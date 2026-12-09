---
title: "用户直接调用执行环境，还是经 AgentCore Gateway 作为唯一入口"
type: decision
id: agentcore-e-layer-best-practices.s0.decision.gateway-or-direct-invoke
chapter: s0
basis: recommendation
tags: [decision, escalate-if-unclear]
source: ["§0"]
---

# <a id="agentcore-e-layer-best-practices.s0.decision.gateway-or-direct-invoke"></a>用户直接调用执行环境，还是经 AgentCore Gateway 作为唯一入口
`escalate: if_unclear（意图不明确时问人）` `建议` · 来源：§0（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3.7 · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.decision.gateway-or-direct-invoke render: paraphrase -->
**问题**：经企业 IdP 认证后的用户，直接调用执行环境，还是把 AgentCore Gateway 作为调用 Runtime 的唯一入口？

**选项**：
- `direct`：用户经企业 IdP（如 Okta、Entra ID、Cognito）认证后直接调用执行环境
  - 适用：主路径（图中实线）
  - 代价：素材未给出代价
- `via-gateway`：以 AgentCore Gateway 作为调用 Runtime 的唯一入口（安全最佳实践 "Front your runtime with an AgentCore Gateway"），提供统一入口、A/B
  - 适用：可选路径（图中虚线）
  - 代价：采用 Gateway 时，Runtime 须拒绝绕过 Gateway 的直接调用

**推荐**：材料以直接调用为主路径、Gateway 为可选路径，两者二选一（建议）

**何时问人**：两者二选一，取决于是否要用 Gateway 做统一入口
