"""deploy / cleanup / admin / web 共用：AWS 会话和部署状态文件。"""
import json
import pathlib
import re
import secrets
import time

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_PREFIX = "mcp-cred-proxy"
TAG = "mcp-credential-proxy-demo"


def add_args(parser):
    parser.add_argument("--prefix", default=DEFAULT_PREFIX, help="资源名前缀，同一账号可用不同前缀部署多套")
    parser.add_argument("--region", default="us-west-2")
    parser.add_argument("--profile", default=None, help="AWS profile，默认用当前环境的凭证")


class Deployment:
    """状态文件记录每个已建资源；cleanup 只删这里记录过的。文件含账号信息，已被 .gitignore 忽略。"""

    def __init__(self, args):
        if not re.fullmatch(r"[a-z][a-z0-9-]{2,24}", args.prefix):
            raise SystemExit("前缀只能用小写字母、数字和短横线，3–25 个字符")
        self.prefix, self.region = args.prefix, args.region
        self.path = HERE / f".deployment-{args.prefix}.json"
        self.session = boto3.Session(region_name=args.region, profile_name=args.profile)
        self._clients = {}
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {"region": args.region, "resources": [], "out": {}}
        self.data.setdefault("id", secrets.token_hex(8))   # 写进资源标签，用来认出“确实是这份状态文件建的”
        self.fresh = set()                                  # 本次运行新建的资源
        if self.data["region"] != args.region:
            raise SystemExit(f"{self.path.name} 属于区域 {self.data['region']}，请加 --region {self.data['region']}")

    def client(self, name):
        if name not in self._clients:
            self._clients[name] = self.session.client(name, config=Config(retries={"mode": "adaptive", "max_attempts": 8}))
        return self._clients[name]

    @property
    def account(self):
        if not hasattr(self, "_account"):
            self._account = self.client("sts").get_caller_identity()["Account"]
            if self.data.setdefault("account", self._account) != self._account:
                raise SystemExit("当前 AWS 凭证与状态文件不是同一个账号，已停止")
        return self._account

    @property
    def out(self):
        return self.data["out"]

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.touch(mode=0o600)
        tmp.write_text(json.dumps(self.data, indent=1, ensure_ascii=False))
        tmp.replace(self.path)

    @property
    def tags(self):
        return {"project": TAG, "deployment": self.data["id"]}

    def find(self, kind, name):
        """返回已确认建好的资源记录。"""
        return next((r for r in self.data["resources"] if r["kind"] == kind and r["name"] == name and not r.get("pending")), None)

    def ensure(self, kind, name, create, **known):
        """没建过就建。先记下“创建中”再动手，所以任何时候中断，重跑和清理都能找回这个资源。

        create 只做“创建”这一步；附加设置放在 ensure 之后每次执行。
        """
        record = next((r for r in self.data["resources"] if r["kind"] == kind and r["name"] == name), None)
        if record and not record.get("pending"):
            return record
        found = locate(self, record) if record else None
        if record is None:
            record = {"kind": kind, "name": name, "pending": True, **known}
            self.data["resources"].append(record)
            self.save()
        if found is None:
            try:
                found = create() or {}
                self.fresh.add((kind, name))
            except ClientError:
                # 可能是超时后自动重试撞上了自己刚建的资源；不是自己的就撤销记录，避免以后误删别人的。
                found = locate(self, record)
                if found is None:
                    self.data["resources"].remove(record)
                    self.save()
                    raise
        record.update(found)
        del record["pending"]
        self.save()
        print(f"  + {kind} {name}")
        return record


GONE = {"ResourceNotFoundException", "NotFoundException", "NoSuchEntity", "NoSuchBucket", "NoSuchTagSet", "NotFound", "404"}


