#!/usr/bin/env bash
# Deploy the privileged-mode demo to AgentCore Runtime (Instances compute type).
#
# Creates: an ECR repo + image, an execution role, one capacity provider with a
# "containers" EBS volume, and two agent runtimes on it running the same image:
#   privmode_demo_privileged  linux.privilegeMode = PRIVILEGED
#   privmode_demo_standard    linux.privilegeMode = STANDARD (control group)
# IDs are written to .state.env for invoke.sh and cleanup.sh.
#
# Required env (defaults are the values used in the 2026-12-08 test run):
#   SUBNETS, SECURITY_GROUP, OPERATOR_ROLE_ARN, INSTANCE_PROFILE_ARN
set -euo pipefail
cd "$(dirname "$0")"

REGION=${REGION:-us-west-2}
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
PREFIX=${PREFIX:-privmode_demo}
REPO=${REPO:-agentcore-privmode-demo}
TAG=${TAG:-v1}
ROLE_NAME=${ROLE_NAME:-AgentCorePrivModeDemoRole}
INSTANCE_TYPE=${INSTANCE_TYPE:-m7g.large}
SUBNETS=${SUBNETS:?set SUBNETS, e.g. subnet-aaa,subnet-bbb}
SECURITY_GROUP=${SECURITY_GROUP:?set SECURITY_GROUP}
OPERATOR_ROLE_ARN=${OPERATOR_ROLE_ARN:?set OPERATOR_ROLE_ARN (capacity provider infrastructure role)}
INSTANCE_PROFILE_ARN=${INSTANCE_PROFILE_ARN:?set INSTANCE_PROFILE_ARN}

STATE=.state.env
echo "REGION=$REGION" > "$STATE"

echo "== 1. ECR image (arm64)"
aws ecr describe-repositories --repository-names "$REPO" --region "$REGION" >/dev/null 2>&1 \
  || aws ecr create-repository --repository-name "$REPO" --region "$REGION" >/dev/null
IMAGE="$ACCOUNT.dkr.ecr.$REGION.amazonaws.com/$REPO:$TAG"
aws ecr get-login-password --region "$REGION" \
  | docker login --username AWS --password-stdin "$ACCOUNT.dkr.ecr.$REGION.amazonaws.com" >/dev/null
docker build --platform linux/arm64 -t "$IMAGE" agent
docker push "$IMAGE"
echo "REPO=$REPO" >> "$STATE"

echo "== 2. Execution role"
cat > /tmp/privmode-trust.json <<EOF
{"Version":"2012-10-17","Statement":[{"Effect":"Allow",
 "Principal":{"Service":"bedrock-agentcore.amazonaws.com"},"Action":"sts:AssumeRole",
 "Condition":{"StringEquals":{"aws:SourceAccount":"$ACCOUNT"}}}]}
EOF
cat > /tmp/privmode-policy.json <<EOF
{"Version":"2012-10-17","Statement":[
 {"Effect":"Allow","Action":["ecr:BatchGetImage","ecr:GetDownloadUrlForLayer"],
  "Resource":"arn:aws:ecr:$REGION:$ACCOUNT:repository/$REPO"},
 {"Effect":"Allow","Action":"ecr:GetAuthorizationToken","Resource":"*"},
 {"Effect":"Allow","Action":["logs:CreateLogGroup","logs:DescribeLogStreams"],
  "Resource":"arn:aws:logs:$REGION:$ACCOUNT:log-group:/aws/bedrock-agentcore/runtimes/*"},
 {"Effect":"Allow","Action":"logs:DescribeLogGroups","Resource":"arn:aws:logs:$REGION:$ACCOUNT:log-group:*"},
 {"Effect":"Allow","Action":["logs:CreateLogStream","logs:PutLogEvents"],
  "Resource":"arn:aws:logs:$REGION:$ACCOUNT:log-group:/aws/bedrock-agentcore/runtimes/*:log-stream:*"}
]}
EOF
aws iam get-role --role-name "$ROLE_NAME" >/dev/null 2>&1 \
  || aws iam create-role --role-name "$ROLE_NAME" \
       --assume-role-policy-document file:///tmp/privmode-trust.json >/dev/null
