r"""cleanup.sh against a simulated AWS account; no AWS calls are made.

    python3 -m unittest discover -s tests -v

CLEANUP_SH=<file> runs the same scenarios against another version of the script.

The scripts must also work with bash 3.2, which macOS ships. To test that, in
this demo's directory (the image provides bash 3.2 as `bash`):

    printf 'FROM bash:3.2\nRUN apk add --no-cache python3 py3-jmespath jq\n' | docker build -t cleanup-bash32 -
    docker run --rm -v "$PWD:/repo:ro" -w /repo cleanup-bash32 \
      python3 -m unittest discover -s tests
"""

import os
from pathlib import Path
import shutil
import tempfile
import unittest

from fake_aws import AwsError, FakeAws, ParallelSuite

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = Path(os.environ.get("CLEANUP_SH", ROOT / "cleanup.sh"))
P, REGION, ACCOUNT = "relmem-demo", "us-west-2", FakeAws.account
RID = "relmem_demo_agent-FAKE"
SM = f"arn:aws:states:{REGION}:{ACCOUNT}:stateMachine:{P}"
QUEUE = f"https://sqs.{REGION}.amazonaws.com/{ACCOUNT}/{P}-episodes"
ENI = f"AWS Lambda VPC ENI-{P}-worker-00000000-0000-0000-0000-00000000000"
STATE = {
    "REGION": REGION,
    "ACCOUNT": ACCOUNT,
    "VPC_ID": "vpc-1",
    "IGW_ID": "igw-1",
    "PUB_SUBNET": "subnet-pub",
    "PRIV_SUBNET_A": "subnet-a",
    "PRIV_SUBNET_B": "subnet-b",
    "EIP_ALLOC": "eipalloc-1",
    "NAT_ID": "nat-1",
    "PUB_RT": "rtb-pub",
    "PRIV_RT": "rtb-priv",
    "S3_VPCE": "vpce-s3",
    "APP_SG": "sg-app",
    "DATA_SG": "sg-data",
    "GRAPH_ID": "g-1",
    "AOSS_VPCE": "vpce-aoss",
    "AOSS_ID": "aoss-1",
    "CACHE_NAME": P,
    "MEMORY_ID": "mem-1",
    "AUDIT_TABLE": f"{P}-audit",
    "DLQ_URL": f"{QUEUE}-dlq.fifo",
    "QUEUE_URL": f"{QUEUE}.fifo",
    "USER_POOL_ID": "pool-1",
    "WRITE_SM": f"{SM}-write",
    "DELETE_SM": f"{SM}-delete",
    "RUNTIME_ARN": f"arn:aws:bedrock-agentcore:{REGION}:{ACCOUNT}:runtime/{RID}",
}
RNF = "ResourceNotFoundException"
# operation prefix: (kind, option holding the ID, not-found code, response with the resource as {id, name, tag})
GET = {
    "scheduler get-schedule": ("schedule", "--name", RNF, lambda r: {"Name": r["id"]}),
    "pipes describe-pipe": (
        "pipe",
        "--name",
        "NotFoundException",
        lambda r: {"Name": r["id"]},
    ),
    "bedrock-agentcore-control get-agent-runtime": (
        "runtime",
        "--agent-runtime-id",
        RNF,
        lambda r: {"agentRuntimeId": r["id"], "agentRuntimeName": r["name"]},
    ),
    "bedrock-agentcore-control get-workload-identity": (
        "identity",
        "--name",
        RNF,
        lambda r: {"name": r["id"]},
    ),
    "bedrock-agentcore-control get-memory": (
        "memory",
        "--memory-id",
        RNF,
        lambda r: {"memory": {"id": r["id"], "name": r["name"]}},
    ),
    "stepfunctions describe-state-machine": (
        "sm",
        "--state-machine-arn",
        "StateMachineDoesNotExist",
        lambda r: {"name": r["id"].split(":")[-1]},
    ),
    "lambda get-function": (
        "function",
        "--function-name",
        RNF,
        lambda r: {"Configuration": {"FunctionName": r["id"]}},
    ),
    "ecr describe-repositories": (
        "ecr",
        "--repository-names",
        "RepositoryNotFoundException",
        lambda r: {"repositories": [{"repositoryName": r["id"]}]},
    ),
    "sqs get-queue-attributes": (
        "queue",
        "--queue-url",
        "AWS.SimpleQueueService.NonExistentQueue",
        lambda r: {
            "Attributes": {
                "QueueArn": f"arn:aws:sqs:{REGION}:{ACCOUNT}:{r['id'].split('/')[-1]}"
            }
        },
    ),
    "dynamodb describe-table": (
        "table",
        "--table-name",
        RNF,
        lambda r: {"Table": {"TableName": r["id"]}},
    ),
    "opensearchserverless batch-get-collection": (
        "collection",
        "--ids",
        None,
        lambda r: {"collectionDetails": [{"id": r["id"], "name": r["name"]}]},
    ),
    "opensearchserverless batch-get-vpc-endpoint": (
        "aoss-vpce",
        "--ids",
        None,
        lambda r: {"vpcEndpointDetails": [{"id": r["id"], "name": r["name"]}]},
    ),
    "opensearchserverless get-access-policy": (
        "aoss-policy",
        "--name",
        RNF,
        lambda r: {"accessPolicyDetail": {"name": r["id"]}},
    ),
    "opensearchserverless get-security-policy": (
        "aoss-policy",
        "--name",
        RNF,
        lambda r: {"securityPolicyDetail": {"name": r["id"]}},
    ),
    "elasticache describe-serverless-caches": (
        "cache",
        "--serverless-cache-name",
        "ServerlessCacheNotFoundFault",
        lambda r: {"ServerlessCaches": [{"ServerlessCacheName": r["id"]}]},
    ),
    "elasticache describe-user-groups": (
        "cache-group",
        "--user-group-id",
        "UserGroupNotFound",
        lambda r: {"UserGroups": [{"UserGroupId": r["id"]}]},
    ),
    "elasticache describe-users": (
        "cache-user",
        "--user-id",
        "UserNotFound",
        lambda r: {"Users": [{"UserId": r["id"]}]},
    ),
    "neptune-graph get-private-graph-endpoint": (
        "graph-pe",
        "--graph-identifier",
        RNF,
        lambda r: {"vpcEndpointId": "vpce-graph", "vpcId": "vpc-1"},
    ),
    "neptune-graph get-graph": (
        "graph",
        "--graph-identifier",
        RNF,
        lambda r: {"id": r["id"], "name": r["name"]},
    ),
    "cognito-idp describe-user-pool": (
        "pool",
        "--user-pool-id",
        RNF,
        lambda r: {"UserPool": {"Id": r["id"], "Name": r["name"]}},
    ),
    "iam get-role": (
        "role",
        "--role-name",
        "NoSuchEntity",
        lambda r: {"Role": {"RoleName": r["id"], "Tags": r["tags"]}},
    ),
}
DELETE = {
    "scheduler delete-schedule": "scheduler get-schedule",
    "pipes delete-pipe": "pipes describe-pipe",
    "bedrock-agentcore-control delete-agent-runtime": "bedrock-agentcore-control get-agent-runtime",
    "bedrock-agentcore-control delete-memory": "bedrock-agentcore-control get-memory",
    "stepfunctions delete-state-machine": "stepfunctions describe-state-machine",
    "lambda delete-function": "lambda get-function",
    "sqs delete-queue": "sqs get-queue-attributes",
    "dynamodb delete-table": "dynamodb describe-table",
    "opensearchserverless delete-access-policy": "opensearchserverless get-access-policy",
    "opensearchserverless delete-security-policy": "opensearchserverless get-security-policy",
    "elasticache delete-serverless-cache": "elasticache describe-serverless-caches",
    "elasticache delete-user-group": "elasticache describe-user-groups",
    "elasticache delete-user": "elasticache describe-users",
    "neptune-graph delete-private-graph-endpoint": "neptune-graph get-private-graph-endpoint",
    "neptune-graph delete-graph": "neptune-graph get-graph",
    "cognito-idp delete-user-pool": "cognito-idp describe-user-pool",
    "iam delete-role": "iam get-role",
}
DELETE_OTHER = {  # deletes whose ID option differs from the lookup's
    "ecr delete-repository": (
        "ecr",
        "--repository-name",
        "RepositoryNotFoundException",
    ),
    "opensearchserverless delete-collection": ("collection", "--id", RNF),
    "opensearchserverless delete-vpc-endpoint": ("aoss-vpce", "--id", RNF),
    "logs delete-log-group": ("logs", "--log-group-name", RNF),
    "ec2 delete-nat-gateway": ("nat", "--nat-gateway-id", "NatGatewayNotFound"),
    "ec2 release-address": ("eip", "--allocation-id", "InvalidAllocationID.NotFound"),
    "ec2 delete-network-interface": (
        "eni",
        "--network-interface-id",
        "InvalidNetworkInterfaceID.NotFound",
    ),
    "ec2 delete-security-group": ("sg", "--group-id", "InvalidGroup.NotFound"),
    "ec2 delete-subnet": ("subnet", "--subnet-id", "InvalidSubnetID.NotFound"),
    "ec2 delete-route-table": (
        "rtb",
        "--route-table-id",
        "InvalidRouteTableID.NotFound",
    ),
    "ec2 delete-internet-gateway": (
        "igw",
        "--internet-gateway-id",
        "InvalidInternetGatewayID.NotFound",
    ),
    "ec2 delete-vpc": ("vpc", "--vpc-id", "InvalidVpcID.NotFound"),
}
EC2 = {  # describe operation: (kind, ID option, not-found code, list name, ID field)
    "ec2 describe-nat-gateways": (
        "nat",
        "--nat-gateway-ids",
        "NatGatewayNotFound",
        "NatGateways",
        "NatGatewayId",
    ),
    "ec2 describe-addresses": (
        "eip",
        "--allocation-ids",
        "InvalidAllocationID.NotFound",
        "Addresses",
        "AllocationId",
    ),
    "ec2 describe-vpc-endpoints": (
        "vpce",
        "--vpc-endpoint-ids",
        "InvalidVpcEndpointId.NotFound",
        "VpcEndpoints",
        "VpcEndpointId",
    ),
    "ec2 describe-security-groups": (
        "sg",
        "--group-ids",
        "InvalidGroup.NotFound",
        "SecurityGroups",
        "GroupId",
    ),
    "ec2 describe-subnets": (
        "subnet",
        "--subnet-ids",
        "InvalidSubnetID.NotFound",
        "Subnets",
        "SubnetId",
    ),
    "ec2 describe-route-tables": (
        "rtb",
        "--route-table-ids",
        "InvalidRouteTableID.NotFound",
        "RouteTables",
        "RouteTableId",
    ),
    "ec2 describe-internet-gateways": (
        "igw",
        "--internet-gateway-ids",
        "InvalidInternetGatewayID.NotFound",
        "InternetGateways",
        "InternetGatewayId",
    ),
    "ec2 describe-vpcs": ("vpc", "--vpc-ids", "InvalidVpcID.NotFound", "Vpcs", "VpcId"),
}
NEVER = float("inf")


