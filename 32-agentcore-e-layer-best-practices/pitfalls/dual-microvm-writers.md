---
title: "新旧两台 microVM 同时写同一个副本"
type: pitfall
id: agentcore-e-layer-best-practices.s6.pitfall.dual-microvm-writers
chapter: s6
basis: recommendation
tags: [pitfall, severity-high]
source: ["§6.3"]
---

# <a id="agentcore-e-layer-best-practices.s6.pitfall.dual-microvm-writers"></a>新旧两台 microVM 同时写同一个副本
`严重度：高` `建议` · 来源：§6.3（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
相关：另见：[SQLite 不要放在 NFS（S3 Files / EFS）上](sqlite-on-nfs.md#agentcore-e-layer-best-practices.s6.pitfall.sqlite-on-nfs) · 原表：[sec-6.3.tbl1](../tables/sec-6.3.tbl1.md) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.pitfall.dual-microvm-writers,agentcore-e-layer-best-practices.s6.pitfall.sqlite-on-nfs render: paraphrase -->
**现象**：新旧两台 microVM 同时写同一个副本
**原因**：会话恢复时，旧实例可能还没完全退出，新实例已经起来了
**处理**：在 S3 上放一个单写者锁，防止旧实例用旧数据覆盖新数据
