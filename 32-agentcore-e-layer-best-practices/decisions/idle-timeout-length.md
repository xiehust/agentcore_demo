---
title: "idleRuntimeSessionTimeout 设多长：交互式 Agent 保持默认"
type: decision
id: agentcore-e-layer-best-practices.s2.decision.idle-timeout-length
chapter: s2
basis: recommendation
tags: [decision, escalate-if-unclear, volatile]
source: ["§2.2"]
---

# <a id="agentcore-e-layer-best-practices.s2.decision.idle-timeout-length"></a>idleRuntimeSessionTimeout 设多长：交互式 Agent 保持默认
`escalate: if_unclear（意图不明确时问人）` `建议` `易变：使用前复核` · 来源：§2.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见：[idleRuntimeSessionTimeout：microVM 60–28800 秒，In…](../reference/config.md#agentcore-e-layer-best-practices.s2.claim.idle-runtime-session-timeout) · 原表：[sec-2.2.tbl1](../tables/sec-2.2.tbl1.md) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.decision.idle-timeout-length,agentcore-e-layer-best-practices.s2.claim.idle-runtime-session-timeout render: paraphrase -->
**问题**：idleRuntimeSessionTimeout 保持默认，还是调短或调长？

**选项**：
- `keep-default`：保持默认 900 秒（15 min）
  - 适用：交互式 Agent
  - 代价：素材未给出代价
- `shorter`：调短空闲超时
  - 代价：太短会频繁冷启动
- `longer`：调长空闲超时
  - 代价：太长会让空闲会话一直占着配额，V1 下空闲内存还会持续计费（V2 空闲 120 秒后回收）

**推荐**：交互式 Agent 保持默认即可（建议）

**何时问人**：非交互式场景要在冷启动频率与配额占用、空闲计费之间取舍
