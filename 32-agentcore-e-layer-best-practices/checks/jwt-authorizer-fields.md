---
title: "JWT 授权器：校验字段都配上"
type: check
id: agentcore-e-layer-best-practices.s3.check.jwt-authorizer-fields
chapter: s3
basis: official
tags: [check]
source: ["§3.2"]
---

# <a id="agentcore-e-layer-best-practices.s3.check.jwt-authorizer-fields"></a>JWT 授权器：校验字段都配上
`官方` · 来源：§3.2（从 Demo 到 10 万用户：AgentC…）
相关：另见：[不配 allowedAudience / allowedClients：同一 IdP 给别的应…](../pitfalls/audience-client-unset.md#agentcore-e-layer-best-practices.s3.pitfall.audience-client-unset)、缓解：[不配 allowedAudience / allowedClients：同一 IdP 给别的应…](../pitfalls/audience-client-unset.md#agentcore-e-layer-best-practices.s3.pitfall.audience-client-unset) · 原表：[sec-3.2.tbl1](../tables/sec-3.2.tbl1.md) · 代码：[sec-3.2.code1.json](../code/sec-3.2.code1.json) · 被引用于：[JWT 授权器校验不通过就直接拒绝，请求进不了 microVM](../reference/behavior.md#agentcore-e-layer-best-practices.s3.claim.jwt-authorizer-rejects)、[Runtime 入站认证：IAM SigV4 还是 JWT](../decisions/inbound-auth.md#agentcore-e-layer-best-practices.s3.decision.inbound-auth) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.check.jwt-authorizer-fields,agentcore-e-layer-best-practices.s3.pitfall.audience-client-unset render: paraphrase -->
**方法**：审查 Runtime 的 JWT 授权器配置，逐项对照「配置字段 → 校验哪个 claim → 不配会怎样」表。

**预期结果**：discoveryUrl 已配置（必填，iss 必须和 discovery 文档里的 issuer 一致）；生产环境还配了 allowedAudience、allowedScopes 和必需的自定义 claim。

**失败时的后果**：不配 allowedScopes，没法区分「能用 Agent」和「只能登录门户」的用户；不配必需的自定义 claim，没法把访问限制在某个部门、某个租户或某个角色。要交回的证据素材未写。
