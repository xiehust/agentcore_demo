---
title: "长任务被中断（一）：阻塞调用卡住 /ping，会话被当成空闲回收"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.idle-timeout-blocking-ping
chapter: s7
basis: official
tags: [pitfall, severity-high, volatile]
source: ["§7.2"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.idle-timeout-blocking-ping"></a>长任务被中断（一）：阻塞调用卡住 /ping，会话被当成空闲回收
`严重度：高` `官方` `易变：使用前复核` · 来源：§7.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见：[长任务被中断（二）：单次同步请求最长 15 分钟，不可调整](sync-request-15min-limit.md#agentcore-e-layer-best-practices.s7.pitfall.sync-request-15min-limit) · 原表：[sec-7.2.tbl1](../tables/sec-7.2.tbl1.md) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.idle-timeout-blocking-ping,agentcore-e-layer-best-practices.s7.pitfall.sync-request-15min-limit render: paraphrase -->
**现象**：长任务被中断：会话被当成空闲，在 idleRuntimeSessionTimeout 到期时回收（默认 900 秒，可以配置）
**原因**：应用是单线程的，entrypoint 里的阻塞调用把 /ping 也卡住了，平台收不到 HealthyBusy
**处理**：阻塞操作放到单独的线程里或改成异步；后台任务用 add_async_task / complete_async_task 登记，SDK 会自动上报 HealthyBusy
