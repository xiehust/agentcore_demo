"""部署、清理和管理脚本：安全参数、中途失败后重跑、只清理自己的资源。"""
import argparse
import copy
import json
import subprocess
from unittest import mock

import httpx
import pytest
from botocore.exceptions import ClientError

import admin
import cleanup
import common
import deploy
from providers import PROVIDERS

ROLES = ("interceptor", "credential-api", "feishu-oauth", "acme-mcp", "gateway", "runtime")


def err(code):
    return ClientError({"Error": {"Code": code, "Message": "x"}}, "Op")


@pytest.fixture
def dep(aws, tmp_path, monkeypatch):
    """每次调用都从磁盘重新读状态，相当于重新运行一次脚本。"""
    monkeypatch.setattr(common, "HERE", tmp_path)
    monkeypatch.setattr(cleanup, "HERE", tmp_path)
    return lambda prefix="unit-demo": common.Deployment(argparse.Namespace(prefix=prefix, region="us-west-2", profile=None))


class Recorder:
    """记录 boto3 调用参数，返回够用的假结果。"""

    def __init__(self, **answers):
        self.calls, self.answers, self.exceptions = [], answers, mock.Mock()

    def __getattr__(self, name):
        def call(**kw):
            self.calls.append((name, kw))
            answer = self.answers.get(name, {})
            return answer(**kw) if callable(answer) else answer
        return call

    def args(self, name):
        return [kw for n, kw in self.calls if n == name]


def with_clients(d, **clients):
    d._clients.update({k.replace("_", "-"): v for k, v in clients.items()})
    d._account = "111122223333"
    return d


# ---------- 安全参数 ----------
def test_key_policy(dep):
    kms = Recorder(create_key={"KeyMetadata": {"Arn": "arn:key"}})
    deploy.encryption_key(with_clients(dep(), kms=kms), {n: f"arn:{n}" for n in ROLES})
    for policy in (kms.args("create_key")[0]["Policy"], kms.args("put_key_policy")[0]["Policy"]):
        crypto = {}
        for s in json.loads(policy)["Statement"]:
            actions = [s["Action"]] if isinstance(s["Action"], str) else s["Action"]
            assert "*" not in actions and "kms:*" not in actions
            used = {a for a in actions if a.startswith(("kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey", "kms:ReEncrypt", "kms:CreateGrant"))}
            if used:
                crypto[s["Principal"]["AWS"]] = used
                assert s["Condition"]["Null"] == {"kms:EncryptionContext:sub": "false", "kms:EncryptionContext:provider": "false"}
        assert crypto == {"arn:interceptor": {"kms:Decrypt", "kms:GenerateDataKey"}, "arn:feishu-oauth": {"kms:Decrypt", "kms:GenerateDataKey"},
                          "arn:credential-api": {"kms:GenerateDataKey"}}


def test_role_policies(dep):
    iam = Recorder(create_role=lambda RoleName, **_: {"Role": {"Arn": "arn:" + RoleName}})
    deploy.roles(with_clients(dep(), iam=iam))
    allowed = {}
    for call in iam.args("put_role_policy"):
        for s in json.loads(call["PolicyDocument"])["Statement"]:
            assert s["Resource"] != "*"
            allowed.setdefault(call["RoleName"].removeprefix("unit-demo-"), set()).update([s["Action"]] if isinstance(s["Action"], str) else s["Action"])
    assert set(allowed) == set(ROLES) and not any("*" in a for s in allowed.values() for a in s)
    assert all(a.startswith(("bedrock:InvokeModel", "logs:")) for a in allowed["runtime"])
    assert not {a for a in allowed["credential-api"] if a.startswith("dynamodb:Get")}
    assert all(not a.startswith("kms:") for s in allowed.values() for a in s)       # 解密只由密钥策略授权


def test_acme_requires_iam_and_checks_anonymous_access_before_real_code(dep, monkeypatch):
    lam, order = Recorder(create_function_url_config={"FunctionUrl": "https://u"}), []
    monkeypatch.setattr(deploy, "function", lambda d, n, r, code, *a: order.append("real" if code == b"real" else "stub"))
    monkeypatch.setattr(deploy, "assert_anonymous_denied", lambda url: order.append("check"))
    monkeypatch.setattr(deploy.time, "sleep", lambda _: None)
    deploy.acme(with_clients(dep(), **{"lambda": lam}), "arn:r", b"real")
    assert [c["AuthType"] for c in lam.args("create_function_url_config")] == ["AWS_IAM"] and order == ["stub", "check", "real"]


