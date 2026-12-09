---
title: "用户会话与 microVM 一对一"
type: concept
id: agentcore-e-layer-best-practices.s2.concept.session-microvm-one-to-one
chapter: s2
basis: official
tags: [concept]
aliases: ["每会话一台 microVM", "一对一隔离"]
source: ["§2", s0-1]
---

# <a id="agentcore-e-layer-best-practices.s2.concept.session-microvm-one-to-one"></a>用户会话与 microVM 一对一
`官方` · 来源：§2、s0-1（从 Demo 到 10 万用户：AgentC…）
别名：每会话一台 microVM、一对一隔离 · 相关：依赖：[一对一的原因之一：Agent 有状态，状态在会话内直接复用](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.why-one-to-one-stateful)、依赖：[一对一的原因之二：缩小安全暴露面，提示注入只影响单个用户](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.why-one-to-one-security) · 被引用于：[Agent 执行环境](agent-execution-environment.md#agentcore-e-layer-best-practices.s0.concept.agent-execution-environment)、[用户与会话的对应关系由客户服务端维护](../reference/behavior.md#agentcore-e-layer-best-practices.s0.claim.session-id-owned-by-server)、[一对一下必须及时回收空闲 microVM，而会话本身一直有效](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.reclaim-cost-session-valid) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.concept.session-microvm-one-to-one render: verbatim -->
在 AgentCore Runtime 中，每个用户会话独占一台 microVM，CPU、内存和文件系统相互隔离，会话结束即销毁；其它最佳实践都以这一假设为前提。Agent 有状态、并执行模型生成的代码，打破了微服务"无状态、只运行审核过的固定代码"这两个前提，这是采用一对一的根本原因。

## 不要混淆
<!-- unit: agentcore-e-layer-best-practices.s2.concept.session-microvm-one-to-one,agentcore-e-layer-best-practices.s2.claim.why-one-to-one-stateful,agentcore-e-layer-best-practices.s2.claim.why-one-to-one-security render: paraphrase -->
容易和传统微服务的共享实例池混淆。区别在于：微服务由一个服务承载所有用户，实例无状态、只运行经过发布流程审核的固定代码，负载均衡把请求分发到任一实例，用户数据集中存放在共享数据库，实例之间可以随时替换。用户会话与 microVM 一对一则是每个用户会话独占一台 microVM（每个会话一台 microVM，CPU、内存和文件系统相互隔离），会话结束后 microVM 销毁。
