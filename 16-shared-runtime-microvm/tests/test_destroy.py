r"""infra/destroy.sh against a simulated AWS account; no AWS calls are made.

    python3 -m unittest discover -s tests -p test_destroy.py -v

DESTROY_SH=<file> runs the same scenarios against another version of the script.

The scripts must also work with bash 3.2, which macOS ships. To test that, in
this demo's directory (the image provides bash 3.2 as `bash`):

    printf 'FROM bash:3.2\nRUN apk add --no-cache python3 py3-jmespath jq\n' | docker build -t cleanup-bash32 -
    docker run --rm -v "$PWD:/repo:ro" -w /repo cleanup-bash32 \
      python3 -m unittest discover -s tests -p test_destroy.py
"""

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from fake_aws import AwsError, FakeAws, ParallelSuite

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = Path(os.environ.get("DESTROY_SH", ROOT / "infra" / "destroy.sh"))
P, REGION, ACCOUNT = "srpool", "us-west-2", FakeAws.account
RID = f"{P}_runtime-FAKE000001"
BUCKET = f"{P}-workspaces-{ACCOUNT}-{REGION}"
ROLES = (
    "runtime-role",
    "s3files-role",
    "ecs-exec-role",
    "router-task-role",
    "reconciler-role",
)
RUNTIME_LOGS = f"/aws/bedrock-agentcore/runtimes/{RID}-DEFAULT"
NEVER = float("inf")
RNF = "ResourceNotFoundException"
POOL = {
    "accountId": ACCOUNT,
    "region": REGION,
    "prefix": P,
    "runtimeName": f"{P}_runtime",
    "runtimeId": RID,
    "workspaceBucket": BUCKET,
}

DELETE = {  # operation: (kind, ID option, not-found code)
    "events delete-rule": ("rule", "--name", RNF),
    "lambda delete-function": ("function", "--function-name", RNF),
    "ecs delete-service": ("service", "--service", "ServiceNotFoundException"),
    "ecs deregister-task-definition": (
        "taskdef",
        "--task-definition",
        "ClientException",
    ),
    "ecs delete-cluster": ("cluster", "--cluster", "ClusterNotFoundException"),
    "elbv2 delete-load-balancer": (
        "alb",
        "--load-balancer-arn",
        "LoadBalancerNotFound",
    ),
    "elbv2 delete-target-group": ("tg", "--target-group-arn", "TargetGroupNotFound"),
    "bedrock-agentcore-control delete-agent-runtime": (
        "runtime",
        "--agent-runtime-id",
        RNF,
    ),
    "dynamodb delete-table": ("table", "--table-name", RNF),
    "s3files delete-access-point": ("ap", "--access-point-id", RNF),
    "s3files delete-mount-target": ("mt", "--mount-target-id", RNF),
    "s3files delete-file-system": ("fs", "--file-system-id", RNF),
    "s3api delete-bucket": ("bucket", "--bucket", "NoSuchBucket"),
    "ec2 delete-nat-gateway": ("nat", "--nat-gateway-id", "NatGatewayNotFound"),
    "ec2 release-address": ("eip", "--allocation-id", "InvalidAllocationID.NotFound"),
    "ec2 delete-security-group": ("sg", "--group-id", "InvalidGroup.NotFound"),
    "ec2 delete-subnet": ("subnet", "--subnet-id", "InvalidSubnetID.NotFound"),
    "ec2 delete-route-table": (
        "rtb",
        "--route-table-id",
        "InvalidRouteTableID.NotFound",
    ),
    "iam delete-role": ("role", "--role-name", "NoSuchEntity"),
    "logs delete-log-group": ("logs", "--log-group-name", RNF),
}
EC2 = {  # describe operation: (kind, list name, ID field)
    "ec2 describe-nat-gateways": ("nat", "NatGateways", "NatGatewayId"),
    "ec2 describe-addresses": ("eip", "Addresses", "AllocationId"),
    "ec2 describe-security-groups": ("sg", "SecurityGroups", "GroupId"),
    "ec2 describe-subnets": ("subnet", "Subnets", "SubnetId"),
    "ec2 describe-route-tables": ("rtb", "RouteTables", "RouteTableId"),
    "ec2 describe-network-interfaces": (
        "eni",
        "NetworkInterfaces",
        "NetworkInterfaceId",
    ),
    "ec2 describe-vpcs": ("vpc", "Vpcs", "VpcId"),
}


