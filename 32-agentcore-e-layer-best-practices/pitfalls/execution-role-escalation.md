---
title: "执行角色权限高于调用方，低权限用户借 Agent 提权"
type: pitfall
id: agentcore-e-layer-best-practices.s4.pitfall.execution-role-escalation
chapter: s4
basis: official
tags: [pitfall, severity-high]
source: ["§4.1"]
---

# <a id="agentcore-e-layer-best-practices.s4.pitfall.execution-role-escalation"></a>执行角色权限高于调用方，低权限用户借 Agent 提权
`严重度：高` `官方` · 来源：§4.1（从 Demo 到 10 万用户：AgentC…）
原表：[sec-4.1.tbl1](../tables/sec-4.1.tbl1.md) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.pitfall.execution-role-escalation render: paraphrase -->
**现象**：权限低的用户通过调用 Agent，间接用上了执行角色更高的权限
**原因**：执行角色的权限大于能调用这个 Runtime 的主体的权限
**处理**：执行角色的权限 ≤ 能调用这个 Runtime 的主体的权限
