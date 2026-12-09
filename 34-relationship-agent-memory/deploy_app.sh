# Sourced by deploy.sh (stage "app"). Expects the infra IDs in the environment.
# Creates: IAM roles, AOSS data access policy, the worker Lambda, the write
# (Express) and delete (Standard) state machines, the SQS -> Step Functions
# pipe, the algorithms schedule, the ECR image and the AgentCore Runtime.

FN="$P-worker"
FN_ARN="arn:aws:lambda:$REGION:$ACCOUNT:function:$FN"
GRAPH_ARN="arn:aws:neptune-graph:$REGION:$ACCOUNT:graph/$GRAPH_ID"
AOSS_ARN="arn:aws:aoss:$REGION:$ACCOUNT:collection/$AOSS_ID"
MEMORY_ARN="arn:aws:bedrock-agentcore:$REGION:$ACCOUNT:memory/$MEMORY_ID"
CACHE_ARN="arn:aws:elasticache:$REGION:$ACCOUNT:serverlesscache:$CACHE_NAME"
CACHE_USER_ARN="arn:aws:elasticache:$REGION:$ACCOUNT:user:$CACHE_USER"
QUEUE_ARN="arn:aws:sqs:$REGION:$ACCOUNT:$P-episodes.fifo"
AUDIT_ARN="arn:aws:dynamodb:$REGION:$ACCOUNT:table/$AUDIT_TABLE"
WRITE_SM_ARN="arn:aws:states:$REGION:$ACCOUNT:stateMachine:$P-write"
DELETE_SM_ARN="arn:aws:states:$REGION:$ACCOUNT:stateMachine:$P-delete"
REPO="$P-agent"
W=/tmp/relmem-deploy; mkdir -p "$W"

BEDROCK_STMT=$(cat <<EOF
{"Effect":"Allow","Action":["bedrock:InvokeModel","bedrock:Converse"],"Resource":[
  "arn:aws:bedrock:$REGION:$ACCOUNT:inference-profile/$LLM_MODEL",
  "arn:aws:bedrock:$REGION:$ACCOUNT:inference-profile/$FAST_MODEL",
  "arn:aws:bedrock:*::foundation-model/${LLM_MODEL#us.}*",
  "arn:aws:bedrock:*::foundation-model/${FAST_MODEL#us.}*",
  "arn:aws:bedrock:$REGION::foundation-model/$EMBED_MODEL"]}
EOF
)
CACHE_STMT="{\"Effect\":\"Allow\",\"Action\":\"elasticache:Connect\",\"Resource\":[\"$CACHE_ARN\",\"$CACHE_USER_ARN\"]}"

mk_role() {  # $1 name, $2 service principal, $3 policy json file
  if ! aws iam get-role --role-name "$1" >/dev/null 2>&1; then
    cat > "$W/trust-$1.json" <<EOF
{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"$2"},
 "Action":"sts:AssumeRole","Condition":{"StringEquals":{"aws:SourceAccount":"$ACCOUNT"}}}]}
EOF
    aws iam create-role --role-name "$1" --assume-role-policy-document "file://$W/trust-$1.json" \
      --tags "$TAGS" >/dev/null
  fi
  aws iam put-role-policy --role-name "$1" --policy-name inline --policy-document "file://$3"
  aws iam get-role --role-name "$1" --query Role.Arn --output text
}

echo "== 9. IAM roles (one per component, scoped to this demo's resources)"
cat > "$W/worker.json" <<EOF
{"Version":"2012-10-17","Statement":[
 $BEDROCK_STMT,
 {"Effect":"Allow","Action":["neptune-graph:ReadDataViaQuery","neptune-graph:WriteDataViaQuery",
   "neptune-graph:DeleteDataViaQuery","neptune-graph:StartGraph"],"Resource":"$GRAPH_ARN"},
 {"Effect":"Allow","Action":"aoss:APIAccessAll","Resource":"$AOSS_ARN"},
 {"Effect":"Allow","Action":["bedrock-agentcore:GetEvent","bedrock-agentcore:DeleteEvent",
   "bedrock-agentcore:ListEvents","bedrock-agentcore:ListSessions",
   "bedrock-agentcore:BatchCreateMemoryRecords","bedrock-agentcore:BatchDeleteMemoryRecords",
   "bedrock-agentcore:ListMemoryRecords","bedrock-agentcore:RetrieveMemoryRecords"],"Resource":"$MEMORY_ARN"},
 $CACHE_STMT,
 {"Effect":"Allow","Action":"dynamodb:UpdateItem","Resource":"$AUDIT_ARN"}
]}
EOF
have WORKER_ROLE_ARN || save WORKER_ROLE_ARN "$(mk_role "$P-worker" lambda.amazonaws.com "$W/worker.json")"
aws iam attach-role-policy --role-name "$P-worker" \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole

