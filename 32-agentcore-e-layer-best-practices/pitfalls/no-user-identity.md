---
title: "单机 Agent 没有用户身份，上平台后无法按人授权、计费、审计"
type: pitfall
id: agentcore-e-layer-best-practices.s1.pitfall.no-user-identity
chapter: s1
basis: recommendation
tags: [pitfall]
source: ["§1"]
---

# <a id="agentcore-e-layer-best-practices.s1.pitfall.no-user-identity"></a>单机 Agent 没有用户身份，上平台后无法按人授权、计费、审计
`建议` · 来源：§1（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[单点登录走 OAuth 2.0 / OIDC，JWT 入站认证的 5 个校验字段都配上](../reference/feature.md#agentcore-e-layer-best-practices.s0.claim.sso-jwt-five-fields)、另见 §3 · 原表：[sec-1.tbl1](../tables/sec-1.tbl1.md) · 章节：[1 客户的问题：从 Demo 到上线需要补齐的 8 项能力](../topics/s1.md)
<!-- unit: agentcore-e-layer-best-practices.s1.pitfall.no-user-identity,agentcore-e-layer-best-practices.s0.claim.sso-jwt-five-fields render: paraphrase -->
**现象**：分不清请求是谁发的，也就没法按人授权、按人计费、按人审计
**原因**：单机 Agent 没有身份，或者用本地配置文件里的一个 API key
**处理**：接企业 IdP 单点登录，每个请求都能追溯到具体的人
