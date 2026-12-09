---
title: "同一会话的第二个请求返回 409"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.same-session-409
chapter: s7
basis: official
tags: [pitfall, severity-low]
source: ["§7.4"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.same-session-409"></a>同一会话的第二个请求返回 409
`严重度：低` `官方` · 来源：§7.4（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
原表：[sec-7.4.tbl1](../tables/sec-7.4.tbl1.md) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.same-session-409 render: paraphrase -->
**现象**：同一会话的第二个请求返回 409
**原因**：会话正在创建或销毁
**处理**：RetryableConflictException 是可以重试的，用较短的指数退避重试
**如何发现**：收到 RetryableConflictException（HTTP 409）
