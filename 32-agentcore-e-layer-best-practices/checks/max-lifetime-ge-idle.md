---
title: "maxLifetime 必须 ≥ idleRuntimeSessionTimeout"
type: check
id: agentcore-e-layer-best-practices.s2.check.max-lifetime-ge-idle
chapter: s2
basis: official
tags: [check]
source: ["§2.2"]
---

# <a id="agentcore-e-layer-best-practices.s2.check.max-lifetime-ge-idle"></a>maxLifetime 必须 ≥ idleRuntimeSessionTimeout
`官方` · 来源：§2.2（从 Demo 到 10 万用户：AgentC…）
相关：另见：[maxLifetime：microVM 最长 28800 秒（8 h），Instances 最…](../reference/config.md#agentcore-e-layer-best-practices.s2.claim.max-lifetime) · 原表：[sec-2.2.tbl1](../tables/sec-2.2.tbl1.md) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.check.max-lifetime-ge-idle,agentcore-e-layer-best-practices.s2.claim.max-lifetime render: paraphrase -->
**方法**：检查 lifecycleConfiguration 中 maxLifetime 与 idleRuntimeSessionTimeout 的取值。

**预期结果**：maxLifetime ≥ idleRuntimeSessionTimeout（idle 超时）。

**要交回的证据**：素材未写。**失败时**：素材未写。