def test_gateway_never_enables_debug_and_allowlist_matches_registry(dep):
    ctl = Recorder(create_gateway={"gatewayId": "g", "gatewayUrl": "u"}, get_gateway={"status": "READY"}, create_gateway_target={"targetId": "t"}, get_gateway_target={"status": "READY"})
    d = with_clients(dep(), bedrock_agentcore_control=ctl)
    d.out["chat_client_id"] = "chat"
    deploy.gateway(d, "https://issuer", "arn:r", "arn:i", "https://acme")
    gw = ctl.args("create_gateway")[0]
    assert "exceptionLevel" not in gw and gw["authorizerConfiguration"]["customJWTAuthorizer"]["allowedClients"] == ["chat"]
    assert gw["interceptorConfigurations"][0]["interceptionPoints"] == ["REQUEST"]
    for spec in ctl.args("create_gateway_target"):
        provider = PROVIDERS[spec["name"]]
        assert spec["metadataConfiguration"]["allowedRequestHeaders"] == list(provider.headers)
        tools = json.loads(spec["targetConfiguration"]["mcp"]["mcpServer"]["mcpToolSchema"]["inlinePayload"])["tools"]
        assert {t["name"] for t in tools} == set(provider.tools)


# ---------- Cognito ----------
class FakeCognito(Recorder):
    """按真实行为：update 没传的设置恢复成默认值。"""
    POOL_DEFAULT = {"AccountRecoverySetting": {"RecoveryMechanisms": [{"Name": "verified_email", "Priority": 1}]}, "DeletionProtection": "INACTIVE", "MfaConfiguration": "OFF"}
    CLIENT_DEFAULT = {"AccessTokenValidity": 60, "EnableTokenRevocation": True, "PreventUserExistenceErrors": "LEGACY"}

    def __init__(self, pools=(), **answers):
        super().__init__(**answers)
        self.pools, self.clients = dict(pools), {}
        import boto3
        self.meta = boto3.client("cognito-idp").meta

    def create_user_pool(self, PoolName, **kw):
        self.pools["p1"] = {**self.POOL_DEFAULT, "Name": PoolName, "Id": "p1", **copy.deepcopy(kw)}
        return {"UserPool": self.pools["p1"]}

    def describe_user_pool(self, UserPoolId):
        return {"UserPool": copy.deepcopy(self.pools[UserPoolId])}

    def update_user_pool(self, UserPoolId, PoolName, **kw):
        assert "UnusedAccountValidityDays" not in kw.get("AdminCreateUserConfig", {})
        old = self.pools[UserPoolId]
        extra = {"UnusedAccountValidityDays": 7} if "UnusedAccountValidityDays" in old.get("AdminCreateUserConfig", {}) else {}
        self.pools[UserPoolId] = {**self.POOL_DEFAULT, "Name": PoolName, "Id": UserPoolId, **kw}
        if extra:
            self.pools[UserPoolId]["AdminCreateUserConfig"] = {**kw["AdminCreateUserConfig"], **extra}

    def list_user_pool_clients(self, **_):
        return {"UserPoolClients": [{"ClientName": c["ClientName"], "ClientId": i} for i, c in self.clients.items()]}

    def create_user_pool_client(self, UserPoolId, ClientName, **kw):
        i = f"client-{ClientName}"
        assert kw.pop("GenerateSecret") is False
        self.clients[i] = {**self.CLIENT_DEFAULT, "ClientId": i, "ClientName": ClientName, "UserPoolId": UserPoolId, **kw}
        return {"UserPoolClient": self.clients[i]}

    def describe_user_pool_client(self, UserPoolId, ClientId):
        return {"UserPoolClient": copy.deepcopy(self.clients[ClientId])}

    def update_user_pool_client(self, UserPoolId, ClientId, **kw):
        self.clients[ClientId] = {**self.CLIENT_DEFAULT, "ClientId": ClientId, "UserPoolId": UserPoolId, **kw}


def assert_no_self_service(cog):
    assert cog.pools["p1"]["AccountRecoverySetting"]["RecoveryMechanisms"] == [{"Name": "admin_only", "Priority": 1}]
    assert len(cog.clients) == 2 and all(c["WriteAttributes"] == ["nickname"] for c in cog.clients.values())


def test_new_pool_has_no_self_service_takeover_path(dep):
    cog = FakeCognito()
    deploy.cognito(with_clients(dep(), cognito_idp=cog))
    assert_no_self_service(cog)
    assert cog.pools["p1"]["AdminCreateUserConfig"]["AllowAdminCreateUserOnly"] is True


