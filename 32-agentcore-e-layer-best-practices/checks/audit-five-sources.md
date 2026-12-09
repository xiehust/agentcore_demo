---
title: "审计链路验收：能回答\"谁、在什么时间、通过哪个会话、让 Agent 做了什么\""
type: check
id: agentcore-e-layer-best-practices.s5.check.audit-five-sources
chapter: s5
basis: official
tags: [check]
source: ["§5"]
---

# <a id="agentcore-e-layer-best-practices.s5.check.audit-five-sources"></a>审计链路验收：能回答"谁、在什么时间、通过哪个会话、让 Agent 做了什么"
`官方` · 来源：§5（从 Demo 到 10 万用户：AgentC…）
章节：[5 企业特征三：审计](../topics/s5.md)
<!-- unit: agentcore-e-layer-best-practices.s5.check.audit-five-sources render: paraphrase -->
**方法**：用关联键（request ID · Session ID · 时间窗 / ENI · Browser sessionId）把五个并列的审计数据源串起来，再统一做告警。

**预期结果**：能回答「谁、在什么时间、通过哪个会话、让 Agent 做了什么」。

**要交回的证据**：素材未写。**失败时**：素材未写。
