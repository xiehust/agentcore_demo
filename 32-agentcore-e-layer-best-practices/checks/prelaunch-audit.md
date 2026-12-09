---
title: "上线前检查清单 · 审计"
type: check
id: agentcore-e-layer-best-practices.s12.check.prelaunch-audit
chapter: s12
basis: recommendation
tags: [check]
source: ["§12"]
---

# <a id="agentcore-e-layer-best-practices.s12.check.prelaunch-audit"></a>上线前检查清单 · 审计
`建议` · 来源：§12（从 Demo 到 10 万用户：AgentC…）
相关：另见 §5、验证对象：[审计：CloudTrail、CloudWatch、VPC Flow Logs、Browser…](../reference/other.md#agentcore-e-layer-best-practices.s10.claim.audit-sources) · 原表：[sec-12.tbl1](../tables/sec-12.tbl1.md) · 章节：[12 上线前检查清单](../topics/s12.md)
<!-- unit: agentcore-e-layer-best-practices.s12.check.prelaunch-audit,agentcore-e-layer-best-practices.s10.claim.audit-sources render: paraphrase -->
**方法**：逐项核对上线前检查清单的"审计"类检查项。

**预期结果**：后端记录 sub ↔ Session ID ↔ request ID，sidecar 的日志都转发到了 stdout；CloudTrail、VPC Flow Logs 已开启，metric filter 告警已配置。

**要交回的证据**：素材未写。**失败时**：素材未写。