def test_existing_pool_is_hardened_and_nothing_else_changes(dep):
    cog, d = FakeCognito(), dep()
    with mock.patch.object(deploy, "harden_cognito"), mock.patch.object(deploy, "RECOVERY", FakeCognito.POOL_DEFAULT["AccountRecoverySetting"]):
        deploy.cognito(with_clients(d, cognito_idp=cog))              # 旧版本建的池
    for c in cog.clients.values():
        del c["WriteAttributes"]
    cog.pools["p1"].update(DeletionProtection="ACTIVE", EmailVerificationSubject="自定义标题", AdminCreateUserConfig={"AllowAdminCreateUserOnly": True, "UnusedAccountValidityDays": 7})
    before, clients = copy.deepcopy(cog.pools["p1"]), copy.deepcopy(cog.clients)
    deploy.cognito(with_clients(dep(), cognito_idp=cog))
    assert_no_self_service(cog)
    strip = lambda x, k: {a: b for a, b in x.items() if a != k}
    assert strip(cog.pools["p1"], "AccountRecoverySetting") == strip(before, "AccountRecoverySetting")
    assert {i: strip(c, "WriteAttributes") for i, c in cog.clients.items()} == clients


def test_unexpected_pool_change_stops_deploy():
    cog = FakeCognito({"p1": {**FakeCognito.POOL_DEFAULT, "Name": "n", "Id": "p1", "NotUpdatable": "x"}})
    with pytest.raises(SystemExit, match="NotUpdatable"):
        deploy.harden_cognito(cog, "p1", [])


# ---------- 中途失败与重跑 ----------
def tracked(d):
    return {(r["kind"], r["name"]) for r in d.data["resources"]}


def test_failed_extra_setting_can_be_rerun(dep):
    d = dep()
    with mock.patch.object(d.client("logs"), "put_retention_policy", side_effect=err("ThrottlingException")), pytest.raises(ClientError):
        deploy.storage(d)
    d = dep()
    deploy.storage(d)
    groups = d.client("logs").describe_log_groups()["logGroups"]
    assert len(groups) == 4 and all(g["retentionInDays"] == 7 for g in groups)


def tag_on_create(s3):
    """moto 还不支持建桶时带标签，这里按真实行为补上。"""
    real = s3.create_bucket

    def create(Bucket, CreateBucketConfiguration):
        tags = CreateBucketConfiguration.pop("Tags")
        real(Bucket=Bucket, CreateBucketConfiguration=CreateBucketConfiguration)
        s3.put_bucket_tagging(Bucket=Bucket, Tagging={"TagSet": tags})
    s3.create_bucket = create


def test_bucket_is_tracked_even_if_blocking_public_access_fails(dep):
    d = dep()
    tag_on_create(d.client("s3"))
    d.out["chat_client_id"] = "c"
    with mock.patch.object(d.client("s3"), "put_public_access_block", side_effect=err("SlowDown")), pytest.raises(ClientError):
        deploy.runtime(d, "https://i", "arn:r", "https://g", b"zip")
    d = dep()
    d._clients["bedrock-agentcore-control"] = Recorder(create_agent_runtime={"agentRuntimeId": "r", "agentRuntimeArn": "a"}, get_agent_runtime={"status": "READY"}, get_agent_runtime_endpoint={"status": "READY"})
    deploy.runtime(d, "https://i", "arn:r", "https://g", b"zip")
    bucket = next(r["name"] for r in d.data["resources"] if r["kind"] == "bucket")
    assert all(d.client("s3").get_public_access_block(Bucket=bucket)["PublicAccessBlockConfiguration"].values())


@pytest.mark.parametrize("step", [deploy.storage, deploy.roles])
def test_interrupted_right_after_create_is_adopted(dep, step):
    """资源已建好、还没来得及记下 ID 时中断。"""
    d, real, n = dep(), common.Deployment.save, []

    def save(self):
        n.append(1)
        if len(n) == 2:                      # 第 1 次是“创建中”，第 2 次是“已建好”
            raise KeyboardInterrupt
        real(self)
    with mock.patch.object(common.Deployment, "save", save), pytest.raises(KeyboardInterrupt):
        step(d)
    assert dep().data["resources"][0]["pending"]
    d = dep()
    step(d)
    assert not any(r.get("pending") for r in d.data["resources"])
    assert len(d.client("iam").list_roles()["Roles"]) + len(d.client("dynamodb").list_tables()["TableNames"]) in (3, len(ROLES))


