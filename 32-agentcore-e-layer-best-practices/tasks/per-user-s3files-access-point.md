---
title: "自建方案：每用户一个 S3 Files access point"
type: task
id: agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point
chapter: s6
basis: recommendation
tags: [task, volatile]
source: ["§6.2", "§6"]
---

# <a id="agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point"></a>自建方案：每用户一个 S3 Files access point
`建议` `易变：使用前复核` · 来源：§6.2、§6（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4) · 素材核对于 2026-10-28
相关：缓解：[自带文件系统是共享存储，不是按用户隔离的存储](../pitfalls/byo-fs-shared-directory.md#agentcore-e-layer-best-practices.s6.pitfall.byo-fs-shared-directory)、所属决策：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](../decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement) · 代码：[sec-6.2.code1.py](../code/sec-6.2.code1.py) · 被引用于：[每用户 access point 的隔离靠四层](../reference/iam_policy.md#agentcore-e-layer-best-practices.s6.claim.four-layer-isolation)、[Code Interpreter 文件系统按用户隔离：会话级挂载只是编排层面的隔离](../decisions/ci-filesystem-isolation.md#agentcore-e-layer-best-practices.s8.decision.ci-filesystem-isolation) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point,agentcore-e-layer-best-practices.s6.pitfall.byo-fs-shared-directory,agentcore-e-layer-best-practices.s6.decision.state-placement,agentcore-e-layer-best-practices.s6.check.per-user-ap-e2e-tests,agentcore-e-layer-best-practices.s6.check.credential-rotation-soak render: paraphrase -->
**目标**：让 Agent 的文件数据同时做到：在客户自己的 S3、按用户隔离、跨会话（跨 microVM）长期保留。这是自建方案，也是推荐做法。

**前提**：开户控制面在 VM 之外、以管理员身份运行；IdP（Cognito）签发 access token；Runtime 为 V2 并配置 VPC，用 JWT 授权器。

**步骤**：
1. 开户：在 IdP 里建用户，为这个用户建一个 access point（根目录 /users/<sha256(sub)>，创建权限 0700，POSIX 用户 1000:1000），再把"用户 → access point"的映射写进 DynamoDB。注意：用哈希做目录名，不让用户 ID 里的特殊字符进入路径，也避免两个 ID 清洗后变成同一个目录；冷启动路径上不调用 S3 Files 的控制面 API，broker 和容器都不需要建 access point 的权限。
2. 登录：用户在 IdP 登录，拿到 access token（JWT）。
3. 首个请求：浏览器带着 Bearer 和 Session ID 调用 Runtime；JWT 授权器先校验一次，Authorization 在 header allowlist 里，被转发给容器内的存储与凭证进程。注意：存储与凭证进程在参考实现源码中叫 gateway，和 AgentCore Gateway 无关。
4. 申请凭证：存储与凭证进程（root）调用 broker Lambda 并把用户 token 交给它；broker 用 IdP 校验 token，再查 DynamoDB 映射，查不到或状态不是 active 就拒绝。注意：broker 不信任调用方（执行角色谁都拿得到），只信 token。
5. 签发窄权限凭证：broker 带着会话策略 assume SessionMountRole，会话策略只允许 s3files:AccessPointArn 等于这个用户 AP 的挂载。注意：凭证最长 1 小时，因为 role chaining 签出的凭证最长只有 1 小时。
6. 挂载：把凭证写进只有 root 能读的 profile，执行 mount -t s3files -o accesspoint=…,awsprofile=…,nodirects3read。注意：nodirects3read 让所有数据都走 NFS，SessionMountRole 不需要 s3:GetObject；挂载失败就返回错误、不提供服务，不退回去用执行角色，也不退回去用本地盘。
7. 转发请求：挂载完成后才把请求转发给 agent 进程，并去掉 Authorization；agent 进程在 import 之前降权（setresgid → setresuid → PR_SET_NO_NEW_PRIVS），降权失败就直接退出。注意：存储与凭证进程记下第一个请求的 sub，之后 sub 不一致的请求一律返回 403。
8. 读写：agent 只能读写 /mnt/user，写下的文件同步到客户自己的 S3 桶。
9. 轮换：后台任务在凭证过期前 min(15 min, 剩余时间 / 4) 时重新申请，原地改写 profile，不重新挂载。注意：efs-utils 的 watchdog 续签 TLS 证书时会读到新的凭证。

**产出**：/mnt/user 对应这个用户的 access point；换会话、换 microVM，数据都还在。

**怎么验证**：运行参考实现附带的端到端测试（覆盖入口认证、没开户的用户被拒绝、agent 读不到凭证文件、跨用户的文件不可见等），预期 33/33 通过；可另按对应的检查项验证凭证轮换。

## 代码与验证

### 步骤 1 · [sec-6.2.code1.py](../code/sec-6.2.code1.py) 第 8–15 行

```python
# infra/infra.yaml：文件系统资源策略（兜底）
- Sid: DenyMountWithoutAccessPoint
  Effect: Deny
  Principal: "*"
  Action: [s3files:ClientMount, s3files:ClientWrite, s3files:ClientRootAccess]
  Condition:
    "Null":
      s3files:AccessPointArn: "true"                                     # ②
```

### 步骤 5 · [sec-6.2.code1.py](../code/sec-6.2.code1.py) 第 1–6 行

```python
# broker/handler.py：签发凭证时附带的会话策略
{ "Sid": "MountThisUsersAccessPointOnly",
  "Effect": "Allow",
  "Action": ["s3files:ClientMount", "s3files:ClientWrite"],
  "Resource": "*",
  "Condition": {"StringEquals": {"s3files:AccessPointArn": ap_arn}} }   # ①
```

- 验证：[每用户 AP 参考实现：端到端测试 33/33 通过](../checks/per-user-ap-e2e-tests.md#agentcore-e-layer-best-practices.s6.check.per-user-ap-e2e-tests)

- 验证：[凭证轮换 soak 测试：挂载一直可写](../checks/credential-rotation-soak.md#agentcore-e-layer-best-practices.s6.check.credential-rotation-soak)
