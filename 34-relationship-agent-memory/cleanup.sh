#!/usr/bin/env bash
# Delete everything deploy.sh created, in dependency order. Uses the IDs in
# .state.env, so it only touches this demo's resources. Safe to re-run.
#
#   ./cleanup.sh               delete all (including the audit table)
#   KEEP_AUDIT=1 ./cleanup.sh  keep the DynamoDB audit table
set -uo pipefail
cd "$(dirname "$0")"
[ -f .state.env ] || { echo "no .state.env, nothing to clean"; exit 0; }
source .state.env
export AWS_DEFAULT_REGION=$REGION
P=relmem-demo
step() { echo "== $*"; }
wait_gone() {  # $1 description, $2.. command that succeeds while the resource exists
  local d=$1; shift
  for _ in $(seq 120); do "$@" >/dev/null 2>&1 || { echo "   $d gone"; return 0; }; sleep 10; done
  echo "   $d still present after 20 min" >&2
}

step "EventBridge schedule and pipe"
aws scheduler delete-schedule --name "$P-algorithms" 2>/dev/null
aws pipes delete-pipe --name "$P-episodes" >/dev/null 2>&1
wait_gone pipe aws pipes describe-pipe --name "$P-episodes"

step "AgentCore Runtime"
if [ -n "${RUNTIME_ARN:-}" ]; then
  RID=${RUNTIME_ARN##*/}
  aws bedrock-agentcore-control delete-agent-runtime --agent-runtime-id "$RID" >/dev/null 2>&1
  wait_gone runtime aws bedrock-agentcore-control get-agent-runtime --agent-runtime-id "$RID"
  for lg in $(aws logs describe-log-groups --log-group-name-prefix "/aws/bedrock-agentcore/runtimes/$RID" \
                --query 'logGroups[].logGroupName' --output text); do
    aws logs delete-log-group --log-group-name "$lg" && echo "   log group $lg"
  done
fi

step "Step Functions, Lambda, log groups"
for sm in "${WRITE_SM:-}" "${DELETE_SM:-}"; do
  [ -n "$sm" ] && aws stepfunctions delete-state-machine --state-machine-arn "$sm"
done
aws lambda delete-function --function-name "$P-worker" 2>/dev/null
for lg in "/aws/lambda/$P-worker" "/aws/vendedlogs/states/$P-write"; do
  aws logs delete-log-group --log-group-name "$lg" 2>/dev/null && echo "   log group $lg"
done

step "AgentCore Memory, ECR, SQS, DynamoDB"
[ -n "${MEMORY_ID:-}" ] && aws bedrock-agentcore-control delete-memory --memory-id "$MEMORY_ID" >/dev/null
aws ecr delete-repository --repository-name "$P-agent" --force >/dev/null 2>&1
[ -n "${QUEUE_URL:-}" ] && aws sqs delete-queue --queue-url "$QUEUE_URL"
[ -n "${DLQ_URL:-}" ] && aws sqs delete-queue --queue-url "$DLQ_URL"
if [ "${KEEP_AUDIT:-}" != 1 ] && [ -n "${AUDIT_TABLE:-}" ]; then
  aws dynamodb delete-table --table-name "$AUDIT_TABLE" >/dev/null && echo "   audit table deleted"
fi

step "OpenSearch Serverless"
[ -n "${AOSS_ID:-}" ] && aws opensearchserverless delete-collection --id "$AOSS_ID" >/dev/null 2>&1
aws opensearchserverless delete-access-policy --type data --name "$P-access" 2>/dev/null
wait_gone collection bash -c "aws opensearchserverless batch-get-collection --ids '${AOSS_ID:-x}' \
  --query 'collectionDetails[0].id' --output text | grep -q '${AOSS_ID:-x}'"
aws opensearchserverless delete-security-policy --type network --name "$P-net" 2>/dev/null
aws opensearchserverless delete-security-policy --type encryption --name "$P-enc" 2>/dev/null
[ -n "${AOSS_VPCE:-}" ] && aws opensearchserverless delete-vpc-endpoint --id "$AOSS_VPCE" >/dev/null 2>&1

step "ElastiCache Serverless"
aws elasticache delete-serverless-cache --serverless-cache-name "$P" >/dev/null 2>&1
wait_gone cache aws elasticache describe-serverless-caches --serverless-cache-name "$P"
aws elasticache delete-user-group --user-group-id "$P-users" >/dev/null 2>&1
wait_gone "user group" aws elasticache describe-user-groups --user-group-id "$P-users"
aws elasticache delete-user --user-id "$P-app" >/dev/null 2>&1

step "Neptune Analytics"
if [ -n "${GRAPH_ID:-}" ]; then
  aws neptune-graph delete-private-graph-endpoint --graph-identifier "$GRAPH_ID" --vpc-id "$VPC_ID" >/dev/null 2>&1
  wait_gone "private graph endpoint" aws neptune-graph get-private-graph-endpoint --graph-identifier "$GRAPH_ID" --vpc-id "$VPC_ID"
  aws neptune-graph delete-graph --graph-identifier "$GRAPH_ID" --skip-snapshot >/dev/null 2>&1
  wait_gone graph aws neptune-graph get-graph --graph-identifier "$GRAPH_ID"
fi

step "Cognito user pool"
[ -n "${USER_POOL_ID:-}" ] && aws cognito-idp delete-user-pool --user-pool-id "$USER_POOL_ID"

step "IAM roles"
for r in worker runtime sfn pipe scheduler; do
  role="$P-$r"
  aws iam get-role --role-name "$role" >/dev/null 2>&1 || continue
  aws iam delete-role-policy --role-name "$role" --policy-name inline 2>/dev/null
  for arn in $(aws iam list-attached-role-policies --role-name "$role" --query 'AttachedPolicies[].PolicyArn' --output text); do
    aws iam detach-role-policy --role-name "$role" --policy-arn "$arn"
  done
  aws iam delete-role --role-name "$role" && echo "   role $role"
done

step "VPC (NAT, EIP, endpoints, security groups, subnets, route tables, IGW)"
if [ -n "${VPC_ID:-}" ]; then
  [ -n "${NAT_ID:-}" ] && aws ec2 delete-nat-gateway --nat-gateway-id "$NAT_ID" >/dev/null 2>&1 \
    && aws ec2 wait nat-gateway-deleted --nat-gateway-ids "$NAT_ID"
  [ -n "${EIP_ALLOC:-}" ] && aws ec2 release-address --allocation-id "$EIP_ALLOC" 2>/dev/null
  [ -n "${S3_VPCE:-}" ] && aws ec2 delete-vpc-endpoints --vpc-endpoint-ids "$S3_VPCE" >/dev/null 2>&1
  # Lambda / Runtime / service-managed ENIs and endpoints are released asynchronously.
  for _ in $(seq 60); do
    left=$(aws ec2 describe-network-interfaces --filters "Name=vpc-id,Values=$VPC_ID" \
             --query 'length(NetworkInterfaces)' --output text)
    [ "$left" = 0 ] && break
    echo "   waiting for $left network interface(s) to be released ..."; sleep 30
  done
  for sg in "${DATA_SG:-}" "${APP_SG:-}"; do
    [ -n "$sg" ] || continue
    aws ec2 revoke-security-group-ingress --group-id "$sg" \
      --ip-permissions "$(aws ec2 describe-security-groups --group-ids "$sg" --query 'SecurityGroups[0].IpPermissions' --output json)" >/dev/null 2>&1
  done
  for sg in "${DATA_SG:-}" "${APP_SG:-}"; do
    [ -n "$sg" ] && aws ec2 delete-security-group --group-id "$sg" && echo "   sg $sg"
  done
  for sn in "${PUB_SUBNET:-}" "${PRIV_SUBNET_A:-}" "${PRIV_SUBNET_B:-}"; do
    [ -n "$sn" ] && aws ec2 delete-subnet --subnet-id "$sn" && echo "   subnet $sn"
  done
  for rt in "${PUB_RT:-}" "${PRIV_RT:-}"; do
    [ -n "$rt" ] && aws ec2 delete-route-table --route-table-id "$rt" && echo "   route table $rt"
  done
  if [ -n "${IGW_ID:-}" ]; then
    aws ec2 detach-internet-gateway --internet-gateway-id "$IGW_ID" --vpc-id "$VPC_ID"
    aws ec2 delete-internet-gateway --internet-gateway-id "$IGW_ID"
  fi
  aws ec2 delete-vpc --vpc-id "$VPC_ID" && echo "   vpc $VPC_ID"
fi

step "Leftovers tagged Project=$P (expect none)"
aws resourcegroupstaggingapi get-resources --tag-filters "Key=Project,Values=$P" \
  --query 'ResourceTagMappingList[].ResourceARN' --output text
echo "Local files .state.env and .tokens/ were kept; remove them by hand when you no longer need the IDs."