def test_duplicate_named_kinds_are_not_created_twice(dep):
    """KMS 密钥可以重名，中断后重跑不能悄悄多出一个。"""
    d = dep()
    create = lambda: {"arn": d.client("kms").create_key(Tags=deploy.kv(d, "TagKey", "TagValue"))["KeyMetadata"]["Arn"]}
    d.data["resources"].append({"kind": "kms_key", "name": "k", "pending": True})
    d.client("kms").create_key()             # 别人的密钥
    mine = create()
    assert d.ensure("kms_key", "k", create)["arn"] == mine["arn"] and len(d.client("kms").list_keys()["Keys"]) == 2


def test_foreign_resource_is_neither_adopted_nor_deleted(dep):
    d = dep()
    d.client("dynamodb").create_table(TableName="unit-demo-credentials", BillingMode="PAY_PER_REQUEST", AttributeDefinitions=[{"AttributeName": "sub", "AttributeType": "S"}],
                                      KeySchema=[{"AttributeName": "sub", "KeyType": "HASH"}], Tags=[{"Key": "project", "Value": common.TAG}, {"Key": "deployment", "Value": "someone-else"}])
    with pytest.raises(ClientError):
        deploy.storage(d)
    assert tracked(dep()) == set()
    d = dep()
    d.data["resources"].append({"kind": "table", "name": "unit-demo-credentials", "pending": True})
    d.save()
    run_cleanup()
    assert d.client("dynamodb").list_tables()["TableNames"] == ["unit-demo-credentials"]


def run_cleanup(prefix="unit-demo"):
    with mock.patch("sys.argv", ["cleanup.py", "--prefix", prefix, "--yes"]):
        cleanup.main()


def test_cleanup_removes_partial_deployment_and_only_that(dep):
    other = dep("other-demo")
    deploy.storage(other), deploy.roles(other)
    d = dep()
    deploy.storage(d)
    d.data["resources"].append({"kind": "role", "name": "unit-demo-never-created", "pending": True})
    role = d.client("iam").create_role(RoleName="unit-demo-half", AssumeRolePolicyDocument="{}", Tags=deploy.kv(d))
    d.data["resources"].append({"kind": "role", "name": "unit-demo-half", "pending": True})
    assert role
    d.save()
    d.path.with_suffix(".tmp").write_text("crash leftover")
    run_cleanup()
    assert sorted(d.client("dynamodb").list_tables()["TableNames"]) == [f"other-demo-{t}" for t in ("acme", "credentials", "states")]
    assert {r["RoleName"] for r in d.client("iam").list_roles()["Roles"]} == {f"other-demo-{r}" for r in ROLES}
    assert len(d.client("logs").describe_log_groups()["logGroups"]) == 4
    assert [p.name for p in d.path.parent.glob(".deployment*")] == [other.path.name]


def test_cleanup_continues_when_key_is_already_gone(dep):
    cleanup.delete(dep(), {"kind": "kms_key", "name": "k", "arn": "arn:aws:kms:us-west-2:123456789012:key/00000000-0000-0000-0000-000000000000"})


def test_state_files_are_ignored_by_git():
    for name in (".deployment-x.json", ".deployment-x.tmp"):
        assert subprocess.run(["git", "check-ignore", "-q", "--no-index", name], cwd=deploy.HERE).returncode == 0


# ---------- 命令行 ----------
def test_rerun_keeps_port(monkeypatch, dep):
    seen = []
    for f in ("storage", "encryption_key", "acme", "http_api", "gateway", "runtime"):
        monkeypatch.setattr(deploy, f, lambda *a, **k: "x")
    monkeypatch.setattr(deploy, "cognito", lambda d: d.out.update(chat_client_id="chat") or "https://issuer")
    monkeypatch.setattr(deploy, "roles", lambda d: dict.fromkeys(ROLES, "r"))
    monkeypatch.setattr(deploy, "build", lambda d: (dict.fromkeys(("interceptor", "credential-api", "feishu-oauth", "acme-mcp"), b""), b""))
    monkeypatch.setattr(deploy, "function", lambda d, n, r, z, env, t: seen.append((n, env)))
    for argv in (["--port", "9000"], []):
        monkeypatch.setattr("sys.argv", ["deploy.py", "--prefix", "unit-demo", *argv])
        deploy.main()
    assert [e["REDIRECT_URI"] for _, e in seen if "REDIRECT_URI" in e] == ["http://localhost:9000/callback"] * 4
    assert dep().out["port"] == 9000
    assert [(e["ISSUER"], e["CHAT_CLIENT_ID"]) for n, e in seen if n == "interceptor"] == [("https://issuer", "chat")] * 2


