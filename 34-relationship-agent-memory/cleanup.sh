#!/usr/bin/env bash
# Delete everything deploy.sh created, in dependency order, then check every
# item again. Only the IDs in .state.env and exact resource names are used, and
# the Project tag or the name is checked before each delete.
#
#   ./cleanup.sh               delete all (including the audit table)
#   KEEP_AUDIT=1 ./cleanup.sh  keep the DynamoDB audit table
#
# Exit code: 0 everything is confirmed gone; 1 something is left or could not be
# checked (listed at the end, re-run after fixing the cause); 2 nothing was
# deleted because the state file or the credentials do not fit.
#
# Every wait has a limit, in seconds: WAIT (one resource, default 1200) and
# ENI_WAIT (network interfaces that Lambda and AgentCore release on their own,
# default 1800). POLL is the interval (default 10).
set -uo pipefail
export AWS_PAGER=""
die() { echo "ERROR: $*" >&2; exit 2; }
cd "$(dirname "$0")" || exit 2
[ -f .state.env ] || die "no .state.env here, so there is no record of what to delete"
# shellcheck source=/dev/null
source .state.env
WAIT=${WAIT:-1200} ENI_WAIT=${ENI_WAIT:-1800} POLL=${POLL:-10}
P=${PREFIX:-relmem-demo}
for v in VPC_ID IGW_ID PUB_SUBNET PRIV_SUBNET_A PRIV_SUBNET_B EIP_ALLOC NAT_ID PUB_RT PRIV_RT S3_VPCE \
         APP_SG DATA_SG GRAPH_ID AOSS_VPCE AOSS_ID MEMORY_ID USER_POOL_ID RUNTIME_ARN CACHE_NAME; do
  [ "${!v:-None}" != None ] || printf -v "$v" '%s' ''   # a failed create leaves an empty value or "None"
done
for arn in "$RUNTIME_ARN" "${WRITE_SM:-}" "${WORKER_ROLE_ARN:-}"; do   # a rebuilt state file may lack ACCOUNT
  [ -n "${ACCOUNT:-}" ] || ACCOUNT=$(cut -s -d: -f5 <<<"$arn")
done
[ -n "${REGION:-}" ] && [ -n "$ACCOUNT" ] || die "add REGION=... and ACCOUNT=... to .state.env"
[ -z "$CACHE_NAME" ] || [ "$CACHE_NAME" = "$P" ] || die ".state.env was written with PREFIX=$CACHE_NAME; set it and re-run"
export AWS_DEFAULT_REGION=$REGION AWS_REGION=$REGION
# With the wrong account every lookup would answer "not found".
me=$(aws sts get-caller-identity --query Account --output text) || die "cannot verify the AWS credentials"
[ "$me" = "$ACCOUNT" ] || die "the credentials are for a different account than .state.env"
RID=${RUNTIME_ARN##*/}
SM_ARN="arn:aws:states:$REGION:$ACCOUNT:stateMachine:$P"
QUEUE="https://sqs.$REGION.amazonaws.com/$ACCOUNT/$P-episodes"

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
DENIED='\((AccessDenied|AccessDeniedException|UnauthorizedOperation|AuthorizationError|ExpiredToken|ExpiredTokenException|RequestExpired|InvalidClientTokenId|UnrecognizedClientException)\)|Unable to locate credentials'
FOUND=() ERR="" TAIL=""  # results of the last look: IDs, error text, end of the ARN
# macOS ships bash 3.2, which has no associative arrays: keep one variable per item.
put() { printf -v "$1_${2//[^A-Za-z0-9]/_}" '%s' "$3"; }
get() { local name="$1_${2//[^A-Za-z0-9]/_}"; printf '%s' "${!name:-}"; }
note() { put NOTE "$1" "$2"; }                # why an item is still there
is_gone() { local name="GONE_${1//[^A-Za-z0-9]/_}"; [ -n "${!name:-}" ]; }   # confirmed gone
ITEMS=""                                      # everything to check again at the end
track() { case " $ITEMS " in *" $1 "*) ;; *) ITEMS="$ITEMS $1" ;; esac; }
TAB=$'\t'
step() { echo "== $*"; }

