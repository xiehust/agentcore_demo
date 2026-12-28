"""一键部署。可重复运行：已建的资源跳过，代码和 target 配置会更新。

    python deploy.py [--prefix mcp-cred-proxy] [--region us-west-2] [--port 8765]
"""
import argparse
import io
import json
import pathlib
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

from common import HERE, Deployment, add_args, retry, wait

sys.path.insert(0, str(HERE / "lambdas" / "shared"))
from providers import PROVIDERS  # noqa: E402

MODEL_ID = "global.anthropic.claude-sonnet-5-6"
MCP_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26"]
FEISHU_MCP = "https://mcp.feishu.cn/mcp"
STUB = "def handler(event, context):\n    return {'statusCode': 503}\n"
ROUTES = {
    "credential-api": ["GET /credentials", "PUT /credentials/{provider}", "DELETE /credentials/{provider}"],
    "feishu-oauth": ["POST /oauth/feishu/start", "POST /oauth/feishu/complete", "GET /oauth/feishu/tools"],
}
ACME_TOOLS = [
    {"name": "list-orders", "description": "列出当前用户在 Acme 的全部订单，含状态和金额。", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "get-order", "description": "按订单号查询当前用户的一笔 Acme 订单。", "inputSchema": {
        "type": "object", "properties": {"order_id": {"type": "string", "description": "订单号，例如 A-1042"}}, "required": ["order_id"]}},
]


def kv(d, tags_key="Key", value_key="Value"):
    return [{tags_key: k, value_key: v} for k, v in d.tags.items()]


# ---------- 打包 ----------
def pip_install(target, *args):
    shutil.rmtree(target, ignore_errors=True)
    subprocess.run(["uv", "pip", "install", "--quiet", "--python-version", "3.13", "--python-platform", "aarch64-manylinux2014",
                    "--only-binary", ":all:", "--target", str(target), *args], check=True)


def zip_dir(*sources, extra=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for src in map(pathlib.Path, sources):
            for f in sorted(src.rglob("*") if src.is_dir() else [src]):
                if f.is_file() and "__pycache__" not in f.parts:
                    info = zipfile.ZipInfo(str(f.relative_to(src if src.is_dir() else src.parent)))
                    info.external_attr, info.compress_type = 0o755 << 16, zipfile.ZIP_DEFLATED
                    z.writestr(info, f.read_bytes())
        for name, text in (extra or {}).items():
            z.writestr(name, text)
    return buf.getvalue()


def build(d):
    base = HERE / ".build" / d.prefix
    base.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(lambda a: pip_install(*a), [(base / "crypto", "-r", str(HERE / "lambdas/requirements.txt")), (base / "agent", "-r", str(HERE / "agent/requirements.txt"))]))
    shared = HERE / "lambdas/shared"
    zips = {n: zip_dir(base / "crypto", shared, HERE / "lambdas" / n.replace("-", "_") / "handler.py")
            for n in ("interceptor", "credential-api", "feishu-oauth")}
    zips["acme-mcp"] = zip_dir(HERE / "lambdas/acme_mcp/handler.py")
    return zips, zip_dir(base / "agent", HERE / "agent/main.py")


# ---------- 存储、角色、密钥 ----------
def storage(d):
    ddb, logs = d.client("dynamodb"), d.client("logs")
    for name, keys in {"credentials": ["sub", "provider"], "states": ["state_hash"], "acme": ["key_hash"]}.items():
        full = f"{d.prefix}-{name}"
        d.ensure("table", full, lambda: ddb.create_table(
            TableName=full, BillingMode="PAY_PER_REQUEST", Tags=kv(d),
            AttributeDefinitions=[{"AttributeName": k, "AttributeType": "S"} for k in keys],
            KeySchema=[{"AttributeName": k, "KeyType": t} for k, t in zip(keys, ("HASH", "RANGE"))]) and None)
    for fn in (*ROUTES, "interceptor", "acme-mcp"):
        group = f"/aws/lambda/{d.prefix}-{fn}"
        d.ensure("log_group", group, lambda: logs.create_log_group(logGroupName=group, tags=d.tags) and None)
        logs.put_retention_policy(logGroupName=group, retentionInDays=7)
    waiter = ddb.get_waiter("table_exists")
    for name in ("credentials", "states", "acme"):
        waiter.wait(TableName=f"{d.prefix}-{name}", WaiterConfig={"Delay": 2})
    states = f"{d.prefix}-states"
    if ddb.describe_time_to_live(TableName=states)["TimeToLiveDescription"]["TimeToLiveStatus"] == "DISABLED":
        ddb.update_time_to_live(TableName=states, TimeToLiveSpecification={"Enabled": True, "AttributeName": "expires_at"})


