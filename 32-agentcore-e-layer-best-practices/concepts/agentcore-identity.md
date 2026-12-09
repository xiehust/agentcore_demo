---
title: "AgentCore Identity"
type: concept
id: agentcore-e-layer-best-practices.s3.concept.agentcore-identity
chapter: s3
basis: official
tags: [concept]
source: ["§3"]
---

# <a id="agentcore-e-layer-best-practices.s3.concept.agentcore-identity"></a>AgentCore Identity
`官方` · 来源：§3（从 Demo 到 10 万用户：AgentC…）
被引用于：[Agent 代码读 Authorization header 拿到用户身份，再向 AgentC…](../reference/header.md#agentcore-e-layer-best-practices.s3.claim.agent-reads-jwt)、[第三方凭证交给 AgentCore Identity，不出现在代码、镜像、环境变量和日志里](../reference/feature.md#agentcore-e-layer-best-practices.s4.claim.third-party-creds-in-identity) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.concept.agentcore-identity render: verbatim -->
独立的托管服务，位于 Runtime 之外；Agent 用用户的 JWT 向它换取访问第三方服务的出站 token。