# look ARN_TAIL OWNER NOT_FOUND_CODES aws-arguments...
# The query prints one "id<TAB>owner" line per match. Returns 0 present and ours,
# 1 confirmed gone, 2 cannot tell, 3 present but not ours. A failed query is
# never read as "gone": only the listed codes are (EMPTY = an empty list).
look() {
  local owner=$2 codes=$3 try out line foreign=0
  TAIL=$1; shift 3
  FOUND=()
  for try in 1 2 3; do
    if out=$(aws "$@" --output text 2>"$TMP/err"); then ERR=""; break; fi
    ERR=$(tr -s '\n\t ' ' ' <"$TMP/err")
    [[ $ERR =~ \(($codes)\) ]] && return 1
    [[ $ERR =~ $DENIED || $try == 3 ]] && return 2
    sleep "$POLL"
  done
  while IFS= read -r line; do
    [[ -n $line && $line != None ]] || continue
    FOUND+=("${line%%"$TAB"*}")
    [[ ${line##*"$TAB"} == "$owner" ]] || foreign=1
  done <<<"$out"
  if ((${#FOUND[@]} == 0)); then
    [[ $codes == *EMPTY* ]] && return 1
    ERR="unexpected empty answer"; return 2
  fi
  ((foreign == 0)) || return 3
}
look_ec2() {  # $1 ARN type, $2 ID, $3 not-found code, $4 describe command, $5 its ID option, $6 result list, $7 ID field
  [ -n "$2" ] || return 4
  look "$1/$2" "$P" "EMPTY|$3" ec2 "$4" "$5" "$2" --query "$6.[$7, Tags[?Key=='Project'].Value | [0]]"
}
look_logs() {
  look "log-group:$1" "$1" EMPTY logs describe-log-groups --log-group-name-prefix "$1" \
    --query "logGroups[?logGroupName=='$1'].logGroupName"
}

probe() {  # $1 item; returns what look returns, or 4 when .state.env has no ID for it
  local agentcore=bedrock-agentcore-control nf=ResourceNotFoundException
  case $1 in
    schedule) look "schedule/default/$P-algorithms" "$P-algorithms" $nf scheduler get-schedule --name "$P-algorithms" --query Name ;;
    pipe) look "pipe/$P-episodes" "$P-episodes" NotFoundException pipes describe-pipe --name "$P-episodes" --query Name ;;
    runtime) [ -n "$RID" ] || return 4
      look "runtime/$RID" "${P//-/_}_agent" $nf $agentcore get-agent-runtime --agent-runtime-id "$RID" \
        --query '[agentRuntimeId, agentRuntimeName]' ;;
    workload-identity) [ -n "$RID" ] || return 4   # created and deleted by AgentCore together with the Runtime
      look "workload-identity/$RID" "$RID" $nf $agentcore get-workload-identity --name "$RID" --query name ;;
    state-machine-*) look "stateMachine:$P-${1##*-}" "$P-${1##*-}" StateMachineDoesNotExist \
      stepfunctions describe-state-machine --state-machine-arn "$SM_ARN-${1##*-}" --query name ;;
    lambda-function) look "function:$P-worker" "$P-worker" $nf lambda get-function --function-name "$P-worker" \
      --query Configuration.FunctionName ;;
    lambda-interfaces) [ -n "$VPC_ID" ] || return 4
      look "" "$VPC_ID" EMPTY ec2 describe-network-interfaces --filters "Name=vpc-id,Values=$VPC_ID" \
        "Name=description,Values=AWS Lambda VPC ENI-$P-worker-*" --query 'NetworkInterfaces[].[NetworkInterfaceId, VpcId]' ;;
    memory) [ -n "$MEMORY_ID" ] || return 4
      look "memory/$MEMORY_ID" "${P//-/_}" $nf $agentcore get-memory --memory-id "$MEMORY_ID" --query 'memory.[id, name]' ;;
    ecr-repository) look "repository/$P-agent" "$P-agent" RepositoryNotFoundException \
      ecr describe-repositories --repository-names "$P-agent" --query 'repositories[].repositoryName' ;;
    queue|queue-dlq) local q=$P-episodes${1#queue}.fifo
      look "$q" "arn:aws:sqs:$REGION:$ACCOUNT:$q" 'AWS.SimpleQueueService.NonExistentQueue|QueueDoesNotExist' \
        sqs get-queue-attributes --queue-url "$QUEUE${1#queue}.fifo" --attribute-names QueueArn --query Attributes.QueueArn ;;
    audit-table) look "table/$P-audit" "$P-audit" $nf dynamodb describe-table --table-name "$P-audit" --query Table.TableName ;;
    search-collection) [ -n "$AOSS_ID" ] || return 4
      look "collection/$AOSS_ID" "$P" EMPTY opensearchserverless batch-get-collection --ids "$AOSS_ID" \
        --query 'collectionDetails[].[id, name]' ;;
    search-access-policy) look "" "$P-access" $nf opensearchserverless get-access-policy --type data \
      --name "$P-access" --query accessPolicyDetail.name ;;
    search-network-policy) look "" "$P-net" $nf opensearchserverless get-security-policy --type network \
      --name "$P-net" --query securityPolicyDetail.name ;;
    search-encryption-policy) look "" "$P-enc" $nf opensearchserverless get-security-policy --type encryption \
      --name "$P-enc" --query securityPolicyDetail.name ;;
    search-endpoint) [ -n "$AOSS_VPCE" ] || return 4
      look "vpc-endpoint/$AOSS_VPCE" "$P-vpce" EMPTY opensearchserverless batch-get-vpc-endpoint --ids "$AOSS_VPCE" \
        --query 'vpcEndpointDetails[].[id, name]' ;;
    cache) look "serverlesscache:$P" "$P" ServerlessCacheNotFoundFault elasticache describe-serverless-caches \
      --serverless-cache-name "$P" --query 'ServerlessCaches[].ServerlessCacheName' ;;
    cache-user-group) look "usergroup:$P-users" "$P-users" 'UserGroupNotFound|UserGroupNotFoundFault' \
      elasticache describe-user-groups --user-group-id "$P-users" --query 'UserGroups[].UserGroupId' ;;
    cache-user) look "user:$P-app" "$P-app" 'UserNotFound|UserNotFoundFault' \
      elasticache describe-users --user-id "$P-app" --query 'Users[].UserId' ;;
    graph-endpoint) [ -n "$GRAPH_ID" ] && [ -n "$VPC_ID" ] || return 4
      look "" "$VPC_ID" $nf neptune-graph get-private-graph-endpoint --graph-identifier "$GRAPH_ID" \
        --vpc-id "$VPC_ID" --query '[vpcEndpointId, vpcId]' ;;
    graph) [ -n "$GRAPH_ID" ] || return 4
      look "graph/$GRAPH_ID" "$P" $nf neptune-graph get-graph --graph-identifier "$GRAPH_ID" --query '[id, name]' ;;
    user-pool) [ -n "$USER_POOL_ID" ] || return 4
      look "userpool/$USER_POOL_ID" "$P" $nf cognito-idp describe-user-pool --user-pool-id "$USER_POOL_ID" \
        --query 'UserPool.[Id, Name]' ;;
    role-*) look "role/$P-${1#role-}" "$P" NoSuchEntity iam get-role --role-name "$P-${1#role-}" \
      --query "Role.[RoleName, Tags[?Key=='Project'].Value | [0]]" ;;
    logs-lambda) look_logs "/aws/lambda/$P-worker" ;;
    logs-write-workflow) look_logs "/aws/vendedlogs/states/$P-write" ;;
    logs-runtime) [ -n "$RID" ] || return 4; look_logs "/aws/bedrock-agentcore/runtimes/$RID-DEFAULT" ;;
    nat-gateway) look_ec2 natgateway "$NAT_ID" NatGatewayNotFound describe-nat-gateways --nat-gateway-ids \
      "NatGateways[?State!='deleted']" NatGatewayId ;;
    elastic-ip) look_ec2 elastic-ip "$EIP_ALLOC" InvalidAllocationID.NotFound describe-addresses --allocation-ids \
      'Addresses[]' AllocationId ;;
    s3-endpoint) look_ec2 vpc-endpoint "$S3_VPCE" InvalidVpcEndpointId.NotFound describe-vpc-endpoints --vpc-endpoint-ids \
      "VpcEndpoints[?State!='deleted']" VpcEndpointId ;;
    network-interfaces) [ -n "$VPC_ID" ] || return 4   # everything still attached to this VPC
      look "" "$VPC_ID" EMPTY ec2 describe-network-interfaces --filters "Name=vpc-id,Values=$VPC_ID" \
        --query 'NetworkInterfaces[].[NetworkInterfaceId, VpcId]' ;;
    security-group-data) look_sg "$DATA_SG" ;;
    security-group-app) look_sg "$APP_SG" ;;
    subnet-public) look_subnet "$PUB_SUBNET" ;;
    subnet-private-a) look_subnet "$PRIV_SUBNET_A" ;;
    subnet-private-b) look_subnet "$PRIV_SUBNET_B" ;;
    route-table-public) look_rt "$PUB_RT" ;;
    route-table-private) look_rt "$PRIV_RT" ;;
    internet-gateway) look_ec2 internet-gateway "$IGW_ID" InvalidInternetGatewayID.NotFound describe-internet-gateways \
      --internet-gateway-ids 'InternetGateways[]' InternetGatewayId ;;
    vpc) look_ec2 vpc "$VPC_ID" InvalidVpcID.NotFound describe-vpcs --vpc-ids 'Vpcs[]' VpcId ;;
    *) ERR="unknown item $1"; return 2 ;;
  esac
}
look_sg() { look_ec2 security-group "$1" InvalidGroup.NotFound describe-security-groups --group-ids 'SecurityGroups[]' GroupId; }
look_subnet() { look_ec2 subnet "$1" InvalidSubnetID.NotFound describe-subnets --subnet-ids 'Subnets[]' SubnetId; }
look_rt() { look_ec2 route-table "$1" InvalidRouteTableID.NotFound describe-route-tables --route-table-ids 'RouteTables[]' RouteTableId; }

