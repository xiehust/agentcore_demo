---
title: "对话历史依赖 microVM 里的数据库，实例没了对话列表也没了"
type: pitfall
id: agentcore-e-layer-best-practices.s6.pitfall.chat-history-in-microvm
chapter: s6
basis: recommendation
tags: [pitfall, severity-medium]
source: ["§6.3"]
---

# <a id="agentcore-e-layer-best-practices.s6.pitfall.chat-history-in-microvm"></a>对话历史依赖 microVM 里的数据库，实例没了对话列表也没了
`严重度：中` `建议` · 来源：§6.3（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
相关：另见：[AgentCore Memory：对话历史和长期记忆的托管存放位置](../reference/feature.md#agentcore-e-layer-best-practices.s6.claim.agentcore-memory) · 原表：[sec-6.3.tbl1](../tables/sec-6.3.tbl1.md) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.pitfall.chat-history-in-microvm,agentcore-e-layer-best-practices.s6.claim.agentcore-memory render: paraphrase -->
**现象**：microVM 里的数据库没了，对话列表也跟着没了
**原因**：对话历史依赖 microVM 里的缓存
**处理**：对话历史以 DynamoDB（或 Memory）为准，不依赖 microVM 里的缓存；实例全部丢失后，也能重建对话
