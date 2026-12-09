---
title: "原表 sec-7.2.tbl1：长任务被中断：两种不同的 15 分钟"
type: table
source: ["§7.2"]
---

# 原表 sec-7.2.tbl1：长任务被中断：两种不同的 15 分钟

来源：§7.2 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[长任务被中断（一）：阻塞调用卡住 /ping，会话被当成空闲回收](../pitfalls/idle-timeout-blocking-ping.md#agentcore-e-layer-best-practices.s7.pitfall.idle-timeout-blocking-ping)、[长任务被中断（二）：单次同步请求最长 15 分钟，不可调整](../pitfalls/sync-request-15min-limit.md#agentcore-e-layer-best-practices.s7.pitfall.sync-request-15min-limit)

|  | 空闲超时 | 同步请求超时 |
|---|---|---|
| 机制 | 会话被当成空闲，在 `idleRuntimeSessionTimeout` 到期时回收。默认 900 秒，可以配置 | 单次同步请求最长 15 分钟，不可调整 |
| 原因 | 应用是单线程的，entrypoint 里的阻塞调用把 `/ping` 也卡住了，平台收不到 `HealthyBusy` | 任务本身就超过了 15 分钟 |
| 解决 | 阻塞操作放到单独的线程里或改成异步；后台任务用 `add_async_task` / `complete_async_task` 登记，SDK 会自动上报 `HealthyBusy` | 先返回"已开始"，再在后台继续执行（最长 8 小时），客户端稍后再取结果 |
