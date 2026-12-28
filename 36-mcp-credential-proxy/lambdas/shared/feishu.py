"""飞书 OAuth（v3）与 token 刷新。端点全部写死，不接受任何外部输入的 URL。"""
import http.client
import json
import ssl
import time
import urllib.parse
import uuid

from vault import ACTIVE, APP_SAVED, REBIND

AUTHORIZE_URL = "https://accounts.feishu.cn/open-apis/authen/v1/authorize"
TOKEN_HOST, TOKEN_PATH = "accounts.feishu.cn", "/oauth/v3/token"
MCP_HOST, MCP_PATH = "mcp.feishu.cn", "/mcp"
# search-doc 与 fetch-doc 在飞书文档里列出的只读权限，加上取得 refresh_token 所需的 offline_access。
SCOPES = ("search:docs:read", "wiki:wiki:readonly", "docx:document:readonly", "task:task:read", "im:chat:read", "offline_access")

REFRESH_AHEAD = 600     # 到期前多久开始刷新
STILL_USABLE = 30       # 锁被别人占着时，旧 token 至少还剩这么久才继续用
LEASE = 60              # 锁的租期，必须大于 Lambda 超时
WAIT = 5.0              # 旧 token 不可用时，等别人刷新完的最长时间
RETRY_AFTER = 20        # 结果不明时，隔多久才用同一个 refresh token 再试
# 飞书明确回应“稍后重试”的错误码，说明 refresh token 没有被消费。
RETRYABLE_CODES = {20050, 20072}

PLEASE_REBIND = "飞书授权已失效，请在网页“我的凭证”里重新授权。"
TRY_LATER = "飞书授权正在刷新或暂时不可用，请过几秒再试。"


class NotSent(Exception):
    """请求没有发出去，可以安全重试。"""


class Unknown(Exception):
    """请求已发出但结果不明。"""


class TokenError(Exception):
    def __init__(self, code):
        super().__init__(f"feishu token error {code}")
        self.code = code


def _post(host, path, body, headers, timeout=8):
    conn = http.client.HTTPSConnection(host, timeout=timeout, context=ssl.create_default_context())
    try:
        try:
            conn.connect()
        except OSError as e:
            raise NotSent(type(e).__name__) from None
        try:
            conn.request("POST", path, body, headers)
            r = conn.getresponse()
            return r.status, r.read(1 << 20)
        except (OSError, http.client.HTTPException) as e:
            raise Unknown(type(e).__name__) from None
    finally:
        conn.close()


def token_request(params):
    """调用 v3 token 端点，成功返回响应 dict。异常只含错误码，不含请求或响应内容。"""
    status, raw = _post(TOKEN_HOST, TOKEN_PATH, urllib.parse.urlencode(params),
                        {"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"})
    if status == 429:
        raise TokenError(20072)
    try:
        body = json.loads(raw)
        code = body.get("code")
    except (ValueError, AttributeError):
        raise Unknown(f"HTTP {status}") from None
    if code == 0 and body.get("access_token") and isinstance(body.get("expires_in"), int):
        return body
    if isinstance(code, int) and code != 0:
        raise TokenError(code)
    raise Unknown(f"HTTP {status}")


def authorize_url(app_id, redirect_uri, state, challenge):
    return AUTHORIZE_URL + "?" + urllib.parse.urlencode({
        "client_id": app_id, "response_type": "code", "redirect_uri": redirect_uri, "scope": " ".join(SCOPES),
        "state": state, "code_challenge": challenge, "code_challenge_method": "S256", "prompt": "consent"})


def token_attrs(seal, body, now):
    """把 token 响应变成要落库的属性。"""
    return {
        "status": ACTIVE,
        "token_blob": seal({"access_token": body["access_token"], "refresh_token": body.get("refresh_token", "")}),
        "access_expires_at": now + body["expires_in"],
        "refresh_expires_at": now + int(body.get("refresh_token_expires_in") or 0) if body.get("refresh_token") else 0,
        "updated_at": now,
    }


