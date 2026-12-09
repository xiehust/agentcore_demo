---
title: "用 Router Lambda 异步自调用，把\"收消息\"和\"处理消息\"拆开"
type: task
id: agentcore-e-layer-best-practices.s7.recipe.async-self-invoke
chapter: s7
basis: recommendation
tags: [task]
source: ["§7.3"]
---

# <a id="agentcore-e-layer-best-practices.s7.recipe.async-self-invoke"></a>用 Router Lambda 异步自调用，把"收消息"和"处理消息"拆开
`建议` · 来源：§7.3（从 Demo 到 10 万用户：AgentC…）
相关：缓解：[上游超时比冷启动短：IM webhook 等不到 Agent 冷启动](../pitfalls/webhook-timeout-vs-cold-start.md#agentcore-e-layer-best-practices.s7.pitfall.webhook-timeout-vs-cold-start)、另见 §2.5 · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.recipe.async-self-invoke,agentcore-e-layer-best-practices.s7.pitfall.webhook-timeout-vs-cold-start render: paraphrase -->
**目标**：在 IM webhook 的等待时间内返回 200，Agent 的冷启动和处理放到异步调用里完成。这是推荐做法。

**步骤**：
1. Router Lambda 收到 webhook 后，用 InvocationType=Event 异步调用自己，然后立刻给 IM 平台返回 200。
2. 被异步调用的那次 Lambda 再去查用户、算 Session ID、调用 Runtime，并把结果通过 IM 的发消息 API 推回给用户。
3. 用"正在唤醒你的助手…"这类提示缓解用户感觉到的冷启动。注意：更彻底的办法是缩短 Agent 自己的初始化时间，再配合 V2 快照。

**怎么验证**：IM 平台在 webhook 的等待时间（一般 3–10 秒）内收到 200，不再重试或报错。
