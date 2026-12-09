#!/usr/bin/env bash
# End-to-end demo; every output is saved under results/.
#
#   ./run_demo.sh write    send data/conversations.json through the Runtime, wait for the pipeline
#   ./run_demo.sh algo     run PageRank / Louvain / closeness now (normally every 6 hours)
#   ./run_demo.sh graph    dump each user's subgraph (persons, aliases, bi-temporal edges)
#   ./run_demo.sh ask      read-path questions, including cross-tenant ones
#   ./run_demo.sh boundary auth / payload spoofing / bad ids / SQS redelivery
#   ./run_demo.sh delete   cascade delete tests (person and user scope, refusals, audit)
#   ./run_demo.sh all
set -euo pipefail
cd "$(dirname "$0")"
source .state.env
export AWS_DEFAULT_REGION=$REGION
mkdir -p results

lambda() {  # $1 payload json, $2 output file
  aws lambda invoke --function-name "$P_FN" --cli-binary-format raw-in-base64-out \
    --cli-read-timeout 300 --payload "$1" /tmp/relmem-lambda.json --query FunctionError --output text >/dev/null
  python3.13 -m json.tool --no-ensure-ascii /tmp/relmem-lambda.json > "$2"
  echo "  -> $2"
}
P=relmem-demo
P_FN=$P-worker

wait_pipeline() {
  echo "  waiting for the queue to drain ..."
  local idle=0
  while [ $idle -lt 3 ]; do
    sleep 10
    n=$(aws sqs get-queue-attributes --queue-url "$QUEUE_URL" \
          --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible \
          --query 'sum([to_number(Attributes.ApproximateNumberOfMessages), to_number(Attributes.ApproximateNumberOfMessagesNotVisible)])' --output text)
    if [ "$n" = "0" ]; then idle=$((idle + 1)); else idle=0; fi
  done
  dlq=$(aws sqs get-queue-attributes --queue-url "$DLQ_URL" --attribute-names ApproximateNumberOfMessages \
          --query Attributes.ApproximateNumberOfMessages --output text)
  echo "  queue empty; DLQ messages: $dlq"
}

write() {
  date +%s > results/.write_started
  python3.13 -c 'import json; [print(m["user"], m["occurred_at"], m["text"], sep="\t") for m in json.load(open("data/conversations.json"))["messages"]]' > /tmp/relmem-msgs.tsv
  i=0
  while IFS=$'\t' read -r u at text; do
    i=$((i + 1))
    OUT=$(printf 'results/01_write_%02d_%s.json' "$i" "$u") ./invoke.sh "$u" chat "$text" "$at" >/dev/null
    echo "  [$i] $u $at $text"
  done < /tmp/relmem-msgs.tsv
  wait_pipeline
  exec_summary
}

exec_summary() {
  aws logs filter-log-events --log-group-name "/aws/vendedlogs/states/$P-write" \
    --start-time $(( $(cat results/.write_started 2>/dev/null || echo $(( $(date +%s) - 3600 ))) * 1000 )) \
    --query 'events[].message' --output text \
    | grep -o '"type":"Execution[A-Za-z]*"' | sort | uniq -c > results/01_write_executions.txt
  cat results/01_write_executions.txt
}

algo() { lambda '{"step":"algorithms"}' results/02_algorithms.json; }

graph() {
  for spec in acme:alice acme:carol globex:bob; do
    lambda "{\"step\":\"inspect\",\"what\":\"graph\",\"tenant\":\"${spec%%:*}\",\"user\":\"${spec##*:}\"}" \
      "results/02_graph_${spec##*:}.json"
  done
}

ask() {
  local n=0
  q() { n=$((n + 1)); OUT=$(printf 'results/03_ask_%02d_%s.json' "$n" "$1") ./invoke.sh "$1" ask "$2" >/dev/null
        echo "  [$n] $1: $2"; python3.13 -c 'import json,sys; print("     ", json.load(open(sys.argv[1])).get("answer","")[:300].replace("\n"," "))' \
        "$(printf 'results/03_ask_%02d_%s.json' "$n" "$1")"; }
  q alice "我现在和王磊是什么关系？"
  q alice "我和王磊的关系是怎么变化的？"
  q alice "这周末想组个聚会，该叫谁？"
  q alice "2025年底的时候我和李娜是什么关系？"
  q alice "张伟的老婆最近怎么样了？"
  q alice "小王最近在忙什么？"
  q alice "我和王建国熟吗？"
  q carol "我现在和王磊是什么关系？"
  q bob "王磊是谁？"
  q bob "张伟的老婆怎么样了？"
  q alice "我和王磊的关系是怎么变化的？"   # second time: profile served from Valkey
}

