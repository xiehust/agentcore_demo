---
title: "执行角色 trust policy 带 aws:SourceAccount 和 aws:SourceArn（防 confused deputy）"
type: check
id: agentcore-e-layer-best-practices.s4.check.trust-policy-confused-deputy
chapter: s4
basis: official
tags: [check]
source: ["§4.1"]
---

# <a id="agentcore-e-layer-best-practices.s4.check.trust-policy-confused-deputy"></a>执行角色 trust policy 带 aws:SourceAccount 和 aws:SourceArn（防 confused deputy）
`官方` · 来源：§4.1（从 Demo 到 10 万用户：AgentC…）
原表：[sec-4.1.tbl1](../tables/sec-4.1.tbl1.md) · 代码：[sec-4.1.code1.json](../code/sec-4.1.code1.json) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.check.trust-policy-confused-deputy render: paraphrase -->
**方法**：检查执行角色 trust policy（Principal 为 bedrock-agentcore.amazonaws.com）的 Condition。

**预期结果**：有 StringEquals aws:SourceAccount（自己的账号）和 ArnLike aws:SourceArn（自己账号的 bedrock-agentcore 资源；知道具体的 Runtime 时把 * 换成完整 ARN），这样只有你自己账号里的 AgentCore 资源能 assume 这个角色。

**失败时的后果**：同账号或跨账号的其他 Runtime 可以 assume 这个角色。要交回的证据素材未写。
