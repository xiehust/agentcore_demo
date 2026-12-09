---
title: "强制 Runtime 只接受 Gateway 调用后，Web 端 WebSocket 直连被拒绝（推断）"
type: pitfall
id: agentcore-e-layer-best-practices.s10.pitfall.gateway-only-blocks-websocket
chapter: s10
basis: inference
tags: [pitfall, volatile]
source: ["§10"]
---

# <a id="agentcore-e-layer-best-practices.s10.pitfall.gateway-only-blocks-websocket"></a>强制 Runtime 只接受 Gateway 调用后，Web 端 WebSocket 直连被拒绝（推断）
`推断` `易变：使用前复核` · 来源：§10（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见：[进入 Runtime：接入层直接调用（主路径）还是经过 Gateway（可选）](../decisions/gateway-optional.md#agentcore-e-layer-best-practices.s10.decision.gateway-optional) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.pitfall.gateway-only-blocks-websocket,agentcore-e-layer-best-practices.s10.decision.gateway-optional render: paraphrase -->
**说明**：以下为推断
**处理**：素材未给出修复方法（素材没有写 Web 端 WebSocket 与「只接受 Gateway 调用」同时需要时怎么处理）
**现象**：强制 Runtime 只接受 Gateway 的调用后，Web 端 WebSocket 直连 Runtime 的路径被拒绝
**原因**：AWS 文档里 Gateway 的 Runtime target 只覆盖 /invocations（支持 SSE），没有提到 WebSocket