def locate(d, record):
    """按名字找“创建中”的资源，只认带有本部署标签的；找不到或不是自己的都返回 None。"""
    kind, name, c = record["kind"], record["name"], d.client
    ctl = c("bedrock-agentcore-control")
    mine = lambda tags: tags.get("deployment") == d.data["id"]
    pairs = lambda items, k="Key", v="Value": {t[k]: t[v] for t in items}

    def pages(client, op, key, **kw):
        return [x for p in client.get_paginator(op).paginate(**kw) for x in p[key]]
    try:
        if kind == "table":
            table = c("dynamodb").describe_table(TableName=name)["Table"]
            if table["TableStatus"] == "CREATING":      # 建好之前读不到标签
                c("dynamodb").get_waiter("table_exists").wait(TableName=name, WaiterConfig={"Delay": 2})
            return {} if mine(pairs(c("dynamodb").list_tags_of_resource(ResourceArn=table["TableArn"])["Tags"])) else None
        if kind == "log_group":
            groups = [g for g in pages(c("logs"), "describe_log_groups", "logGroups", logGroupNamePrefix=name) if g["logGroupName"] == name]
            return {} if groups and mine(c("logs").list_tags_for_resource(resourceArn=groups[0]["arn"].removesuffix(":*"))["tags"]) else None
        if kind == "role":
            role = c("iam").get_role(RoleName=name)["Role"]
            return {"arn": role["Arn"]} if mine(pairs(role.get("Tags", []))) else None
        if kind == "bucket":
            return {} if mine(pairs(c("s3").get_bucket_tagging(Bucket=name)["TagSet"])) else None
        if kind == "lambda":
            fn = c("lambda").get_function(FunctionName=name)
            return {"arn": fn["Configuration"]["FunctionArn"]} if mine(fn.get("Tags", {})) else None
        if kind == "function_url":     # 附属于自己的 Lambda
            return {"url": c("lambda").get_function_url_config(FunctionName=name)["FunctionUrl"]} if d.find("lambda", name) else None
        if kind == "kms_key":
            for k in pages(c("kms"), "list_keys", "Keys"):
                try:
                    if mine(pairs(c("kms").list_resource_tags(KeyId=k["KeyId"])["Tags"], "TagKey", "TagValue")):
                        return {"arn": k["KeyArn"]}
                except ClientError as e:      # AWS 托管密钥或没有权限的密钥
                    if e.response["Error"]["Code"] not in GONE | {"AccessDeniedException"}:
                        raise
            return None
        if kind == "user_pool":
            for p in pages(c("cognito-idp"), "list_user_pools", "UserPools", MaxResults=60):
                if p["Name"] == name and mine(c("cognito-idp").describe_user_pool(UserPoolId=p["Id"])["UserPool"].get("UserPoolTags", {})):
                    return {"id": p["Id"]}
            return None
        if kind == "http_api":
            return next(({"id": a["ApiId"], "url": a["ApiEndpoint"]} for a in pages(c("apigatewayv2"), "get_apis", "Items") if mine(a.get("Tags", {}))), None)
        if kind == "gateway":
            for g in pages(ctl, "list_gateways", "items"):
                if g["name"] == name:
                    full = ctl.get_gateway(gatewayIdentifier=g["gatewayId"])
                    return {"id": full["gatewayId"], "url": full["gatewayUrl"]} if mine(ctl.list_tags_for_resource(resourceArn=full["gatewayArn"])["tags"]) else None
            return None
        if kind == "gateway_target":   # 附属于自己的 Gateway
            return next(({"id": t["targetId"]} for t in pages(ctl, "list_gateway_targets", "items", gatewayIdentifier=record["gateway"]) if t["name"] == name), None)
        if kind == "runtime":
            for r in pages(ctl, "list_agent_runtimes", "agentRuntimes"):
                if r["agentRuntimeName"] == name:
                    return {"id": r["agentRuntimeId"], "arn": r["agentRuntimeArn"]} if mine(ctl.list_tags_for_resource(resourceArn=r["agentRuntimeArn"])["tags"]) else None
            return None
    except ClientError as e:
        if e.response["Error"]["Code"] in GONE:
            return None
        raise
    raise SystemExit(f"不认识的资源类型：{kind}")


def require(args):
    d = Deployment(args)
    if "runtime_arn" not in d.out:
        raise SystemExit(f"还没有部署完成（{d.path.name}），请先运行 python deploy.py")
    return d


def retry(fn, codes, tries=20, delay=3):
    """等待 IAM 传播等最终一致性问题。"""
    for i in range(tries):
        try:
            return fn()
        except ClientError as e:
            if e.response["Error"]["Code"] not in codes or i == tries - 1:
                raise
            time.sleep(delay)


def wait(get, pending=("CREATING", "UPDATING", "SYNCHRONIZING"), tries=150, settle=False):
    """等到 READY。settle=True 时只等“不再变化”，用在更新之前：上次失败的资源也允许更新。"""
    for _ in range(tries):
        r = get()
        if r["status"] == "READY":
            return r
        if r["status"] not in pending:
            if settle:
                return r
            raise SystemExit(f"状态异常：{r['status']} {r.get('statusReasons') or r.get('failureReason') or ''}")
        time.sleep(2)
    raise SystemExit("等待超时")
