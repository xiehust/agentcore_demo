---
title: "User-Id 直接用客户端传来的值，已登录用户可以冒充别人"
type: pitfall
id: agentcore-e-layer-best-practices.s3.pitfall.user-id-impersonation
chapter: s3
basis: official
tags: [pitfall, severity-high]
source: ["§3.4"]
---

# <a id="agentcore-e-layer-best-practices.s3.pitfall.user-id-impersonation"></a>User-Id 直接用客户端传来的值，已登录用户可以冒充别人
`严重度：高` `官方` · 来源：§3.4（从 Demo 到 10 万用户：AgentC…）
相关：另见：[Runtime 入站认证：IAM SigV4 还是 JWT](../decisions/inbound-auth.md#agentcore-e-layer-best-practices.s3.decision.inbound-auth) · 被引用于：[header 里的用户标识只有在「只有你的后端能调 Runtime」时才可信，最稳妥是只信 J…](../reference/header.md#agentcore-e-layer-best-practices.s3.claim.header-identity-trust) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.pitfall.user-id-impersonation,agentcore-e-layer-best-practices.s3.decision.inbound-auth render: paraphrase -->
**现象**：已登录的用户可以冒充别人
**原因**：平台把 User-Id 的值当成不透明的字符串、不核实，而 user-id 直接用了客户端传来的值
**处理**：user-id 的值从已认证的身份里取（IAM 调用方身份或 token 里的 claim）；生产环境有 IdP 时用 JWT 路径（生产环境的单点登录）