def exchange_code(vault, sub, item, code, verifier, redirect_uri):
    """用授权码换 token 并落库；期间用户若更换应用或解绑（bind_id 变了），结果作废。"""
    app, seal = vault.open(sub, "feishu", item["secret_blob"]), vault.sealer(sub, "feishu")
    body = token_request({"grant_type": "authorization_code", "client_id": item["app_id"], "client_secret": app["app_secret"],
                          "code": code, "redirect_uri": redirect_uri, "code_verifier": verifier})
    return vault.update(sub, "feishu", condition="#bind_id = :bind", values={"bind": item["bind_id"]},
                        set_={**token_attrs(seal, body, int(time.time())), "token_version": item.get("token_version", 0) + 1},
                        remove=("reason", "lock_owner", "lock_until"))


class Unavailable(Exception):
    """拿不到可用凭证。code 给程序看，message 给用户看。"""

    def __init__(self, code, message):
        super().__init__(code)
        self.code, self.message = code, message


def access_token(vault, sub, item, sleep=time.sleep, clock=time.time):
    """返回可用的 user_access_token，必要时刷新。

    refresh token 只能用一次，所以用“条件写入 + 租约”保证同一时刻只有一个调用去刷新；新 token 先落库再使用。
    只有飞书明确拒绝才要求重新绑定。结果不明时保留绑定，隔一会儿用同一个 refresh token 再试：
    如果上次其实已经成功，飞书会明确回答“已使用”，那时再要求重新绑定。
    """
    now = int(clock())
    if item["status"] == APP_SAVED:
        raise Unavailable("AUTHORIZATION_REQUIRED", "飞书应用已保存但还没有授权，请在网页“我的凭证”里点“去飞书授权”。")
    if item["status"] != ACTIVE:
        raise Unavailable("REBIND_REQUIRED", PLEASE_REBIND)

    left = item["access_expires_at"] - now
    if left > REFRESH_AHEAD:
        return vault.open(sub, "feishu", item["token_blob"])["access_token"]
    if item["refresh_expires_at"] <= now:
        if left > STILL_USABLE:
            return vault.open(sub, "feishu", item["token_blob"])["access_token"]
        _mark_rebind(vault, sub, item, "refresh_expired")
        raise Unavailable("REBIND_REQUIRED", PLEASE_REBIND)

    # 需要 KMS 的事都在加锁和发请求之前做完：这里出错不会占着锁，也不会丢掉刷新到的新 token。
    ready = (vault.open(sub, "feishu", item["token_blob"]), vault.open(sub, "feishu", item["secret_blob"]), vault.sealer(sub, "feishu"))
    owner = uuid.uuid4().hex
    version = item.get("token_version", 0)
    locked = vault.update(
        sub, "feishu", set_={"lock_owner": owner, "lock_until": now + LEASE},
        condition="#bind_id = :bind AND #token_version = :ver AND #status = :active AND ( attribute_not_exists( #lock_until ) OR #lock_until < :now )",
        values={"bind": item["bind_id"], "ver": version, "active": ACTIVE, "now": now})
    if not locked:
        return _use_old_or_wait(vault, sub, item, sleep, clock)
    return _refresh(vault, sub, item, owner, left, *ready)


