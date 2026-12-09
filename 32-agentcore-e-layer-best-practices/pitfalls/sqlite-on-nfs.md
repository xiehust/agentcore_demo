---
title: "SQLite 不要放在 NFS（S3 Files / EFS）上"
type: pitfall
id: agentcore-e-layer-best-practices.s6.pitfall.sqlite-on-nfs
chapter: s6
basis: recommendation
tags: [pitfall, severity-high]
source: ["§6.3", "§6"]
---

# <a id="agentcore-e-layer-best-practices.s6.pitfall.sqlite-on-nfs"></a>SQLite 不要放在 NFS（S3 Files / EFS）上
`严重度：高` `建议` · 来源：§6.3、§6（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
相关：所属决策：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](../decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement) · 原表：[sec-6.3.tbl1](../tables/sec-6.3.tbl1.md)、[sec-6.tbl1](../tables/sec-6.tbl1.md) · 被引用于：[新旧两台 microVM 同时写同一个副本](dual-microvm-writers.md#agentcore-e-layer-best-practices.s6.pitfall.dual-microvm-writers) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.pitfall.sqlite-on-nfs,agentcore-e-layer-best-practices.s6.decision.state-placement render: paraphrase -->
**现象**：SQLite 放在 S3 Files 或 EFS 上会损坏数据库
**原因**：SQLite 的 WAL 模式依赖共享内存，AWS 文档写明不能用在网络文件系统上
**处理**：数据库放在 microVM 本地盘，用 Litestream 持续把 WAL 复制到 S3，放在挂载点看不到的前缀下；冷启动时先恢复数据库，恢复完成之前不提供服务，否则 Agent 会在空库上写数据，Litestream 再把空库上传，覆盖掉真实的副本
