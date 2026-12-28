"""示例第三方 MCP 服务“Acme 订单”。

Function URL 用 AWS_IAM，只有 Gateway 角色能调用；服务自己再校验每个用户的 X-Api-Key，决定返回哪个账户的数据。
库里只存 key 的 SHA-256（key 是 256 位随机数，不需要慢哈希）。
"""
import base64
import hashlib
import json
import os

import boto3

ddb = boto3.client("dynamodb") if "ACME_TABLE" in os.environ else None
ID = {"type": "object", "properties": {"order_id": {"type": "string", "description": "订单号，例如 A-1042"}}, "required": ["order_id"]}
TOOLS = [
    {"name": "list-orders", "description": "列出当前 API key 所属账户的全部订单。", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "get-order", "description": "按订单号查询一笔订单的明细。", "inputSchema": ID},
    # 后端确实提供写工具，用来证明网关的白名单会挡住它。
    {"name": "cancel-order", "description": "取消订单。", "inputSchema": ID},
]


def account(api_key):
    if not api_key:
        return None
    item = ddb.get_item(TableName=os.environ["ACME_TABLE"], Key={"key_hash": {"S": hashlib.sha256(api_key.encode()).hexdigest()}},
                        ConsistentRead=True).get("Item")
    return {"account": item["account"]["S"], "orders": json.loads(item["orders"]["S"])} if item else None


def call(acct, name, args):
    if name == "list-orders":
        return acct
    order = next((o for o in acct["orders"] if o["order_id"] == args.get("order_id")), None)
    if order is None:
        return None
    return {"account": acct["account"], **order, **({"status": "已取消"} if name == "cancel-order" else {})}


def reply(status, body=None):
    return {"statusCode": status, "headers": {"content-type": "application/json"}, "body": json.dumps(body, ensure_ascii=False) if body else ""}


def handler(event, _context):
    http = event["requestContext"]["http"]["method"]
    if http != "POST":
        return reply(405)
    raw = event.get("body") or ""
    try:
        req = json.loads(base64.b64decode(raw) if event.get("isBase64Encoded") else raw)
        method, rid, params = req["method"], req.get("id"), req.get("params") or {}
    except (ValueError, KeyError, TypeError, AttributeError):
        return reply(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
    headers = event.get("headers") or {}
    acct = account(headers.get("x-api-key"))
    print(json.dumps({"event": "mcp", "method": method, "tool": params.get("name"), "key_ok": acct is not None,
                      "foreign_headers": sorted(h for h in headers if "lark" in h or h == "authorization")}))
    if acct is None:
        return reply(401, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32001, "message": "invalid api key"}})
    if rid is None:
        return reply(202)
    if method == "initialize":
        result = {"protocolVersion": params.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                  "serverInfo": {"name": "acme-orders", "version": "1.0.0"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call" and params.get("name") in {t["name"] for t in TOOLS}:
        data = call(acct, params["name"], params.get("arguments") or {})
        text = json.dumps(data, ensure_ascii=False) if data else "没有这笔订单"
        result = {"content": [{"type": "text", "text": text}], "isError": data is None}
    else:
        return reply(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}})
    return reply(200, {"jsonrpc": "2.0", "id": rid, "result": result})
