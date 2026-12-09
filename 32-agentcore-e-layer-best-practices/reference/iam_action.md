---
title: "参考：IAM 权限（`iam_action`）"
type: reference
kind: iam_action
---

# 参考：IAM 权限（`iam_action`）

<!-- unit: agentcore-e-layer-best-practices.s0.claim.separate-invoke-and-command-permissions,agentcore-e-layer-best-practices.s3.claim.invoke-for-user-permission,agentcore-e-layer-best-practices.s4.claim.separate-command-authorization,agentcore-e-layer-best-practices.s9.claim.profile-iam-authz render: paraphrase -->
这张表按 IAM action 列出授权相关的条目；授权前先看对应条目里写明的限定条件。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [`InvokeAgentRuntimeCommand`](#agentcore-e-layer-best-practices.s0.claim.separate-invoke-and-command-permissions) |  |  | `建议` | s0-1 |
| [`bedrock-agentcore:InvokeAgentRuntimeForUser`](#agentcore-e-layer-best-practices.s3.claim.invoke-for-user-permission) |  |  | `官方` | §3.4 |
| [`bedrock-agentcore:InvokeAgentRuntimeCommand`](#agentcore-e-layer-best-practices.s4.claim.separate-command-authorization) |  |  | `官方` | §4、§4.3 |
| [StartBrowserSession / SaveBrowserSessionProfile](#agentcore-e-layer-best-practices.s9.claim.profile-iam-authz) | `browser-profile/*` |  | `官方` `易变：使用前复核` | §9.3 |

## 条目

### <a id="agentcore-e-layer-best-practices.s0.claim.separate-invoke-and-command-permissions"></a>`InvokeAgentRuntimeCommand`
`建议` · 来源：s0-1（从 Demo 到 10 万用户：AgentC…）
相关：另见 §4.3 · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.claim.separate-invoke-and-command-permissions render: verbatim -->
InvokeAgentRuntimeCommand 在容器里执行命令，能调用 Agent 的人不一定应该能执行命令，所以调用 Agent 的权限和执行命令的权限分开授予。

### <a id="agentcore-e-layer-best-practices.s3.claim.invoke-for-user-permission"></a>`bedrock-agentcore:InvokeAgentRuntimeForUser`
`官方` · 来源：§3.4（从 Demo 到 10 万用户：AgentC…）
章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.invoke-for-user-permission render: verbatim -->
使用 User-Id header 需要额外的 IAM 权限 bedrock-agentcore:InvokeAgentRuntimeForUser；这个权限只授予可信的调用方，并限定到具体的 Runtime ARN；同时记录「IAM 调用方 ↔ user-id」的对应关系供审计。

### <a id="agentcore-e-layer-best-practices.s4.claim.separate-command-authorization"></a>`bedrock-agentcore:InvokeAgentRuntimeCommand`
`官方` · 来源：§4、§4.3（从 Demo 到 10 万用户：AgentC…）
相关：另见：[JWT 入站认证下，用户拿自己的 JWT 也能调命令接口，在自己的 microVM 里拿到 r…](../pitfalls/jwt-user-command-root.md#agentcore-e-layer-best-practices.s4.pitfall.jwt-user-command-root) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.separate-command-authorization render: verbatim -->
InvokeAgentRuntime 让调用方和 Agent 对话；InvokeAgentRuntimeCommand / InvokeAgentRuntimeCommandShell 让调用方直接在容器里执行命令，要单独授权。不是能调用 Agent 的人都应该能执行命令：两个 IAM action 分开授予，命令执行只给运维人员或 CI/CD 流水线这类可信主体，并限定到具体的 Runtime ARN。

### <a id="agentcore-e-layer-best-practices.s9.claim.profile-iam-authz"></a>StartBrowserSession / SaveBrowserSessionProfile
`官方` `易变：使用前复核` · 来源：§9.3（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`browser-profile/*` · 相关：缓解：[多个用户共用一个 Browser profile，等于冒用他人身份](../pitfalls/shared-browser-profile.md#agentcore-e-layer-best-practices.s9.pitfall.shared-browser-profile) · 被引用于：[可以按 profile ID 或 tag 把 profile 访问限定到具体用户（推断）](iam_policy.md#agentcore-e-layer-best-practices.s9.claim.profile-scope-by-id-or-tag) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.profile-iam-authz render: verbatim -->
用 IAM 限制谁能加载哪个 profile：StartBrowserSession 和 SaveBrowserSessionProfile 都要对 browser-profile/* 资源授权。