class Account(FakeAws):
    """The demo as deployed, plus look-alike resources that belong to someone else."""

    def __init__(self, deployed=True):
        super().__init__()
        self.res = {}
        self.delay: dict[str, float] = {
            "nat": 90,
            "runtime": 30,
            "collection": 60,
            "aoss-vpce": 60,
            "cache": 120,
            "cache-group": 20,
            "graph-pe": 60,
            "graph": 120,
            "function": 0,
            "pipe": 20,
            "sm": 5,
            "table": 10,
            "memory": 10,
        }
        self.eip_lag = 60  # the address stays associated after the NAT gateway is gone
        self.eni_idle, self.eni_gone = 600, 900  # after the function is deleted
        # Someone else's resources with similar names, in the same account.
        self.add("role", f"{P}-worker-prod")
        self.add("logs", f"/aws/lambda/{P}-worker-prod")
        self.add("logs", "/aws/bedrock-agentcore/runtimes/other_agent-FAKE-DEFAULT")
        self.add("function", f"{P}-worker-prod")
        self.add(
            "eni",
            "eni-other-vpc",
            vpc="vpc-2",
            subnet="subnet-z",
            sg="sg-z",
            description=ENI + "9",
            status="available",
        )
        self.others = set(self.res)
        if deployed:
            self.deploy()

    def add(self, kind, rid, **kw):
        self.res[kind, rid] = {
            "id": rid,
            "name": P,
            "tags": [{"Key": "Project", "Value": P}],
            "gone_at": NEVER,
            **kw,
        }

    def deploy(self):
        for kind, rid in [
            ("schedule", f"{P}-algorithms"),
            ("pipe", f"{P}-episodes"),
            ("sm", f"{SM}-write"),
            ("sm", f"{SM}-delete"),
            ("function", f"{P}-worker"),
            ("ecr", f"{P}-agent"),
            ("queue", f"{QUEUE}.fifo"),
            ("queue", f"{QUEUE}-dlq.fifo"),
            ("table", f"{P}-audit"),
            ("collection", "aoss-1"),
            ("aoss-policy", f"{P}-access"),
            ("aoss-policy", f"{P}-net"),
            ("aoss-policy", f"{P}-enc"),
            ("cache", P),
            ("cache-group", f"{P}-users"),
            ("cache-user", f"{P}-app"),
            ("graph-pe", "g-1"),
            ("graph", "g-1"),
            ("pool", "pool-1"),
            ("logs", f"/aws/lambda/{P}-worker"),
            ("logs", f"/aws/vendedlogs/states/{P}-write"),
            ("logs", f"/aws/bedrock-agentcore/runtimes/{RID}-DEFAULT"),
            ("identity", RID),
            ("nat", "nat-1"),
            ("eip", "eipalloc-1"),
            ("vpce", "vpce-s3"),
            ("igw", "igw-1"),
            ("subnet", "subnet-pub"),
            ("subnet", "subnet-a"),
            ("subnet", "subnet-b"),
            ("sg", "sg-app"),
            ("sg", "sg-data"),
            ("rtb", "rtb-pub"),
            ("rtb", "rtb-priv"),
            ("vpc", "vpc-1"),
        ]:
            self.add(kind, rid)
        self.add("runtime", RID, name="relmem_demo_agent")
        self.add("memory", "mem-1", name="relmem_demo")
        self.add("aoss-vpce", "vpce-aoss", name=f"{P}-vpce")
        for role in ("worker", "runtime", "sfn", "pipe", "scheduler"):
            self.add(
                "role",
                f"{P}-{role}",
                inline=["inline"],
                attached=["arn:aws:iam::aws:policy/x"] if role == "worker" else [],
            )
        for n, (subnet, sg, owner, text) in enumerate(
            [
                ("subnet-a", "sg-app", ("function", f"{P}-worker"), ENI + "1"),
                ("subnet-b", "sg-app", ("function", f"{P}-worker"), ENI + "2"),
                ("subnet-a", "sg-app", ("runtime", RID), "AgentCore"),
                ("subnet-pub", "", ("nat", "nat-1"), "NAT"),
                ("subnet-a", "sg-data", ("aoss-vpce", "vpce-aoss"), "AOSS"),
                ("subnet-a", "sg-data", ("graph-pe", "g-1"), "Neptune"),
            ]
        ):
            self.add(
                "eni",
                f"eni-{n}",
                vpc="vpc-1",
                subnet=subnet,
                sg=sg,
                owner=owner,
                description=text,
                status="in-use",
            )

    # ---- state over time
    def alive(self, kind, rid):
        r = self.res.get((kind, rid))
        return r if r and self.now < r["gone_at"] else None

    def tick(self):
        for (kind, _), r in list(self.res.items()):
            if kind == "eni" and r.get("owner") and r["gone_at"] == NEVER:
                gone = self.res[r["owner"]]["gone_at"]
                if r["owner"][0] != "function":
                    if self.now >= gone + 30:
                        r["gone_at"] = self.now
                    continue
                if self.now >= gone + self.eni_idle:
                    r["status"] = "available"
                # Lambda can only remove its interfaces while the execution role exists.
                if self.now >= gone + self.eni_gone and self.alive(
                    "role", f"{P}-worker"
                ):
                    r["gone_at"] = self.now
            if kind == "identity" and self.now >= self.res["runtime", RID]["gone_at"]:
                r["gone_at"] = min(r["gone_at"], self.now)

    def left(self):
        return sorted(
            f"{k} {i}"
            for (k, i) in self.res
            if self.alive(k, i) and (k, i) not in self.others
        )

    def in_vpc(self, kind):
        return [
            r
            for (k, i), r in self.res.items()
            if k == kind and self.alive(k, i) and r.get("vpc", "vpc-1") == "vpc-1"
        ]

    # ---- the API
    def handle(self, op, opt):
        self.tick()
        if op in GET:
            kind, option, missing, build = GET[op]
            r = self.alive(kind, opt[option])
            if r:
                return build(r)
            if missing:
                raise AwsError(missing)
            return {"collectionDetails": [], "vpcEndpointDetails": []}
        if op in EC2:
            kind, option, missing, field, key = EC2[op]
            r = self.alive(kind, opt[option])
            if not r and kind == "nat" and (kind, opt[option]) in self.res:
                return {field: [{key: opt[option], "State": "deleted", "Tags": []}]}
            if not r:
                raise AwsError(missing)
            return {
                field: [
                    {
                        key: r["id"],
                        "State": "available",
                        "Tags": r["tags"],
                        "IpPermissions": [],
                    }
                ]
            }
        if op in DELETE:
            kind, option, missing, _ = GET[DELETE[op]]
            return self.delete(kind, opt[option], missing)
        if op in DELETE_OTHER:
            kind, option, missing = DELETE_OTHER[op]
            return self.delete(kind, opt[option], missing)
        return getattr(self, "do_" + op.replace(" ", "_").replace("-", "_"))(opt)

    def delete(self, kind, rid, missing):
        r = self.alive(kind, rid)
        if not r:
            raise AwsError(missing)
        enis = self.in_vpc("eni")
        blocked = {
            "sg": any(e["sg"] == rid for e in enis)
            or (rid == "sg-app" and self.alive("sg", "sg-data")),
            "subnet": any(e["subnet"] == rid for e in enis),
            "rtb": bool(self.in_vpc("subnet")),
            "igw": bool(r.get("attached", True)),
            "vpc": any(self.in_vpc(k) for k in ("eni", "sg", "subnet", "rtb", "vpce"))
            or any(i["id"] and i.get("attached", True) for i in self.in_vpc("igw")),
        }.get(kind)
        if blocked:
            raise AwsError("DependencyViolation")
        if (
            kind == "eip"
            and self.now < self.res["nat", "nat-1"]["gone_at"] + self.eip_lag
        ):
            raise AwsError(
                "AuthFailure",
                "You do not have permission to access the specified resource.",
            )
        if kind == "eni" and r["status"] != "available":
            raise AwsError("InvalidParameterValue", "in use")
        if kind == "role" and (r.get("inline") or r.get("attached")):
            raise AwsError("DeleteConflict")
        if (kind == "cache-group" and self.alive("cache", P)) or (
            kind == "graph" and self.alive("graph-pe", rid)
        ):
            raise AwsError(
                "InvalidUserGroupState"
                if kind == "cache-group"
                else "ConflictException"
            )
        if r["gone_at"] == NEVER:
            r["gone_at"] = self.now + self.delay.get(kind, 0)
        return {}

    def do_sts_get_caller_identity(self, _):
        return {"Account": self.account}

    def do_ec2_wait_nat_gateway_deleted(self, opt):
        for _ in range(40):
            if not self.alive("nat", opt["--nat-gateway-ids"]):
                return None
            self.now += 15
        raise AwsError("Waiter", "Max attempts exceeded")

    def do_ec2_delete_vpc_endpoints(self, opt):
        self.delete("vpce", opt["--vpc-endpoint-ids"], "InvalidVpcEndpointId.NotFound")
        return {"Unsuccessful": []}

    def do_ec2_revoke_security_group_ingress(self, _):
        return {}

    def do_ec2_detach_internet_gateway(self, opt):
        if self.alive("eip", "eipalloc-1"):
            raise AwsError("DependencyViolation")
        self.res["igw", opt["--internet-gateway-id"]]["attached"] = False

    def do_ec2_describe_network_interfaces(self, opt):
        filters = (
            opt["--filters"]
            if isinstance(opt["--filters"], list)
            else [opt["--filters"]]
        )
        rows = [r for (k, i), r in self.res.items() if k == "eni" and self.alive(k, i)]
        for f in filters:
            name, value = f.split(",Values=")
            field = {"vpc-id": "vpc", "description": "description"}[
                name.removeprefix("Name=")
            ]
            rows = [
                r
                for r in rows
                if r[field] == value
                or (value.endswith("*") and r[field].startswith(value[:-1]))
            ]
        return {
            "NetworkInterfaces": [
                {
                    "NetworkInterfaceId": r["id"],
                    "VpcId": r["vpc"],
                    "SubnetId": r["subnet"],
                    "Status": r["status"],
                    "Description": r["description"],
                    "Groups": [{"GroupId": r["sg"]}],
                    **(
                        {"Attachment": {"AttachmentId": "eni-attach"}}
                        if r["status"] == "in-use"
                        else {}
                    ),
                }
                for r in rows
            ]
        }

    def do_logs_describe_log_groups(self, opt):
        return {
            "logGroups": [
                {"logGroupName": i}
                for (k, i) in self.res
                if k == "logs"
                and self.alive(k, i)
                and i.startswith(opt["--log-group-name-prefix"])
            ]
        }

    def do_iam_list_role_policies(self, opt):
        return {"PolicyNames": self.res["role", opt["--role-name"]].get("inline", [])}

    def do_iam_list_attached_role_policies(self, opt):
        return {
            "AttachedPolicies": [
                {"PolicyArn": a}
                for a in self.res["role", opt["--role-name"]].get("attached", [])
            ]
        }

    def do_iam_delete_role_policy(self, opt):
        self.res["role", opt["--role-name"]]["inline"].remove(opt["--policy-name"])

    def do_iam_detach_role_policy(self, opt):
        self.res["role", opt["--role-name"]]["attached"].remove(opt["--policy-arn"])

    def do_resourcegroupstaggingapi_get_resources(self, _):
        # The index lags: it still lists the NAT gateway and the user pool after they are gone.
        kinds = {
            "nat": "ec2:%s:natgateway/",
            "pool": "cognito-idp:%s:userpool/",
            "table": "dynamodb:%s:table/",
            "runtime": "bedrock-agentcore:%s:runtime/",
            "extra": "ec2:%s:volume/",
        }
        return {
            "ResourceTagMappingList": [
                {"ResourceARN": "arn:aws:" + kinds[k] % f"{REGION}:{ACCOUNT}" + i}
                for (k, i) in self.res
                if k in kinds
            ]
        }