aws iam put-role-policy --role-name "$ROLE_NAME" --policy-name exec \
  --policy-document file:///tmp/privmode-policy.json
ROLE_ARN=$(aws iam get-role --role-name "$ROLE_NAME" --query Role.Arn --output text)
echo "ROLE_NAME=$ROLE_NAME" >> "$STATE"
sleep 10  # IAM propagation

echo "== 3. Capacity provider"
SUBNET_JSON=$(printf '"%s",' ${SUBNETS//,/ }); SUBNET_JSON="[${SUBNET_JSON%,}]"
CP_ARN=$(aws bedrock-agentcore-control create-capacity-provider --region "$REGION" \
  --name "${PREFIX}_cp" \
  --description "31-runtime-privileged-mode demo" \
  --permissions-configuration "{\"capacityProviderOperatorRoleArn\":\"$OPERATOR_ROLE_ARN\"}" \
  --compute-configuration "{
    \"ec2Configuration\": {
      \"launchTemplateSource\": {\"launchParameters\": {
        \"operatingSystem\": \"LINUX_ARM64\",
        \"instanceRequirements\": {\"allowedInstanceTypes\": [\"$INSTANCE_TYPE\"]},
        \"instanceProfileArn\": \"$INSTANCE_PROFILE_ARN\"}},
      \"vpcConfiguration\": {\"subnets\": $SUBNET_JSON, \"securityGroups\": [\"$SECURITY_GROUP\"]},
      \"lifecycleConfiguration\": {\"idleInstanceTimeout\": 900, \"maxLifetime\": 7200},
      \"volumes\": [{\"ebsConfiguration\": {\"name\": \"containers\", \"sizeGiB\": 30, \"volumeType\": \"gp3\"}}]
    }}" \
  --query capacityProviderArn --output text)
CP_ID=${CP_ARN##*/}
echo "CP_ID=$CP_ID" >> "$STATE"
until [ "$(aws bedrock-agentcore-control get-capacity-provider --region "$REGION" \
          --capacity-provider-id "$CP_ID" --query status --output text)" = READY ]; do
  sleep 5
done
echo "capacity provider $CP_ID READY"

echo "== 4. Agent runtimes"
create_runtime() {  # $1 = name suffix, $2 = privilege mode
  aws bedrock-agentcore-control create-agent-runtime --region "$REGION" \
    --agent-runtime-name "${PREFIX}_$1" \
    --role-arn "$ROLE_ARN" \
    --agent-runtime-artifact "{\"containerConfiguration\":{\"containerUri\":\"$IMAGE\"}}" \
    --capacity-provider-configuration "{
      \"capacityProviderArn\": \"$CP_ARN\",
      \"operatingSystemConfiguration\": {\"linux\": {\"privilegeMode\": \"$2\"}}}" \
    --lifecycle-configuration '{"idleRuntimeSessionTimeout": 900, "maxLifetime": 3600}' \
    --filesystem-configurations '[{"capacityProviderVolume":{"volumeName":"containers","mountPath":"/mnt/containers"}}]' \
    --query agentRuntimeArn --output text
}
PRIV_ARN=$(create_runtime privileged PRIVILEGED)
STD_ARN=$(create_runtime standard STANDARD)
echo "PRIV_ARN=$PRIV_ARN" >> "$STATE"
echo "STD_ARN=$STD_ARN" >> "$STATE"
for arn in "$PRIV_ARN" "$STD_ARN"; do
  until [ "$(aws bedrock-agentcore-control get-agent-runtime --region "$REGION" \
            --agent-runtime-id "${arn##*/}" --query status --output text)" = READY ]; do
    sleep 5
  done
  echo "${arn##*/} READY, capacity provider configuration:"
  # CLI 2.43.2 prints {} for --query '...operatingSystemConfiguration' (a tagged
  # union), so query the parent structure instead.
  aws bedrock-agentcore-control get-agent-runtime --region "$REGION" \
    --agent-runtime-id "${arn##*/}" \
    --query 'capacityProviderConfiguration' --output json
done
echo "state written to $STATE"
