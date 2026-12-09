---
title: "交还控制前不清理页面，敏感输入对 Agent 可见"
type: pitfall
id: agentcore-e-layer-best-practices.s9.pitfall.handback-page-state-visible
chapter: s9
basis: inference
tags: [pitfall]
source: ["§9"]
---

# <a id="agentcore-e-layer-best-practices.s9.pitfall.handback-page-state-visible"></a>交还控制前不清理页面，敏感输入对 Agent 可见
`推断` · 来源：§9（从 Demo 到 10 万用户：AgentC…）
相关：另见：[用户接管控制期间，自动化流被禁用](../reference/api.md#agentcore-e-layer-best-practices.s9.claim.take-control-disables-automation) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.pitfall.handback-page-state-visible,agentcore-e-layer-best-practices.s9.claim.take-control-disables-automation render: paraphrase -->
**说明**：以下为推断
**现象**：用户接管控制输入密码、验证码等敏感信息后交还控制，页面状态（包括已经填写的字段和 cookie）对 Agent 可见
**原因**：交还控制后，页面状态（包括已经填写的字段和 cookie）对 Agent 是可见的
**处理**：敏感信息输入完成后，先离开那个页面或清理表单，再把控制交还给 Agent
