#!/usr/bin/env bash
# Delete everything deploy.sh created, in dependency order:
# sessions -> agent runtimes -> capacity provider -> log groups -> role -> ECR repo.
set -uo pipefail
cd "$(dirname "$0")"
source .state.env

if [ -f .sessions ]; then
  for sid in $(sort -u .sessions); do
    echo "delete session $sid"
    aws bedrock-agentcore delete-capacity-provider-session --region "$REGION" \
      --capacity-provider-id "$CP_ID" --session-id "$sid" --query status --output text
  done
fi

for arn in "$PRIV_ARN" "$STD_ARN"; do
  id=${arn##*/}
  echo "delete runtime $id"
  aws bedrock-agentcore-control delete-agent-runtime --region "$REGION" --agent-runtime-id "$id" >/dev/null
done
for arn in "$PRIV_ARN" "$STD_ARN"; do
  while aws bedrock-agentcore-control get-agent-runtime --region "$REGION" \
          --agent-runtime-id "${arn##*/}" >/dev/null 2>&1; do sleep 5; done
done

echo "delete capacity provider $CP_ID"
aws bedrock-agentcore-control delete-capacity-provider --region "$REGION" --capacity-provider-id "$CP_ID" >/dev/null
while aws bedrock-agentcore-control get-capacity-provider --region "$REGION" \
        --capacity-provider-id "$CP_ID" >/dev/null 2>&1; do sleep 10; done

for arn in "$PRIV_ARN" "$STD_ARN"; do
  for lg in $(aws logs describe-log-groups --region "$REGION" \
                --log-group-name-prefix "/aws/bedrock-agentcore/runtimes/${arn##*/}" \
                --query 'logGroups[].logGroupName' --output text); do
    echo "delete log group $lg"
    aws logs delete-log-group --region "$REGION" --log-group-name "$lg"
  done
done

echo "delete role $ROLE_NAME"
aws iam delete-role-policy --role-name "$ROLE_NAME" --policy-name exec
aws iam delete-role --role-name "$ROLE_NAME"

echo "delete ECR repo $REPO"
aws ecr delete-repository --region "$REGION" --repository-name "$REPO" --force >/dev/null

echo "remaining managed instances of $CP_ID (expect none):"
aws ec2 describe-instances --region "$REGION" --include-managed-resources \
  --filters "Name=tag:bedrock-agentcore:capacity-provider-id,Values=$CP_ID" \
  --query 'Reservations[].Instances[?State.Name!=`terminated`].[InstanceId,State.Name]' --output text
