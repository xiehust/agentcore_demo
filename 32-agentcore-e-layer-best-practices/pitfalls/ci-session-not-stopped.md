---
title: "Code Interpreter 会话用完不停，会一直占着配额直到超时"
type: pitfall
id: agentcore-e-layer-best-practices.s8.pitfall.ci-session-not-stopped
chapter: s8
basis: official
tags: [pitfall, severity-medium, volatile]
source: ["§8"]
---

# <a id="agentcore-e-layer-best-practices.s8.pitfall.ci-session-not-stopped"></a>Code Interpreter 会话用完不停，会一直占着配额直到超时
`严重度：中` `官方` `易变：使用前复核` · 来源：§8（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：属于：[Code Interpreter 调用链路：开会话 → 执行 → 访问数据 → 返回结果 →…](../tasks/code-interpreter-session-flow.md#agentcore-e-layer-best-practices.s8.recipe.code-interpreter-session-flow) · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.pitfall.ci-session-not-stopped,agentcore-e-layer-best-practices.s8.recipe.code-interpreter-session-flow render: paraphrase -->
**现象**：会话会一直占着配额，直到超时；有后台进程时，空闲期间仍然可能计费
**原因**：用完没有调用 StopCodeInterpreterSession
**处理**：用完调用 StopCodeInterpreterSession 释放资源
