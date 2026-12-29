"""HTTP API（payload v2）的小工具。sub 只取自 JWT 授权器验证过的 claims。"""
import base64
import json


class HttpError(Exception):
    def __init__(self, status, code, message):
        super().__init__(code)
        self.status, self.code, self.message = status, code, message


def subject(event):
    claims = event["requestContext"]["authorizer"]["jwt"]["claims"]
    if claims.get("token_use") != "access" or not claims.get("sub"):
        raise HttpError(401, "unauthorized", "请重新登录")
    return claims["sub"]


def body(event, *fields):
    """只接受恰好包含 fields 的 JSON 对象，值都是字符串。"""
    raw = event.get("body") or ""
    try:
        data = json.loads(base64.b64decode(raw) if event.get("isBase64Encoded") else raw)
    except ValueError:
        data = None
    if not isinstance(data, dict) or set(data) != set(fields) or not all(isinstance(v, str) for v in data.values()):
        raise HttpError(400, "invalid_request", "请求内容不正确")
    return data


def reply(status, data):
    return {"statusCode": status, "headers": {"content-type": "application/json", "cache-control": "no-store"},
            "body": json.dumps(data, ensure_ascii=False)}


def serve(event, routes):
    """按 routeKey 分派；日志只有路由、状态码和错误代号。"""
    key = event.get("routeKey")
    code = None
    try:
        status, data = 200, routes[key](event, subject(event))
    except HttpError as e:
        status, code, data = e.status, e.code, {"error": e.code, "message": e.message}
    except Exception as e:
        status, code, data = 500, type(e).__name__, {"error": "internal", "message": "服务暂时不可用，请稍后再试"}
    print(json.dumps({"event": "api", "route": key, "status": status, "code": code}))
    return reply(status, data)
