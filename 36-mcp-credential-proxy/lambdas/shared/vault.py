"""凭证库：DynamoDB + KMS 信封加密。

每次写入都用新的数据密钥做 AES-256-GCM。加密上下文 {sub, provider} 同时传给 KMS 并作为 GCM 的 AAD，
所以把 A 的密文搬到 B 的条目里，KMS 会拒绝解密。
"""
import base64
import json
import os
import re
import time
import uuid

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# 凭证状态
APP_SAVED, ACTIVE, REBIND = "app_saved", "active", "rebind_required"


class Vault:
    def __init__(self, kms, ddb, key_id=None, table=None):
        self.kms, self.ddb = kms, ddb
        self.key_id = key_id or os.environ["KMS_KEY_ARN"]
        self.table = table or os.environ["CREDENTIALS_TABLE"]

    # ---- 加解密 ----
    @staticmethod
    def _context(sub, provider):
        return {"sub": sub, "provider": provider}

    @staticmethod
    def _aad(context):
        return json.dumps(context, sort_keys=True).encode()

    def sealer(self, sub, provider):
        """先向 KMS 要好数据密钥，返回一个不再访问网络的加密函数。每个返回值只用一次。"""
        ctx = self._context(sub, provider)
        key = self.kms.generate_data_key(KeyId=self.key_id, KeySpec="AES_256", EncryptionContext=ctx)

        def seal(secret: dict) -> str:
            nonce = os.urandom(12)
            data = AESGCM(key["Plaintext"]).encrypt(nonce, json.dumps(secret).encode(), self._aad(ctx))
            return json.dumps({"v": 1, "k": _b64(key["CiphertextBlob"]), "n": _b64(nonce), "c": _b64(data)})
        return seal

    def seal(self, sub, provider, secret: dict) -> str:
        return self.sealer(sub, provider)(secret)

    def open(self, sub, provider, blob: str) -> dict:
        ctx, b = self._context(sub, provider), json.loads(blob)
        key = self.kms.decrypt(KeyId=self.key_id, CiphertextBlob=base64.b64decode(b["k"]), EncryptionContext=ctx)
        return json.loads(AESGCM(key["Plaintext"]).decrypt(base64.b64decode(b["n"]), base64.b64decode(b["c"]), self._aad(ctx)))

    # ---- 条目 ----
    def key(self, sub, provider):
        return {"sub": {"S": sub}, "provider": {"S": provider}}

    def get(self, sub, provider):
        """强一致读，不缓存：解除绑定后下一次调用立即失效。"""
        item = self.ddb.get_item(TableName=self.table, Key=self.key(sub, provider), ConsistentRead=True).get("Item")
        return _plain(item) if item else None

    def list(self, sub):
        r = self.ddb.query(TableName=self.table, KeyConditionExpression="#s = :s", ConsistentRead=True,
                           ExpressionAttributeNames={"#s": "sub"}, ExpressionAttributeValues={":s": {"S": sub}})
        return [_plain(i) for i in r["Items"]]

    def put(self, sub, provider, **attrs):
        """整条替换。每次绑定生成新的 bind_id，用来作废旧的授权流程和进行中的刷新。"""
        item = {"sub": sub, "provider": provider, "bind_id": uuid.uuid4().hex, "updated_at": int(time.time()), **attrs}
        self.ddb.put_item(TableName=self.table, Item=_typed(item))
        return item

    def delete(self, sub, provider):
        self.ddb.delete_item(TableName=self.table, Key=self.key(sub, provider))

    def update(self, sub, provider, *, condition, values, set_=None, remove=()):
        """条件更新；条件不成立时返回 False。condition 里用 #属性名 和 :值名。"""
        set_ = set_ or {}
        names = {f"#{k}": k for k in (*set_, *remove, *re.findall(r"#(\w+)", condition))}
        expr = ("SET " + ", ".join(f"#{k} = :set_{k}" for k in set_)) if set_ else ""
        if remove:
            expr += " REMOVE " + ", ".join(f"#{k}" for k in remove)
        try:
            self.ddb.update_item(
                TableName=self.table, Key=self.key(sub, provider), UpdateExpression=expr.strip(), ConditionExpression=condition,
                ExpressionAttributeNames=names,
                ExpressionAttributeValues=_typed({**{f":set_{k}": v for k, v in set_.items()}, **{f":{k}": v for k, v in values.items()}}))
            return True
        except self.ddb.exceptions.ConditionalCheckFailedException:
            return False


def mask(secret: str) -> str:
    """只露出末尾 4 位；太短的值完全不露。"""
    return "••••" + (secret[-4:] if len(secret) >= 12 else "")


def _b64(b):
    return base64.b64encode(b).decode()


def _typed(d):
    return {k: {"N": str(v)} if isinstance(v, int) else {"S": v} for k, v in d.items()}


def _plain(item):
    return {k: int(v["N"]) if "N" in v else v["S"] for k, v in item.items()}
