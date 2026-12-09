---
title: "不配 allowedAudience / allowedClients：同一 IdP 给别的应用签的 token 也能调你的 Agent"
type: pitfall
id: agentcore-e-layer-best-practices.s3.pitfall.audience-client-unset
chapter: s3
basis: official
tags: [pitfall, severity-high]
source: ["§3.2"]
---

# <a id="agentcore-e-layer-best-practices.s3.pitfall.audience-client-unset"></a>不配 allowedAudience / allowedClients：同一 IdP 给别的应用签的 token 也能调你的 Agent
`严重度：高` `官方` · 来源：§3.2（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[JWT 授权器：校验字段都配上](../checks/jwt-authorizer-fields.md#agentcore-e-layer-best-practices.s3.check.jwt-authorizer-fields) · 原表：[sec-3.2.tbl1](../tables/sec-3.2.tbl1.md) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.pitfall.audience-client-unset,agentcore-e-layer-best-practices.s3.check.jwt-authorizer-fields render: paraphrase -->
**现象**：同一个 IdP 给其他应用签发的 token 也能调用你的 Agent
**原因**：JWT 授权器没有配 allowedAudience（校验 aud）或 allowedClients（校验 client_id）
**处理**：配上 allowedAudience 和 allowedClients；client 和 audience 都配了时，两个都会校验
