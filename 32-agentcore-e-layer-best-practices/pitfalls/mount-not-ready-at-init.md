---
title: "启动代码读不到挂载点上的文件"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.mount-not-ready-at-init
chapter: s7
basis: official
tags: [pitfall, severity-medium]
source: ["§7.4"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.mount-not-ready-at-init"></a>启动代码读不到挂载点上的文件
`严重度：中` `官方` · 来源：§7.4（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
相关：另见：[Runtime 用 filesystemConfigurations 挂载持久化存储](../reference/config.md#agentcore-e-layer-best-practices.s6.claim.filesystem-configurations) · 原表：[sec-7.4.tbl1](../tables/sec-7.4.tbl1.md) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.mount-not-ready-at-init,agentcore-e-layer-best-practices.s6.claim.filesystem-configurations render: paraphrase -->
**现象**：启动代码读不到挂载点上的文件
**原因**：挂载点只在调用时可用，初始化阶段还看不到
**处理**：依赖挂载点的初始化，放到第一个请求里做
