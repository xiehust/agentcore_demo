---
title: PKCE
type: concept
id: agentcore-e-layer-best-practices.s3.concept.pkce
chapter: s3
basis: recommendation
tags: [concept]
source: ["§3"]
---

# <a id="agentcore-e-layer-best-practices.s3.concept.pkce"></a>PKCE
`建议` · 来源：§3（从 Demo 到 10 万用户：AgentC…）
章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.concept.pkce render: verbatim -->
防止授权码被截获的 OAuth 扩展。单点登录路径里，桌面客户端登录时用 PKCE，token 存在系统的凭证库里。