class Account(FakeAws):
    """The demo as deployed, plus look-alike resources that belong to someone else."""

    def __init__(self, deployed=True, versions=5):
        super().__init__()
        self.res = {}
        self.delay: dict[str, float] = {
            "nat": 90,
            "runtime": 60,
            "service": 60,
            "alb": 30,
            "table": 10,
            "fs": 30,
            "mt": 30,
        }
        self.eip_lag = 60  # the address stays associated after the NAT gateway is gone
        self.eni_lag: float = (
            120  # interfaces are released after the resource that owns them
        )
        self.locked = 0  # object versions that S3 refuses to delete
        self.add("vpc", "vpc-default", **{"is-default": "true"})
        self.add("role", f"{P}-runtime-role-prod", Description="someone else's")
        self.add("logs", f"/aws/lambda/{P}-reconciler-prod")
        self.add("logs", f"/ecs/{P}-router-prod")
        self.add(
            "logs", "/aws/bedrock-agentcore/runtimes/other_runtime-FAKE000001-DEFAULT"
        )
        self.add(
            "subnet",
            "subnet-other",
            **{"cidr-block": "172.31.66.0/24", "vpc-id": "vpc-default"},
        )
        self.add("bucket", "someone-elses-bucket", versions=[])
        self.add("image", "shared:other-tag")
        self.others = set(self.res)
        if deployed:
            self.deploy(versions)

    def add(self, kind, rid, **kw):
        self.res[kind, rid] = {"id": rid, "gone_at": NEVER, **kw}

    def deploy(self, versions):
        tag = {"tag:project": P}
        vpc = {"vpc-id": "vpc-default"}
        for kind, rid in [
            ("rule", f"{P}-reconciler-schedule"),
            ("function", f"{P}-reconciler"),
            ("service", f"{P}-router"),
            ("taskdef", f"arn:aws:ecs:x:task-definition/{P}-router:1"),
            ("taskdef", f"arn:aws:ecs:x:task-definition/{P}-router:2"),
            ("cluster", f"{P}-cluster"),
            ("alb", f"arn:alb/{P}-alb"),
            ("tg", f"arn:tg/{P}-router-tg"),
            ("table", f"{P}-session-pool"),
            ("fs", "fs-1"),
            ("ap", "ap-1"),
            ("mt", "mt-1"),
            ("mt", "mt-2"),
            ("logs", f"/ecs/{P}-router"),
            ("logs", f"/aws/lambda/{P}-reconciler"),
            ("logs", RUNTIME_LOGS),
            ("image", f"launchpad-agents:{P}-runtime-v1"),
            ("image", f"launchpad-agents:{P}-router-v1"),
        ]:
            self.add(kind, rid, **tag)
        self.add("runtime", RID, role=f"arn:aws:iam::{ACCOUNT}:role/{P}-runtime-role")
        self.add(
            "bucket",
            BUCKET,
            versions=[
                {
                    "Key": f"users/u{i // 3}/文件 {i // 3}.txt",
                    "VersionId": f"v{i}",
                    "marker": i % 3 == 2,
                }
                for i in range(versions)
            ],
        )
        self.add("nat", "nat-1", **tag, **vpc, **{"tag:Name": f"{P}-nat"})
        self.add("eip", "eipalloc-1", **tag, **{"tag:Name": f"{P}-nat-eip"})
        self.add("rtb", "rtb-1", **tag, **vpc, **{"tag:Name": f"{P}-private-rtb"})
        for n in (1, 2):
            self.add(
                "subnet",
                f"subnet-{n}",
                **tag,
                **vpc,
                **{
                    "tag:Name": f"{P}-private-{n}",
                    "cidr-block": f"172.31.{63 + n}.0/24",
                },
            )
        for name in ("task", "alb", "runtime", "s3files-mt"):
            self.add(
                "sg", f"sg-{name}", **tag, **vpc, **{"group-name": f"{P}-{name}-sg"}
            )
        for role in ROLES:
            self.add(
                "role",
                f"{P}-{role}",
                Description=f"shared-runtime session pool demo ({P})",
                inline=["A", "B"],
                attached=["arn:aws:iam::aws:policy/x"],
            )
        for n, (sg, subnet, owner) in enumerate(
            [
                ("sg-task", "", ("service", f"{P}-router")),
                ("sg-alb", "", ("alb", f"arn:alb/{P}-alb")),
                ("sg-runtime", "subnet-1", ("runtime", RID)),
                ("sg-s3files-mt", "subnet-2", ("mt", "mt-1")),
            ]
        ):
            self.add("eni", f"eni-{n}", owner=owner, subnet=subnet, **{"group-id": sg})

    # ---- state over time
    def alive(self, kind, rid):
        r = self.res.get((kind, rid))
        if r and kind == "eni" and r["owner"] in self.res:
            return (
                r if self.now < self.res[r["owner"]]["gone_at"] + self.eni_lag else None
            )
        return r if r and self.now < r["gone_at"] else None

    def rows(self, kind):
        return [r for (k, i), r in self.res.items() if k == kind and self.alive(k, i)]

    def left(self):
        return sorted(
            f"{k} {i}"
            for (k, i) in self.res
            if self.alive(k, i) and (k, i) not in self.others
        )

    # ---- the API
    def need(self, kind, rid, code):
        if not self.alive(kind, rid):
            raise AwsError(code)
        return self.res[kind, rid]

    def handle(self, op, opt):
        if op in EC2:
            return self.describe_ec2(op, opt)
        if op in DELETE:
            kind, option, missing = DELETE[op]
            return self.delete(kind, opt[option], missing)
        return getattr(self, "do_" + op.replace(" ", "_").replace("-", "_"))(opt)

    def describe_ec2(self, op, opt):
        kind, field, key = EC2[op]
        rows = self.rows(kind)
        filters = opt.get("--filters", opt.get("--filter", []))
        for f in [filters] if isinstance(filters, str) else filters:
            name, values = f.removeprefix("Name=").split(",Values=")
            if name != "state":
                rows = [r for r in rows if r.get(name) in values.split(",")]
        return {
            field: [
                {
                    key: r["id"],
                    "State": "available",
                    "Tags": [
                        {"Key": k[4:], "Value": v}
                        for k, v in r.items()
                        if k.startswith("tag:")
                    ],
                }
                for r in rows
            ]
        }

    def delete(self, kind, rid, missing):
        r = self.need(kind, rid, missing)
        enis = self.rows("eni")
        blocked = {
            "sg": any(e["group-id"] == rid for e in enis)
            or (rid == "sg-alb" and self.alive("sg", "sg-task"))
            or (rid == "sg-runtime" and self.alive("sg", "sg-s3files-mt")),
            "subnet": any(e["subnet"] == rid for e in enis),
            "rtb": any(s["id"] != "subnet-other" for s in self.rows("subnet")),
            "cluster": bool(self.rows("service")),
            "tg": bool(self.rows("alb")),
            "fs": bool(self.rows("ap") or self.rows("mt")),
            "role": bool(r.get("inline") or r.get("attached")),
            "rule": bool(r.get("tag:project") and not r.get("no_target")),
            "bucket": bool(r.get("versions")),
        }.get(kind)
        if blocked:
            raise AwsError(
                "BucketNotEmpty" if kind == "bucket" else "DependencyViolation"
            )
        if (
            kind == "eip"
            and self.now < self.res["nat", "nat-1"]["gone_at"] + self.eip_lag
        ):
            raise AwsError(
                "AuthFailure",
                "You do not have permission to access the specified resource.",
            )
        if r["gone_at"] == NEVER:
            r["gone_at"] = self.now + self.delay.get(kind, 0)
        return {}

    def do_sts_get_caller_identity(self, _):
        return {"Account": self.account}

    def do_events_describe_rule(self, opt):
        return {"Name": self.need("rule", opt["--name"], RNF)["id"]}

    def do_events_remove_targets(self, opt):
        self.need("rule", opt["--rule"], RNF)["no_target"] = True
        return {"FailedEntryCount": 0, "FailedEntries": []}

    def do_lambda_get_function(self, opt):
        return {
            "Configuration": {
                "FunctionName": self.need("function", opt["--function-name"], RNF)["id"]
            },
            "Tags": {"project": P},
        }

    def do_ecs_describe_services(self, opt):
        self.need("cluster", opt["--cluster"], "ClusterNotFoundException")
        status = (
            "DRAINING"
            if self.res["service", f"{P}-router"]["gone_at"] != NEVER
            else "ACTIVE"
        )
        return {
            "services": [
                {
                    "serviceName": r["id"],
                    "status": status,
                    "tags": [{"key": "project", "value": P}],
                }
                for r in self.rows("service")
            ]
        }

    def do_ecs_update_service(self, _):
        return {}

    def do_ecs_wait_services_inactive(self, _):
        self.now += 120

    def do_ecs_describe_clusters(self, _):
        return {
            "clusters": [
                {
                    "clusterName": r["id"],
                    "status": "ACTIVE",
                    "tags": [{"key": "project", "value": P}],
                }
                for r in self.rows("cluster")
            ]
        }

    def do_ecs_list_task_definitions(self, _):
        return {"taskDefinitionArns": [r["id"] for r in self.rows("taskdef")]}

    def do_elbv2_describe_load_balancers(self, opt):
        r = self.need("alb", "arn:alb/" + opt["--names"], "LoadBalancerNotFound")
        return {
            "LoadBalancers": [
                {"LoadBalancerArn": r["id"], "LoadBalancerName": opt["--names"]}
            ]
        }

    def do_elbv2_describe_tags(self, opt):
        return {
            "TagDescriptions": [
                {
                    "ResourceArn": opt["--resource-arns"],
                    "Tags": [{"Key": "project", "Value": P}],
                }
            ]
        }

    def do_elbv2_describe_listeners(self, _):
        return {"Listeners": []}

    def do_elbv2_wait_load_balancers_deleted(self, _):
        self.now += 60

    def do_elbv2_describe_target_groups(self, opt):
        r = self.need("tg", "arn:tg/" + opt["--names"], "TargetGroupNotFound")
        return {
            "TargetGroups": [
                {"TargetGroupArn": r["id"], "TargetGroupName": opt["--names"]}
            ]
        }

    def do_bedrock_agentcore_control_list_agent_runtimes(self, _):
        return {
            "agentRuntimes": [
                {"agentRuntimeId": r["id"], "agentRuntimeName": f"{P}_runtime"}
                for r in self.rows("runtime")
            ]
        }

    def do_bedrock_agentcore_control_get_agent_runtime(self, opt):
        r = self.need("runtime", opt["--agent-runtime-id"], RNF)
        return {"agentRuntimeId": r["id"], "roleArn": r["role"]}

    def do_dynamodb_describe_table(self, opt):
        return {
            "Table": {"TableName": self.need("table", opt["--table-name"], RNF)["id"]}
        }

    def do_s3files_list_file_systems(self, _):
        return {
            "fileSystems": [
                {"fileSystemId": r["id"], "bucket": f"arn:aws:s3:::{BUCKET}"}
                for r in self.rows("fs")
            ]
        }

    def do_s3files_get_file_system(self, opt):
        return {
            "fileSystemId": self.need("fs", opt["--file-system-id"], RNF)["id"],
            "tags": [{"key": "project", "value": P}],
        }

    def do_s3files_list_access_points(self, opt):
        self.need("fs", opt["--file-system-id"], RNF)
        return {
            "accessPoints": [
                {"accessPointId": r["id"], "fileSystemId": "fs-1"}
                for r in self.rows("ap")
            ]
        }

    def do_s3files_list_mount_targets(self, opt):
        self.need("fs", opt["--file-system-id"], RNF)
        return {
            "mountTargets": [
                {"mountTargetId": r["id"], "fileSystemId": "fs-1"}
                for r in self.rows("mt")
            ]
        }

    def do_s3api_list_object_versions(self, opt):
        r = self.need("bucket", opt["--bucket"], "NoSuchBucket")
        page = r["versions"][: min(int(opt.get("--max-keys", 1000)), 1000)]
        body = {"Name": r["id"], "IsTruncated": len(page) < len(r["versions"])}
        for field, marker in (("Versions", False), ("DeleteMarkers", True)):
            if rows := [
                {"Key": v["Key"], "VersionId": v["VersionId"]}
                for v in page
                if v["marker"] is marker
            ]:
                body[field] = rows
        return body

    def do_s3api_delete_objects(self, opt):
        batch = json.loads(
            Path(opt["--delete"].removeprefix("file://")).read_text(encoding="utf-8")
        )["Objects"]
        assert 0 < len(batch) <= 1000, "S3 accepts 1 to 1000 objects"
        r = self.need("bucket", opt["--bucket"], "NoSuchBucket")
        ids = {(o["Key"], o["VersionId"]) for o in batch}
        keep = r["versions"][: self.locked]
        r["versions"] = keep + [
            v
            for v in r["versions"][self.locked :]
            if (v["Key"], v["VersionId"]) not in ids
        ]
        return (
            {"Errors": [{"Code": "AccessDenied", "Key": v["Key"]} for v in keep]}
            if keep
            else {}
        )

    def do_s3_rb(
        self, opt
    ):  # what `aws s3 rb --force` does: current objects get a delete marker, old versions stay
        name = next(w for w in opt["_"] if w.startswith("s3://"))[5:]
        return self.delete("bucket", name, "NoSuchBucket")

    def do_ec2_wait_nat_gateway_deleted(self, opt):
        for _ in range(40):
            if not self.alive("nat", opt["--nat-gateway-ids"]):
                return None
            self.now += 15
        raise AwsError("Waiter", "Max attempts exceeded")

    def do_ec2_revoke_security_group_ingress(self, _):
        return {}

    def do_iam_get_role(self, opt):
        r = self.need("role", opt["--role-name"], "NoSuchEntity")
        return {"Role": {"RoleName": r["id"], "Description": r["Description"]}}

    def do_iam_list_role_policies(self, opt):
        return {"PolicyNames": self.res["role", opt["--role-name"]]["inline"]}

    def do_iam_list_attached_role_policies(self, opt):
        return {
            "AttachedPolicies": [
                {"PolicyArn": a}
                for a in self.res["role", opt["--role-name"]]["attached"]
            ]
        }

    def do_iam_delete_role_policy(self, opt):
        self.res["role", opt["--role-name"]]["inline"].remove(opt["--policy-name"])

    def do_iam_detach_role_policy(self, opt):
        self.res["role", opt["--role-name"]]["attached"].remove(opt["--policy-arn"])

    def do_logs_describe_log_groups(self, opt):
        return {
            "logGroups": [
                {"logGroupName": r["id"]}
                for r in self.rows("logs")
                if r["id"].startswith(opt["--log-group-name-prefix"])
            ]
        }

    def do_ecr_describe_images(self, opt):
        self.need(
            "image",
            f"{opt['--repository-name']}:{opt['--image-ids'].removeprefix('imageTag=')}",
            "ImageNotFoundException",
        )
        return {
            "imageDetails": [
                {"imageDigest": "sha256:x", "repositoryName": opt["--repository-name"]}
            ]
        }

    def do_ecr_batch_delete_image(self, opt):
        tags = (
            opt["--image-ids"]
            if isinstance(opt["--image-ids"], list)
            else [opt["--image-ids"]]
        )
        for tag in tags:
            self.res[
                "image", f"{opt['--repository-name']}:{tag.removeprefix('imageTag=')}"
            ]["gone_at"] = self.now
        return {"failures": []}


