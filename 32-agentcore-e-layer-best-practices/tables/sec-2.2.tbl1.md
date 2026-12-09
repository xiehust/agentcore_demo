---
title: "原表 sec-2.2.tbl1：生命周期参数"
type: table
source: ["§2.2"]
---

# 原表 sec-2.2.tbl1：生命周期参数

来源：§2.2 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[生命周期参数都在 lifecycleConfiguration 里设置，到期终止最长 15 秒](../reference/config.md#agentcore-e-layer-best-practices.s2.claim.lifecycle-configuration)、[idleRuntimeSessionTimeout：microVM 60–28800 秒，In…](../reference/config.md#agentcore-e-layer-best-practices.s2.claim.idle-runtime-session-timeout)、[idleRuntimeSessionTimeout 设多长：交互式 Agent 保持默认](../decisions/idle-timeout-length.md#agentcore-e-layer-best-practices.s2.decision.idle-timeout-length)、[maxLifetime：microVM 最长 28800 秒（8 h），Instances 最…](../reference/config.md#agentcore-e-layer-best-practices.s2.claim.max-lifetime)、[maxLifetime 必须 ≥ idleRuntimeSessionTimeout](../checks/max-lifetime-ge-idle.md#agentcore-e-layer-best-practices.s2.check.max-lifetime-ge-idle)

| 参数 | microVM 取值范围 | Instances 取值范围 | 默认值 | 建议 |
|---|---|---|---|---|
| `idleRuntimeSessionTimeout` | 60–28800 秒 | 60–1209600 秒 | 900 秒（15 min） | 交互式 Agent 保持默认即可。太短会频繁冷启动；太长会让空闲会话一直占着配额，V1 下空闲内存还会持续计费（V2 空闲 120 秒后回收） |
| `maxLifetime` | 60–28800 秒（8 h） | 60–1209600 秒（14 天） | 28800 秒（8 h） | 必须 ≥ idle 超时。到期后 microVM 被回收，但会话可以用新实例继续 |
