---
title: BFF
type: concept
id: agentcore-e-layer-best-practices.s3.concept.bff
chapter: s3
basis: recommendation
tags: [concept]
aliases: ["Backend for Frontend", "客户后端"]
source: ["§3"]
---

# <a id="agentcore-e-layer-best-practices.s3.concept.bff"></a>BFF
`建议` · 来源：§3（从 Demo 到 10 万用户：AgentC…）
别名：Backend for Frontend、客户后端 · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.concept.bff render: verbatim -->
专门服务前端的后端。单点登录路径里，客户端把 JWT 发给它；它从 JWT 取 sub、算 Session ID 并记录用户与会话的对应。
