"""删除一套部署。只删状态文件里记录过的资源，可重复运行。

    python cleanup.py [--prefix mcp-cred-proxy] [--yes]
"""
import argparse
import shutil
import time

from botocore.exceptions import ClientError

from common import GONE, HERE, Deployment, add_args, locate, retry

# 资源还在创建或更新时不能删，等它停下来
BUSY = {"ConflictException", "ResourceConflictException", "ResourceInUseException"}

ORDER = ["runtime", "gateway_target", "gateway", "http_api", "function_url", "lambda", "user_pool", "table", "bucket", "role", "kms_key", "log_group"]


def gone(fn, **kw):
    """资源不存在时返回 True。"""
    try:
        r = retry(lambda: fn(**kw), BUSY, tries=150, delay=2)
        return r.get("status") == "DELETED"
    except ClientError as e:
        if e.response["Error"]["Code"] in GONE:
            return True
        raise


def until_gone(fn, **kw):
    for _ in range(150):
        if gone(fn, **kw):
            return
        time.sleep(2)
    raise SystemExit(f"等待删除超时：{kw}")


def delete(d, r):
    c, kind, name = d.client, r["kind"], r["name"]
    ctl = c("bedrock-agentcore-control")
    if kind == "runtime":
        gone(ctl.delete_agent_runtime, agentRuntimeId=r["id"])
        until_gone(ctl.get_agent_runtime, agentRuntimeId=r["id"])
        prefix = f"/aws/bedrock-agentcore/runtimes/{r['id']}-"   # 由服务自动创建，名字含本 runtime 的唯一 ID
        for g in c("logs").describe_log_groups(logGroupNamePrefix=prefix)["logGroups"]:
            gone(c("logs").delete_log_group, logGroupName=g["logGroupName"])
    elif kind == "gateway_target":
        gone(ctl.delete_gateway_target, gatewayIdentifier=r["gateway"], targetId=r["id"])
        until_gone(ctl.get_gateway_target, gatewayIdentifier=r["gateway"], targetId=r["id"])
    elif kind == "gateway":
        gone(ctl.delete_gateway, gatewayIdentifier=r["id"])
        until_gone(ctl.get_gateway, gatewayIdentifier=r["id"])
    elif kind == "http_api":
        gone(c("apigatewayv2").delete_api, ApiId=r["id"])
    elif kind == "function_url":
        gone(c("lambda").delete_function_url_config, FunctionName=name)
    elif kind == "lambda":
        gone(c("lambda").delete_function, FunctionName=name)
    elif kind == "user_pool":
        gone(c("cognito-idp").delete_user_pool, UserPoolId=r["id"])
    elif kind == "table":
        gone(c("dynamodb").delete_table, TableName=name)
        until_gone(c("dynamodb").describe_table, TableName=name)
    elif kind == "bucket":
        gone(c("s3").delete_object, Bucket=name, Key="agent.zip")
        gone(c("s3").delete_bucket, Bucket=name)
    elif kind == "role":
        gone(c("iam").delete_role_policy, RoleName=name, PolicyName="inline")
        gone(c("iam").delete_role, RoleName=name)
    elif kind == "kms_key":
        if gone(c("kms").describe_key, KeyId=r["arn"]):
            return
        if c("kms").describe_key(KeyId=r["arn"])["KeyMetadata"]["KeyState"] != "PendingDeletion":
            c("kms").schedule_key_deletion(KeyId=r["arn"], PendingWindowInDays=7)
    elif kind == "log_group":
        gone(c("logs").delete_log_group, logGroupName=name)
    else:
        raise SystemExit(f"不认识的资源类型：{kind}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_args(ap)
    ap.add_argument("--yes", action="store_true", help="不再询问")
    args = ap.parse_args()
    d = Deployment(args)
    if not d.path.exists():
        raise SystemExit(f"没有找到 {d.path.name}，没有可删的东西")
    d.account   # 核对账号，不一致会停止
    items = sorted(d.data["resources"], key=lambda r: ORDER.index(r["kind"]))
    print(f"将删除前缀 {d.prefix} 的 {len(items)} 项资源，用户保存的凭证会一并删除：")
    for r in items:
        print(f"  {r['kind']:15} {r['name']}")
    if not args.yes and input("输入前缀确认删除：").strip() != d.prefix:
        raise SystemExit("已取消")
    for r in items:
        if r.get("pending"):           # 上次部署中断在这里，不确定建成没有
            found = locate(d, r)
            if found is None:
                d.data["resources"].remove(r)
                d.save()
                print(f"  - {r['kind']} {r['name']}（没有建成，或不是本部署建的，不处理）")
                continue
            r.update(found)
        delete(d, r)
        d.data["resources"].remove(r)
        d.save()
        print(f"  - {r['kind']} {r['name']}" + ("（7 天后销毁，期间不可用）" if r["kind"] == "kms_key" else ""))
    d.path.unlink()
    d.path.with_suffix(".tmp").unlink(missing_ok=True)
    shutil.rmtree(HERE / ".build" / d.prefix, ignore_errors=True)
    print("清理完成")


if __name__ == "__main__":
    main()