pid_of() {  # $1 user json, $2 name
  python3.13 -c 'import json,sys; print(next(p["id"] for p in json.load(open(sys.argv[1]))["persons"] if p["name"]==sys.argv[2]))' "$1" "$2"
}

find() {  # $1 tenant $2 user $3 name $4 person_id $5 out
  lambda "{\"step\":\"inspect\",\"what\":\"find_person\",\"tenant\":\"$1\",\"user\":\"$2\",\"name\":\"$3\",\"person_id\":\"$4\"}" "$5"
}

wait_exec() {  # $1 execution arn -> status
  local s
  while :; do
    s=$(aws stepfunctions describe-execution --execution-arn "$1" --query status --output text)
    [ "$s" != RUNNING ] && { echo "$s"; return; }
    sleep 5
  done
}

delete() {
  LINA=$(pid_of results/02_graph_alice.json 李娜)
  echo "  李娜 = $LINA"
  find acme alice 李娜 "$LINA" results/04_before_delete_lina.json

  echo "  [boundary] bob (tenant globex) asks the runtime to forget alice's person id"
  OUT=results/04_forget_cross_tenant_by_bob.json ./invoke.sh bob forget "$LINA" >/dev/null
  echo "  [boundary] admin starts the workflow with a mismatched owner (tenant globex / bob)"
  arn=$(aws stepfunctions start-execution --state-machine-arn "$DELETE_SM" --name "del-mismatch-$(date +%s)" \
        --input "{\"audit_id\":\"del-mismatch-$(date +%s)\",\"scope\":\"person\",\"tenant\":\"globex\",\"user\":\"bob\",\"person_id\":\"$LINA\",\"requested_by\":\"admin-cli\"}" \
        --query executionArn --output text)
  echo "  status: $(wait_exec "$arn")"
  aws stepfunctions describe-execution --execution-arn "$arn" --query '{status:status,error:error,output:output}' \
    > results/04_delete_mismatch_execution.json

  echo "  alice forgets 李娜 through the runtime"
  OUT=results/04_forget_lina.json ./invoke.sh alice forget "$LINA" >/dev/null
  arn=$(python3.13 -c 'import json; print(json.load(open("results/04_forget_lina.json"))["execution_arn"])')
  echo "  status: $(wait_exec "$arn")"
  aws stepfunctions get-execution-history --execution-arn "$arn" \
    --query 'events[?type==`TaskStateExited`].stateExitedEventDetails.{state:name,output:output}' \
    > results/04_delete_lina_history.json
  audit=$(python3.13 -c 'import json; print(json.load(open("results/04_forget_lina.json"))["audit_id"])')
  aws dynamodb get-item --table-name "$AUDIT_TABLE" --key "{\"audit_id\":{\"S\":\"$audit\"}}" > results/04_audit_lina.json
  sleep 15  # OpenSearch Serverless refresh
  find acme alice 李娜 "$LINA" results/04_after_delete_lina.json
  OUT=results/04_ask_after_delete_1.json ./invoke.sh alice ask "我和李娜是什么关系？" >/dev/null
  OUT=results/04_ask_after_delete_2.json ./invoke.sh alice ask "我前女友送过我什么？" >/dev/null
  OUT=results/04_ask_after_delete_3.json ./invoke.sh alice ask "我和李娜是什么关系？" >/dev/null  # cache path again
  echo "  forgetting the same person again"
  OUT=results/04_forget_lina_again.json ./invoke.sh alice forget "$LINA" >/dev/null

  echo "  admin deletes user bob (scope=user)"
  BOB_WL=$(pid_of results/02_graph_bob.json 王磊)
  find globex bob 王磊 "$BOB_WL" results/04_before_delete_bob.json
  audit="del-user-bob-$(date +%s)"
  arn=$(aws stepfunctions start-execution --state-machine-arn "$DELETE_SM" --name "$audit" \
        --input "{\"audit_id\":\"$audit\",\"scope\":\"user\",\"tenant\":\"globex\",\"user\":\"bob\",\"requested_by\":\"admin-cli\"}" \
        --query executionArn --output text)
  echo "  status: $(wait_exec "$arn")"
  aws dynamodb get-item --table-name "$AUDIT_TABLE" --key "{\"audit_id\":{\"S\":\"$audit\"}}" > results/04_audit_user_bob.json
  sleep 15
  find globex bob 王磊 "$BOB_WL" results/04_after_delete_bob.json
  lambda '{"step":"inspect","what":"graph","tenant":"globex","user":"bob"}' results/04_graph_bob_after_delete.json
  lambda '{"step":"inspect","what":"graph","tenant":"acme","user":"alice"}' results/04_graph_alice_after_delete.json
  aws dynamodb scan --table-name "$AUDIT_TABLE" > results/04_audit_table.json
}

