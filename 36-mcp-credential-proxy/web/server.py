"""本机网页服务：登录、绑定凭证、聊天。只监听 127.0.0.1，没有改监听地址的选项。

    python web/server.py [--prefix mcp-cred-proxy]    然后打开 http://localhost:8765

登录令牌只放在本进程内存里，浏览器只拿到一个 HttpOnly 的会话 cookie；用户填的密钥只是经过这里转给凭证 API，不落盘、不写日志。
"""
import argparse
import json
import pathlib
import secrets
import sys
import time
import urllib.parse
from contextlib import asynccontextmanager

import boto3
import httpx
import uvicorn
from botocore import UNSIGNED
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.responses import FileResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import add_args, require  # noqa: E402

RENEW_AHEAD = 120          # access token 剩余不足 2 分钟就续期
SESSION_HOURS = 8
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
    "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store",
}


class LoginRequired(Exception):
    pass


class LoginUnavailable(Exception):
    """暂时连不上登录服务。用户的会话仍然有效，不登出。"""


# 这些才说明登录真的失效了；限流、断网等都是暂时的。
SESSION_ENDED = {"NotAuthorizedException", "UserNotFoundException", "UserNotConfirmedException", "PasswordResetRequiredException"}


class Web:
    def __init__(self, out, region):
        self.out, self.region = out, region
        self.port = out["port"]
        self.cookie = f"mcpcred_{self.port}"
        self.sessions = {}
        self.cognito = boto3.client("cognito-idp", region_name=region, config=Config(signature_version=UNSIGNED))
        self.http = httpx.AsyncClient(timeout=httpx.Timeout(40, read=180))
        self.runtime_url = f"https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{urllib.parse.quote(out['runtime_arn'], safe='')}/invocations?qualifier=DEFAULT"

    # ---- 会话 ----
    def _auth(self, purpose, flow, **params):
        """purpose 是 chat（token 会交给 Agent）或 api（只在本进程里用来管理凭证），两种 token 互不通用。"""
        r = self.cognito.initiate_auth(ClientId=self.out[f"{purpose}_client_id"], AuthFlow=flow, AuthParameters=params)
        if "AuthenticationResult" not in r:
            raise LoginRequired
        a = r["AuthenticationResult"]
        return {"access": a["AccessToken"], "expires": time.time() + a["ExpiresIn"], **({"refresh": a["RefreshToken"]} if "RefreshToken" in a else {})}

    def session(self, request):
        s = self.sessions.get(request.cookies.get(self.cookie, ""))
        if not s or s["until"] < time.time():
            raise LoginRequired
        return s

    async def token(self, request, purpose):
        """返回有效的 access token，快到期时用 refresh token 续期。"""
        s = self.session(request)[purpose]
        if s["expires"] - time.time() < RENEW_AHEAD:
            try:
                s.update(await run_in_threadpool(self._auth, purpose, "REFRESH_TOKEN_AUTH", REFRESH_TOKEN=s["refresh"]))
            except (ClientError, BotoCoreError) as e:
                if isinstance(e, ClientError) and e.response["Error"]["Code"] in SESSION_ENDED:
                    self.sessions.pop(request.cookies.get(self.cookie, ""), None)
                    raise LoginRequired from None
                if s["expires"] <= time.time():
                    raise LoginUnavailable from None
        return s["access"]

    async def login(self, request):
        data = await body(request)
        user, password = data.get("username"), data.get("password")
        if not isinstance(user, str) or not isinstance(password, str) or not user or not password:
            return fail(400, "请输入用户名和密码")
        try:
            tokens = {p: await run_in_threadpool(self._auth, p, "USER_PASSWORD_AUTH", USERNAME=user, PASSWORD=password) for p in ("chat", "api")}
        except BotoCoreError:
            raise LoginUnavailable from None
        except (ClientError, LoginRequired) as e:
            limited = isinstance(e, ClientError) and e.response["Error"]["Code"] in ("TooManyRequestsException", "LimitExceededException")
            return fail(429 if limited else 401, "尝试次数过多，请稍后再试" if limited else "用户名或密码不对")
        sid = secrets.token_urlsafe(32)
        self.sessions[sid] = {**tokens, "user": user, "chat_id": new_chat(), "until": time.time() + SESSION_HOURS * 3600}
        r = JSONResponse({"user": user})
        r.set_cookie(self.cookie, sid, httponly=True, samesite="lax", path="/")   # Lax：从飞书跳回来时要能带上
        return r

    async def logout(self, request):
        s = self.sessions.pop(request.cookies.get(self.cookie, ""), None)
        for purpose in ("chat", "api") if s else ():
            try:
                await run_in_threadpool(self.cognito.revoke_token, Token=s[purpose]["refresh"], ClientId=self.out[f"{purpose}_client_id"])
            except (ClientError, BotoCoreError):
                pass
        r = JSONResponse({})
        r.delete_cookie(self.cookie, path="/")
        return r

    async def whoami(self, request):
        await self.token(request, "api")
        return JSONResponse({"user": self.session(request)["user"]})

    # ---- 凭证 API ----
    async def api(self, request, method, path, data=None):
        token = await self.token(request, "api")
        return await self.http.request(method, self.out["api_url"] + path, json=data, headers={"Authorization": f"Bearer {token}"})

    async def relay(self, request, method, path, data=None):
        try:
            r = await self.api(request, method, path, data)
            payload = r.json()
        except (httpx.HTTPError, ValueError):
            return fail(502, "连不上凭证服务，请稍后再试")
        if r.status_code == 401:
            raise LoginRequired
        return JSONResponse(payload, r.status_code)

    async def credentials(self, request):
        return await self.relay(request, "GET", "/credentials")

    async def credential(self, request):
        path = f"/credentials/{urllib.parse.quote(request.path_params['provider'], safe='')}"
        return await self.relay(request, request.method, path, await body(request) if request.method == "PUT" else None)

    async def oauth_start(self, request):
        return await self.relay(request, "POST", "/oauth/feishu/start")

    async def callback(self, request):
        """飞书跳回本机。把 code、state 和当前用户的 JWT 一起交给 API，再跳到干净的地址。"""
        q = request.query_params
        try:
            self.session(request)
            if q.get("error"):
                result = "denied"
            else:
                r = await self.api(request, "POST", "/oauth/feishu/complete", {"code": q.get("code", ""), "state": q.get("state", "")})
                result = "ok" if r.status_code == 200 else "state" if r.json().get("error") in ("invalid_state", "changed") else "failed"
        except LoginRequired:
            result = "login"
        except (LoginUnavailable, httpx.HTTPError, ValueError):
            result = "error"
        return RedirectResponse(f"/?feishu={result}", 303)

    # ---- 聊天 ----
    async def chat(self, request):
        token, s = await self.token(request, "chat"), self.session(request)
        prompt = (await body(request)).get("prompt")
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 4000:
            return fail(400, "消息不能为空，也不能超过 4000 字")
        return StreamingResponse(self._stream(token, s["chat_id"], prompt), media_type="text/event-stream")

    async def _stream(self, token, chat, prompt):
        headers = {"Authorization": f"Bearer {token}", "Accept": "text/event-stream", "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id": chat}
        try:
            async with self.http.stream("POST", self.runtime_url, json={"prompt": prompt}, headers=headers) as r:
                if r.status_code != 200:
                    yield event("请求过多，请稍后再试" if r.status_code == 429 else f"Agent 没有接受请求（HTTP {r.status_code}）")
                    return
                async for line in r.aiter_lines():
                    if line.startswith("data: "):
                        yield line + "\n\n"
        except httpx.HTTPError:
            yield event("与 Agent 的连接中断，请重试")

    async def reset(self, request):
        self.session(request)["chat_id"] = new_chat()
        return JSONResponse({})


