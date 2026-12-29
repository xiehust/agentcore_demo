#!/usr/bin/env bash
# Tear down everything infra/deploy.sh created, then check every item again.
# Resources are found by exact name or by the tags deploy.sh sets, and the owner
# is checked before each delete.
#
#   bash infra/destroy.sh
#   DELETE_BUCKET=1       also delete the S3 workspace bucket (user data), with
#                         all object versions; kept by default
#   DELETE_ECR_IMAGES=1   also delete the two image tags from the (possibly
#                         shared) ECR repository; kept by default
#   RUNTIME_ID=<id>       delete the log group of a Runtime that is already gone
#                         and is not recorded in pool.json
#
# Set PREFIX, REGION and other name overrides exactly as at deploy time.
#
# Exit code: 0 everything is confirmed gone (or kept as described above);
# 1 something is left or could not be checked (listed at the end; pool.json is
# kept, re-run after fixing the cause); 2 the settings do not fit, nothing deleted.
#
# Every wait has a limit, in seconds: WAIT (one resource, default 900) and
# ENI_WAIT (network interfaces AWS releases on its own, default 1800). POLL is
# the interval (default 10). BUCKET_PAGES limits how many batches of 1000 object
# versions are deleted (default 10000).
set -uo pipefail
stop() { echo "ERROR: $*" >&2; exit 2; }
command -v jq >/dev/null || stop "missing required tool: jq"
# shellcheck source-path=SCRIPTDIR source=env.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"
WAIT="${WAIT:-900}" ENI_WAIT="${ENI_WAIT:-1800}" POLL="${POLL:-10}" BUCKET_PAGES="${BUCKET_PAGES:-10000}"
export AWS_DEFAULT_REGION="${REGION}" AWS_REGION="${REGION}"

# With the wrong account or prefix every lookup would answer "not found".
me="$(aws sts get-caller-identity --query Account --output text)" || stop "cannot verify the AWS credentials"
[[ "${me}" == "${ACCOUNT_ID}" ]] || stop "the credentials are for a different account than ACCOUNT_ID"
RUNTIME_ID_FILE="${POOL_CONFIG}.runtime-id"   # keeps the ID for a re-run when there is no pool.json
RUNTIME_IDS=""
remember_runtime() {
  [[ "$1" =~ ^"${RUNTIME_NAME}"-[A-Za-z0-9]+$ ]] || return 1
  [[ " ${RUNTIME_IDS} " == *" $1 "* ]] || RUNTIME_IDS="${RUNTIME_IDS} $1"
}
if [[ -f "${POOL_CONFIG}" ]]; then
  while IFS='=' read -r key want; do
    have="$(jq -r --arg k "${key}" '.[$k] // empty' "${POOL_CONFIG}")" || stop "cannot read ${POOL_CONFIG}"
    [[ -z "${have}" || "${have}" == "${want}" ]] \
      || stop "${POOL_CONFIG} has ${key}=${have}, but the current settings give ${want}"
  done <<<"accountId=${ACCOUNT_ID}
region=${REGION}
prefix=${PREFIX}
tableName=${TABLE_NAME}
runtimeName=${RUNTIME_NAME}
workspaceBucket=${WORKSPACE_BUCKET}
clusterName=${CLUSTER_NAME}
lambdaName=${LAMBDA_NAME}"
  remember_runtime "$(jq -r '.runtimeId // empty' "${POOL_CONFIG}")"
fi
if [[ -f "${RUNTIME_ID_FILE}" ]]; then
  while IFS= read -r id; do remember_runtime "${id}"; done <"${RUNTIME_ID_FILE}"
fi
[[ -z "${RUNTIME_ID:-}" ]] || remember_runtime "${RUNTIME_ID}" || stop "RUNTIME_ID must look like ${RUNTIME_NAME}-xxxxxxxxxx"

TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT
exec 3>&1
DENIED='\((AccessDenied|AccessDeniedException|UnauthorizedOperation|AuthorizationError|ExpiredToken|ExpiredTokenException|RequestExpired|InvalidClientTokenId|UnrecognizedClientException)\)|Unable to locate credentials'
# macOS ships bash 3.2, which has no associative arrays: keep one variable per item.
put() { printf -v "$1_${2//[^A-Za-z0-9]/_}" '%s' "$3"; }
get() { local name="$1_${2//[^A-Za-z0-9]/_}"; printf '%s' "${!name:-}"; }
note() { put NOTE "$1" "$2"; }                # why an item is still there
is_gone() { local name="GONE_${1//[^A-Za-z0-9]/_}"; [ -n "${!name:-}" ]; }   # confirmed gone
ITEMS=""                                      # everything to check again at the end
track() { case " $ITEMS " in *" $1 "*) ;; *) ITEMS="$ITEMS $1" ;; esac; }
TAB=$'\t'
FOUND=() ERR=""        # results of the last look: IDs, error text
FS_ID="" SG_IDS=""

# look OWNER NOT_FOUND_CODES aws-arguments...
# The query prints one "id<TAB>owner" line per match. Returns 0 present and ours,
# 1 confirmed gone, 2 cannot tell, 3 present but not ours. A failed query is
# never read as "gone": only the listed codes are (EMPTY = an empty list).
look() {
  local owner="$1" codes="$2" try out line foreign=0
  shift 2
  FOUND=()
  for try in 1 2 3; do
    if out="$(aws "$@" --output text 2>"${TMP}/err")"; then ERR=""; break; fi
    ERR="$(tr -s '\n\t ' ' ' <"${TMP}/err")"
    [[ "${ERR}" =~ \((${codes})\) ]] && return 1
    [[ "${ERR}" =~ ${DENIED} || "${try}" == 3 ]] && return 2
    sleep "${POLL}"
  done
  while IFS= read -r line; do
    [[ -n "${line}" && "${line}" != None ]] || continue
    FOUND+=("${line%%"$TAB"*}")
    [[ "${line##*"$TAB"}" == "${owner}" ]] || foreign=1
  done <<<"${out}"
  if ((${#FOUND[@]} == 0)); then
    [[ "${codes}" == *EMPTY* ]] && return 1
    ERR="unexpected empty answer"; return 2
  fi
  ((foreign == 0)) || return 3
}
look_tagged() {  # $1 describe command, $2 filter option, $3 Name tag(s), $4 result list, $5 ID field
  look "${PREFIX}" EMPTY ec2 "$1" "$2" Name=tag:project,Values="${PREFIX}" Name=tag:Name,Values="$3" \
    --query "$4.[$5, Tags[?Key=='project'].Value | [0]]"
}
look_sg() {  # $1 exact group name, in any VPC: the Runtime's groups may be in another one
  look "${PREFIX}" EMPTY ec2 describe-security-groups --filters Name=group-name,Values="$1" \
    --query "SecurityGroups[].[GroupId, Tags[?Key=='project'].Value | [0]]"
}
look_role() {
  look "shared-runtime session pool demo (${PREFIX})" NoSuchEntity iam get-role --role-name "$1" \
    --query 'Role.[RoleName, Description]'
}
look_logs() {
  look "$1" EMPTY logs describe-log-groups --log-group-name-prefix "$1" \
    --query "logGroups[?logGroupName=='$1'].logGroupName"
}
look_image() {
  look "${REPO}" 'ImageNotFoundException|RepositoryNotFoundException' ecr describe-images \
    --repository-name "${REPO}" --image-ids imageTag="$1" --query 'imageDetails[].[imageDigest, repositoryName]'
}

probe() {  # $1 item; returns what look returns
  local nf=ResourceNotFoundException names="" i cidrs
  case "$1" in
    schedule-rule) look "${RULE_NAME}" "${nf}" events describe-rule --name "${RULE_NAME}" --query Name ;;
    lambda-function) look "${PREFIX}" "${nf}" lambda get-function --function-name "${LAMBDA_NAME}" \
      --query '[Configuration.FunctionName, Tags.project]' ;;
    ecs-service) look "${PREFIX}" 'EMPTY|ClusterNotFoundException' ecs describe-services --cluster "${CLUSTER_NAME}" \
      --services "${SERVICE_NAME}" --include TAGS \
      --query "services[?status!='INACTIVE'].[serviceName, tags[?key=='project'].value | [0]]" ;;
    task-definitions) look "${TASK_FAMILY}" EMPTY ecs list-task-definitions --family-prefix "${TASK_FAMILY}" --status ACTIVE \
      --query "taskDefinitionArns[?contains(@, ':task-definition/${TASK_FAMILY}:')].[@, '${TASK_FAMILY}']" ;;
    ecs-cluster) look "${PREFIX}" EMPTY ecs describe-clusters --clusters "${CLUSTER_NAME}" --include TAGS \
      --query "clusters[?status!='INACTIVE'].[clusterName, tags[?key=='project'].value | [0]]" ;;
    load-balancer)
      look "${ALB_NAME}" LoadBalancerNotFound elbv2 describe-load-balancers --names "${ALB_NAME}" \
        --query 'LoadBalancers[].[LoadBalancerArn, LoadBalancerName]' || return
      look "${PREFIX}" LoadBalancerNotFound elbv2 describe-tags --resource-arns "${FOUND[0]}" \
        --query "TagDescriptions[].[ResourceArn, Tags[?Key=='project'].Value | [0]]" ;;
    target-group) look "${TG_NAME}" TargetGroupNotFound elbv2 describe-target-groups --names "${TG_NAME}" \
      --query 'TargetGroups[].[TargetGroupArn, TargetGroupName]' ;;
    runtime)
      look "${RUNTIME_NAME}" EMPTY bedrock-agentcore-control list-agent-runtimes \
        --query "agentRuntimes[?agentRuntimeName=='${RUNTIME_NAME}'].[agentRuntimeId, agentRuntimeName]" || return
      look "arn:aws:iam::${ACCOUNT_ID}:role/${RUNTIME_ROLE_NAME}" "${nf}" bedrock-agentcore-control get-agent-runtime \
        --agent-runtime-id "${FOUND[0]}" --query '[agentRuntimeId, roleArn]' ;;
    table) look "${TABLE_NAME}" "${nf}" dynamodb describe-table --table-name "${TABLE_NAME}" --query Table.TableName ;;
    file-system)
      look "${BUCKET_ARN}" EMPTY s3files list-file-systems --bucket "${BUCKET_ARN}" \
        --query "fileSystems[?bucket=='${BUCKET_ARN}'].[fileSystemId, bucket]" || return
      look "${PREFIX}" "${nf}" s3files get-file-system --file-system-id "${FOUND[0]}" \
        --query "[fileSystemId, tags[?key=='project'].value | [0]]" ;;
    access-points) look "${FS_ID}" "EMPTY|${nf}" s3files list-access-points --file-system-id "${FS_ID}" \
      --query 'accessPoints[].[accessPointId, fileSystemId]' ;;
    mount-targets) look "${FS_ID}" "EMPTY|${nf}" s3files list-mount-targets --file-system-id "${FS_ID}" \
      --query 'mountTargets[].[mountTargetId, fileSystemId]' ;;
    bucket) look "${WORKSPACE_BUCKET}" NoSuchBucket s3api list-object-versions --bucket "${WORKSPACE_BUCKET}" \
      --expected-bucket-owner "${ACCOUNT_ID}" --max-keys 1 --no-paginate --query Name ;;
    nat-gateway) look_tagged describe-nat-gateways --filter "${PREFIX}-nat" "NatGateways[?State!='deleted']" NatGatewayId ;;
    elastic-ip) look_tagged describe-addresses --filters "${PREFIX}-nat-eip" 'Addresses[]' AllocationId ;;
    network-interfaces)   # whatever still uses this demo's security groups
      look ours EMPTY ec2 describe-network-interfaces --filters Name=group-id,Values="${SG_IDS}" \
        --query "NetworkInterfaces[].[NetworkInterfaceId, 'ours']" ;;
    security-group-task) look_sg "${TASK_SG_NAME}" ;;
    security-group-alb) look_sg "${ALB_SG_NAME}" ;;
    security-group-mount) look_sg "${MOUNT_SG_NAME}" ;;
    security-group-runtime) look_sg "${RUNTIME_SG_NAME}" ;;
    private-subnets)
      IFS=',' read -r -a cidrs <<<"${PRIVATE_SUBNET_CIDRS}"
      for i in "${!cidrs[@]}"; do names+="${names:+,}${PREFIX}-private-$((i + 1))"; done
      look_tagged describe-subnets --filters "${names}" 'Subnets[]' SubnetId ;;
    route-table) look_tagged describe-route-tables --filters "${PREFIX}-private-rtb" 'RouteTables[]' RouteTableId ;;
    role-runtime) look_role "${RUNTIME_ROLE_NAME}" ;;
    role-s3files) look_role "${S3FILES_ROLE_NAME}" ;;
    role-ecs-exec) look_role "${ECS_EXEC_ROLE_NAME}" ;;
    role-router-task) look_role "${ROUTER_TASK_ROLE_NAME}" ;;
    role-lambda) look_role "${LAMBDA_ROLE_NAME}" ;;
    logs-router) look_logs "${LOG_GROUP}" ;;
    logs-lambda) look_logs "/aws/lambda/${LAMBDA_NAME}" ;;
    logs-runtime:*) look_logs "/aws/bedrock-agentcore/runtimes/${1#*:}-DEFAULT" ;;
    image-runtime) look_image "${RUNTIME_TAG}" ;;
    image-router) look_image "${ROUTER_TAG}" ;;
    *) ERR="unknown item $1"; return 2 ;;
  esac
}

