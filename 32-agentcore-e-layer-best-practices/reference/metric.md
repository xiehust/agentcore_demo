---
title: "参考：指标（`metric`）"
type: reference
kind: metric
---

# 参考：指标（`metric`）

<!-- unit: agentcore-e-layer-best-practices.s5.claim.metric-filter-alert-patterns,agentcore-e-layer-best-practices.s6.claim.per-user-ap-cold-start-latency,agentcore-e-layer-best-practices.s6.claim.page-pin-measured-effect render: paraphrase -->
表中耗时数据来自实测，告警模式是推断，引用时要保留这一区别。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [metric filter 告警](#agentcore-e-layer-best-practices.s5.claim.metric-filter-alert-patterns) |  |  | `推断` | §5 |
| [冷启动耗时（broker 签发凭证 / mount）](#agentcore-e-layer-best-practices.s6.claim.per-user-ap-cold-start-latency) | `broker_p50_ms`=`218`、`mount_p50_s`=`0.94`、`mount_tail_s`=`7.8`、`37.6` | us-west-2 | `实测` `易变：使用前复核` | §6.2 |
| [page pin 前后的首次挂载指标](#agentcore-e-layer-best-practices.s6.claim.page-pin-measured-effect) | `cold_read_mb`=`no_pin`=`37`、`pin`=`3-4`、`major_faults`=`no_pin`=`225`、`pin`=`5-6`、`first_mount_s`=`no_pin`=`0.8-24`、`pin`=`0.7-4.6`、`mount_p50_s`=`no_pin`=`1.96`、`pin`=`0.8`、`extra_before_port_ms`=`30-40` |  | `实测` `易变：使用前复核` | §6.4 |

## 条目

### <a id="agentcore-e-layer-best-practices.s5.claim.metric-filter-alert-patterns"></a>metric filter 告警
`推断` · 来源：§5（从 Demo 到 10 万用户：AgentC…）
章节：[5 企业特征三：审计](../topics/s5.md)
<!-- unit: agentcore-e-layer-best-practices.s5.claim.metric-filter-alert-patterns render: verbatim -->
用 metric filter 在日志里匹配异常模式并触发告警。建议关注的模式：异常命令模式、越权访问被拒、同一 sub 的会话数暴涨、不经 Gateway 的直接调用；具体规则要按客户的威胁模型定。

### <a id="agentcore-e-layer-best-practices.s6.claim.per-user-ap-cold-start-latency"></a>冷启动耗时（broker 签发凭证 / mount）
`实测` `易变：使用前复核` · 来源：§6.2（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4) · 核对于 2026-10-21 · 适用：us-west-2
值：`broker_p50_ms`=`218`、`mount_p50_s`=`0.94`、`mount_tail_s`=`7.8`、`37.6` · 相关：缓解措施：[V2 冷启动：将冷启动所需文件保留在快照中（page pin）](../tasks/v2-page-pin.md#agentcore-e-layer-best-practices.s6.recipe.v2-page-pin) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.per-user-ap-cold-start-latency render: verbatim -->
broker 签发凭证的中位数是 218 ms；mount 的中位数是 0.94 s，长尾出现在新版本发布后的头几次（7.8 s 到 37.6 s），原因是 V2 快照恢复后挂载工具要冷读文件。

### <a id="agentcore-e-layer-best-practices.s6.claim.page-pin-measured-effect"></a>page pin 前后的首次挂载指标
`实测` `易变：使用前复核` · 来源：§6.4（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`cold_read_mb`=`no_pin`=`37`、`pin`=`3-4`、`major_faults`=`no_pin`=`225`、`pin`=`5-6`、`first_mount_s`=`no_pin`=`0.8-24`、`pin`=`0.7-4.6`、`mount_p50_s`=`no_pin`=`1.96`、`pin`=`0.8`、`extra_before_port_ms`=`30-40` · 相关：验证对象：[V2 冷启动：将冷启动所需文件保留在快照中（page pin）](../tasks/v2-page-pin.md#agentcore-e-layer-best-practices.s6.recipe.v2-page-pin) · 原表：[sec-6.4.tbl1](../tables/sec-6.4.tbl1.md) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.page-pin-measured-effect render: verbatim -->
实测：首次挂载 S3 Files 的冷读量从约 37 MB、225 次 major fault 降到 3–4 MB、5–6 次 major fault；首次挂载耗时从 0.8–24 s 降到 0.7–4.6 s；挂载耗时 p50（上线前后各 2 天）从 1.96 s 降到 0.80 s；开端口前多花约 30–40 ms。

## 相关原表

- [sec-6.4.tbl1](../tables/sec-6.4.tbl1.md)：V2 冷启动：将冷启动所需文件保留在快照中
