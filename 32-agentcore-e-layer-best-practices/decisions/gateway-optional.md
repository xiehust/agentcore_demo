---
title: "进入 Runtime：接入层直接调用（主路径）还是经过 Gateway（可选）"
type: decision
id: agentcore-e-layer-best-practices.s10.decision.gateway-optional
chapter: s10
basis: recommendation
tags: [decision, escalate-if-unclear]
source: ["§10"]
---

# <a id="agentcore-e-layer-best-practices.s10.decision.gateway-optional"></a>进入 Runtime：接入层直接调用（主路径）还是经过 Gateway（可选）
`escalate: if_unclear（意图不明确时问人）` `建议` · 来源：§10（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3.7 · 被引用于：[强制 Runtime 只接受 Gateway 调用后，Web 端 WebSocket 直连被拒…](../pitfalls/gateway-only-blocks-websocket.md#agentcore-e-layer-best-practices.s10.pitfall.gateway-only-blocks-websocket) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.decision.gateway-optional render: paraphrase -->
**问题**：进入 Runtime 的路径二选一：由接入层直接调用，还是经过 Gateway？

**选项**：
- `direct`：由接入层直接调用 Runtime（实线，主路径）
  - 代价：素材未给出代价
- `via-gateway`：在 Runtime 前面加 Gateway，同时让 Runtime 只接受来自 Gateway 的调用（虚线，可选）
  - 适用：需要统一入口、在 Agent 外面挂 Policy 或 Guardrails、做 A/B 测试时
  - 代价：AWS 文档里 Gateway 的 Runtime target 只覆盖 /invocations（支持 SSE），没有提到 WebSocket

**推荐**：主路径由接入层直接调用；需要统一入口、Policy 或 Guardrails、A/B 测试时才加 Gateway（建议）

**何时问人**：取决于是否需要统一入口、Policy/Guardrails、A/B 测试，以及 Web 端是否要 WebSocket 直连 Runtime
