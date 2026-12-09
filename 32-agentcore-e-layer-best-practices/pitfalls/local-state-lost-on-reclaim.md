---
title: "状态写本地磁盘：microVM 被回收后本地文件和内存一起消失"
type: pitfall
id: agentcore-e-layer-best-practices.s1.pitfall.local-state-lost-on-reclaim
chapter: s1
basis: recommendation
tags: [pitfall]
source: ["§1"]
---

# <a id="agentcore-e-layer-best-practices.s1.pitfall.local-state-lost-on-reclaim"></a>状态写本地磁盘：microVM 被回收后本地文件和内存一起消失
`建议` · 来源：§1（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[状态外置：先用托管方案，有自有 S3 / 按用户隔离要求再自建](../decisions/state-managed-or-self-built.md#agentcore-e-layer-best-practices.s0.decision.state-managed-or-self-built)、另见：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](../decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement) · 原表：[sec-1.tbl1](../tables/sec-1.tbl1.md) · 章节：[1 客户的问题：从 Demo 到上线需要补齐的 8 项能力](../topics/s1.md)
<!-- unit: agentcore-e-layer-best-practices.s1.pitfall.local-state-lost-on-reclaim,agentcore-e-layer-best-practices.s0.decision.state-managed-or-self-built,agentcore-e-layer-best-practices.s6.decision.state-placement render: paraphrase -->
**现象**：microVM 空闲 15 分钟或运行满 8 小时就会被回收，本地文件和内存跟着消失
**原因**：单机 Agent 写本地磁盘，进程常驻
**处理**：对话、文件、数据库都能跨会话、跨设备保留（需要保留的数据均存放于 Runtime 之外）
