---
title: "V2 下在启动阶段生成的随机数、时间、凭证会被写进快照"
type: pitfall
id: agentcore-e-layer-best-practices.s2.pitfall.v2-startup-values-frozen
chapter: s2
basis: official
tags: [pitfall]
source: ["§2.5"]
---

# <a id="agentcore-e-layer-best-practices.s2.pitfall.v2-startup-values-frozen"></a>V2 下在启动阶段生成的随机数、时间、凭证会被写进快照
`官方` · 来源：§2.5（从 Demo 到 10 万用户：AgentC…） · 适用：Runtime V2
相关：属于：[平台版本 V2（platformVersion）](../concepts/platform-version-v2-snapshot.md#agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot)、缓解措施：[V2 代码结构：启动阶段建客户端并预热，每请求不同的值放进 handler](../tasks/v2-startup-vs-handler-code.md#agentcore-e-layer-best-practices.s2.recipe.v2-startup-vs-handler-code) · 代码：[sec-2.5.code1.py](../code/sec-2.5.code1.py) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.pitfall.v2-startup-values-frozen,agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot,agentcore-e-layer-best-practices.s2.recipe.v2-startup-vs-handler-code render: paraphrase -->
**现象**：所有从同一个快照恢复的实例拿到同一个随机数、请求 ID、当前时间、临时凭证；启动阶段读到的凭证到实例恢复时可能已经过期；启动阶段取的时间就是打快照的时间；time.monotonic() 在恢复前后不会前进
**原因**：这些每个请求都不同的值在启动阶段生成，被写进了快照
**处理**：每个请求都不同的值在 handler 里生成：凭证在请求里获取、过期就刷新，每个请求单独生成随机值，取当前时间而不用快照时的时间；所有实例的 hostname 都是 localhost、PID 都是 1，不能拿来当实例 ID
