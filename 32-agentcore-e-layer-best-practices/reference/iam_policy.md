---
title: "参考：IAM 策略（`iam_policy`）"
type: reference
kind: iam_policy
---

# 参考：IAM 策略（`iam_policy`）

本页汇总素材中 `iam_policy` 类的 4 条事实，同一对象的事实排在一起。值和名称照抄素材；总表下面是每条的原文陈述。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [`DenyUserIdDelegation`](#agentcore-e-layer-best-practices.s3.claim.deny-user-id-delegation) |  |  | `官方` | §3.4 |
| [VPC 终端节点 policy](#agentcore-e-layer-best-practices.s4.claim.vpce-policy-oauth) |  |  | `官方` | §4.6 |
| [SessionMountRole 会话策略 + S3 Files 文件系统策略](#agentcore-e-layer-best-practices.s6.claim.four-layer-isolation) |  |  | `建议` | §6.2 |
| [browser-profile 资源按 profile ID 或 tag 限定](#agentcore-e-layer-best-practices.s9.claim.profile-scope-by-id-or-tag) |  |  | `推断` `易变：使用前复核` | §9.3 |

## 条目

### <a id="agentcore-e-layer-best-practices.s3.claim.deny-user-id-delegation"></a>`DenyUserIdDelegation`
`官方` · 来源：§3.4（从 Demo 到 10 万用户：AgentC…）
代码：[sec-3.4.code1.json](../code/sec-3.4.code1.json) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.deny-user-id-delegation render: verbatim -->
不需要 User-Id header 的 Runtime，显式 Deny bedrock-agentcore:InvokeAgentRuntimeForUser（示例 Sid DenyUserIdDelegation，Resource 为 runtime/*）；一直有 JWT 的工作负载，同时 Deny GetWorkloadAccessTokenForUserId。

### <a id="agentcore-e-layer-best-practices.s4.claim.vpce-policy-oauth"></a>VPC 终端节点 policy
`官方` · 来源：§4.6（从 Demo 到 10 万用户：AgentC…）
原表：[sec-4.6.tbl1](../tables/sec-4.6.tbl1.md) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.vpce-policy-oauth render: verbatim -->
VPC 终端节点 policy 只能按 IAM 主体限制；OAuth 调用要把 Principal 设为 *，靠 JWT 授权器把关。

### <a id="agentcore-e-layer-best-practices.s6.claim.four-layer-isolation"></a>SessionMountRole 会话策略 + S3 Files 文件系统策略
`建议` · 来源：§6.2（从 Demo 到 10 万用户：AgentC…）
相关：属于：[自建方案：每用户一个 S3 Files access point](../tasks/per-user-s3files-access-point.md#agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point)、验证方法：[root 攻击测试：拿到 root 也只能看到自己的数据](../checks/root-attack-test.md#agentcore-e-layer-best-practices.s6.check.root-attack-test) · 原表：[sec-6.2.tbl1](../tables/sec-6.2.tbl1.md) · 代码：[sec-6.2.code1.py](../code/sec-6.2.code1.py) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.four-layer-isolation render: verbatim -->
四层隔离：①会话策略：broker 签发的凭证只允许 s3files:AccessPointArn 等于本用户的 AP，挡住拿着 alice 的凭证去挂 bob 的 AP；②文件系统策略：对没有经过 AP 的 ClientMount / ClientWrite / ClientRootAccess 显式 Deny，挡住绕过 AP 挂根目录，显式 Deny 优先于任何 Allow；③执行角色零数据权限：没有任何 S3 或 S3 Files 权限，只能调用 broker、Bedrock、写日志，挡住 VM 里的代码从 MMDS 拿到执行角色后直接读桶；④agent 以非 root 运行（uid 1000 + NoNewPrivs），microVM 绑定到第一个用户，挡住读凭证文件、自己执行 mount、冒用别人的会话。

### <a id="agentcore-e-layer-best-practices.s9.claim.profile-scope-by-id-or-tag"></a>browser-profile 资源按 profile ID 或 tag 限定
`推断` `易变：使用前复核` · 来源：§9.3（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见：[StartBrowserSession 和 SaveBrowserSessionProfile…](iam_action.md#agentcore-e-layer-best-practices.s9.claim.profile-iam-authz) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.profile-scope-by-id-or-tag render: verbatim -->
可以按 profile ID 或 tag 把 profile 的访问权限限定到具体的用户。

## 相关原表

- [sec-4.6.tbl1](../tables/sec-4.6.tbl1.md)：网络
- [sec-6.2.tbl1](../tables/sec-6.2.tbl1.md)：自建方案：每用户一个 S3 Files access point
