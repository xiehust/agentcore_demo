---
title: "同一个用户开了多个并发会话，同名文件互相覆盖"
type: pitfall
id: agentcore-e-layer-best-practices.s6.pitfall.concurrent-sessions-same-ap
chapter: s6
basis: recommendation
tags: [pitfall, severity-medium]
source: ["§6.3"]
---

# <a id="agentcore-e-layer-best-practices.s6.pitfall.concurrent-sessions-same-ap"></a>同一个用户开了多个并发会话，同名文件互相覆盖
`严重度：中` `建议` · 来源：§6.3（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
相关：另见 §3.3 · 原表：[sec-6.3.tbl1](../tables/sec-6.3.tbl1.md) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.pitfall.concurrent-sessions-same-ap render: paraphrase -->
**现象**：同一个用户开了多个并发会话，同名文件会互相覆盖
**原因**：两台 microVM 挂同一个 AP
**处理**：后端保证一个用户同一时间只有一个活跃会话，或者在用户目录下按会话分子目录
