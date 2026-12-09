---
title: "什么时候在 Runtime 前面加 Gateway"
type: decision
id: agentcore-e-layer-best-practices.s3.decision.when-to-add-gateway
chapter: s3
basis: recommendation
tags: [decision, escalate-if-unclear]
source: ["§3.7"]
---

# <a id="agentcore-e-layer-best-practices.s3.decision.when-to-add-gateway"></a>什么时候在 Runtime 前面加 Gateway
`escalate: if_unclear（意图不明确时问人）` `建议` · 来源：§3.7（从 Demo 到 10 万用户：AgentC…）
相关：另见：[可选：把 Runtime 注册成 Gateway 的 Runtime target，让 Gat…](../reference/feature.md#agentcore-e-layer-best-practices.s3.claim.gateway-runtime-target) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.decision.when-to-add-gateway,agentcore-e-layer-best-practices.s3.claim.gateway-runtime-target render: paraphrase -->
**问题**：是否需要在 Runtime 前面加 AgentCore Gateway？

**选项**：
- `no-gateway`：不加 Gateway，用第 3.1–3.4 节的做法
  - 适用：客户端只通过一个后端访问一个 Agent
  - 代价：素材未给出代价
- `add-gateway`：把 Runtime 注册成 Gateway 的 AgentCore Runtime target（让 Gateway 成为调用 Runtime 的唯一入口），并让 Runtime 拒收绕过 Gateway 的直接调用
  - 适用：多个 Agent 需要统一入口、需要在 Agent 外面挂 Guardrails 或 Policy、需要用真实流量做 A/B 测试
  - 代价：素材未给出代价

**推荐**：不是所有场景都需要 Gateway；有统一入口、外挂 Guardrails / Policy 或 A/B 测试需求时再加（建议）

**何时问人**：取决于是否有多 Agent 统一入口、外挂 Guardrails / Policy、真实流量 A/B 测试这些需求
