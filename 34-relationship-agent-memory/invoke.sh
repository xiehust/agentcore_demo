#!/usr/bin/env bash
# Call the AgentCore Runtime as a Cognito user (JWT bearer token).
#
#   ./invoke.sh <user> chat   "<message>" [occurred_at ISO-8601]
#   ./invoke.sh <user> ask    "<question>"
#   ./invoke.sh <user> forget <person_id>
#
# Users created by deploy.sh: alice (tenant acme), carol (tenant acme), bob (tenant globex).
# The tenant is a claim in the ID token; the payload cannot choose it.
# Output JSON goes to stdout; set OUT=<file> to also save it.
set -euo pipefail
cd "$(dirname "$0")"
source .state.env
export AWS_DEFAULT_REGION=$REGION

U=${1:?user}; ACTION=${2:?chat|ask|forget}; ARG=${3:?text, question or person_id}
# A new runtime version only serves new sessions, so the default session id carries the version.
SESSION=${SESSION:-relmem-demo-session-$U-v${RUNTIME_VERSION:-0}-0000000000000000}

tok=".tokens/$U.idtoken"
if [ ! -s "$tok" ] || [ $(( $(date +%s) - $(stat -c %Y "$tok") )) -gt 3000 ]; then
  req=$(mktemp); chmod 600 "$req"
  python3.13 - "$USER_POOL_CLIENT" "$U" ".tokens/$U.pw" > "$req" <<'EOF'
import json, sys
print(json.dumps({"AuthFlow": "USER_PASSWORD_AUTH", "ClientId": sys.argv[1],
                  "AuthParameters": {"USERNAME": sys.argv[2], "PASSWORD": open(sys.argv[3]).read()}}))
EOF
  (umask 077; aws cognito-idp initiate-auth --cli-input-json "file://$req" \
     --query AuthenticationResult.IdToken --output text > "$tok")
  rm -f "$req"
fi

body=$(python3.13 - "$ACTION" "$ARG" "${4:-}" <<'EOF'
import json, sys
action, arg, extra = sys.argv[1:4]
p = {"action": action}
if action == "chat":
    p["text"] = arg
    if extra:
        p["occurred_at"] = extra
elif action == "ask":
    p["question"] = arg
else:
    p["person_id"] = arg
print(json.dumps(p, ensure_ascii=False))
EOF
)
[ -n "${RAW_PAYLOAD:-}" ] && body=$RAW_PAYLOAD   # boundary tests: send an arbitrary payload
ARN_ENC=$(python3.13 -c "import urllib.parse,sys; print(urllib.parse.quote(sys.argv[1], safe=''))" "$RUNTIME_ARN")
resp=$(curl -sS --max-time 300 -X POST \
  "https://bedrock-agentcore.$REGION.amazonaws.com/runtimes/$ARN_ENC/invocations?qualifier=DEFAULT" \
  -H "Authorization: Bearer $(cat "$tok")" -H "Content-Type: application/json" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id: $SESSION" \
  --data-binary "$body")
printf '%s' "$resp" | python3.13 -c '
import json, sys
d = sys.stdin.read()
try:
    print(json.dumps(json.loads(d), ensure_ascii=False, indent=1))
except ValueError:
    print(d)' | tee "${OUT:-/dev/null}"
