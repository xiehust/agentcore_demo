---
title: "只有本地日志：出了问题说不清谁在何时通过哪个会话执行了什么"
type: pitfall
id: agentcore-e-layer-best-practices.s1.pitfall.no-audit-trail
chapter: s1
basis: recommendation
tags: [pitfall]
source: ["§1"]
---

# <a id="agentcore-e-layer-best-practices.s1.pitfall.no-audit-trail"></a>只有本地日志：出了问题说不清谁在何时通过哪个会话执行了什么
`建议` · 来源：§1（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[执行环境开审计日志开关，trace 与评估由 Observability 提供](../reference/feature.md#agentcore-e-layer-best-practices.s0.claim.observability-handoff)、另见 §5 · 原表：[sec-1.tbl1](../tables/sec-1.tbl1.md) · 章节：[1 客户的问题：从 Demo 到上线需要补齐的 8 项能力](../topics/s1.md)
<!-- unit: agentcore-e-layer-best-practices.s1.pitfall.no-audit-trail,agentcore-e-layer-best-practices.s0.claim.observability-handoff render: paraphrase -->
**现象**：出了问题说不清谁、在什么时间、通过哪个会话、执行了什么
**原因**：单机 Agent 只有本地日志，或者没有日志
**处理**：API 调用、执行的命令、浏览器操作都可以追溯
