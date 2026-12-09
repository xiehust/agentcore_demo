---
title: "状态没变也更新 time_of_last_update，空闲会话不被释放"
type: pitfall
id: agentcore-e-layer-best-practices.s0.pitfall.time-of-last-update-keeps-idle
chapter: s0
basis: official
tags: [pitfall]
source: [s0-1, "§2.7"]
---

# <a id="agentcore-e-layer-best-practices.s0.pitfall.time-of-last-update-keeps-idle"></a>状态没变也更新 time_of_last_update，空闲会话不被释放
`官方` · 来源：s0-1、§2.7（从 Demo 到 10 万用户：AgentC…）
相关：另见：[生命周期管理：平台根据 /ping 返回和请求活动决定何时回收 microVM](../reference/behavior.md#agentcore-e-layer-best-practices.s7.claim.microvm-reclaim-by-ping)、另见：[空闲会话不被释放，产生额外成本（time_of_last_update 每次都设成当前时间）](idle-session-not-released.md#agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released) · 被引用于：[后台任务要靠 /ping 返回 HealthyBusy 自己报告"还在忙"](../reference/api.md#agentcore-e-layer-best-practices.s2.claim.ping-healthybusy)、[每账号活跃会话数：us-east-1 / us-west-2 为 5,000，其他 Regio…](../reference/quota.md#agentcore-e-layer-best-practices.s2.claim.quota-active-sessions) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.pitfall.time-of-last-update-keeps-idle,agentcore-e-layer-best-practices.s7.claim.microvm-reclaim-by-ping,agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released render: paraphrase -->
**现象**：空闲会话不被释放，持续计费直至 8 小时上限，并占用会话配额；活跃会话数只增不减，通常不是因为流量大
**原因**：/ping 返回的 time_of_last_update 在状态没有真正变化时也被更新，空闲会话因此没有被释放
**处理**：生命周期按平台的规则写：只在状态真正变化时更新 /ping 返回的 time_of_last_update
