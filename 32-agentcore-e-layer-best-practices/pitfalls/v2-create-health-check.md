---
title: "V2 创建失败，报健康检查错误（120 秒内没有报告健康）"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.v2-create-health-check
chapter: s7
basis: official
tags: [pitfall, severity-medium, volatile]
source: ["§7.4"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.v2-create-health-check"></a>V2 创建失败，报健康检查错误（120 秒内没有报告健康）
`严重度：中` `官方` `易变：使用前复核` · 来源：§7.4（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4) · 素材核对于 2026-10-28
原表：[sec-7.4.tbl1](../tables/sec-7.4.tbl1.md) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.v2-create-health-check render: paraphrase -->
**现象**：V2 创建失败，报健康检查错误
**原因**：启动后 120 秒内没有报告健康
**处理**：缩短初始化时间；耗时的加载放到后台线程