cat > "$W/runtime.json" <<EOF
{"Version":"2012-10-17","Statement":[
 {"Effect":"Allow","Action":["ecr:BatchGetImage","ecr:GetDownloadUrlForLayer"],
  "Resource":"arn:aws:ecr:$REGION:$ACCOUNT:repository/$REPO"},
 {"Effect":"Allow","Action":"ecr:GetAuthorizationToken","Resource":"*"},
 {"Effect":"Allow","Action":["logs:CreateLogGroup","logs:DescribeLogStreams","logs:CreateLogStream","logs:PutLogEvents"],
  "Resource":["arn:aws:logs:$REGION:$ACCOUNT:log-group:/aws/bedrock-agentcore/runtimes/*",
              "arn:aws:logs:$REGION:$ACCOUNT:log-group:/aws/bedrock-agentcore/runtimes/*:log-stream:*"]},
 {"Effect":"Allow","Action":"logs:DescribeLogGroups","Resource":"arn:aws:logs:$REGION:$ACCOUNT:log-group:*"},
 $BEDROCK_STMT,
 {"Effect":"Allow","Action":["neptune-graph:ReadDataViaQuery","neptune-graph:StartGraph"],"Resource":"$GRAPH_ARN"},
 {"Effect":"Allow","Action":"aoss:APIAccessAll","Resource":"$AOSS_ARN"},
 {"Effect":"Allow","Action":["bedrock-agentcore:CreateEvent","bedrock-agentcore:RetrieveMemoryRecords"],
  "Resource":"$MEMORY_ARN"},
 {"Effect":"Allow","Action":"sqs:SendMessage","Resource":"$QUEUE_ARN"},
 {"Effect":"Allow","Action":"states:StartExecution","Resource":"$DELETE_SM_ARN"},
 $CACHE_STMT
]}
EOF
have RUNTIME_ROLE_ARN || save RUNTIME_ROLE_ARN "$(mk_role "$P-runtime" bedrock-agentcore.amazonaws.com "$W/runtime.json")"

cat > "$W/sfn.json" <<EOF
{"Version":"2012-10-17","Statement":[
 {"Effect":"Allow","Action":"lambda:InvokeFunction","Resource":["$FN_ARN","$FN_ARN:*"]},
 {"Effect":"Allow","Action":["logs:CreateLogDelivery","logs:GetLogDelivery","logs:UpdateLogDelivery",
   "logs:DeleteLogDelivery","logs:ListLogDeliveries","logs:PutResourcePolicy",
   "logs:DescribeResourcePolicies","logs:DescribeLogGroups"],"Resource":"*"}
]}
EOF
have SFN_ROLE_ARN || save SFN_ROLE_ARN "$(mk_role "$P-sfn" states.amazonaws.com "$W/sfn.json")"

cat > "$W/pipe.json" <<EOF
{"Version":"2012-10-17","Statement":[
 {"Effect":"Allow","Action":["sqs:ReceiveMessage","sqs:DeleteMessage","sqs:GetQueueAttributes"],"Resource":"$QUEUE_ARN"},
 {"Effect":"Allow","Action":"states:StartSyncExecution","Resource":"$WRITE_SM_ARN"}
]}
EOF
have PIPE_ROLE_ARN || save PIPE_ROLE_ARN "$(mk_role "$P-pipe" pipes.amazonaws.com "$W/pipe.json")"

