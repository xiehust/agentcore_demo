---
title: "镜像层数超过 53 层且 USER 用用户名，启动报 424"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.image-layers-user-name-424
chapter: s7
basis: official
tags: [pitfall, severity-medium, volatile]
source: ["§7.4"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.image-layers-user-name-424"></a>镜像层数超过 53 层且 USER 用用户名，启动报 424
`严重度：中` `官方` `易变：使用前复核` · 来源：§7.4（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4) · 素材核对于 2026-10-28
原表：[sec-7.4.tbl1](../tables/sec-7.4.tbl1.md) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.image-layers-user-name-424 render: paraphrase -->
**现象**：镜像层数超过 53 层，启动报 424
**原因**：层数多，同时 Dockerfile 里的 USER 用的是用户名而不是数字
**处理**：把 USER myuser 改成 USER 1000
