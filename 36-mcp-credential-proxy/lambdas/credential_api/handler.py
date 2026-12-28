"""凭证配置 API：只写不读。这个函数的角色没有 kms:Decrypt，所以即使代码有漏洞也还原不出凭证。"""
import os
import re

import boto3

import web
from feishu import PLEASE_REBIND, SCOPES
from providers import PROVIDERS
from vault import ACTIVE, APP_SAVED, REBIND, Vault, mask

vault = Vault(boto3.client("kms"), boto3.client("dynamodb")) if "KMS_KEY_ARN" in os.environ else None
APP_ID = re.compile(r"cli_[A-Za-z0-9]{8,64}")
APP_SECRET = re.compile(r"[A-Za-z0-9_-]{16,128}")
API_KEY = re.compile(r"[\x21-\x7e]{16,512}")   # 可打印 ASCII、无空白，杜绝请求头注入


def view(item):
    """只返回状态和掩码，不返回密文、bind_id 或锁信息。"""
    out = {k: item[k] for k in ("status", "mask", "app_id_mask", "updated_at", "access_expires_at", "refresh_expires_at") if k in item}
    if item["status"] == APP_SAVED:
        out["message"] = "应用已保存，还差一步：去飞书授权。"
    elif item["status"] == REBIND:
        out["message"] = PLEASE_REBIND
    elif item["provider"] == "feishu" and not item.get("refresh_expires_at"):
        out["message"] = "飞书没有返回刷新令牌，授权约 2 小时后失效。请为应用开通 offline_access 权限后重新授权。"
    return out


def make_routes(store):
    def list_(_event, sub):
        return {"credentials": {i["provider"]: view(i) for i in store.list(sub)},
                "feishu": {"redirect_uri": os.environ["REDIRECT_URI"], "scopes": list(SCOPES)}}

    def provider(event):
        name = event["pathParameters"]["provider"]
        if name not in PROVIDERS:
            raise web.HttpError(404, "unknown_provider", "没有这个服务")
        return name

    def put(event, sub):
        name = provider(event)
        if name == "feishu":
            data = web.body(event, "app_id", "app_secret")
            app_id, secret = data["app_id"].strip(), data["app_secret"].strip()
            if not APP_ID.fullmatch(app_id):
                raise web.HttpError(400, "invalid_app_id", "应用 ID 格式不对，应以 cli_ 开头")
            if not APP_SECRET.fullmatch(secret):
                raise web.HttpError(400, "invalid_app_secret", "应用密钥格式不对，请从飞书后台重新复制")
            item = store.put(sub, name, status=APP_SAVED, app_id=app_id, app_id_mask=f"{app_id[:6]}••••{app_id[-4:]}",
                             mask=mask(secret), secret_blob=store.seal(sub, name, {"app_secret": secret}))
        else:
            key = web.body(event, "api_key")["api_key"].strip()
            if not API_KEY.fullmatch(key):
                raise web.HttpError(400, "invalid_api_key", "API key 应为 16–512 个字符，不含空格")
            item = store.put(sub, name, status=ACTIVE, mask=mask(key), secret_blob=store.seal(sub, name, {"api_key": key}))
        return view(item)

    def delete(event, sub):
        store.delete(sub, provider(event))
        return {"status": "unbound"}

    return {"GET /credentials": list_, "PUT /credentials/{provider}": put, "DELETE /credentials/{provider}": delete}


def handler(event, _context):
    return web.serve(event, make_routes(vault))