class CleanupTest(unittest.TestCase):
    def run_cleanup(self, aws, state=STATE, **env):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(SCRIPT, Path(tmp, "cleanup.sh"))
            if state is not None:
                Path(tmp, ".state.env").write_text(
                    "".join(f"{k}={v}\n" for k, v in state.items())
                )
            aws.calls.clear()
            code, out = aws.run(Path(tmp, "cleanup.sh"), env={"POLL": "30", **env})
        self.assertEqual(aws.problems, [], out)
        self.assertEqual(
            {k for k in aws.others if not aws.alive(*k)},
            set(),
            "deleted someone else's resource",
        )
        return code, out

    def assert_clean(self, aws, result):
        self.assertEqual(aws.left(), [], result[1])
        self.assertEqual(result[0], 0, result[1])

    def test_normal_delete_and_repeat(self):
        aws = Account()
        self.assert_clean(aws, self.run_cleanup(aws))
        self.assertLess(aws.now, 3600)
        # Second run: nothing to delete, still success, although the tag index is stale.
        self.assert_clean(aws, self.run_cleanup(aws))
        self.assertEqual(aws.deletes(), [])

    def test_nothing_was_deployed(self):
        aws = Account(deployed=False)
        self.assert_clean(
            aws,
            self.run_cleanup(
                aws,
                {"REGION": REGION, "ACCOUNT": ACCOUNT, "VPC_ID": "None", "NAT_ID": ""},
            ),
        )
        self.assertEqual(aws.deletes(), [])

    def test_state_file_without_account(self):
        aws = Account()
        self.assert_clean(
            aws,
            self.run_cleanup(aws, {k: v for k, v in STATE.items() if k != "ACCOUNT"}),
        )

    def test_slow_nat_gateway(self):
        aws = Account()
        aws.delay["nat"], aws.eip_lag = 1000, 300  # longer than `aws ec2 wait` allows
        self.assert_clean(aws, self.run_cleanup(aws))

    def test_nat_gateway_never_deleted(self):
        aws = Account()
        aws.delay["nat"] = NEVER
        code, out = self.run_cleanup(aws)
        self.assertEqual(code, 1, out)
        self.assertIn("eip eipalloc-1", aws.left())
        self.assertNotIn("release-address", " ".join(aws.calls))
        self.assertRegex(out, r"LEFT +nat-gateway \(nat-1\)")
        self.assertRegex(out, r"LEFT +elastic-ip \(eipalloc-1\)")
        self.assertLess(aws.now, 3 * 3600)

    def test_slow_lambda_interfaces(self):
        aws = Account()
        aws.eni_idle, aws.eni_gone = 1200, 1700
        self.assert_clean(aws, self.run_cleanup(aws))
        self.assertNotIn("delete-network-interface ", " ".join(aws.calls))

    def test_lambda_interfaces_stay_unused(self):
        aws = Account()
        aws.eni_gone = NEVER
        self.assert_clean(aws, self.run_cleanup(aws))
        self.assertEqual(
            [c for c in aws.calls if "delete-network-interface " in c],
            [
                f"ec2 delete-network-interface --network-interface-id eni-{n}"
                for n in (0, 1)
            ],
        )

    def test_lambda_interfaces_stay_in_use(self):
        aws = Account()
        aws.eni_idle = aws.eni_gone = NEVER
        code, out = self.run_cleanup(aws)
        self.assertEqual(code, 1, out)
        self.assertNotIn("delete-network-interface ", " ".join(aws.calls))
        self.assertIn(f"role {P}-worker", aws.left())  # Lambda still needs it
        self.assertRegex(out, r"LEFT +vpc \(vpc-1\)")
        aws.eni_idle = aws.eni_gone = 0  # released later: a second run finishes the job
        self.assert_clean(aws, self.run_cleanup(aws))

    def test_unused_interface_of_someone_else_in_the_vpc(self):
        aws = Account()
        aws.eni_gone = NEVER
        aws.add(
            "eni",
            "eni-foreign",
            vpc="vpc-1",
            subnet="subnet-a",
            sg="sg-foreign",
            description=ENI + "8",
            status="available",
        )
        code, out = self.run_cleanup(aws)
        self.assertEqual(code, 1, out)
        self.assertIn("eni eni-foreign", aws.left())
        self.assertIn("eni-foreign", out)

    def test_permission_denied(self):
        aws = Account()
        aws.fail("neptune-graph delete-graph", "AccessDeniedException")
        code, out = self.run_cleanup(aws)
        self.assertEqual(aws.left(), ["graph g-1"], out)
        self.assertEqual(code, 1, out)
        self.assertRegex(
            out, r"LEFT +graph \(g-1\): delete failed: .*AccessDeniedException"
        )
        aws.faults.clear()
        self.assert_clean(aws, self.run_cleanup(aws))

    def test_function_not_deleted_keeps_its_role(self):
        aws = Account()
        aws.fail("lambda delete-function", "AccessDeniedException")
        code, out = self.run_cleanup(aws)
        self.assertEqual(code, 1, out)
        self.assertIn(f"role {P}-worker", aws.left())

    def test_query_error_is_not_gone(self):
        for code in ("InternalError", "UnauthorizedOperation"):
            with self.subTest(code):
                aws = Account()
                aws.fail("ec2 (describe-nat-gateways|wait)", code)
                status, out = self.run_cleanup(aws)
                self.assertEqual(status, 1, out)
                self.assertRegex(out, rf"UNKNOWN +nat-gateway: query failed: .*{code}")

    def test_short_query_error_is_retried(self):
        aws = Account()
        aws.fail("iam get-role", "Throttling", 2)
        aws.fail("neptune-graph get-graph", "InternalServerException", 2)
        self.assert_clean(aws, self.run_cleanup(aws))

    def test_wrong_tag_is_not_touched(self):
        aws = Account()
        aws.res["sg", "sg-data"]["tags"] = []
        code, out = self.run_cleanup(aws)
        self.assertEqual(code, 1, out)
        self.assertIn("sg sg-data", aws.left())
        self.assertRegex(out, r"LEFT +security-group-data \(sg-data\)")

    def test_tagged_resource_missing_from_the_state_file(self):
        aws = Account()
        aws.add("extra", "vol-1")
        code, out = self.run_cleanup(aws)
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"TAGGED .*volume/vol-1")

    def test_keep_audit(self):
        aws = Account()
        code, out = self.run_cleanup(aws, KEEP_AUDIT="1")
        self.assertEqual(aws.left(), [f"table {P}-audit"], out)
        self.assertEqual(code, 0, out)

    def test_refuses_to_start(self):
        for name, state, env in [
            ("no state file", None, {}),
            ("other prefix", {**STATE, "CACHE_NAME": "other"}, {}),
            ("other account", {**STATE, "ACCOUNT": "444455556666"}, {}),
        ]:
            with self.subTest(name):
                aws = Account()
                code, out = self.run_cleanup(aws, state, **env)
                self.assertEqual(code, 2, out)
                self.assertEqual(aws.deletes(), [])


def load_tests(loader, _tests, _pattern):
    return ParallelSuite(loader.loadTestsFromTestCase(CleanupTest))


if __name__ == "__main__":
    unittest.main()
