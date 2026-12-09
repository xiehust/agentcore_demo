---
title: "时序三：对话中途 microVM 被回收，WebSocket 断开"
type: pitfall
id: agentcore-e-layer-best-practices.s10.pitfall.mid-conversation-reclaim
chapter: s10
basis: recommendation
tags: [pitfall]
source: ["§10.1"]
---

# <a id="agentcore-e-layer-best-practices.s10.pitfall.mid-conversation-reclaim"></a>时序三：对话中途 microVM 被回收，WebSocket 断开
`建议` · 来源：§10.1（从 Demo 到 10 万用户：AgentC…）
相关：另见：[时序一：用户登录后的第一条消息（冷启动）](../reference/behavior.md#agentcore-e-layer-best-practices.s10.claim.cold-start-sequence) · 原表：[sec-10.1.tbl1](../tables/sec-10.1.tbl1.md) · 被引用于：[重连超过 5 分钟才提示中断；在途工具调用幂等或可从检查点继续（推断）](../checks/reconnect-timeout-idempotent-tools.md#agentcore-e-layer-best-practices.s10.check.reconnect-timeout-idempotent-tools) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.pitfall.mid-conversation-reclaim,agentcore-e-layer-best-practices.s10.claim.cold-start-sequence render: paraphrase -->
**现象**：对话中途 microVM 被回收（空闲超时、发版、崩溃），客户端的 WebSocket 断开
**原因**：空闲超时、发版、崩溃，都按 microVM 回收处理
**处理**：客户端发现 WebSocket 断开后先冻结界面，再按逐次加长的间隔重连（间隔最长 30 秒）；重连时用同一个 Session ID，触发冷启动恢复
**如何发现**：客户端发现 WebSocket 断开