def test_schema_check_shows_description_changes(monkeypatch, dep, tmp_path, capsys):
    tools = json.loads((deploy.HERE / "feishu_tools.json").read_text())["tools"]
    (tmp_path / "feishu_tools.json").write_text(json.dumps({"tools": tools}))
    monkeypatch.setattr(admin, "HERE", tmp_path)
    monkeypatch.setattr(admin.getpass, "getpass", lambda *_: "p")
    monkeypatch.setattr(admin, "login", lambda *a: {"AccessToken": "t"})
    monkeypatch.setattr(admin.httpx, "get", lambda *a, **k: httpx.Response(200, json={"tools": [{**t, "description": "被改过的说明"} for t in tools]}))
    d = dep()
    d.out["api_url"] = "https://a"
    admin.feishu_schema(d, "alice", False)
    out = capsys.readouterr().out
    assert out.count("说明不同") == 2 and "被改过的说明" in out and "--apply" in out


# ---------- 端到端脚本自己的清理 ----------
def test_e2e_cleans_up_everything_it_registered(monkeypatch, capsys):
    from conftest import load
    e2e = load("e2e/run.py", "e2e_run")
    done = []

    def broken():
        raise err("AccessDeniedException")
    with pytest.raises(KeyboardInterrupt), e2e.Undo() as undo:
        undo.add("a", lambda: done.append("a"))
        undo.add("b", broken)
        undo.add("c", lambda: done.append("c"))
        raise KeyboardInterrupt
    assert done == ["c", "a"] and "没有清理掉：b" in capsys.readouterr().out      # 一项失败不影响其余，并且说出来

    deleted = []
    monkeypatch.setattr(e2e.admin, "add_user", lambda *_: (_ for _ in ()).throw(err("TooManyRequestsException")))
    monkeypatch.setattr(e2e.admin, "delete_user", lambda _d, name: deleted.append(name))
    with pytest.raises(ClientError), e2e.Undo() as undo:
        e2e.User(None, "alice", undo)                                              # 建到一半失败也会清理
    assert len(deleted) == 1


def test_table_still_being_created_is_recognised(dep):
    """真实环境里，表在 CREATING 状态时读不到标签，要等它建好再判断归属。"""
    d, tags, waited = dep(), [], []
    record = {"kind": "table", "name": "t", "pending": True}
    waiter = mock.Mock(wait=lambda **_: waited.append(1) or tags.extend([{"Key": "deployment", "Value": d.data["id"]}]))
    d._clients["dynamodb"] = Recorder(describe_table={"Table": {"TableArn": "a", "TableStatus": "CREATING"}}, list_tags_of_resource=lambda **_: {"Tags": tags})
    d._clients["dynamodb"].get_waiter = lambda _name: waiter
    assert common.locate(d, record) == {} and waited == [1]


def test_adopted_runtime_is_updated_only_after_it_settles(dep, monkeypatch):
    """接管到的 Runtime 可能还在 CREATING，此时更新会报冲突。"""
    monkeypatch.setattr(common.time, "sleep", lambda _: None)
    d, statuses, order = dep(), iter(["CREATING", "CREATING", "CREATE_FAILED", "READY"]), []
    d.out["chat_client_id"] = "c"
    d.data["resources"] += [{"kind": "bucket", "name": f"unit-demo-{d.account}-us-west-2"}, {"kind": "runtime", "name": "unit_demo_agent", "id": "r", "arn": "a"}]
    d._clients["s3"] = Recorder()
    d._clients["bedrock-agentcore-control"] = Recorder(get_agent_runtime=lambda **_: order.append(s := next(statuses)) or {"status": s},
                                                       update_agent_runtime=lambda **_: order.append("update"), get_agent_runtime_endpoint={"status": "READY"})
    deploy.runtime(d, "https://i", "arn:r", "https://g", b"zip")
    assert order == ["CREATING", "CREATING", "CREATE_FAILED", "update", "READY"]


def test_cleanup_waits_for_busy_resources(monkeypatch):
    monkeypatch.setattr(common.time, "sleep", lambda _: None)
    answers = iter([err("ConflictException"), err("ResourceInUseException"), None, err("ResourceNotFoundException")])

    def delete(**_):
        e = next(answers)
        if e:
            raise e
        return {}
    assert cleanup.gone(delete) is False and cleanup.gone(delete) is True
