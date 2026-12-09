---
title: "执行角色最小权限审查"
type: check
id: agentcore-e-layer-best-practices.s4.check.execution-role-least-privilege
chapter: s4
basis: official
tags: [check]
source: ["§4.1"]
---

# <a id="agentcore-e-layer-best-practices.s4.check.execution-role-least-privilege"></a>执行角色最小权限审查
`官方` · 来源：§4.1（从 Demo 到 10 万用户：AgentC…）
原表：[sec-4.1.tbl1](../tables/sec-4.1.tbl1.md) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.check.execution-role-least-privilege render: paraphrase -->
**方法**：按「做法 / 为什么 / 不这样做会怎样」表逐项审查执行角色：Resource 是否写具体 ARN；执行角色的权限与能调用这个 Runtime 的主体的权限对比；用 IAM Access Analyzer 校验策略。

**预期结果**：Resource 写具体 ARN、不用通配符；执行角色的权限 ≤ 能调用这个 Runtime 的主体的权限；IAM Access Analyzer 没有发现过宽的权限。

**失败时的后果**：用通配符时，权限会随账号里资源的增加而自动扩大。要交回的证据素材未写。