cat > "$W/sched.json" <<EOF
{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":"lambda:InvokeFunction","Resource":"$FN_ARN"}]}
EOF
have SCHED_ROLE_ARN || save SCHED_ROLE_ARN "$(mk_role "$P-scheduler" scheduler.amazonaws.com "$W/sched.json")"
sleep 10  # IAM propagation

echo "== 10. OpenSearch data access policy (worker: read/write, runtime: read only)"
cat > "$W/aoss-access.json" <<EOF
[{"Rules":[{"ResourceType":"index","Resource":["index/$P/*"],
   "Permission":["aoss:CreateIndex","aoss:DescribeIndex","aoss:UpdateIndex","aoss:ReadDocument","aoss:WriteDocument"]}],
  "Principal":["$WORKER_ROLE_ARN"]},
 {"Rules":[{"ResourceType":"index","Resource":["index/$P/*"],"Permission":["aoss:DescribeIndex","aoss:ReadDocument"]}],
  "Principal":["$RUNTIME_ROLE_ARN"]}]
EOF
if ! have AOSS_ACCESS; then
  aws opensearchserverless create-access-policy --type data --name "$P-access" \
    --policy "file://$W/aoss-access.json" >/dev/null
  save AOSS_ACCESS "$P-access"
fi

ENV_VARS="GRAPH_ID=$GRAPH_ID,AOSS_ENDPOINT=$AOSS_ENDPOINT,CACHE_ENDPOINT=$CACHE_ENDPOINT,CACHE_NAME=$CACHE_NAME,CACHE_USER=$CACHE_USER,MEMORY_ID=$MEMORY_ID,QUEUE_URL=$QUEUE_URL,DELETE_SM_ARN=$DELETE_SM_ARN,AUDIT_TABLE=$AUDIT_TABLE,LLM_MODEL=$LLM_MODEL,FAST_MODEL=$FAST_MODEL,EMBED_MODEL=$EMBED_MODEL"
[ -n "${RELMEM_NOW:-}" ] && ENV_VARS="$ENV_VARS,RELMEM_NOW=$RELMEM_NOW"

echo "== 11. Worker Lambda (arm64, python3.13, private subnets)"
rm -rf build/lambda && mkdir -p build/lambda
python3.13 -m pip install -q --platform manylinux2014_aarch64 --python-version 3.13 --only-binary=:all: \
  --target build/lambda boto3==1.44.21 opensearch-py==3.2.0 redis==8.2.0 requests==2.34.2
cp -r src/relmem src/handler.py build/lambda/
(cd build/lambda && rm -rf ./*.dist-info/RECORD && zip -qr ../worker.zip .)
if ! have LAMBDA_CREATED; then
  aws lambda create-function --function-name "$FN" --runtime python3.13 --architectures arm64 \
    --role "$WORKER_ROLE_ARN" --handler handler.handler --zip-file fileb://build/worker.zip \
    --timeout 300 --memory-size 1024 \
    --vpc-config "SubnetIds=$PRIV_SUBNET_A,$PRIV_SUBNET_B,SecurityGroupIds=$APP_SG" \
    --environment "Variables={$ENV_VARS}" --tags "Project=$P" >/dev/null
  save LAMBDA_CREATED "$FN"
else
  aws lambda update-function-code --function-name "$FN" --zip-file fileb://build/worker.zip >/dev/null
  aws lambda wait function-updated-v2 --function-name "$FN"
  aws lambda update-function-configuration --function-name "$FN" --environment "Variables={$ENV_VARS}" >/dev/null
fi
aws lambda wait function-active-v2 --function-name "$FN"
aws lambda wait function-updated-v2 --function-name "$FN"

echo "== 12. State machines: write (Express, run synchronously by the pipe) and delete (Standard)"
task() {  # $1 state name, $2 step, $3 next or END
  local nxt; if [ "$3" = END ]; then nxt='"End":true'; else nxt="\"Next\":\"$3\""; fi
  cat <<EOF
"$1":{"Type":"Task","Resource":"arn:aws:states:::lambda:invoke",
 "Parameters":{"FunctionName":"$FN_ARN","Payload":{"step":"$2","input.\$":"\$"}},
 "OutputPath":"\$.Payload",
 "Retry":[{"ErrorEquals":["Lambda.ServiceException","Lambda.AWSLambdaException","Lambda.SdkClientException","Lambda.TooManyRequestsException"],
           "IntervalSeconds":2,"MaxAttempts":3,"BackoffRate":2}],
 $4 $nxt}
EOF
}
cat > "$W/write-sm.json" <<EOF
{"Comment":"Episode -> extract -> resolve -> temporal graph -> indexes","StartAt":"Load","States":{
$(task Load load Extract ""),
$(task Extract extract Resolve ""),
$(task Resolve resolve WriteGraph ""),
$(task WriteGraph write_graph Index ""),
$(task Index index END "")
}}
EOF
CATCH='"Catch":[{"ErrorEquals":["States.ALL"],"ResultPath":"$.caught","Next":"AuditFail"}],'
cat > "$W/delete-sm.json" <<EOF
{"Comment":"Cascade delete by personId or userId, with an audit record","StartAt":"AuditStart","States":{
$(task AuditStart audit_start Verify "$CATCH"),
$(task Verify verify DeleteGraph "$CATCH"),
$(task DeleteGraph delete_graph DeleteSearch "$CATCH"),
$(task DeleteSearch delete_search DeleteMemory "$CATCH"),
$(task DeleteMemory delete_memory InvalidateCache "$CATCH"),
$(task InvalidateCache invalidate_cache Recompute "$CATCH"),
$(task Recompute recompute AuditFinish "$CATCH"),
$(task AuditFinish audit_finish END "$CATCH"),
"AuditFail":{"Type":"Task","Resource":"arn:aws:states:::lambda:invoke",
 "Parameters":{"FunctionName":"$FN_ARN","Payload":{"step":"audit_fail","state.\$":"\$","error.\$":"\$.caught"}},
 "OutputPath":"\$.Payload","Next":"Failed"},
"Failed":{"Type":"Fail","Error":"DeleteFailed"}
}}
EOF
python3.13 -m json.tool "$W/write-sm.json" >/dev/null && python3.13 -m json.tool "$W/delete-sm.json" >/dev/null
aws logs create-log-group --log-group-name "/aws/vendedlogs/states/$P-write" 2>/dev/null || true
aws logs put-retention-policy --log-group-name "/aws/vendedlogs/states/$P-write" --retention-in-days 7
LOGCFG="{\"level\":\"ALL\",\"includeExecutionData\":false,\"destinations\":[{\"cloudWatchLogsLogGroup\":{\"logGroupArn\":\"arn:aws:logs:$REGION:$ACCOUNT:log-group:/aws/vendedlogs/states/$P-write:*\"}}]}"
if ! have WRITE_SM; then
  aws stepfunctions create-state-machine --name "$P-write" --type EXPRESS --role-arn "$SFN_ROLE_ARN" \
    --definition "file://$W/write-sm.json" --logging-configuration "$LOGCFG" --tags "key=Project,value=$P" >/dev/null
  save WRITE_SM "$WRITE_SM_ARN"
else
  aws stepfunctions update-state-machine --state-machine-arn "$WRITE_SM_ARN" --definition "file://$W/write-sm.json" >/dev/null
fi
if ! have DELETE_SM; then
  aws stepfunctions create-state-machine --name "$P-delete" --type STANDARD --role-arn "$SFN_ROLE_ARN" \
    --definition "file://$W/delete-sm.json" --tags "key=Project,value=$P" >/dev/null
  save DELETE_SM "$DELETE_SM_ARN"
else
  aws stepfunctions update-state-machine --state-machine-arn "$DELETE_SM_ARN" --definition "file://$W/delete-sm.json" >/dev/null
fi

echo "== 13. EventBridge Pipe SQS FIFO -> write state machine; Scheduler for graph algorithms"
if ! have PIPE_NAME; then
  aws pipes create-pipe --name "$P-episodes" --role-arn "$PIPE_ROLE_ARN" --source "$QUEUE_ARN" \
    --source-parameters '{"SqsQueueParameters":{"BatchSize":1}}' --target "$WRITE_SM_ARN" \
    --target-parameters '{"StepFunctionStateMachineParameters":{"InvocationType":"REQUEST_RESPONSE"}}' \
    --tags "Project=$P" >/dev/null
  save PIPE_NAME "$P-episodes"
fi
if ! have SCHEDULE_NAME; then
  aws scheduler create-schedule --name "$P-algorithms" --schedule-expression "rate(6 hours)" \
    --flexible-time-window Mode=OFF \
    --target "{\"Arn\":\"$FN_ARN\",\"RoleArn\":\"$SCHED_ROLE_ARN\",\"Input\":\"{\\\"step\\\":\\\"algorithms\\\"}\"}" >/dev/null
  save SCHEDULE_NAME "$P-algorithms"
fi
echo "   create the OpenSearch index"
aws lambda invoke --function-name "$FN" --cli-binary-format raw-in-base64-out \
  --payload '{"step":"init_index"}' "$W/init.json" >/dev/null && cat "$W/init.json"; echo

echo "== 14. ECR image (arm64) and AgentCore Runtime (VPC mode, Cognito JWT inbound auth)"
aws ecr describe-repositories --repository-names "$REPO" >/dev/null 2>&1 \
  || aws ecr create-repository --repository-name "$REPO" --image-scanning-configuration scanOnPush=true \
       --tags "$TAGS" >/dev/null
have REPO_NAME || save REPO_NAME "$REPO"
TAG=$(date -u +%Y%m%d%H%M%S)
IMAGE="$ACCOUNT.dkr.ecr.$REGION.amazonaws.com/$REPO:$TAG"
aws ecr get-login-password | docker login --username AWS --password-stdin "$ACCOUNT.dkr.ecr.$REGION.amazonaws.com" >/dev/null
docker build -q --platform linux/arm64 -t "$IMAGE" src
docker push -q "$IMAGE"
DISCOVERY="https://cognito-idp.$REGION.amazonaws.com/$USER_POOL_ID/.well-known/openid-configuration"
RT_ENV=$(python3.13 -c "import json,sys; print(json.dumps(dict(kv.split('=',1) for kv in sys.argv[1].split(','))))" "$ENV_VARS")
RT_ARGS=(--role-arn "$RUNTIME_ROLE_ARN"
  --agent-runtime-artifact "{\"containerConfiguration\":{\"containerUri\":\"$IMAGE\"}}"
  --network-configuration "{\"networkMode\":\"VPC\",\"networkModeConfig\":{\"subnets\":[\"$PRIV_SUBNET_A\",\"$PRIV_SUBNET_B\"],\"securityGroups\":[\"$APP_SG\"]}}"
  --authorizer-configuration "{\"customJWTAuthorizer\":{\"discoveryUrl\":\"$DISCOVERY\",\"allowedAudience\":[\"$USER_POOL_CLIENT\"]}}"
  --request-header-configuration '{"requestHeaderAllowlist":["Authorization"]}'
  --environment-variables "$RT_ENV")
if ! have RUNTIME_ARN; then
  save RUNTIME_ARN "$(aws bedrock-agentcore-control create-agent-runtime --agent-runtime-name "${P_}_agent" \
    "${RT_ARGS[@]}" --tags "Project=$P" --query agentRuntimeArn --output text)"
else
  aws bedrock-agentcore-control update-agent-runtime --agent-runtime-id "${RUNTIME_ARN##*/}" "${RT_ARGS[@]}" >/dev/null
fi
until [ "$(aws bedrock-agentcore-control get-agent-runtime --agent-runtime-id "${RUNTIME_ARN##*/}" \
          --query status --output text)" = READY ]; do sleep 5; done
save RUNTIME_VERSION "$(aws bedrock-agentcore-control get-agent-runtime --agent-runtime-id "${RUNTIME_ARN##*/}" \
  --query agentRuntimeVersion --output text)"
echo "runtime ${RUNTIME_ARN##*/} READY (image $TAG)"