refused() {  # some calls answer 200 and put the failures in the body; $1 = "code<TAB>message" lines
  [[ -n "$1" && "$1" != None ]] || return 1
  echo "($(head -1 <<<"$1" | cut -f1)) $(head -1 <<<"$1" | cut -f2-), $(wc -l <<<"$1") failure(s)" >&2
}

# A versioned bucket is only empty when every version and delete marker is gone.
empty_bucket() {
  local page out
  : >"${TMP}/last"
  for ((page = 1; page <= BUCKET_PAGES; page++)); do
    aws s3api list-object-versions --bucket "${WORKSPACE_BUCKET}" --expected-bucket-owner "${ACCOUNT_ID}" \
      --max-keys 1000 --no-paginate --output json >"${TMP}/page" || return 1
    jq '{Objects: [((.Versions // []) + (.DeleteMarkers // []))[] | {Key, VersionId}], Quiet: true}' \
      "${TMP}/page" >"${TMP}/batch" || return 1
    [[ "$(jq '.Objects | length' "${TMP}/batch")" != 0 ]] || return 0
    if cmp -s "${TMP}/batch" "${TMP}/last"; then echo "the same object versions are still listed after deleting them" >&2; return 1; fi
    cp "${TMP}/batch" "${TMP}/last"
    out="$(aws s3api delete-objects --bucket "${WORKSPACE_BUCKET}" --expected-bucket-owner "${ACCOUNT_ID}" \
      --delete "file://${TMP}/batch" --query 'Errors[].[Code, Key]' --output text)" || return 1
    refused "${out}" && return 1
    ((page % 20 != 0)) || echo "   bucket: $((page * 1000)) object versions deleted so far" >&3
  done
  echo "still not empty after ${BUCKET_PAGES} batches (raise BUCKET_PAGES)" >&2
  return 1
}

