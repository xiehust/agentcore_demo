---
title: "能 assume Gateway 执行角色的主体都可以冒充 Gateway"
type: pitfall
id: agentcore-e-layer-best-practices.s3.pitfall.gateway-role-impersonation
chapter: s3
basis: official
tags: [pitfall, severity-high]
source: ["§3.7"]
---

# <a id="agentcore-e-layer-best-practices.s3.pitfall.gateway-role-impersonation"></a>能 assume Gateway 执行角色的主体都可以冒充 Gateway
`严重度：高` `官方` · 来源：§3.7（从 Demo 到 10 万用户：AgentC…）
原表：[sec-3.7.tbl1](../tables/sec-3.7.tbl1.md) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.pitfall.gateway-role-impersonation render: paraphrase -->
**现象**：能 assume Gateway 执行角色的主体都可以冒充 Gateway 调用 Runtime
**原因**：SigV4 方案下 Runtime 只按 Gateway 执行角色放行
**处理**：在这个角色的 trust policy 里加 aws:SourceArn（设为 Gateway ARN）和 aws:SourceAccount