boundary() {
  local url arn_enc tok body
  arn_enc=$(python3.13 -c "import urllib.parse,sys; print(urllib.parse.quote(sys.argv[1], safe=''))" "$RUNTIME_ARN")
  url="https://bedrock-agentcore.$REGION.amazonaws.com/runtimes/$arn_enc/invocations?qualifier=DEFAULT"
  sid="relmem-demo-boundary-0000000000000000000000"
  {
    echo "## 1. no token"
    curl -sS -w '\nHTTP %{http_code}\n' -X POST "$url" -H "Content-Type: application/json" \
      -H "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id: $sid" -d '{"action":"ask","question":"王磊是谁"}'
    echo "## 2. token with a forged tenant claim (payload edited, signature kept)"
    tok=$(python3.13 - .tokens/bob.idtoken <<'PY'
import base64, json, sys
h, p, sig = open(sys.argv[1]).read().strip().split(".")
c = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
c["custom:tenant"], c["cognito:username"] = "acme", "alice"
print(h + "." + base64.urlsafe_b64encode(json.dumps(c).encode()).decode().rstrip("=") + "." + sig)
PY
)
    curl -sS -w '\nHTTP %{http_code}\n' -X POST "$url" -H "Content-Type: application/json" \
      -H "Authorization: Bearer $tok" -H "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id: $sid" \
      -d '{"action":"ask","question":"王磊是谁"}'
    echo "## 3. SigV4 (IAM) invocation of a JWT-protected runtime"
    printf '{"action":"ask","question":"王磊是谁"}' > /tmp/relmem-b.json
    aws bedrock-agentcore invoke-agent-runtime --agent-runtime-arn "$RUNTIME_ARN" --runtime-session-id "$sid" \
      --payload fileb:///tmp/relmem-b.json /tmp/relmem-b.out 2>&1 | tail -2 || true
  } > results/05_boundary_auth.txt 2>&1
  echo "  -> results/05_boundary_auth.txt"
  [ "${AUTH_ONLY:-}" = 1 ] && return
  echo "  4. bob puts tenant/user of alice into the payload"
  RAW_PAYLOAD='{"action":"ask","question":"我和李娜是什么关系？","tenant":"acme","user":"alice"}' \
    OUT=results/05_boundary_payload_spoof.json ./invoke.sh bob ask x >/dev/null
  echo "  5. invalid person id / injection attempt in forget"
  RAW_PAYLOAD='{"action":"forget","person_id":"x\" OR 1=1 //"}' OUT=results/05_boundary_bad_person_id.json \
    ./invoke.sh alice forget x >/dev/null || true
  echo "  6. redelivered SQS message for an already processed episode (idempotency)"
  body=$(python3.13 -c 'import json; d=json.load(open("results/01_write_01_alice.json"))["stored"]; print(json.dumps({"tenant":"acme","user":"alice","session_id":d["session_id"],"event_id":d["memory_event_id"],"occurred_at":d["occurred_at"]}))')
  lambda '{"step":"inspect","what":"graph","tenant":"acme","user":"alice"}' /tmp/relmem-before.json >/dev/null
  aws sqs send-message --queue-url "$QUEUE_URL" --message-body "$body" --message-group-id acme_alice \
    --message-deduplication-id "redeliver-$(date +%s)" > /dev/null
  date +%s > results/.write_started
  wait_pipeline
  lambda '{"step":"inspect","what":"graph","tenant":"acme","user":"alice"}' /tmp/relmem-after.json >/dev/null
  python3.13 - <<'PY' > results/05_boundary_redelivery.json
import json
b, a = json.load(open("/tmp/relmem-before.json")), json.load(open("/tmp/relmem-after.json"))
print(json.dumps({"node_counts_before": b["node_counts"], "node_counts_after": a["node_counts"],
                  "relations_before": len(b["relations"]), "relations_after": len(a["relations"]),
                  "mentions_before": {r["id"]: r["mentions"] for r in b["relations"]},
                  "mentions_after": {r["id"]: r["mentions"] for r in a["relations"]},
                  "unchanged": b["node_counts"] == a["node_counts"] and b["relations"] == a["relations"]},
                 ensure_ascii=False, indent=1))
PY
  echo "  -> results/05_boundary_redelivery.json"
}

case "${1:-all}" in
  write) write ;; wait) wait_pipeline; exec_summary ;; boundary) boundary ;; algo) algo ;; graph) graph ;; ask) ask ;; delete) delete ;;
  all) write; algo; graph; ask; boundary; delete ;;
  *) echo "usage: $0 [write|algo|graph|ask|delete|all]" >&2; exit 2 ;;
esac