drop() {  # $1 item that probe just found; its IDs are in FOUND
  local id out name
  for id in "${FOUND[@]}"; do
    case "$1" in
      schedule-rule)
        out="$(aws events remove-targets --rule "${id}" --ids reconciler \
          --query 'FailedEntries[].[ErrorCode, ErrorMessage]' --output text)" || return 1
        refused "${out}" && return 1
        aws events delete-rule --name "${id}" ;;
      lambda-function) aws lambda delete-function --function-name "${id}" ;;
      ecs-service) aws ecs delete-service --cluster "${CLUSTER_NAME}" --service "${id}" --force ;;
      task-definitions) aws ecs deregister-task-definition --task-definition "${id}" ;;
      ecs-cluster) aws ecs delete-cluster --cluster "${id}" ;;
      load-balancer) aws elbv2 delete-load-balancer --load-balancer-arn "${id}" ;;
      target-group) aws elbv2 delete-target-group --target-group-arn "${id}" ;;
      runtime) aws bedrock-agentcore-control delete-agent-runtime --agent-runtime-id "${id}" ;;
      table) aws dynamodb delete-table --table-name "${id}" ;;
      access-points) aws s3files delete-access-point --access-point-id "${id}" ;;
      mount-targets) aws s3files delete-mount-target --mount-target-id "${id}" ;;
      # Refused while changes are not exported to the bucket yet; never forced, only retried.
      file-system) aws s3files delete-file-system --file-system-id "${id}" ;;
      bucket) empty_bucket && aws s3api delete-bucket --bucket "${id}" --expected-bucket-owner "${ACCOUNT_ID}" ;;
      nat-gateway) aws ec2 delete-nat-gateway --nat-gateway-id "${id}" ;;
      elastic-ip) aws ec2 release-address --allocation-id "${id}" ;;
      security-group-*) aws ec2 delete-security-group --group-id "${id}" ;;
      private-subnets) aws ec2 delete-subnet --subnet-id "${id}" ;;
      route-table) aws ec2 delete-route-table --route-table-id "${id}" ;;
      role-*)
        out="$(aws iam list-role-policies --role-name "${id}" --query 'PolicyNames[]' --output text)" || return 1
        for name in ${out}; do
          [[ "${name}" == None ]] || aws iam delete-role-policy --role-name "${id}" --policy-name "${name}" || return 1
        done
        out="$(aws iam list-attached-role-policies --role-name "${id}" --query 'AttachedPolicies[].PolicyArn' --output text)" || return 1
        for name in ${out}; do
          [[ "${name}" == None ]] || aws iam detach-role-policy --role-name "${id}" --policy-arn "${name}" || return 1
        done
        aws iam delete-role --role-name "${id}" ;;
      logs-*) aws logs delete-log-group --log-group-name "${id}" ;;
      image-*)
        name="${RUNTIME_TAG}"; [[ "$1" == image-runtime ]] || name="${ROUTER_TAG}"
        out="$(aws ecr batch-delete-image --repository-name "${REPO}" --image-ids imageTag="${name}" \
          --query 'failures[].[failureCode, failureReason]' --output text)" || return 1
        ! refused "${out}" ;;
      network-interfaces) ;;   # AWS removes these, only wait
    esac || return 1
  done
}

