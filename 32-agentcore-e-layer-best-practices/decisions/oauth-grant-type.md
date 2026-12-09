---
title: "Agent 取第三方凭证：Authorization Code Grant 还是 Client Credentials Grant"
type: decision
id: agentcore-e-layer-best-practices.s4.decision.oauth-grant-type
chapter: s4
basis: official
tags: [decision, escalate-never]
source: ["§4.4"]
---

# <a id="agentcore-e-layer-best-practices.s4.decision.oauth-grant-type"></a>Agent 取第三方凭证：Authorization Code Grant 还是 Client Credentials Grant
`escalate: never（可自行决定）` `官方` · 来源：§4.4（从 Demo 到 10 万用户：AgentC…）
章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.decision.oauth-grant-type render: paraphrase -->
**问题**：Agent 访问第三方服务时用哪种 OAuth 授权方式？

**选项**：
- `authorization-code`：用 Authorization Code Grant（用户委托）
  - 适用：Agent 代表某个用户访问
  - 代价：素材未给出代价
- `client-credentials`：用 Client Credentials Grant
  - 适用：Agent 自主执行任务
  - 代价：素材未给出代价

**推荐**：代表用户访问用 Authorization Code Grant，自主执行任务用 Client Credentials Grant；两种凭证分开管理（官方）
