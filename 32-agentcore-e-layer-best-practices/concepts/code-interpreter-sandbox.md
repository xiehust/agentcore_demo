---
title: "AgentCore Code Interpreter"
type: concept
id: agentcore-e-layer-best-practices.s8.concept.code-interpreter-sandbox
chapter: s8
basis: official
tags: [concept]
aliases: ["Code Interpreter"]
source: ["§8"]
---

# <a id="agentcore-e-layer-best-practices.s8.concept.code-interpreter-sandbox"></a>AgentCore Code Interpreter
`官方` · 来源：§8（从 Demo 到 10 万用户：AgentC…）
别名：Code Interpreter · 被引用于：[Code Interpreter 调用链路：开会话 → 执行 → 访问数据 → 返回结果 →…](../tasks/code-interpreter-session-flow.md#agentcore-e-layer-best-practices.s8.recipe.code-interpreter-session-flow) · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.concept.code-interpreter-sandbox render: verbatim -->
把模型生成的代码放进一个独立的沙箱里执行：每个会话一台 microVM，CPU、内存、文件系统都隔离，会话结束后 microVM 被销毁，内存被清零。

## 不要混淆
<!-- unit: agentcore-e-layer-best-practices.s8.concept.code-interpreter-sandbox render: paraphrase -->
容易和单机 Agent 本地执行代码混淆。单机 Agent 执行模型生成的代码时，代码直接跑在用户的电脑上，和 Agent 共用同一个权限边界；AgentCore Code Interpreter 则把代码放进独立的沙箱，每个会话一台 microVM，CPU、内存、文件系统都隔离。