def _refresh(vault, sub, item, owner, left, old, app, seal):
    mine = {"condition": "#lock_owner = :owner AND #bind_id = :bind", "values": {"owner": owner, "bind": item["bind_id"]}}

    def later(pause=0):
        if pause:   # 锁多留一会儿，让可能还在途中的上一次请求先有结果
            vault.update(sub, "feishu", set_={"lock_until": int(time.time()) + pause}, **mine)
        else:
            vault.update(sub, "feishu", remove=("lock_owner", "lock_until"), **mine)
        if left > STILL_USABLE:
            return old["access_token"]
        raise Unavailable("TRY_AGAIN", TRY_LATER)

    def rebind(reason):
        vault.update(sub, "feishu", set_={"status": REBIND, "reason": reason, "updated_at": int(time.time())},
                     remove=("lock_owner", "lock_until", "token_blob"), **mine)
        _log("refresh", result="rebind_required", reason=reason)
        raise Unavailable("REBIND_REQUIRED", PLEASE_REBIND)

    try:
        body = token_request({"grant_type": "refresh_token", "client_id": item["app_id"], "client_secret": app["app_secret"],
                              "refresh_token": old["refresh_token"]})
    except NotSent:
        return later()
    except TokenError as e:
        return later() if e.code in RETRYABLE_CODES else rebind(f"feishu_{e.code}")
    except Unknown as e:
        _log("refresh", result="unknown", detail=str(e))
        return later(RETRY_AFTER)

    attrs = {**token_attrs(seal, body, int(time.time())), "token_version": item.get("token_version", 0) + 1}
    # 先落库再使用。写失败会抛异常，新 token 不会被使用；租约到期后会再试一次，飞书明确回答“已使用”时才要求重新绑定。
    if not vault.update(sub, "feishu", set_=attrs, remove=("reason", "lock_owner", "lock_until"), **mine):
        raise Unavailable("TRY_AGAIN", "凭证刚刚被更改，请再试一次。")
    _log("refresh", result="ok", token_version=attrs["token_version"])
    return body["access_token"]


def _use_old_or_wait(vault, sub, item, sleep, clock):
    if item["access_expires_at"] - clock() > STILL_USABLE:
        return vault.open(sub, "feishu", item["token_blob"])["access_token"]
    deadline = clock() + WAIT
    while clock() < deadline:
        sleep(0.25)
        fresh = vault.get(sub, "feishu")
        if fresh is None or fresh["bind_id"] != item["bind_id"]:
            raise Unavailable("TRY_AGAIN", "凭证刚刚被更改，请再试一次。")
        if fresh["status"] != ACTIVE:
            raise Unavailable("REBIND_REQUIRED", PLEASE_REBIND)
        if fresh["access_expires_at"] - clock() > STILL_USABLE:
            return vault.open(sub, "feishu", fresh["token_blob"])["access_token"]
    raise Unavailable("TRY_AGAIN", TRY_LATER)


def _mark_rebind(vault, sub, item, reason):
    vault.update(sub, "feishu", condition="#bind_id = :bind AND #token_version = :ver",
                 values={"bind": item["bind_id"], "ver": item.get("token_version", 0)},
                 set_={"status": REBIND, "reason": reason, "updated_at": int(time.time())}, remove=("token_blob",))


def list_tools(token):
    """用用户自己的 token 向飞书取只读工具的真实 schema，用于核对静态 schema。"""
    from providers import FEISHU_TOOLS
    status, raw = _post(MCP_HOST, MCP_PATH, json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}),
                        {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                         "X-Lark-MCP-UAT": token, "X-Lark-MCP-Allowed-Tools": ",".join(FEISHU_TOOLS)})
    text = raw.decode("utf-8", "replace")
    if text.startswith(("event:", "data:", "id:", ":")):   # SSE 响应
        text = next((l[5:] for l in text.splitlines() if l.startswith("data:")), "")
    try:
        body = json.loads(text)
    except ValueError:
        raise Unknown(f"HTTP {status}") from None
    if not isinstance(body, dict) or "result" not in body:
        raise TokenError((body.get("error") or {}).get("code", status) if isinstance(body, dict) else status)
    return [{k: t[k] for k in ("name", "description", "inputSchema") if k in t} for t in body["result"]["tools"] if t["name"] in FEISHU_TOOLS]


def _log(event, **fields):
    print(json.dumps({"event": event, "provider": "feishu", **fields}))