drop() {  # $1 item that probe just found; its ID is ${FOUND[0]}
  local id=${FOUND[0]} arns arn name out
  case $1 in
    schedule) aws scheduler delete-schedule --name "$id" ;;
    pipe) aws pipes delete-pipe --name "$id" ;;
    runtime) aws bedrock-agentcore-control delete-agent-runtime --agent-runtime-id "$id" ;;
    state-machine-*) aws stepfunctions delete-state-machine --state-machine-arn "$SM_ARN-${1##*-}" ;;
    lambda-function) aws lambda delete-function --function-name "$id" ;;
    memory) aws bedrock-agentcore-control delete-memory --memory-id "$id" ;;
    ecr-repository) aws ecr delete-repository --repository-name "$id" --force ;;
    queue|queue-dlq) aws sqs delete-queue --queue-url "$QUEUE${1#queue}.fifo" ;;
    audit-table) aws dynamodb delete-table --table-name "$id" ;;
    search-collection) aws opensearchserverless delete-collection --id "$id" ;;
    search-access-policy) aws opensearchserverless delete-access-policy --type data --name "$id" ;;
    search-network-policy) aws opensearchserverless delete-security-policy --type network --name "$id" ;;
    search-encryption-policy) aws opensearchserverless delete-security-policy --type encryption --name "$id" ;;
    search-endpoint) aws opensearchserverless delete-vpc-endpoint --id "$id" ;;
    cache) aws elasticache delete-serverless-cache --serverless-cache-name "$id" ;;
    cache-user-group) aws elasticache delete-user-group --user-group-id "$id" ;;
    cache-user) aws elasticache delete-user --user-id "$id" ;;
    graph-endpoint) aws neptune-graph delete-private-graph-endpoint --graph-identifier "$GRAPH_ID" --vpc-id "$VPC_ID" ;;
    graph) aws neptune-graph delete-graph --graph-identifier "$id" --skip-snapshot ;;
    user-pool) aws cognito-idp delete-user-pool --user-pool-id "$id" ;;
    role-*)
      out=$(aws iam list-role-policies --role-name "$id" --query 'PolicyNames[]' --output text) || return 1
      for name in $out; do
        [ "$name" = None ] || aws iam delete-role-policy --role-name "$id" --policy-name "$name" || return 1
      done
      arns=$(aws iam list-attached-role-policies --role-name "$id" --query 'AttachedPolicies[].PolicyArn' --output text) || return 1
      for arn in $arns; do
        [ "$arn" = None ] || aws iam detach-role-policy --role-name "$id" --policy-arn "$arn" || return 1
      done
      aws iam delete-role --role-name "$id" ;;
    logs-*) aws logs delete-log-group --log-group-name "$id" ;;
    nat-gateway) aws ec2 delete-nat-gateway --nat-gateway-id "$id" ;;
    elastic-ip) aws ec2 release-address --allocation-id "$id" ;;
    s3-endpoint)   # answers 200 even when it refuses; the reason is in the body
      out=$(aws ec2 delete-vpc-endpoints --vpc-endpoint-ids "$id" --query 'Unsuccessful[].Error.[Code, Message]' --output text) || return 1
      [[ -z $out || $out == None ]] || { echo "(${out%%"$TAB"*}) ${out#*"$TAB"}" >&2; return 1; } ;;
    security-group-*) aws ec2 delete-security-group --group-id "$id" ;;
    subnet-*) aws ec2 delete-subnet --subnet-id "$id" ;;
    route-table-*) aws ec2 delete-route-table --route-table-id "$id" ;;
    internet-gateway)
      out=$(aws ec2 detach-internet-gateway --internet-gateway-id "$id" --vpc-id "$VPC_ID" 2>&1) \
        || [[ $out == *"(Gateway.NotAttached)"* ]] || { echo "$out" >&2; return 1; }
      aws ec2 delete-internet-gateway --internet-gateway-id "$id" ;;
    vpc) aws ec2 delete-vpc --vpc-id "$id" ;;
    lambda-interfaces|network-interfaces|workload-identity) ;;   # AWS removes these, only wait
  esac
}