def new_chat():
    return f"chat-{secrets.token_hex(20)}"


def event(message):
    return "data: " + json.dumps({"type": "error", "message": message}, ensure_ascii=False) + "\n\n"


def fail(status, message):
    return JSONResponse({"message": message}, status)


async def body(request):
    try:
        data = await request.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


class Guard:
    """本机服务也要防别的网站：校验 Host（防 DNS 重绑定），写请求校验 Origin 和自定义头（防 CSRF）。"""

    def __init__(self, app, port):
        self.app, self.port = app, port
        self.origin = f"http://localhost:{port}"

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        h = {k.decode().lower(): v.decode("latin-1") for k, v in scope["headers"]}
        host, path = h.get("host", ""), scope["path"]
        reject = None
        if host == f"127.0.0.1:{self.port}" and scope["method"] == "GET" and not path.startswith("/api/"):
            reject = RedirectResponse(self.origin + "/", 307)     # 统一用 localhost，cookie 才能和飞书回调对上
        elif host != f"localhost:{self.port}":
            reject = Response("bad host", 421)
        elif path.startswith("/api/") and h.get("x-requested-with") != "mcp-cred":
            reject = fail(403, "请求来源不正确")
        elif scope["method"] not in ("GET", "HEAD") and h.get("origin") != self.origin:
            reject = fail(403, "请求来源不正确")

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                message["headers"] = [*(x for x in message.get("headers", []) if x[0].lower() != b"cache-control"), *((k.encode(), v.encode()) for k, v in HEADERS.items())]
            await send(message)
        await (reject or self.app)(scope, receive, send_with_headers)


def make_app(out, region):
    web = Web(out, region)

    async def index(_):
        return FileResponse(HERE / "static/index.html")

    async def login_required(_request, _exc):
        return fail(401, "登录已过期，请重新登录")

    async def login_unavailable(_request, _exc):
        return fail(503, "暂时连不上登录服务，请稍后再试")

    @asynccontextmanager
    async def lifespan(_app):
        yield
        await web.http.aclose()
    app = Starlette(lifespan=lifespan, exception_handlers={LoginRequired: login_required, LoginUnavailable: login_unavailable}, routes=[
        Route("/", index), Route("/callback", web.callback), Mount("/static", StaticFiles(directory=HERE / "static")),
        Route("/api/session", web.whoami), Route("/api/login", web.login, methods=["POST"]), Route("/api/logout", web.logout, methods=["POST"]),
        Route("/api/credentials", web.credentials), Route("/api/credentials/{provider}", web.credential, methods=["PUT", "DELETE"]),
        Route("/api/oauth/feishu/start", web.oauth_start, methods=["POST"]),
        Route("/api/chat", web.chat, methods=["POST"]), Route("/api/chat/reset", web.reset, methods=["POST"]),
    ])
    app.state.web = web
    return Guard(app, web.port)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_args(ap)
    d = require(ap.parse_args())
    print(f"打开 http://localhost:{d.out['port']}   （Ctrl+C 停止）")
    # 不写访问日志：/callback 的地址里有授权码。
    uvicorn.run(make_app(d.out, d.region), host="127.0.0.1", port=d.out["port"], access_log=False, log_level="warning")


if __name__ == "__main__":
    main()
