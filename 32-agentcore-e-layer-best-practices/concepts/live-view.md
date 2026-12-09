---
title: "Live View"
type: concept
id: agentcore-e-layer-best-practices.s9.concept.live-view
chapter: s9
basis: official
tags: [concept]
source: ["§9"]
---

# <a id="agentcore-e-layer-best-practices.s9.concept.live-view"></a>Live View
`官方` · 来源：§9（从 Demo 到 10 万用户：AgentC…）
被引用于：[用户接管控制期间，自动化流被禁用](../reference/api.md#agentcore-e-layer-best-practices.s9.claim.take-control-disables-automation) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.concept.live-view render: verbatim -->
用 SigV4 预签名的、有时效的 URL 做 Browser 会话的实时画面流，底层是 Amazon DCV 远程显示协议；最终用户通过它实时观看和接管控制。
