---
title: "EC2 对比选型偏大会夸大节省比例"
type: pitfall
id: agentcore-e-layer-best-practices.s11.pitfall.ec2-sizing-inflates-savings
chapter: s11
basis: recommendation
tags: [pitfall]
source: ["§11.2"]
---

# <a id="agentcore-e-layer-best-practices.s11.pitfall.ec2-sizing-inflates-savings"></a>EC2 对比选型偏大会夸大节省比例
`建议` · 来源：§11.2（从 Demo 到 10 万用户：AgentC…）
相关：另见：[算例 场景 A（工作日深度会话）：Runtime V2 对比每用户一台常驻 EC2（单用户每月…](../estimates/v2-vs-ec2-scenario-a.md#agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a) · 原表：[sec-11.2.tbl1](../tables/sec-11.2.tbl1.md) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.pitfall.ec2-sizing-inflates-savings,agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a render: paraphrase -->
**现象**：场景 A 用 t4g.large（8 GiB）对比，对平均 1 GB 的内存来说偏大，算出节省 78.3%；改用 t4g.medium（4 GiB，$0.0336/h）后 EC2 是 $30.58，节省降到约 61%
**原因**：EC2 选型对结果影响很大；两个场景沿用常见的对比选型
**处理**：为客户测算成本时，EC2 要按峰值内存加余量选型
