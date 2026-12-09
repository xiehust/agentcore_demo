---
title: "prompt 里塞 toolUse 结构，可能跳过模型推理直接执行工具"
type: pitfall
id: agentcore-e-layer-best-practices.s4.pitfall.tooluse-in-prompt-bypass
chapter: s4
basis: official
tags: [pitfall, severity-high]
source: ["§4.5"]
---

# <a id="agentcore-e-layer-best-practices.s4.pitfall.tooluse-in-prompt-bypass"></a>prompt 里塞 toolUse 结构，可能跳过模型推理直接执行工具
`严重度：高` `官方` · 来源：§4.5（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[entrypoint 校验 prompt 是非空字符串](../checks/prompt-type-validation.md#agentcore-e-layer-best-practices.s4.check.prompt-type-validation) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.pitfall.tooluse-in-prompt-bypass,agentcore-e-layer-best-practices.s4.check.prompt-type-validation render: paraphrase -->
**现象**：Agent 框架可能跳过模型推理，直接执行调用方塞进来的工具，同时绕过 guardrail 和 system prompt
**原因**：entrypoint 收到的 payload 是任意 JSON，调用方可以在 prompt 字段里放一个包含 toolUse 的结构而不是字符串，而 Agent 框架接受非字符串的内容块；payload.get("prompt", "Hello") 这样的默认值写法拦不住非字符串的输入
**处理**：用 Pydantic 或 Zod 定义 schema，把 prompt 声明为 str；接受多轮消息数组时，剔除用户传入的 toolUse 块
