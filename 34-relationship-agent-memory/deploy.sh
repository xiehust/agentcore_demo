#!/usr/bin/env bash
# Deploy the relationship-memory demo (report section 6) with the AWS CLI.
#
# Every created resource ID is appended to .state.env; re-running skips the
# steps whose IDs are already there, so a failed run can be resumed.
#
#   ./deploy.sh            all stages
#   ./deploy.sh infra      network + data stores only (VPC, Neptune, AOSS, Valkey, Memory, Cognito ...)
#   ./deploy.sh app        IAM + Lambda + Step Functions + Pipe + Scheduler + Runtime (needs infra)
#
# Nothing gets a public endpoint: Neptune Analytics, OpenSearch Serverless and
# ElastiCache are reachable only through VPC endpoints from the "app" security
# group; Runtime callers authenticate with a Cognito JWT, everything else is
# SigV4/IAM.
set -euo pipefail
cd "$(dirname "$0")"

REGION=${REGION:-us-west-2}
export AWS_DEFAULT_REGION=$REGION
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
P=${PREFIX:-relmem-demo}            # resource name prefix (hyphen form)
P_=${P//-/_}                         # underscore form for AgentCore names
TAGS="Key=Project,Value=$P"
LLM_MODEL=${LLM_MODEL:-us.anthropic.claude-sonnet-5-5}
FAST_MODEL=${FAST_MODEL:-us.anthropic.claude-haiku-5-5}
EMBED_MODEL=${EMBED_MODEL:-amazon.titan-embed-text-v2:0}
STATE=.state.env
touch "$STATE"; chmod 600 "$STATE"
# shellcheck disable=SC1090
source "$STATE"

save() { echo "$1=$2" >> "$STATE"; export "$1=$2"; echo "  $1=$2"; }
have() { [ -n "${!1:-}" ]; }
grep -q '^REGION=' "$STATE" || save REGION "$REGION"
grep -q '^ACCOUNT=' "$STATE" || save ACCOUNT "$ACCOUNT"

# ---------------------------------------------------------------- infra
stage_infra() {
echo "== 1. VPC: 1 public subnet (NAT only) + 2 private subnets in AgentCore-supported AZs"
if ! have VPC_ID; then
  save VPC_ID "$(aws ec2 create-vpc --cidr-block 10.34.0.0/16 \
    --tag-specifications "ResourceType=vpc,Tags=[{Key=Name,Value=$P},{$TAGS}]" \
    --query Vpc.VpcId --output text)"
  aws ec2 modify-vpc-attribute --vpc-id "$VPC_ID" --enable-dns-support
  aws ec2 modify-vpc-attribute --vpc-id "$VPC_ID" --enable-dns-hostnames
fi
if ! have IGW_ID; then
  save IGW_ID "$(aws ec2 create-internet-gateway \
    --tag-specifications "ResourceType=internet-gateway,Tags=[{$TAGS}]" \
    --query InternetGateway.InternetGatewayId --output text)"
  aws ec2 attach-internet-gateway --internet-gateway-id "$IGW_ID" --vpc-id "$VPC_ID"
fi
mk_subnet() {  # $1 cidr, $2 az-id, $3 name
  aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block "$1" --availability-zone-id "$2" \
    --tag-specifications "ResourceType=subnet,Tags=[{Key=Name,Value=$P-$3},{$TAGS}]" \
    --query Subnet.SubnetId --output text
}
have PUB_SUBNET || save PUB_SUBNET "$(mk_subnet 10.34.0.0/24 usw2-az1 public)"
have PRIV_SUBNET_A || save PRIV_SUBNET_A "$(mk_subnet 10.34.10.0/24 usw2-az1 private-a)"
have PRIV_SUBNET_B || save PRIV_SUBNET_B "$(mk_subnet 10.34.11.0/24 usw2-az2 private-b)"
if ! have EIP_ALLOC; then
  save EIP_ALLOC "$(aws ec2 allocate-address --domain vpc \
    --tag-specifications "ResourceType=elastic-ip,Tags=[{$TAGS}]" --query AllocationId --output text)"
fi
if ! have NAT_ID; then
  save NAT_ID "$(aws ec2 create-nat-gateway --subnet-id "$PUB_SUBNET" --allocation-id "$EIP_ALLOC" \
    --tag-specifications "ResourceType=natgateway,Tags=[{$TAGS}]" \
    --query NatGateway.NatGatewayId --output text)"
fi
if ! have PUB_RT; then
  save PUB_RT "$(aws ec2 create-route-table --vpc-id "$VPC_ID" \
    --tag-specifications "ResourceType=route-table,Tags=[{Key=Name,Value=$P-public},{$TAGS}]" \
    --query RouteTable.RouteTableId --output text)"
  aws ec2 create-route --route-table-id "$PUB_RT" --destination-cidr-block 0.0.0.0/0 --gateway-id "$IGW_ID" >/dev/null
  aws ec2 associate-route-table --route-table-id "$PUB_RT" --subnet-id "$PUB_SUBNET" >/dev/null
fi
if ! have PRIV_RT; then
  save PRIV_RT "$(aws ec2 create-route-table --vpc-id "$VPC_ID" \
    --tag-specifications "ResourceType=route-table,Tags=[{Key=Name,Value=$P-private},{$TAGS}]" \
    --query RouteTable.RouteTableId --output text)"
  aws ec2 associate-route-table --route-table-id "$PRIV_RT" --subnet-id "$PRIV_SUBNET_A" >/dev/null
  aws ec2 associate-route-table --route-table-id "$PRIV_RT" --subnet-id "$PRIV_SUBNET_B" >/dev/null
fi
if ! have S3_VPCE; then
  save S3_VPCE "$(aws ec2 create-vpc-endpoint --vpc-id "$VPC_ID" --vpc-endpoint-type Gateway \
    --service-name "com.amazonaws.$REGION.s3" --route-table-ids "$PRIV_RT" \
    --tag-specifications "ResourceType=vpc-endpoint,Tags=[{$TAGS}]" \
    --query VpcEndpoint.VpcEndpointId --output text)"
fi
echo "   security groups: app (Runtime + Lambda, no ingress) / data (ingress only from app SG)"
if ! have APP_SG; then
  save APP_SG "$(aws ec2 create-security-group --vpc-id "$VPC_ID" --group-name "$P-app" \
    --description "relmem demo: AgentCore Runtime and Lambda (no ingress)" \
    --tag-specifications "ResourceType=security-group,Tags=[{$TAGS}]" --query GroupId --output text)"
fi
if ! have DATA_SG; then
  save DATA_SG "$(aws ec2 create-security-group --vpc-id "$VPC_ID" --group-name "$P-data" \
    --description "relmem demo: Neptune/AOSS/Valkey endpoints, ingress from app SG only" \
    --tag-specifications "ResourceType=security-group,Tags=[{$TAGS}]" --query GroupId --output text)"
  aws ec2 authorize-security-group-ingress --group-id "$DATA_SG" \
    --ip-permissions "IpProtocol=tcp,FromPort=443,ToPort=443,UserIdGroupPairs=[{GroupId=$APP_SG}]" \
                     "IpProtocol=tcp,FromPort=6379,ToPort=6380,UserIdGroupPairs=[{GroupId=$APP_SG}]" >/dev/null
fi

echo "== 2. Neptune Analytics graph session (4 s-NCU, no public connectivity, 1024-d vector index)"
if ! have GRAPH_ID; then
  save GRAPH_ID "$(aws neptune-graph create-graph --graph-name "$P" \
    --compute-configuration '{"graphSession":{"minMemory":4}}' \
    --no-public-connectivity --no-deletion-protection \
    --vector-search-configuration dimension=1024 \
    --tags "Project=$P" --query id --output text)"
fi

echo "== 3. OpenSearch Serverless: VPC endpoint + SEARCH collection (standby replicas off)"
if ! have AOSS_VPCE; then
  save AOSS_VPCE "$(aws opensearchserverless create-vpc-endpoint --name "$P-vpce" --vpc-id "$VPC_ID" \
    --subnet-ids "$PRIV_SUBNET_A" "$PRIV_SUBNET_B" --security-group-ids "$DATA_SG" \
    --query createVpcEndpointDetail.id --output text)"
fi
if ! have AOSS_POLICIES; then
  aws opensearchserverless create-security-policy --type encryption --name "$P-enc" \
    --policy "{\"Rules\":[{\"ResourceType\":\"collection\",\"Resource\":[\"collection/$P\"]}],\"AWSOwnedKey\":true}" >/dev/null
  # VPC-only: no public access, no dashboards rule at all.
  aws opensearchserverless create-security-policy --type network --name "$P-net" \
    --policy "[{\"Rules\":[{\"ResourceType\":\"collection\",\"Resource\":[\"collection/$P\"]}],\"AllowFromPublic\":false,\"SourceVPCEs\":[\"$AOSS_VPCE\"]}]" >/dev/null
  save AOSS_POLICIES "$P-enc,$P-net"
fi
if ! have AOSS_ID; then
  save AOSS_ID "$(aws opensearchserverless create-collection --name "$P" --type SEARCH \
    --standby-replicas DISABLED --tags "key=Project,value=$P" \
    --query createCollectionDetail.id --output text)"
fi

echo "== 4. ElastiCache Serverless (Valkey) with an IAM-authenticated user"
if ! have CACHE_USER; then
  aws elasticache create-user --engine valkey --user-id "$P-app" --user-name "$P-app" \
    --authentication-mode Type=iam --access-string "on ~relmem:* +@all -@dangerous" \
    --tags "$TAGS" >/dev/null
  save CACHE_USER "$P-app"
fi
if ! have CACHE_USER_GROUP; then
  aws elasticache create-user-group --engine valkey --user-group-id "$P-users" \
    --user-ids "$CACHE_USER" --tags "$TAGS" >/dev/null
  save CACHE_USER_GROUP "$P-users"
fi
until [ "$(aws elasticache describe-user-groups --user-group-id "$CACHE_USER_GROUP" \
          --query 'UserGroups[0].Status' --output text)" = active ]; do sleep 5; done
if ! have CACHE_NAME; then
  aws elasticache create-serverless-cache --serverless-cache-name "$P" --engine valkey \
    --subnet-ids "$PRIV_SUBNET_A" "$PRIV_SUBNET_B" --security-group-ids "$DATA_SG" \
    --user-group-id "$CACHE_USER_GROUP" \
    --cache-usage-limits 'DataStorage={Maximum=1,Unit=GB},ECPUPerSecond={Maximum=1000}' \
    --tags "$TAGS" >/dev/null
  save CACHE_NAME "$P"
fi

echo "== 5. AgentCore Memory (short-term events + indexed metadata keys for person records)"
if ! have MEMORY_ID; then
  save MEMORY_ID "$(aws bedrock-agentcore-control create-memory --name "${P_}" \
    --description "34-relationship-agent-memory demo" --event-expiry-duration 30 \
    --indexed-keys key=tenant_id,type=STRING key=person_id,type=STRING key=relation_type,type=STRING key=record_kind,type=STRING \
    --tags "Project=$P" --query memory.id --output text)"
fi

echo "== 6. DynamoDB audit table, SQS FIFO queue + DLQ"
if ! have AUDIT_TABLE; then
  aws dynamodb create-table --table-name "$P-audit" --billing-mode PAY_PER_REQUEST \
    --attribute-definitions AttributeName=audit_id,AttributeType=S \
    --key-schema AttributeName=audit_id,KeyType=HASH --tags "$TAGS" >/dev/null
  save AUDIT_TABLE "$P-audit"
fi
if ! have DLQ_URL; then
  save DLQ_URL "$(aws sqs create-queue --queue-name "$P-episodes-dlq.fifo" \
    --attributes FifoQueue=true,SqsManagedSseEnabled=true,MessageRetentionPeriod=1209600 \
    --tags "Project=$P" --query QueueUrl --output text)"
fi
DLQ_ARN="arn:aws:sqs:$REGION:$ACCOUNT:$P-episodes-dlq.fifo"
if ! have QUEUE_URL; then
  cat > /tmp/relmem-q.json <<EOF
{"FifoQueue":"true","SqsManagedSseEnabled":"true","VisibilityTimeout":"360",
 "RedrivePolicy":"{\"deadLetterTargetArn\":\"$DLQ_ARN\",\"maxReceiveCount\":\"3\"}"}
EOF
  save QUEUE_URL "$(aws sqs create-queue --queue-name "$P-episodes.fifo" \
    --attributes file:///tmp/relmem-q.json --tags "Project=$P" --query QueueUrl --output text)"
fi

echo "== 7. Cognito user pool: Runtime callers authenticate with an ID token; tenant is an admin-only attribute"
if ! have USER_POOL_ID; then
  save USER_POOL_ID "$(aws cognito-idp create-user-pool --pool-name "$P" \
    --schema Name=tenant,AttributeDataType=String,Mutable=true,DeveloperOnlyAttribute=false \
    --policies 'PasswordPolicy={MinimumLength=16,RequireUppercase=true,RequireLowercase=true,RequireNumbers=true,RequireSymbols=false}' \
    --admin-create-user-config AllowAdminCreateUserOnly=true \
    --user-pool-tags "Project=$P" --query UserPool.Id --output text)"
fi
if ! have USER_POOL_CLIENT; then
  # The client may read custom:tenant but not write it, so users cannot change their tenant.
  save USER_POOL_CLIENT "$(aws cognito-idp create-user-pool-client --user-pool-id "$USER_POOL_ID" \
    --client-name "$P-cli" --no-generate-secret \
    --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH \
    --read-attributes custom:tenant email --write-attributes email \
    --id-token-validity 60 --token-validity-units IdToken=minutes \
    --query UserPoolClient.ClientId --output text)"
fi
mkdir -p .tokens; chmod 700 .tokens
for spec in acme:alice globex:bob acme:carol; do
  tenant=${spec%%:*}; user=${spec##*:}
  if [ ! -f ".tokens/$user.pw" ]; then
    pw="Rm$(openssl rand -hex 12)Q"
    aws cognito-idp admin-create-user --user-pool-id "$USER_POOL_ID" --username "$user" \
      --user-attributes "Name=custom:tenant,Value=$tenant" --message-action SUPPRESS >/dev/null
    aws cognito-idp admin-set-user-password --user-pool-id "$USER_POOL_ID" --username "$user" \
      --password "$pw" --permanent
    (umask 077; printf '%s' "$pw" > ".tokens/$user.pw")
    echo "  cognito user $user (tenant=$tenant)"
  fi
done

echo "== 8. Wait for NAT, graph, collection, cache; then the Neptune private endpoint"
aws ec2 wait nat-gateway-available --nat-gateway-ids "$NAT_ID"
if ! have NAT_ROUTE; then
  aws ec2 create-route --route-table-id "$PRIV_RT" --destination-cidr-block 0.0.0.0/0 --nat-gateway-id "$NAT_ID" >/dev/null
  save NAT_ROUTE done
fi
until [ "$(aws neptune-graph get-graph --graph-identifier "$GRAPH_ID" --query status --output text)" = AVAILABLE ]; do sleep 10; done
echo "  graph $GRAPH_ID AVAILABLE"
if ! have GRAPH_PE; then
  aws neptune-graph create-private-graph-endpoint --graph-identifier "$GRAPH_ID" --vpc-id "$VPC_ID" \
    --subnet-ids "$PRIV_SUBNET_A" "$PRIV_SUBNET_B" --vpc-security-group-ids "$DATA_SG" >/dev/null
  save GRAPH_PE "$VPC_ID"
fi
until [ "$(aws neptune-graph get-private-graph-endpoint --graph-identifier "$GRAPH_ID" --vpc-id "$VPC_ID" \
          --query status --output text)" = AVAILABLE ]; do sleep 10; done
echo "  private graph endpoint AVAILABLE"
until [ "$(aws opensearchserverless batch-get-collection --ids "$AOSS_ID" \
          --query 'collectionDetails[0].status' --output text)" = ACTIVE ]; do sleep 15; done
have AOSS_ENDPOINT || save AOSS_ENDPOINT "$(aws opensearchserverless batch-get-collection --ids "$AOSS_ID" \
  --query 'collectionDetails[0].collectionEndpoint' --output text)"
until [ "$(aws elasticache describe-serverless-caches --serverless-cache-name "$CACHE_NAME" \
          --query 'ServerlessCaches[0].Status' --output text)" = available ]; do sleep 15; done
have CACHE_ENDPOINT || save CACHE_ENDPOINT "$(aws elasticache describe-serverless-caches \
  --serverless-cache-name "$CACHE_NAME" --query 'ServerlessCaches[0].Endpoint.Address' --output text)"
until [ "$(aws bedrock-agentcore-control get-memory --memory-id "$MEMORY_ID" \
          --query memory.status --output text)" = ACTIVE ]; do sleep 10; done
echo "infra ready"
}

# ---------------------------------------------------------------- app
stage_app() {
  source ./deploy_app.sh
}

case "${1:-all}" in
  infra) stage_infra ;;
  app)   stage_app ;;
  all)   stage_infra; stage_app ;;
  *) echo "usage: $0 [all|infra|app]" >&2; exit 2 ;;
esac