# destroy ITEM [LIMIT]: delete it and wait until AWS confirms it is gone. A
# refused delete is retried until the limit, except when permission is missing.
destroy() {
  local item=$1 limit=${2:-$WAIT} waited=0 asked="" out
  track "$item"
  while :; do
    probe "$item"
    case $? in
      0) if [ -z "$asked" ]; then
           if out=$(drop "$item" 2>&1 >/dev/null); then
             asked=1; note "$item" "still there after waiting ${limit}s"
             continue
           fi
           note "$item" "delete failed: $(tr -s '\n\t ' ' ' <<<"$out")"
           [[ $out =~ $DENIED ]] && break
         fi ;;
      1) put GONE "$item" 1; note "$item" ""; echo "   $item: $([ -n "$asked" ] && echo gone || echo "already gone")"; return 0 ;;
      2) note "$item" "query failed: $ERR"; [[ $ERR =~ $DENIED ]] && break ;;
      3) note "$item" "its tag or name does not match this demo, not touched"; break ;;
      4) put GONE "$item" 1; echo "   $item: no ID in .state.env, skipped"; return 0 ;;
    esac
    ((waited < limit)) || break
    sleep "$POLL"; ((waited += POLL))
  done
  echo "   $item: NOT deleted, $(get NOTE "$item")" >&2
  return 1
}
# after "ITEM ..." ITEM [LIMIT]: destroy the last one only once the others are gone.
after() {
  local dep
  for dep in $1; do
    is_gone "$dep" && continue
    track "$2"; note "$2" "kept because $dep is not confirmed gone"
    echo "   $2: $(get NOTE "$2")" >&2
    return 1
  done
  shift; destroy "$@"
}

