---
title: "空闲会话不被释放，产生额外成本（time_of_last_update 每次都设成当前时间）"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released
chapter: s7
basis: official
tags: [pitfall, severity-high, volatile]
source: ["§7.1"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released"></a>空闲会话不被释放，产生额外成本（time_of_last_update 每次都设成当前时间）
`严重度：高` `官方` `易变：使用前复核` · 来源：§7.1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：属于：[生命周期管理：平台根据 /ping 返回和请求活动决定何时回收 microVM](../reference/behavior.md#agentcore-e-layer-best-practices.s7.claim.microvm-reclaim-by-ping) · 原表：[sec-7.1.tbl1](../tables/sec-7.1.tbl1.md) · 代码：[sec-7.1.code1.py](../code/sec-7.1.code1.py) · 被引用于：[状态没变也更新 time_of_last_update，空闲会话不被释放](time-of-last-update-keeps-idle.md#agentcore-e-layer-best-practices.s0.pitfall.time-of-last-update-keeps-idle)、[每账号活跃会话数：us-east-1 / us-west-2 为 5,000，其他 Regio…](../reference/quota.md#agentcore-e-layer-best-practices.s2.claim.quota-active-sessions)、[microVM 内部拆成三个进程：服务契约适配、存储与凭证（root）、OpenClaw 本体…](../reference/other.md#agentcore-e-layer-best-practices.s10.claim.microvm-three-processes)、[怎么写代码才能真正省钱：省钱做法一览](../reference/other.md#agentcore-e-layer-best-practices.s11.claim.cost-saving-practices)、[上线前检查清单 · 生命周期](../checks/prelaunch-lifecycle.md#agentcore-e-layer-best-practices.s12.check.prelaunch-lifecycle) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released,agentcore-e-layer-best-practices.s7.claim.microvm-reclaim-by-ping render: paraphrase -->
**现象**：会话已空闲，过了空闲超时仍不释放，持续占用资源并计费，直至 maxLifetime（默认 8 小时）；会话数随之累积，突发调用时触及配额上限，出现 ServiceQuotaExceededException 或 maxVms 错误
**原因**：会话报告 Healthy 时，平台根据 /ping 响应里的 time_of_last_update 计算它空闲了多久；这个字段应该是 status 上一次变化的时间，如果 ping handler 每次都把它设成当前时间，空闲时间就一直被清零，空闲超时永远不会触发
**处理**：只在 status 真正变化时更新 time_of_last_update，或者不返回这个字段，让平台自己跟踪（{"status": "Healthy"}）；用 SDK 的升级到最新版本（add_async_task / complete_async_task 时 SDK 会自动处理这个字段）；临时处理：对卡住的会话调用 StopRuntimeSession
**如何发现**：出现 ServiceQuotaExceededException 或 maxVms 错误；空闲会话过了空闲超时仍在计费
