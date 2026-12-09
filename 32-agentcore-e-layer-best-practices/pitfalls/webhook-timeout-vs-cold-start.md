---
title: "上游超时比冷启动短：IM webhook 等不到 Agent 冷启动"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.webhook-timeout-vs-cold-start
chapter: s7
basis: inference
tags: [pitfall, severity-high]
source: ["§7.3"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.webhook-timeout-vs-cold-start"></a>上游超时比冷启动短：IM webhook 等不到 Agent 冷启动
`严重度：高` `推断` · 来源：§7.3（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[用 Router Lambda 异步自调用，把"收消息"和"处理消息"拆开](../tasks/async-self-invoke.md#agentcore-e-layer-best-practices.s7.recipe.async-self-invoke) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.webhook-timeout-vs-cold-start,agentcore-e-layer-best-practices.s7.recipe.async-self-invoke render: paraphrase -->
**说明**：以下为推断
**现象**：IM 平台（Telegram、Slack、飞书等）的 webhook 一般只等 3–10 秒，没收到响应就会重试或报错
**原因**：OpenClaw 这类 Agent 的冷启动要几十秒甚至几分钟（某客户的 OpenClaw 改造方案里，端到端冷启动约 4 分钟，主要来自 Agent 自身的初始化，而不是平台本身）
**处理**：把"收消息"和"处理消息"拆开，用异步自调用