KEPT = [
    f"bucket {BUCKET}",
    f"image launchpad-agents:{P}-router-v1",
    f"image launchpad-agents:{P}-runtime-v1",
]


class DestroyTest(unittest.TestCase):
    def run_destroy(self, aws, pool=POOL, **env):
        with tempfile.TemporaryDirectory() as tmp:
            infra = Path(tmp, "infra")
            infra.mkdir()
            shutil.copy(SCRIPT, infra / "destroy.sh")
            shutil.copy(ROOT / "infra" / "env.sh", infra / "env.sh")
            config = Path(tmp, "pool.json")
            if pool:
                config.write_text(json.dumps(pool))
            aws.calls.clear()
            code, out = aws.run(
                infra / "destroy.sh",
                env={"CLIENT_CIDR": "10.0.0.1/32", "POLL": "30", **env},
            )
            self.pool_left = config.exists()
        self.assertEqual(aws.problems, [], out)
        self.assertEqual(
            {k for k in aws.others if not aws.alive(*k)},
            set(),
            "deleted someone else's resource",
        )
        return code, out

    def assert_left(self, aws, result, expected, code=0):
        self.assertEqual(aws.left(), sorted(expected), result[1])
        self.assertEqual(result[0], code, result[1])

    def test_normal_delete_and_repeat(self):
        aws = Account()
        self.assert_left(aws, self.run_destroy(aws), KEPT)
        self.assertFalse(self.pool_left)
        self.assertEqual(
            len(aws.res["bucket", BUCKET]["versions"]), 5
        )  # user data is kept by default
        self.assert_left(aws, self.run_destroy(aws, pool=None), KEPT)
        self.assertEqual(aws.deletes(), [])

    def test_nothing_was_deployed(self):
        aws = Account(deployed=False)
        self.assert_left(
            aws,
            self.run_destroy(aws, pool=None, DELETE_BUCKET="1", DELETE_ECR_IMAGES="1"),
            [],
        )
        self.assertEqual(aws.deletes(), [])

    def test_delete_bucket_with_many_versions(self):
        aws = Account(versions=2500)
        self.assert_left(
            aws, self.run_destroy(aws, DELETE_BUCKET="1", DELETE_ECR_IMAGES="1"), []
        )
        self.assertEqual(sum("delete-objects" in c for c in aws.calls), 3)

    def test_bucket_versions_that_cannot_be_deleted(self):
        aws = Account()
        aws.locked = 2
        code, out = self.run_destroy(aws, DELETE_BUCKET="1")
        self.assert_left(aws, (code, out), KEPT, 1)
        self.assertRegex(out, r"LEFT +bucket .*delete failed: .*AccessDenied")
        self.assertNotIn(f"deleted bucket {BUCKET}", out)
        self.assertTrue(self.pool_left)

    def test_log_groups_after_the_runtime_is_gone(self):
        for name, pool, env in [
            ("pool.json", POOL, {}),
            ("RUNTIME_ID", None, {"RUNTIME_ID": RID}),
        ]:
            with self.subTest(name):
                aws = Account(deployed=False)
                aws.add("logs", RUNTIME_LOGS)
                self.assert_left(aws, self.run_destroy(aws, pool=pool, **env), [])

    def test_log_group_of_an_unknown_runtime_is_only_reported(self):
        aws = Account(deployed=False)
        aws.add("logs", RUNTIME_LOGS)
        code, out = self.run_destroy(aws, pool=None)
        self.assert_left(aws, (code, out), [f"logs {RUNTIME_LOGS}"], 1)
        self.assertIn("RUNTIME_ID=", out)

    def test_slow_nat_gateway(self):
        aws = Account()
        aws.delay["nat"], aws.eip_lag = 800, 300  # longer than `aws ec2 wait` allows
        self.assert_left(aws, self.run_destroy(aws), KEPT)

    def test_nat_gateway_never_deleted(self):
        aws = Account()
        aws.delay["nat"] = NEVER
        code, out = self.run_destroy(aws)
        self.assert_left(aws, (code, out), [*KEPT, "nat nat-1", "eip eipalloc-1"], 1)
        self.assertRegex(out, r"LEFT +elastic-ip \(eipalloc-1\)")

    def test_slow_network_interfaces(self):
        aws = Account()
        aws.eni_lag = 1500
        self.assert_left(aws, self.run_destroy(aws), KEPT)

    def test_network_interfaces_never_released(self):
        aws = Account()
        aws.eni_lag = NEVER
        code, out = self.run_destroy(aws)
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"LEFT +security-group-runtime \(sg-runtime\)")
        self.assertRegex(out, r"LEFT +network-interfaces \(eni-0 ")
        self.assertLess(aws.now, 2 * 3600)
        aws.eni_lag = 0
        self.assert_left(aws, self.run_destroy(aws), KEPT)

    def test_permission_denied(self):
        aws = Account()
        aws.fail("dynamodb delete-table", "AccessDeniedException")
        aws.fail("iam delete-role .*s3files", "AccessDenied")
        code, out = self.run_destroy(aws)
        self.assert_left(
            aws,
            (code, out),
            [*KEPT, f"table {P}-session-pool", f"role {P}-s3files-role"],
            1,
        )
        self.assertRegex(out, r"LEFT +table .*AccessDeniedException")
        self.assertTrue(self.pool_left)

    def test_query_error_is_not_gone(self):
        aws = Account()
        aws.fail("s3files list-file-systems", "InternalServerException")
        aws.fail("logs describe-log-groups", "AccessDeniedException")
        code, out = self.run_destroy(aws, DELETE_BUCKET="1")
        self.assertEqual(code, 1, out)
        self.assertRegex(
            out, r"UNKNOWN +file-system: query failed: .*InternalServerException"
        )
        self.assertRegex(
            out, r"UNKNOWN +logs-lambda: query failed: .*AccessDeniedException"
        )
        self.assertIn(
            f"bucket {BUCKET}", aws.left()
        )  # the file system may still write to it
        self.assertIn(f"role {P}-s3files-role", aws.left())

    def test_short_query_error_is_retried(self):
        aws = Account()
        aws.fail("iam get-role", "Throttling", 2)
        aws.fail("s3files list-file-systems", "ThrottlingException", 2)
        self.assert_left(aws, self.run_destroy(aws), KEPT)

    def test_same_name_without_our_tag_is_not_touched(self):
        aws = Account()
        del aws.res["sg", "sg-runtime"]["tag:project"]
        aws.res["role", f"{P}-ecs-exec-role"]["Description"] = "someone else's"
        code, out = self.run_destroy(aws)
        self.assert_left(
            aws, (code, out), [*KEPT, "sg sg-runtime", f"role {P}-ecs-exec-role"], 1
        )

    def test_refuses_to_start(self):
        for name, pool, env in [
            ("other prefix", {**POOL, "prefix": "other"}, {}),
            ("other account", {**POOL, "accountId": "444455556666"}, {}),
            ("credentials", POOL, {"ACCOUNT_ID": "444455556666"}),
        ]:
            with self.subTest(name):
                aws = Account()
                code, out = self.run_destroy(aws, pool, **env)
                self.assertEqual(code, 2, out)
                self.assertEqual(aws.deletes(), [])


def load_tests(loader, _tests, _pattern):
    return ParallelSuite(loader.loadTestsFromTestCase(DestroyTest))


if __name__ == "__main__":
    unittest.main()
