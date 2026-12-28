"""deploy / cleanup / admin / web 共用：AWS 会话和部署状态文件。"""
import json
import pathlib
import re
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

    def find(self, kind, name):
        return next((r for r in self.data["resources"] if r["kind"] == kind and r["name"] == name), None)

    def ensure(self, kind, name, create):
        """没建过就建，并立即落盘；返回资源记录。"""
        found = self.find(kind, name)
        if found:
            return found
        found = {"kind": kind, "name": name, **(create() or {})}
        self.data["resources"].append(found)
        self.save()
        print(f"  + {kind} {name}")
        return found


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


def wait(get, ok=("READY",), pending=("CREATING", "UPDATING", "SYNCHRONIZING"), tries=150):
    for _ in range(tries):
        r = get()
        if r["status"] in ok:
            return r
        if r["status"] not in pending:
            raise SystemExit(f"状态异常：{r['status']} {r.get('statusReasons') or r.get('failureReason') or ''}")
        time.sleep(2)
    raise SystemExit("等待超时")