def roles(d):
    """每个组件一个角色。能解密凭证的只有 interceptor 和 feishu-oauth；Runtime 角色完全不涉及表和密钥。"""
    iam, a, r, p = d.client("iam"), d.account, d.region, d.prefix
    table = lambda n: f"arn:aws:dynamodb:{r}:{a}:table/{p}-{n}"
    fn = lambda n: f"arn:aws:lambda:{r}:{a}:function:{p}-{n}"
    allow = lambda actions, resource, **c: {"Effect": "Allow", "Action": actions, "Resource": resource, **({"Condition": c} if c else {})}
    logs = lambda n: allow(["logs:CreateLogStream", "logs:PutLogEvents"], f"arn:aws:logs:{r}:{a}:log-group:/aws/lambda/{p}-{n}:*")
    model = MODEL_ID.split(".", 1)[1]
    runtime_logs = f"arn:aws:logs:{r}:{a}:log-group:/aws/bedrock-agentcore/runtimes/{runtime_name(d)}-*"
    agentcore = {"StringEquals": {"aws:SourceAccount": a}, "ArnLike": {"aws:SourceArn": f"arn:aws:bedrock-agentcore:{r}:{a}:*"}}
    specs = {
        "interceptor": ("lambda", None, [logs("interceptor"), allow(["dynamodb:GetItem", "dynamodb:UpdateItem"], table("credentials"))]),
        "credential-api": ("lambda", None, [logs("credential-api"), allow(["dynamodb:Query", "dynamodb:PutItem", "dynamodb:DeleteItem"], table("credentials"))]),
        "feishu-oauth": ("lambda", None, [logs("feishu-oauth"), allow(["dynamodb:GetItem", "dynamodb:UpdateItem"], table("credentials")),
                                          allow(["dynamodb:PutItem", "dynamodb:DeleteItem"], table("states"))]),
        "acme-mcp": ("lambda", None, [logs("acme-mcp"), allow("dynamodb:GetItem", table("acme"))]),
        "gateway": ("bedrock-agentcore", agentcore, [
            allow("lambda:InvokeFunction", fn("interceptor")),
            allow("lambda:InvokeFunctionUrl", fn("acme-mcp"), StringEquals={"lambda:FunctionUrlAuthType": "AWS_IAM"}),
            allow("lambda:InvokeFunction", fn("acme-mcp"), Bool={"lambda:InvokedViaFunctionUrl": "true"})]),
        "runtime": ("bedrock-agentcore", agentcore, [
            allow(["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
                  [f"arn:aws:bedrock:{r}:{a}:inference-profile/{MODEL_ID}", f"arn:aws:bedrock:*::foundation-model/{model}", f"arn:aws:bedrock:::foundation-model/{model}"]),
            allow(["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams"], [runtime_logs, runtime_logs + ":*"]),
            allow("logs:DescribeLogGroups", f"arn:aws:logs:{r}:{a}:log-group:*")]),
    }
    out = {}
    for name, (service, condition, statements) in specs.items():
        trust = {"Effect": "Allow", "Principal": {"Service": f"{service}.amazonaws.com"}, "Action": "sts:AssumeRole", **({"Condition": condition} if condition else {})}
        full = f"{p}-{name}"
        out[name] = d.ensure("role", full, lambda: {"arn": iam.create_role(
            RoleName=full, Tags=kv(d), AssumeRolePolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": [trust]}))["Role"]["Arn"]})["arn"]
        iam.put_role_policy(RoleName=full, PolicyName="inline", PolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": statements}))
    return out


def encryption_key(d, role):
    """密钥策略不给账号管理员加解密权限：别的角色光有 kms:Decrypt 解不开。

    挡不住能改密钥策略（kms:PutKeyPolicy）的人，这一条必须留给管理员，否则密钥无法管理。
    """
    context = {"Null": {"kms:EncryptionContext:sub": "false", "kms:EncryptionContext:provider": "false"},
               "ForAllValues:StringEquals": {"kms:EncryptionContextKeys": ["sub", "provider"]}}
    feishu = {**context, "StringEquals": {"kms:EncryptionContext:provider": "feishu"}}
    use = lambda sid, name, actions, cond: {"Sid": sid, "Effect": "Allow", "Principal": {"AWS": role[name]}, "Action": actions, "Resource": "*", "Condition": cond}
    policy = {"Version": "2012-10-17", "Statement": [
        {"Sid": "AdminWithoutCrypto", "Effect": "Allow", "Principal": {"AWS": f"arn:aws:iam::{d.account}:root"}, "Resource": "*", "Action": [
            "kms:Describe*", "kms:Get*", "kms:List*", "kms:PutKeyPolicy", "kms:EnableKeyRotation", "kms:TagResource", "kms:UntagResource",
            "kms:ScheduleKeyDeletion", "kms:CancelKeyDeletion", "kms:DisableKey", "kms:EnableKey"]},
        use("InterceptorReadsAndRefreshes", "interceptor", ["kms:Decrypt", "kms:GenerateDataKey"], context),
        use("CredentialApiOnlyWrites", "credential-api", "kms:GenerateDataKey", context),
        use("FeishuOauth", "feishu-oauth", ["kms:Decrypt", "kms:GenerateDataKey"], feishu)]}
    kms, text = d.client("kms"), json.dumps(policy)

    def create():
        k = retry(lambda: kms.create_key(Description=f"{d.prefix} user credentials", Policy=text, Tags=kv(d, "TagKey", "TagValue")), {"MalformedPolicyDocumentException"})
        return {"arn": k["KeyMetadata"]["Arn"]}
    arn = d.ensure("kms_key", f"{d.prefix}-credentials", create)["arn"]
    retry(lambda: kms.put_key_policy(KeyId=arn, PolicyName="default", Policy=text), {"MalformedPolicyDocumentException"})
    kms.enable_key_rotation(KeyId=arn)
    return arn


# ---------- Lambda ----------
def function(d, name, role_arn, code, env, timeout):
    lam, full = d.client("lambda"), f"{d.prefix}-{name}"
    waiter = lambda w: lam.get_waiter(w).wait(FunctionName=full, WaiterConfig={"Delay": 1, "MaxAttempts": 120})
    cfg = dict(FunctionName=full, Role=role_arn, Handler="handler.handler", Runtime="python3.13", MemorySize=1024, Timeout=timeout, Environment={"Variables": env})
    d.ensure("lambda", full, lambda: {"arn": retry(lambda: lam.create_function(
        **cfg, Architectures=["arm64"], Tags=d.tags, Code={"ZipFile": code}), {"InvalidParameterValueException", "AccessDeniedException"})["FunctionArn"]})
    waiter("function_active_v2")
    if ("lambda", full) not in d.fresh:
        lam.update_function_configuration(**cfg)
        waiter("function_updated_v2")
        lam.update_function_code(FunctionName=full, ZipFile=code)
    waiter("function_updated_v2")
    return d.find("lambda", full)["arn"]


def assert_anonymous_denied(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=b"{}", method="POST"), timeout=15) as r:
            raise SystemExit(f"匿名请求返回 {r.status}，已停止部署")
    except urllib.error.HTTPError as e:
        if e.code != 403 or "AccessDenied" not in (e.headers.get("x-amzn-errortype") or ""):
            raise SystemExit(f"匿名请求返回 {e.code}，但不是 IAM 授权拒绝，已停止部署") from None


def acme(d, role_arn, code):
    """先放空壳并确认匿名访问被拒，再上传真正的代码。"""
    lam, full = d.client("lambda"), f"{d.prefix}-acme-mcp"
    env = {"ACME_TABLE": f"{d.prefix}-acme"}
    if not d.find("function_url", full):
        function(d, "acme-mcp", role_arn, zip_dir(extra={"handler.py": STUB}), env, 10)
        d.ensure("function_url", full, lambda: {"url": lam.create_function_url_config(FunctionName=full, AuthType="AWS_IAM")["FunctionUrl"]})
        time.sleep(3)
    url = d.find("function_url", full)["url"]
    assert_anonymous_denied(url)
    function(d, "acme-mcp", role_arn, code, env, 10)
    return url


# ---------- 登录与 API ----------
# 聊天 token 会交给 Agent，而 Cognito 允许用它自助修改账号。只让管理员重设密码，并把可写属性收到一个无关紧要的，
# 就不能“改邮箱 → 找回密码 → 拿到凭证管理 token”。
RECOVERY = {"RecoveryMechanisms": [{"Name": "admin_only", "Priority": 1}]}
WRITABLE = ["nickname"]
VOLATILE = {"LastModifiedDate", "EstimatedNumberOfUsers"}


def update_keeping_rest(cog, op, describe, changes, rename=None):
    """Cognito 的 update 会把没传的设置恢复成默认值，所以先读出现有配置整份传回，再核对只有预期的项变了。"""
    before = describe()
    if all(before.get(k) == v for k, v in changes.items()):
        return
    current = {(rename or {}).get(k, k): v for k, v in before.items()}
    allowed = cog.meta.service_model.operation_model(op).input_shape.members
    params = {k: v for k, v in current.items() if k in allowed}
    if "AdminCreateUserConfig" in params:   # 与 TemporaryPasswordValidityDays 是同一个设置，两个一起传会报错
        params["AdminCreateUserConfig"] = {k: v for k, v in params["AdminCreateUserConfig"].items() if k != "UnusedAccountValidityDays"}
    getattr(cog, {"UpdateUserPool": "update_user_pool", "UpdateUserPoolClient": "update_user_pool_client"}[op])(**{**params, **changes})
    after = describe()
    changed = {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)} - VOLATILE
    if changed != set(changes):
        raise SystemExit(f"{op} 后变化的设置与预期不符：{sorted(changed)}，预期 {sorted(changes)}。请检查用户池配置。")
    print(f"  ~ {op}：{', '.join(sorted(changed))}")


def harden_cognito(cog, pool, clients):
    """已有的用户池也补上这两项设置；用户和密码不受影响。"""
    describe_pool = lambda: {**cog.describe_user_pool(UserPoolId=pool)["UserPool"], "UserPoolId": pool}
    update_keeping_rest(cog, "UpdateUserPool", describe_pool, {"AccountRecoverySetting": RECOVERY}, {"Name": "PoolName"})
    for client in clients:
        update_keeping_rest(cog, "UpdateUserPoolClient", lambda: cog.describe_user_pool_client(UserPoolId=pool, ClientId=client)["UserPoolClient"], {"WriteAttributes": WRITABLE})


def cognito(d):
    cog, p = d.client("cognito-idp"), d.prefix
    pool = d.ensure("user_pool", p, lambda: {"id": cog.create_user_pool(
        PoolName=p, AdminCreateUserConfig={"AllowAdminCreateUserOnly": True}, UserPoolTags=d.tags, AccountRecoverySetting=RECOVERY,
        Policies={"PasswordPolicy": {"MinimumLength": 14, "RequireUppercase": True, "RequireLowercase": True, "RequireNumbers": True, "RequireSymbols": False}})["UserPool"]["Id"]})["id"]
    # 两个客户端：chat 的 token 会交给 Agent，只能用于 Runtime 和 Gateway；api 的 token 只留在本机网页，用来管理凭证。
    # 所以 Agent 即使被攻破，也不能拿手里的 token 去覆盖或删除用户的绑定。
    for purpose in ("chat", "api"):
        if f"{purpose}_client_id" in d.out:
            continue
        name = f"{p}-{purpose}"
        c = next((x for x in cog.list_user_pool_clients(UserPoolId=pool, MaxResults=60)["UserPoolClients"] if x["ClientName"] == name), None) or cog.create_user_pool_client(
            UserPoolId=pool, ClientName=name, WriteAttributes=WRITABLE, GenerateSecret=False, ExplicitAuthFlows=["ALLOW_USER_PASSWORD_AUTH", "ALLOW_REFRESH_TOKEN_AUTH"],
            AccessTokenValidity=15, IdTokenValidity=15, RefreshTokenValidity=8, TokenValidityUnits={"AccessToken": "minutes", "IdToken": "minutes", "RefreshToken": "hours"},
            PreventUserExistenceErrors="ENABLED", EnableTokenRevocation=True)["UserPoolClient"]
        d.out.update({"user_pool_id": pool, f"{purpose}_client_id": c["ClientId"]})
        d.save()
    harden_cognito(cog, pool, [d.out["chat_client_id"], d.out["api_client_id"]])
    return f"https://cognito-idp.{d.region}.amazonaws.com/{pool}"


def http_api(d, issuer, functions):
    api, lam, p = d.client("apigatewayv2"), d.client("lambda"), d.prefix
    rec = d.ensure("http_api", p, lambda: {k: v for k, v in zip(("id", "url"), (lambda r: (r["ApiId"], r["ApiEndpoint"]))(
        api.create_api(Name=p, ProtocolType="HTTP", Tags=d.tags)))})
    api_id = rec["id"]
    existing = {r["RouteKey"] for r in api.get_routes(ApiId=api_id)["Items"]}
    authorizers = api.get_authorizers(ApiId=api_id)["Items"]
    jwt = {"Issuer": issuer, "Audience": [d.out["api_client_id"]]}
    if authorizers:
        auth_id = authorizers[0]["AuthorizerId"]
        api.update_authorizer(ApiId=api_id, AuthorizerId=auth_id, JwtConfiguration=jwt)
    else:
        auth_id = api.create_authorizer(ApiId=api_id, Name="cognito", AuthorizerType="JWT", IdentitySource=["$request.header.Authorization"], JwtConfiguration=jwt)["AuthorizerId"]
    for name, keys in ROUTES.items():
        missing = [k for k in keys if k not in existing]
        if missing:
            integ = api.create_integration(ApiId=api_id, IntegrationType="AWS_PROXY", IntegrationUri=functions[name], PayloadFormatVersion="2.0", TimeoutInMillis=29000)["IntegrationId"]
            for key in missing:
                api.create_route(ApiId=api_id, RouteKey=key, AuthorizationType="JWT", AuthorizerId=auth_id, Target=f"integrations/{integ}")
        try:
            lam.add_permission(FunctionName=functions[name], StatementId="http-api", Action="lambda:InvokeFunction", Principal="apigateway.amazonaws.com",
                               SourceArn=f"arn:aws:execute-api:{d.region}:{d.account}:{api_id}/*/*")
        except lam.exceptions.ResourceConflictException:
            pass
    if not api.get_stages(ApiId=api_id)["Items"]:
        api.create_stage(ApiId=api_id, StageName="$default", AutoDeploy=True, DefaultRouteSettings={"ThrottlingBurstLimit": 20, "ThrottlingRateLimit": 10})
    return rec["url"]


# ---------- Gateway 与 Runtime ----------
def jwt_authorizer(d, issuer):
    return {"customJWTAuthorizer": {"discoveryUrl": f"{issuer}/.well-known/openid-configuration", "allowedClients": [d.out["chat_client_id"]]}}


def feishu_schema():
    return json.dumps(json.loads((HERE / "feishu_tools.json").read_text()), ensure_ascii=False)


def target_spec(name, acme_url, region):
    """静态 schema，不触发同步；请求头白名单直接取自 provider 注册表，两边不会不一致。"""
    endpoint, schema = {"feishu": (FEISHU_MCP, feishu_schema()), "acme": (acme_url, json.dumps({"tools": ACME_TOOLS}, ensure_ascii=False))}[name]
    spec = {"name": name, "targetConfiguration": {"mcp": {"mcpServer": {"endpoint": endpoint, "mcpToolSchema": {"inlinePayload": schema}}}},
            "metadataConfiguration": {"allowedRequestHeaders": list(PROVIDERS[name].headers)}}
    if name == "acme":
        spec["credentialProviderConfigurations"] = [{"credentialProviderType": "GATEWAY_IAM_ROLE", "credentialProvider": {"iamCredentialProvider": {"service": "lambda", "region": region}}}]
    return spec


def gateway(d, issuer, role_arn, interceptor_arn, acme_url):
    ctl = d.client("bedrock-agentcore-control")
    cfg = dict(
        name=d.prefix, roleArn=role_arn, protocolType="MCP", protocolConfiguration={"mcp": {"supportedVersions": MCP_VERSIONS}},
        authorizerType="CUSTOM_JWT", authorizerConfiguration=jwt_authorizer(d, issuer),
        # 不设 exceptionLevel=DEBUG：那会把 interceptor 的异常细节返回给客户端。
        interceptorConfigurations=[{"interceptor": {"lambda": {"arn": interceptor_arn}}, "interceptionPoints": ["REQUEST"], "inputConfiguration": {"passRequestHeaders": True}}])
    rec = d.ensure("gateway", d.prefix, lambda: (lambda g: {"id": g["gatewayId"], "url": g["gatewayUrl"]})(retry(
        lambda: ctl.create_gateway(**cfg, tags=d.tags), {"ValidationException", "AccessDeniedException"}, tries=10)))
    if ("gateway", d.prefix) not in d.fresh:
        wait(lambda: ctl.get_gateway(gatewayIdentifier=rec["id"]), settle=True)
        ctl.update_gateway(gatewayIdentifier=rec["id"], **cfg)
    gid = rec["id"]
    wait(lambda: ctl.get_gateway(gatewayIdentifier=gid))
    for name in PROVIDERS:
        spec = target_spec(name, acme_url, d.region)
        t = d.ensure("gateway_target", name, lambda: {"id": ctl.create_gateway_target(gatewayIdentifier=gid, **spec)["targetId"]}, gateway=gid)
        if ("gateway_target", name) not in d.fresh:
            wait(lambda: ctl.get_gateway_target(gatewayIdentifier=gid, targetId=t["id"]), settle=True)
            ctl.update_gateway_target(gatewayIdentifier=gid, targetId=t["id"], **spec)
        wait(lambda: ctl.get_gateway_target(gatewayIdentifier=gid, targetId=t["id"]))
    return rec["url"]


def runtime_name(d):
    return d.prefix.replace("-", "_") + "_agent"


def runtime(d, issuer, role_arn, gateway_url, package):
    ctl, s3 = d.client("bedrock-agentcore-control"), d.client("s3")
    bucket = f"{d.prefix}-{d.account}-{d.region}"
    location = {} if d.region == "us-east-1" else {"LocationConstraint": d.region}
    d.ensure("bucket", bucket, lambda: s3.create_bucket(Bucket=bucket, CreateBucketConfiguration={**location, "Tags": kv(d)}) and None)
    s3.put_public_access_block(Bucket=bucket, PublicAccessBlockConfiguration=dict.fromkeys(("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets"), True))
    s3.put_object(Bucket=bucket, Key="agent.zip", Body=package)
    cfg = dict(
        agentRuntimeArtifact={"codeConfiguration": {"code": {"s3": {"bucket": bucket, "prefix": "agent.zip"}}, "runtime": "PYTHON_3_13", "entryPoint": ["main.py"]}},
        roleArn=role_arn, networkConfiguration={"networkMode": "PUBLIC"}, protocolConfiguration={"serverProtocol": "HTTP"},
        authorizerConfiguration=jwt_authorizer(d, issuer), requestHeaderConfiguration={"requestHeaderAllowlist": ["Authorization"]},
        lifecycleConfiguration={"idleRuntimeSessionTimeout": 600, "maxLifetime": 3600},
        environmentVariables={"GATEWAY_URL": gateway_url, "MODEL_ID": MODEL_ID})
    rec = d.ensure("runtime", runtime_name(d), lambda: (lambda r: {"id": r["agentRuntimeId"], "arn": r["agentRuntimeArn"]})(retry(
        lambda: ctl.create_agent_runtime(agentRuntimeName=runtime_name(d), tags=d.tags, **cfg), {"ValidationException", "AccessDeniedException"}, tries=10)))
    if ("runtime", runtime_name(d)) not in d.fresh:
        wait(lambda: ctl.get_agent_runtime(agentRuntimeId=rec["id"]), settle=True)
        ctl.update_agent_runtime(agentRuntimeId=rec["id"], **cfg)
    wait(lambda: ctl.get_agent_runtime(agentRuntimeId=rec["id"]))
    wait(lambda: ctl.get_agent_runtime_endpoint(agentRuntimeId=rec["id"], endpointName="DEFAULT"))
    return rec["arn"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_args(ap)
    ap.add_argument("--port", type=int, help="本机网页端口，决定飞书重定向 URL；默认沿用上次的，首次为 8765")
    args = ap.parse_args()
    d = Deployment(args)
    print(f"账号 {d.account[:4]}…{d.account[-2:]}，区域 {d.region}，前缀 {d.prefix}")
    port = d.out["port"] = args.port or d.out.get("port", 8765)
    d.save()
    print("[1/6] 打包")
    zips, agent_zip = build(d)
    print("[2/6] 表、日志组、角色、密钥")
    storage(d)
    role = roles(d)
    key = encryption_key(d, role)
    print("[3/6] Cognito")
    issuer = cognito(d)
    print("[4/6] Lambda 与凭证 API")
    redirect = f"http://localhost:{port}/callback"
    env = {"KMS_KEY_ARN": key, "CREDENTIALS_TABLE": f"{d.prefix}-credentials"}
    envs = {"interceptor": {**env, "ISSUER": issuer, "CHAT_CLIENT_ID": d.out["chat_client_id"]}, "credential-api": {**env, "REDIRECT_URI": redirect}, "feishu-oauth": {**env, "REDIRECT_URI": redirect, "STATES_TABLE": f"{d.prefix}-states"}}
    fns = {n: function(d, n, role[n], zips[n], e, 25) for n, e in envs.items()}
    acme_url = acme(d, role["acme-mcp"], zips["acme-mcp"])
    api_url = http_api(d, issuer, fns)
    print("[5/6] Gateway")
    gateway_url = gateway(d, issuer, role["gateway"], fns["interceptor"], acme_url)
    print("[6/6] Runtime")
    arn = runtime(d, issuer, role["runtime"], gateway_url, agent_zip)
    d.out.update(api_url=api_url, gateway_url=gateway_url, runtime_arn=arn, redirect_uri=redirect)
    d.save()
    print(f"""
部署完成。接下来：
  python admin.py add-user alice          # 建登录用户，密码只显示一次
  python admin.py issue-key alice         # 发一个 Acme 的 API key，只显示一次
  python web/server.py                    # 打开 http://localhost:{port}""")


if __name__ == "__main__":
    main()
