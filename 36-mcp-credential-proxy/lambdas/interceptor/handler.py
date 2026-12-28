"""Gateway REQUEST interceptor：按 JWT 里的 sub 取该用户的凭证，注入后端请求头。

- 自己再验一次 JWT，不假设调用方一定是 Gateway。
- 只处理 MCP 的几个必要方法；tools/call 按 `<target>___` 前缀选 provider，未知前缀或白名单外的工具一律拒绝。
- 每次都写该 provider 的全部 header，客户端自带的同名 header 会被覆盖。
- 绝不返回 Authorization：一旦返回，Gateway 会把它转发给第三方。
- 出任何错都返回拒绝，请求不会到后端。日志只有方法、provider、工具名和结果。
"""
import hashlib
import json
import os

import boto3

import feishu
from identity import InvalidToken, KeysUnavailable, TokenVerifier
from providers import route
from vault import ACTIVE, Vault

vault = Vault(boto3.client("kms"), boto3.client("dynamodb")) if "KMS_KEY_ARN" in os.environ else None
verifier = TokenVerifier(os.environ["ISSUER"], os.environ["CHAT_CLIENT_ID"]) if "ISSUER" in os.environ else None
OPEN_METHODS = {"initialize", "ping", "tools/list"}   # 都由 Gateway 自己应答，不需要凭证
MAX_HEADER = 8192   # 文档上限 4 KB；实测 8 KB 可到达后端，更长会失败，这里提前给出明确错误


class Denied(Exception):
    def __init__(self, code, message):
        super().__init__(code)
        self.code, self.message = code, message


def subject(headers, verify, log):
    auth = next((v for k, v in (headers or {}).items() if k.lower() == "authorization"), "")
    scheme, _, token = auth.partition(" ")
    try:
        if scheme.lower() != "bearer":
            raise InvalidToken("NoBearer")
        return verify.subject(token)
    except InvalidToken as e:
        log["reason"] = e.reason
        raise Denied("UNAUTHENTICATED", "无法确认用户身份，请重新登录。") from None
    except KeysUnavailable:
        raise Denied("TRY_AGAIN", "暂时无法核对登录状态，请过几秒再试。") from None


def credential(store, sub, provider):
    item = store.get(sub, provider.name)
    if item is None:
        raise Denied("CREDENTIAL_NOT_BOUND", f"你还没有绑定{provider.title}的凭证，请在网页“我的凭证”里绑定。")
    if provider.kind == "feishu_oauth":
        value = feishu.access_token(store, sub, item)
    else:
        if item["status"] != ACTIVE:
            raise Denied("REBIND_REQUIRED", f"{provider.title}的凭证已失效，请在网页“我的凭证”里重新绑定。")
        value = store.open(sub, provider.name, item["secret_blob"])["api_key"]
    if len(value) > MAX_HEADER or not all(33 <= ord(c) <= 126 for c in value):
        raise Denied("CREDENTIAL_UNUSABLE", f"{provider.title}的凭证过长或含有非法字符，无法放进请求头。")
    return value


def respond(body, code, message, tool_call):
    rid = body.get("id") if isinstance(body, dict) else None
    if tool_call:   # 以工具结果返回，Agent 和用户都能看到原因
        out = {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": f"[{code}] {message}"}], "isError": True}}
    else:
        out = {"jsonrpc": "2.0", "id": rid, "error": {"code": -32600, "message": f"[{code}] {message}"}}
    return {"interceptorOutputVersion": "1.0", "mcp": {"transformedGatewayResponse": {"statusCode": 200, "body": out}}}


def forward(body, headers=None):
    request = {"body": body, **({"headers": headers} if headers else {})}
    return {"interceptorOutputVersion": "1.0", "mcp": {"transformedGatewayRequest": request}}


def handle(event, store, verify):
    request = (event.get("mcp") or {}).get("gatewayRequest") or {}
    body = request.get("body")
    method = body.get("method") if isinstance(body, dict) else None
    log = {"event": "request", "method": method if isinstance(method, str) else None}
    tool_call = method == "tools/call"
    try:
        sub = subject(request.get("headers"), verify, log)
        log["user"] = hashlib.sha256(sub.encode()).hexdigest()[:12]
        if method in OPEN_METHODS or (isinstance(method, str) and method.startswith("notifications/")):
            return forward(body)
        if not tool_call:
            raise Denied("METHOD_NOT_ALLOWED", "不支持这个请求。")
        params = body.get("params")
        target = route(params.get("name") if isinstance(params, dict) else None)
        if target is None:
            raise Denied("TOOL_NOT_ALLOWED", "这个工具没有开放。")
        provider, tool = target
        log.update(provider=provider.name, tool=tool)
        headers = {provider.credential_header: credential(store, sub, provider), **dict(provider.fixed_headers)}
        log["result"] = "injected"
        return forward(body, headers)
    except (Denied, feishu.Unavailable) as e:
        log["result"] = e.code
        return respond(body, e.code, e.message, tool_call)
    except Exception as e:   # 失败即拒绝；只记异常类型，避免把数据带进日志
        log["result"], log["error"] = "INTERNAL", type(e).__name__
        return respond(body, "INTERNAL", "凭证服务暂时不可用，请稍后再试。", tool_call)
    finally:
        print(json.dumps(log))


def handler(event, _context):
    return handle(event, vault, verifier)
