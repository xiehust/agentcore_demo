"""飞书授权：发起授权、用授权码换 token、核对工具 schema。

state 绑定 sub 和当次的 bind_id，10 分钟有效，只能用一次；库里只存它的哈希。PKCE 用 S256。
"""
import base64
import hashlib
import os
import secrets
import time

import boto3

import feishu
import web
from vault import Vault

vault = Vault(boto3.client("kms"), boto3.client("dynamodb")) if "KMS_KEY_ARN" in os.environ else None
STATE_TTL = 600


class States:
    def __init__(self, ddb, table=None):
        self.ddb, self.table = ddb, table or os.environ["STATES_TABLE"]

    @staticmethod
    def _key(state):
        return {"state_hash": {"S": hashlib.sha256(state.encode()).hexdigest()}}

    def save(self, state, sub, bind_id, verifier_blob):
        self.ddb.put_item(TableName=self.table, ConditionExpression="attribute_not_exists(state_hash)", Item={
            **self._key(state), "sub": {"S": sub}, "bind_id": {"S": bind_id}, "verifier": {"S": verifier_blob},
            "expires_at": {"N": str(int(time.time()) + STATE_TTL)}})

    def consume(self, state, sub):
        """原子地“检查并删除”。state 不存在、过期、已用过或属于别人时返回 None；属于别人时不会删掉它。"""
        try:
            old = self.ddb.delete_item(
                TableName=self.table, Key=self._key(state), ReturnValues="ALL_OLD",
                ConditionExpression="#s = :s AND expires_at > :now", ExpressionAttributeNames={"#s": "sub"},
                ExpressionAttributeValues={":s": {"S": sub}, ":now": {"N": str(int(time.time()))}})["Attributes"]
        except self.ddb.exceptions.ConditionalCheckFailedException:
            return None
        return {"bind_id": old["bind_id"]["S"], "verifier": old["verifier"]["S"]}


def make_routes(store, states):
    def start(_event, sub):
        item = store.get(sub, "feishu")
        if item is None:
            raise web.HttpError(409, "not_bound", "请先保存飞书应用 ID 和密钥")
        state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        states.save(state, sub, item["bind_id"], store.seal(sub, "feishu", {"verifier": verifier}))
        return {"authorize_url": feishu.authorize_url(item["app_id"], os.environ["REDIRECT_URI"], state, challenge)}

    def complete(event, sub):
        data = web.body(event, "code", "state")
        saved = states.consume(data["state"], sub) if 0 < len(data["state"]) <= 200 and 0 < len(data["code"]) <= 2000 else None
        item = store.get(sub, "feishu") if saved else None
        if item is None or item["bind_id"] != saved["bind_id"]:
            raise web.HttpError(400, "invalid_state", "授权请求无效或已过期，请重新点授权")
        verifier = store.open(sub, "feishu", saved["verifier"])["verifier"]
        try:
            stored = feishu.exchange_code(store, sub, item, data["code"], verifier, os.environ["REDIRECT_URI"])
        except feishu.TokenError as e:
            raise web.HttpError(400, f"feishu_{e.code}", f"飞书拒绝了这次授权（错误码 {e.code}），请检查应用 ID、密钥和权限") from None
        except (feishu.NotSent, feishu.Unknown):
            raise web.HttpError(502, "feishu_unreachable", "暂时连不上飞书，请重新点授权") from None
        if not stored:
            raise web.HttpError(409, "changed", "授权期间凭证被更改，请重新点授权")
        return {"status": "active"}

    def tools(_event, sub):
        item = store.get(sub, "feishu")
        if item is None:
            raise web.HttpError(409, "not_bound", "请先绑定飞书")
        try:
            return {"tools": feishu.list_tools(feishu.access_token(store, sub, item))}
        except feishu.Unavailable as e:
            raise web.HttpError(409, e.code.lower(), e.message) from None
        except feishu.TokenError as e:
            raise web.HttpError(502, f"feishu_{e.code}", f"飞书拒绝返回工具列表（错误码 {e.code}）") from None
        except (feishu.NotSent, feishu.Unknown):
            raise web.HttpError(502, "feishu_unreachable", "暂时连不上飞书，请稍后再试") from None

    return {"POST /oauth/feishu/start": start, "POST /oauth/feishu/complete": complete, "GET /oauth/feishu/tools": tools}


def handler(event, _context):
    return web.serve(event, make_routes(vault, States(vault.ddb)))