# destroy ITEM [LIMIT]: delete it and wait until AWS confirms it is gone. A
# refused delete is retried until the limit, except when permission is missing.
destroy() {
  local item="$1" limit="${2:-${WAIT}}" waited=0 asked="" out
  track "${item}"
  while :; do
    probe "${item}"
    case $? in
      0) if [[ -z "${asked}" ]]; then
           if out="$(drop "${item}" 2>&1 >/dev/null)"; then
             asked=1; note "${item}" "still there after waiting ${limit}s"
             continue
           fi
           note "${item}" "delete failed: $(tr -s '\n\t ' ' ' <<<"${out}")"
           [[ "${out}" =~ ${DENIED} ]] && break
         fi ;;
      1) put GONE "${item}" 1; note "${item}" ""
         echo "   ${item}: $([[ -n "${asked}" ]] && echo gone || echo "already gone")"; return 0 ;;
      2) note "${item}" "query failed: ${ERR}"; [[ "${ERR}" =~ ${DENIED} ]] && break ;;
      3) note "${item}" "its tag, role or description does not match this demo, not touched"; break ;;
    esac
    ((waited < limit)) || break
    sleep "${POLL}"; ((waited += POLL))
  done
  echo "   ${item}: NOT deleted, $(get NOTE "${item}")" >&2
  return 1
}
# after "ITEM ..." ITEM [LIMIT]: destroy the last one only once the others are gone.
after() {
  local dep
  for dep in $1; do
    is_gone "${dep}" && continue
    track "$2"; note "$2" "kept because ${dep} is not confirmed gone"
    echo "   $2: $(get NOTE "$2")" >&2
    return 1
  done
  shift; destroy "$@"
}

log "reconciler"
destroy schedule-rule
destroy lambda-function

log "ECS service"
destroy ecs-service
destroy task-definitions
after ecs-service ecs-cluster

log "ALB"
destroy load-balancer
after load-balancer target-group

log "AgentCore Runtime"
if probe runtime; then
  remember_runtime "${FOUND[0]}"
  for id in ${RUNTIME_IDS}; do echo "${id}"; done >"${RUNTIME_ID_FILE}"   # its log group is named after the ID