# Fallback for interfaces Lambda did not remove: delete one only if it is unused
# and its description, subnet and security group all belong to this demo.
delete_idle_lambda_interfaces() {
  local id status attachment subnet description groups
  aws ec2 describe-network-interfaces --filters "Name=vpc-id,Values=$VPC_ID" \
    "Name=description,Values=AWS Lambda VPC ENI-$P-worker-*" --output text \
    --query "NetworkInterfaces[].[NetworkInterfaceId, Status, Attachment.AttachmentId, SubnetId, Description, join(',', Groups[].GroupId)]" \
    >"$TMP/enis" || return 1
  while IFS=$'\t' read -r id status attachment subnet description groups; do
    if [[ $status == available && $attachment == None && -n $APP_SG && $groups == "$APP_SG" &&
          -n $subnet && ($subnet == "$PRIV_SUBNET_A" || $subnet == "$PRIV_SUBNET_B") &&
          $description =~ ^"AWS Lambda VPC ENI-$P-worker-"[0-9a-f-]{36}$ ]]; then
      aws ec2 delete-network-interface --network-interface-id "$id" && echo "   unused interface $id: deleted"
    else
      echo "   interface $id ($status): in use or not confirmed as ours, not touched" >&2
    fi
  done <"$TMP/enis"
}

