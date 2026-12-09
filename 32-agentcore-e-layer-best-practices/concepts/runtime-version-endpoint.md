---
title: "Runtime 版本与 endpoint"
type: concept
id: agentcore-e-layer-best-practices.s2.concept.runtime-version-endpoint
chapter: s2
basis: official
tags: [concept]
aliases: ["DEFAULT endpoint", "自定义 endpoint"]
source: ["§2.6"]
---

# <a id="agentcore-e-layer-best-practices.s2.concept.runtime-version-endpoint"></a>Runtime 版本与 endpoint
`官方` · 来源：§2.6（从 Demo 到 10 万用户：AgentC…）
别名：DEFAULT endpoint、自定义 endpoint · 被引用于：[用自定义 endpoint 做零停机灰度和回滚](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.endpoint-canary-rollback)、[V2 每个被 endpoint 引用的版本各有一个快照，不再引用的最长 8 小时后删除](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.v2-snapshot-per-version) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.concept.runtime-version-endpoint render: verbatim -->
每次更新 Runtime 都会生成一个不可变的版本；DEFAULT endpoint 自动指向最新版本，也可以创建自定义 endpoint（例如 prod），让它固定指向某个版本。
