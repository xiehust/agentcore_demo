---
title: "长任务被中断（二）：单次同步请求最长 15 分钟，不可调整"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.sync-request-15min-limit
chapter: s7
basis: official
tags: [pitfall, severity-high, volatile]
source: ["§7.2"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.sync-request-15min-limit"></a>长任务被中断（二）：单次同步请求最长 15 分钟，不可调整
`严重度：高` `官方` `易变：使用前复核` · 来源：§7.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见：[长任务被中断（一）：阻塞调用卡住 /ping，会话被当成空闲回收](idle-timeout-blocking-ping.md#agentcore-e-layer-best-practices.s7.pitfall.idle-timeout-blocking-ping) · 原表：[sec-7.2.tbl1](../tables/sec-7.2.tbl1.md) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.sync-request-15min-limit,agentcore-e-layer-best-practices.s7.pitfall.idle-timeout-blocking-ping render: paraphrase -->
**现象**：单次同步请求超过 15 分钟被中断（这个上限不可调整）
**原因**：任务本身就超过了 15 分钟
**处理**：先返回"已开始"，再在后台继续执行（最长 8 小时），客户端稍后再取结果
