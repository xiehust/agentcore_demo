---
title: "阻塞操作放在 entrypoint 线程里，/ping 被卡住，会话按空闲被回收"
type: pitfall
id: agentcore-e-layer-best-practices.s0.pitfall.blocking-entrypoint-ping
chapter: s0
basis: official
tags: [pitfall]
source: [s0-1]
---

# <a id="agentcore-e-layer-best-practices.s0.pitfall.blocking-entrypoint-ping"></a>阻塞操作放在 entrypoint 线程里，/ping 被卡住，会话按空闲被回收
`官方` · 来源：s0-1（从 Demo 到 10 万用户：AgentC…）
相关：另见：[生命周期管理：平台根据 /ping 返回和请求活动决定何时回收 microVM](../reference/behavior.md#agentcore-e-layer-best-practices.s7.claim.microvm-reclaim-by-ping) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.pitfall.blocking-entrypoint-ping,agentcore-e-layer-best-practices.s7.claim.microvm-reclaim-by-ping render: paraphrase -->
**现象**：会话被当成空闲，在空闲超时（默认 15 分钟）时被回收
**原因**：阻塞操作放在 entrypoint 线程里，/ping 被卡住
**处理**：阻塞操作不要放在 entrypoint 线程里
