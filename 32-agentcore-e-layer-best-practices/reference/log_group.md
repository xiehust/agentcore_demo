---
title: "参考：日志组（`log_group`）"
type: reference
kind: log_group
---

# 参考：日志组（`log_group`）

本页汇总素材中 `log_group` 类的 1 条事实，同一对象的事实排在一起。值和名称照抄素材；总表下面是每条的原文陈述。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [Agent 的日志组](#agentcore-e-layer-best-practices.s5.claim.cloudwatch-logs-request-id) |  |  | `官方` | §5 |

## 条目

### <a id="agentcore-e-layer-best-practices.s5.claim.cloudwatch-logs-request-id"></a>Agent 的日志组
`官方` · 来源：§5（从 Demo 到 10 万用户：AgentC…）
章节：[5 企业特征三：审计](../topics/s5.md)
<!-- unit: agentcore-e-layer-best-practices.s5.claim.cloudwatch-logs-request-id render: verbatim -->
Runtime 会把 request ID 和执行的命令写进 Agent 的日志组，可以用 request ID 和 CloudTrail 记录对上。
