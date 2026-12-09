---
title: "启动阶段读按用户的配置，V2 下被写进快照、所有用户共用一份"
type: pitfall
id: agentcore-e-layer-best-practices.s4.pitfall.per-user-config-in-snapshot
chapter: s4
basis: official
tags: [pitfall, severity-high]
source: ["§4.4"]
---

# <a id="agentcore-e-layer-best-practices.s4.pitfall.per-user-config-in-snapshot"></a>启动阶段读按用户的配置，V2 下被写进快照、所有用户共用一份
`严重度：高` `官方` · 来源：§4.4（从 Demo 到 10 万用户：AgentC…）
相关：另见 §2.5 · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.pitfall.per-user-config-in-snapshot render: paraphrase -->
**现象**：每个用户各自的配置（如模型网关地址和 API key）变成所有用户共用同一份
**原因**：按用户注入的配置写进了镜像或在启动阶段读取；V2 下启动阶段读到的值会被写进快照
**处理**：按用户注入的配置不要写进镜像，要在请求时从 Secrets Manager 或 Identity 取，不在启动阶段读
