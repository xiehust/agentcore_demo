---
title: "Agent 执行环境"
type: concept
id: agentcore-e-layer-best-practices.s0.concept.agent-execution-environment
chapter: s0
basis: recommendation
tags: [concept]
aliases: ["执行环境"]
source: ["§0"]
---

# <a id="agentcore-e-layer-best-practices.s0.concept.agent-execution-environment"></a>Agent 执行环境
`建议` · 来源：§0（从 Demo 到 10 万用户：AgentC…）
别名：执行环境 · 相关：另见：[用户会话与 microVM 一对一](session-microvm-one-to-one.md#agentcore-e-layer-best-practices.s2.concept.session-microvm-one-to-one) · 被引用于：[出站凭证交给 AgentCore Identity，工具授权交给 Policy](../reference/feature.md#agentcore-e-layer-best-practices.s0.claim.identity-policy-handoff)、[对话历史和长期记忆放在 AgentCore Memory，microVM 不保留](../reference/feature.md#agentcore-e-layer-best-practices.s0.claim.memory-handoff)、[执行环境开审计日志开关，trace 与评估由 Observability 提供](../reference/feature.md#agentcore-e-layer-best-practices.s0.claim.observability-handoff) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.concept.agent-execution-environment render: verbatim -->
Agent 执行环境决定 Agent 的代码在哪里运行、如何隔离、状态存放在哪里、费用如何计算，涉及三个服务：AgentCore Runtime（运行 Agent 本身）、Code Interpreter（运行 Agent 生成的代码）、Browser（供 Agent 操作网页）。执行环境与周边服务有四处交接（Gateway、Identity / Policy、Memory、Observability），本材料只介绍交接接口的配置，不展开周边服务的能力。
