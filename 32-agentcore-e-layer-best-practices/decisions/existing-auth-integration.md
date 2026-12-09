---
title: "客户已有自建鉴权系统：Cognito 联邦，还是接入层换 OIDC token（推断）"
type: decision
id: agentcore-e-layer-best-practices.s10.decision.existing-auth-integration
chapter: s10
basis: inference
tags: [decision, escalate-always]
source: ["§10"]
---

# <a id="agentcore-e-layer-best-practices.s10.decision.existing-auth-integration"></a>客户已有自建鉴权系统：Cognito 联邦，还是接入层换 OIDC token（推断）
`escalate: always（必须问人）` `推断` · 来源：§10（从 Demo 到 10 万用户：AgentC…）
相关：另见：[企业身份：登录接企业 IdP，接入层从已认证身份确定 Session ID 并记录对应关系](../reference/other.md#agentcore-e-layer-best-practices.s10.claim.enterprise-identity-session-mapping) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.decision.existing-auth-integration,agentcore-e-layer-best-practices.s10.claim.enterprise-identity-session-mapping render: paraphrase -->
**问题**：客户已经有自己的鉴权系统（企业自有的用户中心或内部 SSO）时，怎么接入企业身份？

**选项**：
- `cognito-federation`：通过 Cognito 联邦接入
  - 代价：素材未给出代价
- `oidc-token-exchange`：由接入层把内部 token 换成标准的 OIDC token
  - 代价：素材未给出代价

**何时问人**：素材未给出推荐
