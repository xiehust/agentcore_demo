---
title: "原表 sec-7.1.tbl1：空闲会话不被释放，产生额外成本"
type: table
source: ["§7.1"]
---

# 原表 sec-7.1.tbl1：空闲会话不被释放，产生额外成本

来源：§7.1 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[空闲会话不被释放，产生额外成本（time_of_last_update 每次都设成当前时间）](../pitfalls/idle-session-not-released.md#agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released)

|  |  |
|---|---|
| 现象 | 会话已空闲，过了空闲超时仍不释放，持续占用资源并计费，直至 `maxLifetime`（默认 8 小时）。会话数随之累积，突发调用时还会触及配额上限，出现 `ServiceQuotaExceededException` 或 `maxVms` 错误 |
| 原因 | 会话报告 `Healthy` 时，平台根据 `/ping` 响应里的 `time_of_last_update` 计算它空闲了多久。这个字段应该是 `status` **上一次变化**的时间。如果 ping handler 每次都把它设成当前时间，空闲时间就一直被清零，空闲超时永远不会触发，会话会一直活到 `maxLifetime`（默认 8 小时） |
| 解决 | 只在 `status` 真正变化时更新 `time_of_last_update`，或者干脆不返回这个字段，让平台自己跟踪：`{"status": "Healthy"}`。用 SDK 的，升级到最新版本。临时处理：对卡住的会话调用 `StopRuntimeSession` |
