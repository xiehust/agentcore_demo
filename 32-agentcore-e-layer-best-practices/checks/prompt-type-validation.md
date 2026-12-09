---
title: "entrypoint 校验 prompt 是非空字符串"
type: check
id: agentcore-e-layer-best-practices.s4.check.prompt-type-validation
chapter: s4
basis: official
tags: [check]
source: ["§4.5"]
---

# <a id="agentcore-e-layer-best-practices.s4.check.prompt-type-validation"></a>entrypoint 校验 prompt 是非空字符串
`官方` · 来源：§4.5（从 Demo 到 10 万用户：AgentC…）
相关：缓解：[prompt 里塞 toolUse 结构，可能跳过模型推理直接执行工具](../pitfalls/tooluse-in-prompt-bypass.md#agentcore-e-layer-best-practices.s4.pitfall.tooluse-in-prompt-bypass) · 代码：[sec-4.5.code1.py](../code/sec-4.5.code1.py) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.check.prompt-type-validation,agentcore-e-layer-best-practices.s4.pitfall.tooluse-in-prompt-bypass render: paraphrase -->
**方法**：在 entrypoint 里取 payload 的 prompt，先用 isinstance(user_message, str) 和 strip() 判断，通过后才交给 agent。

**预期结果**：非字符串或空的 prompt 直接返回 {"error": "Invalid input: 'prompt' must be a non-empty string"}，不交给 agent。

**要交回的证据**：素材未写。**失败时**：非字符串的 prompt 没被拦下时，调用方可以在 prompt 字段里放一个包含 toolUse 的结构；Agent 框架如果接受非字符串的内容块，可能会跳过模型推理直接执行这个工具，同时绕过 guardrail 和 system prompt。
