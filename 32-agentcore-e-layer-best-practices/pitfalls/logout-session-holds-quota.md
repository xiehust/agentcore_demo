---
title: "用户退出后，会话还占着配额 15 分钟"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.logout-session-holds-quota
chapter: s7
basis: official
tags: [pitfall, severity-medium]
source: ["§7.4"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.logout-session-holds-quota"></a>用户退出后，会话还占着配额 15 分钟
`严重度：中` `官方` · 来源：§7.4（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
原表：[sec-7.4.tbl1](../tables/sec-7.4.tbl1.md) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.logout-session-holds-quota render: paraphrase -->
**现象**：用户退出后，会话还占着配额 15 分钟
**原因**：只能等空闲超时
**处理**：用户登出或关闭应用时，后端调用 StopRuntimeSession
