---
title: "重连超过 5 分钟才提示中断；在途工具调用幂等或可从检查点继续（推断）"
type: check
id: agentcore-e-layer-best-practices.s10.check.reconnect-timeout-idempotent-tools
chapter: s10
basis: inference
tags: [check]
source: ["§10.1"]
---

# <a id="agentcore-e-layer-best-practices.s10.check.reconnect-timeout-idempotent-tools"></a>重连超过 5 分钟才提示中断；在途工具调用幂等或可从检查点继续（推断）
`推断` · 来源：§10.1（从 Demo 到 10 万用户：AgentC…）
相关：另见：[时序三：对话中途 microVM 被回收，WebSocket 断开](../pitfalls/mid-conversation-reclaim.md#agentcore-e-layer-best-practices.s10.pitfall.mid-conversation-reclaim) · 原表：[sec-10.1.tbl1](../tables/sec-10.1.tbl1.md) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.check.reconnect-timeout-idempotent-tools,agentcore-e-layer-best-practices.s10.pitfall.mid-conversation-reclaim render: paraphrase -->
这条检查是推断，不是官方给出的要求。

**方法**：检查客户端断线重连的提示逻辑，以及正在执行的工具调用的设计。

**预期结果**：超过 5 分钟还没恢复，才提示"响应已中断"；正在执行的工具调用设计成幂等的，或者能从检查点继续。

**要交回的证据**：素材未写。**失败时**：素材未写。
