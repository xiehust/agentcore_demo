---
title: "会话创建或销毁中再发操作返回 HTTP 409 RetryableConflictException"
type: pitfall
id: agentcore-e-layer-best-practices.s2.pitfall.retryable-conflict-409
chapter: s2
basis: official
tags: [pitfall]
source: ["§2.1"]
---

# <a id="agentcore-e-layer-best-practices.s2.pitfall.retryable-conflict-409"></a>会话创建或销毁中再发操作返回 HTTP 409 RetryableConflictException
`官方` · 来源：§2.1（从 Demo 到 10 万用户：AgentC…）
相关：属于：[Runtime 会话生命周期（microVM 计算类型）](../concepts/runtime-session-lifecycle.md#agentcore-e-layer-best-practices.s2.concept.runtime-session-lifecycle) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.pitfall.retryable-conflict-409,agentcore-e-layer-best-practices.s2.concept.runtime-session-lifecycle render: paraphrase -->
**现象**：同一会话的第二个操作返回 HTTP 409 RetryableConflictException
**原因**：会话正在创建或销毁时，对同一会话发起了第二个操作
**处理**：用较短的指数退避重试
