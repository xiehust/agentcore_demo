---
title: "page pin"
type: concept
id: agentcore-e-layer-best-practices.s6.concept.page-pin
chapter: s6
basis: recommendation
tags: [concept]
aliases: [pinner, "页面锁定"]
source: ["§6.4"]
---

# <a id="agentcore-e-layer-best-practices.s6.concept.page-pin"></a>page pin
`建议` · 来源：§6.4（从 Demo 到 10 万用户：AgentC…）
别名：`pinner`、页面锁定 · 被引用于：[V2 冷启动：将冷启动所需文件保留在快照中（page pin）](../tasks/v2-page-pin.md#agentcore-e-layer-best-practices.s6.recipe.v2-page-pin) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.concept.page-pin render: verbatim -->
在开端口之前起一个小进程（pinner），把首个请求要读的文件 mmap 住；清空页缓存时，被活进程映射着的页清不掉，这些页就会随内存一起进快照。端口不开，平台就不会判定 ready、不会打快照，所以页面锁定一定发生在清缓存之前。
