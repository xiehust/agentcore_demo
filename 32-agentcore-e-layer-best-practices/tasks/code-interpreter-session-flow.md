---
title: "Code Interpreter 调用链路：开会话 → 执行 → 访问数据 → 返回结果 → 停会话 → 审计"
type: task
id: agentcore-e-layer-best-practices.s8.recipe.code-interpreter-session-flow
chapter: s8
basis: official
tags: [task, volatile]
source: ["§8"]
---

# <a id="agentcore-e-layer-best-practices.s8.recipe.code-interpreter-session-flow"></a>Code Interpreter 调用链路：开会话 → 执行 → 访问数据 → 返回结果 → 停会话 → 审计
`官方` `易变：使用前复核` · 来源：§8（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：使用：[AgentCore Code Interpreter](../concepts/code-interpreter-sandbox.md#agentcore-e-layer-best-practices.s8.concept.code-interpreter-sandbox) · 被引用于：[Code Interpreter 会话用完不停，会一直占着配额直到超时](../pitfalls/ci-session-not-stopped.md#agentcore-e-layer-best-practices.s8.pitfall.ci-session-not-stopped) · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.recipe.code-interpreter-session-flow,agentcore-e-layer-best-practices.s8.concept.code-interpreter-sandbox render: paraphrase -->
**目标**：让 Runtime 里的 Agent 在 Code Interpreter 会话里执行模型生成的代码，并把结果交回模型继续推理。

**步骤**：
1. 开会话：Agent 调用 StartCodeInterpreterSession，并设置超时时间；一个 Code Interpreter 下可以同时有多个会话，每个会话有自己的状态和环境。
2. 执行：通过 InvokeCodeInterpreter 执行代码（executeCode）、执行 shell 命令（executeCommand，也有异步的 startCommandExecution / getTask / stopTask），以及读写文件（writeFiles / readFiles / listFiles / removeFiles）。注意：多次执行之间，变量和文件都会保留。
3. 访问数据：VPC 模式下可以挂自带的 S3 Files 或 EFS，也可以访问内网的数据库和 API。
4. 返回结果：执行结果以流的形式返回，Agent 把结果交给模型继续推理。
5. 停会话：用完调用 StopCodeInterpreterSession 释放资源。
6. 审计：每个工具的关键指标进 CloudWatch，API 调用进 CloudTrail。

**怎么验证**：素材没有写怎么验证这条调用链路（素材未给出验证方法）。
