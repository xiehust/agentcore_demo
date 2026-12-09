---
title: "参考：Header（`header`）"
type: reference
kind: header
---

# 参考：Header（`header`）

本页汇总素材中 `header` 类的 5 条事实，同一对象的事实排在一起。值和名称照抄素材；总表下面是每条的原文陈述。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [`X-Amzn-Bedrock-AgentCore-Runtime-User-Id`](#agentcore-e-layer-best-practices.s0.claim.no-user-id-header-in-prod) |  |  | `建议` | s0-1 |
| [`Authorization`](#agentcore-e-layer-best-practices.s3.claim.agent-reads-jwt) |  |  | `官方` | §3 |
| [`Authorization`](#agentcore-e-layer-best-practices.s3.claim.authorization-header-jwt-only) |  |  | `官方` | §3.8 |
| [`X-Amzn-Bedrock-AgentCore-Runtime-Custom-*`](#agentcore-e-layer-best-practices.s3.claim.header-prefix-rules) |  |  | `官方` `易变：使用前复核` | §3.8 |
| [自定义 header 中的用户标识](#agentcore-e-layer-best-practices.s3.claim.header-identity-trust) |  |  | `建议` | §3.8 |

## 条目

### <a id="agentcore-e-layer-best-practices.s0.claim.no-user-id-header-in-prod"></a>`X-Amzn-Bedrock-AgentCore-Runtime-User-Id`
`建议` · 来源：s0-1（从 Demo 到 10 万用户：AgentC…）
相关：另见：[单点登录走 OAuth 2.0 / OIDC，JWT 入站认证的 5 个校验字段都配上](feature.md#agentcore-e-layer-best-practices.s0.claim.sso-jwt-five-fields)、另见 §3 · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.claim.no-user-id-header-in-prod render: verbatim -->
生产环境不要依赖 X-Amzn-Bedrock-AgentCore-Runtime-User-Id header 传用户身份；不需要它的 Runtime，显式 Deny InvokeAgentRuntimeForUser。

### <a id="agentcore-e-layer-best-practices.s3.claim.agent-reads-jwt"></a>`Authorization`
`官方` · 来源：§3（从 Demo 到 10 万用户：AgentC…）
相关：依赖：[AgentCore Identity](../concepts/agentcore-identity.md#agentcore-e-layer-best-practices.s3.concept.agentcore-identity)、另见 §3.8 · 被引用于：[只有配置了 customJWTAuthorizer 的 Runtime 才能把 Authori…](header.md#agentcore-e-layer-best-practices.s3.claim.authorization-header-jwt-only) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.agent-reads-jwt render: verbatim -->
把 Authorization 加进 header allowlist 后，Agent 代码就能读到用户的 JWT、解出 claim；Agent 要代表用户访问第三方服务时，用这个 JWT 向 AgentCore Identity 换取出站 token。

### <a id="agentcore-e-layer-best-practices.s3.claim.authorization-header-jwt-only"></a>`Authorization`
`官方` · 来源：§3.8（从 Demo 到 10 万用户：AgentC…）
相关：另见：[Agent 代码读 Authorization header 拿到用户身份，再向 AgentC…](header.md#agentcore-e-layer-best-practices.s3.claim.agent-reads-jwt) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.authorization-header-jwt-only render: verbatim -->
只有配置了 customJWTAuthorizer 的 Runtime，才能把 Authorization header 传进 Agent。

### <a id="agentcore-e-layer-best-practices.s3.claim.header-prefix-rules"></a>`X-Amzn-Bedrock-AgentCore-Runtime-Custom-*`
`官方` `易变：使用前复核` · 来源：§3.8（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.header-prefix-rules render: verbatim -->
以 x-amzn- 开头的 header 不能放进 allowlist，X-Amzn-Bedrock-AgentCore-Runtime-Custom- 前缀除外。

### <a id="agentcore-e-layer-best-practices.s3.claim.header-identity-trust"></a>自定义 header 中的用户标识
`建议` · 来源：§3.8（从 Demo 到 10 万用户：AgentC…）
相关：另见：[User-Id 直接用客户端传来的值，已登录用户可以冒充别人](../pitfalls/user-id-impersonation.md#agentcore-e-layer-best-practices.s3.pitfall.user-id-impersonation) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.header-identity-trust render: verbatim -->
header 里的值是调用方填的；只有在「能调用这个 Runtime 的只有你的后端」（用 resource policy 或 allowedWorkloadConfiguration 保证）的前提下，才能信任 header 里传来的用户标识。最稳妥的做法是只信 JWT 里的 claim。