fi
destroy runtime

log "NAT gateway, then its public IP (both are billed until deleted)"
destroy nat-gateway
# The address stays associated for a while after the gateway is gone, so the release is retried.
after nat-gateway elastic-ip

log "DynamoDB"
destroy table

log "S3 Files (access points, mount targets, file system)"
BUCKET_ARN="arn:aws:s3:::${WORKSPACE_BUCKET}"
if probe file-system; then
  FS_ID="${FOUND[0]}"
  after runtime access-points
  after runtime mount-targets
  after "access-points mount-targets" file-system
else
  destroy file-system
fi
if [[ "${DELETE_BUCKET:-0}" == "1" ]]; then
  after file-system bucket
else
  echo "   bucket ${WORKSPACE_BUCKET}: kept if it exists (DELETE_BUCKET=1 to delete user workspaces)"
fi

log "security groups (waiting up to ${ENI_WAIT}s for network interfaces to be released)"
for item in security-group-{task,alb,mount,runtime}; do   # each one before the group it refers to
  if probe "${item}"; then SG_IDS+="${SG_IDS:+,}$(IFS=,; echo "${FOUND[*]}")"; fi
done
[[ -z "${SG_IDS}" ]] || destroy network-interfaces "${ENI_WAIT}"
for item in security-group-{task,alb,mount,runtime}; do destroy "${item}" 120; done

log "private subnets, route table"
destroy private-subnets 120
destroy route-table 120

log "IAM roles"
# Each role goes after the resource that uses it: S3 Files needs its role to clean up.
after runtime role-runtime
after file-system role-s3files
after ecs-service role-ecs-exec
after ecs-service role-router-task
after lambda-function role-lambda

log "CloudWatch log groups"
after ecs-service logs-router
after lambda-function logs-lambda
for id in ${RUNTIME_IDS}; do after runtime "logs-runtime:${id}"; done

if [[ "${DELETE_ECR_IMAGES:-0}" == "1" ]]; then
  log "ECR images"
  after runtime image-runtime
  after ecs-service image-router
else
  echo "   ECR images ${REPO}:${RUNTIME_TAG} and :${ROUTER_TAG}: kept if they exist (DELETE_ECR_IMAGES=1 to delete)"
fi

log "final check"
left=0
report() { echo "   $*" >&2; left=$((left + 1)); }
for item in ${ITEMS}; do
  probe "${item}"
  case $? in
    0) why="$(get NOTE "${item}")"
       report "LEFT     ${item} (${FOUND[*]}): ${why:-it came back after it was deleted}" ;;
    2) report "UNKNOWN  ${item}: query failed: ${ERR}" ;;
    3) report "LEFT     ${item} (${FOUND[*]}): its tag, role or description does not match this demo, not touched" ;;
  esac
done
# A Runtime deleted earlier leaves a log group whose exact name needs its ID. List, never delete by prefix.
base="/aws/bedrock-agentcore/runtimes/${RUNTIME_NAME}-"
if names="$(aws logs describe-log-groups --log-group-name-prefix "${base}" --query 'logGroups[].[logGroupName]' --output text 2>"${TMP}/err")"; then
  while IFS= read -r name; do
    [[ -n "${name}" && "${name}" != None ]] || continue
    for id in ${RUNTIME_IDS}; do [[ "${name}" == "/aws/bedrock-agentcore/runtimes/${id}-DEFAULT" ]] && continue 2; done
    report "LEFT     log group ${name}: from a Runtime ID that is not recorded here; if it is yours, re-run with RUNTIME_ID=<that ID>"
  done <<<"${names}"
else
  report "UNKNOWN  Runtime log groups: query failed: $(tr -s '\n\t ' ' ' <"${TMP}/err")"
fi
if ((left > 0)); then
  echo "NOT CLEAN: ${left} item(s) listed above are left or could not be checked. Fix the cause and re-run infra/destroy.sh." >&2
  exit 1
fi
rm -f "${POOL_CONFIG}" "${RUNTIME_ID_FILE}"
echo "destroy complete: every item is confirmed gone, except what is listed as kept"
