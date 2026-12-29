"""管理命令：建用户、发示例 API key、核对飞书工具 schema。

    python admin.py add-user alice            建登录用户，密码只显示一次
    python admin.py delete-user alice         删除登录用户
    python admin.py issue-key alice           在示例服务 Acme 建一个账户并发 API key，只显示一次
    python admin.py feishu-schema alice       用 alice 已绑定的飞书凭证取真实 schema，与静态 schema 比较
    python admin.py feishu-schema alice --apply   把真实 schema 写进 feishu_tools.json 并更新 Gateway target
"""
import argparse
import getpass
import hashlib
import json
import random
import secrets
import sys

import httpx

from common import HERE, add_args, require, wait

sys.path.insert(0, str(HERE / "lambdas" / "shared"))
from providers import PROVIDERS  # noqa: E402

GOODS = [("机械键盘", 599), ("显示器支架", 329), ("降噪耳机", 1299), ("人体工学椅", 2180), ("便携投影仪", 1899), ("手冲咖啡壶", 268), ("登山背包", 745), ("电子墨水屏", 990)]


def new_password():
    return "Aa1" + secrets.token_urlsafe(18)


def add_user(d, name):
    cog, pool, password = d.client("cognito-idp"), d.out["user_pool_id"], new_password()
    try:
        cog.admin_create_user(UserPoolId=pool, Username=name, MessageAction="SUPPRESS")
    except cog.exceptions.UsernameExistsException:
        raise SystemExit(f"用户 {name} 已存在；要重设密码请先 delete-user（会换一个新身份，需要重新绑定凭证）") from None
    cog.admin_set_user_password(UserPoolId=pool, Username=name, Password=password, Permanent=True)
    return password


def delete_user(d, name):
    """同时删除该用户保存的凭证，避免留下无主密文。"""
    cog, pool, ddb = d.client("cognito-idp"), d.out["user_pool_id"], d.client("dynamodb")
    sub = next(a["Value"] for a in cog.admin_get_user(UserPoolId=pool, Username=name)["UserAttributes"] if a["Name"] == "sub")
    for provider in PROVIDERS:
        ddb.delete_item(TableName=f"{d.prefix}-credentials", Key={"sub": {"S": sub}, "provider": {"S": provider}})
    cog.admin_delete_user(UserPoolId=pool, Username=name)


def issue_key(d, account):
    key, rnd = "acme_" + secrets.token_urlsafe(32), random.Random()   # rnd 只用来编示例订单
    orders = [{"order_id": f"A-{n}", "item": g, "amount_cny": p, "status": rnd.choice(["待发货", "已发货", "已签收"])}
              for n, (g, p) in zip(sorted(rnd.sample(range(1000, 9999), 3)), rnd.sample(GOODS, 3))]
    d.client("dynamodb").put_item(TableName=f"{d.prefix}-acme", Item={
        "key_hash": {"S": hashlib.sha256(key.encode()).hexdigest()}, "account": {"S": account}, "orders": {"S": json.dumps(orders, ensure_ascii=False)}})
    return key, orders


def login(d, name, password, purpose):
    return d.client("cognito-idp").initiate_auth(ClientId=d.out[f"{purpose}_client_id"], AuthFlow="USER_PASSWORD_AUTH", AuthParameters={
        "USERNAME": name, "PASSWORD": password})["AuthenticationResult"]


def feishu_schema(d, name, apply):
    from deploy import target_spec
    token = login(d, name, getpass.getpass(f"{name} 的登录密码："), "api")["AccessToken"]
    r = httpx.get(d.out["api_url"] + "/oauth/feishu/tools", headers={"Authorization": f"Bearer {token}"}, timeout=30)
    if r.status_code != 200:
        raise SystemExit(f"没有取到：{r.json().get('message', r.status_code)}")
    path = HERE / "feishu_tools.json"
    current = {t["name"]: t for t in json.loads(path.read_text())["tools"]}
    live = {t["name"]: t for t in r.json()["tools"]}
    same = True
    for tool in sorted(current | live):
        for field, label in (("inputSchema", "参数"), ("description", "说明")):    # 说明会进入模型上下文，也要人看过再更新
            a, b = current.get(tool, {}).get(field), live.get(tool, {}).get(field)
            same &= a == b
            print(f"{tool}：{label}{'一致' if a == b else '不同'}")
            if a != b:
                print("  静态：", json.dumps(a, ensure_ascii=False), "\n  实际：", json.dumps(b, ensure_ascii=False))
    if set(live) != set(current):
        raise SystemExit("飞书返回的工具与白名单不一致，没有更新。请检查应用权限。")
    if apply:
        path.write_text(json.dumps({"tools": [live[n] for n in current]}, ensure_ascii=False, indent=2) + "\n")
        ctl, t = d.client("bedrock-agentcore-control"), d.find("gateway_target", "feishu")
        ctl.update_gateway_target(gatewayIdentifier=t["gateway"], targetId=t["id"], **target_spec("feishu", None, d.region))
        wait(lambda: ctl.get_gateway_target(gatewayIdentifier=t["gateway"], targetId=t["id"]))
        print("已更新 feishu_tools.json 和 Gateway target")
    elif not same:
        print("确认无误后加 --apply 更新")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["add-user", "delete-user", "issue-key", "feishu-schema"])
    ap.add_argument("name")
    ap.add_argument("--apply", action="store_true")
    add_args(ap)
    args = ap.parse_args()
    d = require(args)
    d.account
    if args.command == "add-user":
        print(f"用户名：{args.name}\n密码：{add_user(d, args.name)}\n（只显示这一次）")
    elif args.command == "delete-user":
        delete_user(d, args.name)
        print("已删除用户和他保存的凭证")
    elif args.command == "issue-key":
        print(f"Acme 账户：{args.name}\nAPI key：{issue_key(d, args.name)[0]}\n（只显示这一次，填到网页“我的凭证”里）")
    else:
        feishu_schema(d, args.name, args.apply)


if __name__ == "__main__":
    main()
