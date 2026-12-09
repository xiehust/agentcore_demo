---
title: "V2 恢复后首个请求要冷读挂载工具、CLI、惰性 import 的模块"
type: pitfall
id: agentcore-e-layer-best-practices.s2.pitfall.v2-page-cache-cold-read
chapter: s2
basis: official
tags: [pitfall]
source: ["§2.5"]
---

# <a id="agentcore-e-layer-best-practices.s2.pitfall.v2-page-cache-cold-read"></a>V2 恢复后首个请求要冷读挂载工具、CLI、惰性 import 的模块
`官方` · 来源：§2.5（从 Demo 到 10 万用户：AgentC…） · 适用：Runtime V2
相关：属于：[平台版本 V2（platformVersion）](../concepts/platform-version-v2-snapshot.md#agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot)、缓解措施 §6.4 · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.pitfall.v2-page-cache-cold-read,agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot render: paraphrase -->
**现象**：快照恢复后，首个请求要执行的挂载工具、CLI 工具、惰性 import 的模块都要冷读
**原因**：首个请求要执行的程序，文件内容不在快照里：平台打快照前会清空页缓存
**处理**：用 page pin