step "EventBridge schedule and pipe"
destroy schedule
destroy pipe

step "AgentCore Runtime, Step Functions, Lambda function"
destroy runtime
after runtime workload-identity 300
destroy state-machine-write
destroy state-machine-delete
destroy lambda-function   # its network interfaces take a while; they are waited for below

step "NAT gateway, then its public IP (both are billed until deleted)"
destroy nat-gateway
# The address stays associated for a while after the gateway is gone, so the release is retried.
after nat-gateway elastic-ip

step "AgentCore Memory, ECR, SQS, DynamoDB"
destroy memory
destroy ecr-repository
destroy queue
destroy queue-dlq
if [ "${KEEP_AUDIT:-}" = 1 ]; then echo "   audit-table: kept (KEEP_AUDIT=1)"; else destroy audit-table; fi

step "OpenSearch Serverless"
destroy search-collection
destroy search-access-policy
after search-collection search-network-policy
after search-collection search-encryption-policy
after search-collection search-endpoint

step "ElastiCache Serverless"
destroy cache
after cache cache-user-group
after cache-user-group cache-user

step "Neptune Analytics"
destroy graph-endpoint
after graph-endpoint graph

step "Cognito user pool"
destroy user-pool

step "Lambda network interfaces (up to ${ENI_WAIT}s), then the IAM roles"
# Lambda needs the worker role to remove its interfaces, so the role goes last.
if ! after lambda-function lambda-interfaces "$ENI_WAIT" && is_gone lambda-function; then
  delete_idle_lambda_interfaces
  destroy lambda-interfaces 120
fi
after "lambda-function lambda-interfaces" role-worker
after runtime role-runtime
after "state-machine-write state-machine-delete" role-sfn
after pipe role-pipe
after schedule role-scheduler

step "CloudWatch log groups"
after lambda-function logs-lambda
after state-machine-write logs-write-workflow
after runtime logs-runtime

step "VPC"
destroy s3-endpoint
destroy network-interfaces "$ENI_WAIT"
for item in security-group-{data,app} subnet-{public,private-a,private-b} route-table-{public,private} internet-gateway vpc; do
  destroy "$item" 120
done

step "Final check"
left=0
report() { echo "   $*" >&2; left=$((left + 1)); }
gone_arns=""
for item in $ITEMS; do
  probe "$item"
  case $? in
    0) why=$(get NOTE "$item")
       report "LEFT     $item (${FOUND[*]}): ${why:-it came back after it was deleted}" ;;
    1) [ -z "$TAIL" ] || gone_arns="$gone_arns $TAIL" ;;
    2) report "UNKNOWN  $item: query failed: $ERR" ;;
    3) report "LEFT     $item (${FOUND[*]}): its tag or name does not match this demo, not touched" ;;
  esac
done
# The tag index lags: entries confirmed gone above are ignored, anything else is reported.
if tagged=$(aws resourcegroupstaggingapi get-resources --tag-filters "Key=Project,Values=$P" \
              --query 'ResourceTagMappingList[].[ResourceARN]' --output text 2>"$TMP/err"); then
  [ "${KEEP_AUDIT:-}" = 1 ] && gone_arns="$gone_arns table/$P-audit"
  while IFS= read -r arn; do
    [[ -n $arn && $arn != None ]] || continue
    for item in $gone_arns; do
      [[ $arn == *[:/]"$item" || $arn == *[:/]"$item"/* ]] && continue 2
    done
    report "TAGGED   $arn: has the tag Project=$P but was not confirmed gone above"
  done <<<"$tagged"
else
  report "UNKNOWN  tag index: query failed: $(tr -s '\n\t ' ' ' <"$TMP/err")"
fi
echo "Local files .state.env and .tokens/ were kept; remove them by hand when you no longer need the IDs."
if ((left > 0)); then
  echo "NOT CLEAN: $left item(s) listed above are left or could not be checked. Fix the cause and re-run ./cleanup.sh." >&2
  exit 1
fi
echo "Clean: every item is confirmed gone$([ "${KEEP_AUDIT:-}" = 1 ] && echo ", except the audit table (KEEP_AUDIT=1)")."
