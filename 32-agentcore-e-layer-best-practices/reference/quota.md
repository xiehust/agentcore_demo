---
title: "参考：配额（`quota`）"
type: reference
kind: quota
---

# 参考：配额（`quota`）

<!-- unit: agentcore-e-layer-best-practices.s2.claim.quota-active-sessions,agentcore-e-layer-best-practices.s2.claim.quota-session-rate-and-tps,agentcore-e-layer-best-practices.s3.claim.header-allowlist-limits,agentcore-e-layer-best-practices.s6.claim.byo-fs-config-limits,agentcore-e-layer-best-practices.s6.claim.s3files-access-point-quota,agentcore-e-layer-best-practices.s8.claim.ci-quotas,agentcore-e-layer-best-practices.s9.claim.browser-concurrency-quotas render: paraphrase -->
这张表里的配额值都变化较快，引用前先到当前官方配额页复核；标注“可提升”的值是默认值，不是硬上限。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [每账号活跃会话数](#agentcore-e-layer-best-practices.s2.claim.quota-active-sessions) | `us-east-1`=`5000`、`us-west-2`=`5000`、`other_regions`=`2500`、`adjustable`=`true` |  | `官方` `易变：使用前复核` | §2.7 |
| [Runtime 会话创建速率与数据面 API 速率](#agentcore-e-layer-best-practices.s2.claim.quota-session-rate-and-tps) | `new_session_tps`=`25`、`data_plane_tps`=`1000`、`adjustable`=`true` |  | `官方` `易变：使用前复核` | §2.7 |
| [`requestHeaderAllowlist`](#agentcore-e-layer-best-practices.s3.claim.header-allowlist-limits) | `max_headers_per_runtime`=`20`、`max_value_kb`=`4` |  | `官方` `易变：使用前复核` | §3.8 |
| [Runtime 文件系统配置数](#agentcore-e-layer-best-practices.s6.claim.byo-fs-config-limits) | `total`=`5`、`s3_files`=`2`、`efs`=`2`、`session_storage`=`1` |  | `官方` `易变：使用前复核` | §6.1 |
| [S3 Files access point 数量 / 文件系统](#agentcore-e-layer-best-practices.s6.claim.s3files-access-point-quota) | `25000` |  | `官方` `易变：使用前复核` | §6.2 |
| [Code Interpreter Service Quotas](#agentcore-e-layer-best-practices.s8.claim.ci-quotas) | `concurrent_sessions_per_account`=`1000`、`configs_per_account`=`1000`、`per_session_vcpu`=`2`、`per_session_memory_gb`=`8` |  | `官方` `易变：使用前复核` | §8.2 |
| [Browser 并发会话配额](#agentcore-e-layer-best-practices.s9.claim.browser-concurrency-quotas) | `sessions_per_browser_resource`=`500`、`active_sessions_per_account`=`1000`、`account_quota_adjustable`=`true` |  | `官方` `易变：使用前复核` | §9.1、§9.4 |

## 条目

### <a id="agentcore-e-layer-best-practices.s2.claim.quota-active-sessions"></a>每账号活跃会话数
`官方` `易变：使用前复核` · 来源：§2.7（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`us-east-1`=`5000`、`us-west-2`=`5000`、`other_regions`=`2500`、`adjustable`=`true` · 相关：另见：[状态没变也更新 time_of_last_update，空闲会话不被释放](../pitfalls/time-of-last-update-keeps-idle.md#agentcore-e-layer-best-practices.s0.pitfall.time-of-last-update-keeps-idle)、另见：[空闲会话不被释放，产生额外成本（time_of_last_update 每次都设成当前时间）](../pitfalls/idle-session-not-released.md#agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released) · 原表：[sec-2.7.tbl1](../tables/sec-2.7.tbl1.md) · 被引用于：[新会话创建 25 TPS、数据面 API 1,000 TPS（每账号，可提升）](quota.md#agentcore-e-layer-best-practices.s2.claim.quota-session-rate-and-tps)、[同步请求超时 15 分钟，不可提升；更长的任务走异步，最长 8 小时](limit.md#agentcore-e-layer-best-practices.s2.claim.limit-sync-request-timeout)、[流式连接 60 分钟、payload 100 MB、容器镜像 2 GB，均不可提升](limit.md#agentcore-e-layer-best-practices.s2.claim.limits-stream-payload-image) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.quota-active-sessions render: verbatim -->
§2.7 表列出上线前需要事先知道的 Runtime 配额（默认值、能否提升）。其中活跃会话配额是上线时最常触及的一项：每账号活跃会话数在 us-east-1、us-west-2 默认 5,000，其他 Region 为 2,500，可以提升。

### <a id="agentcore-e-layer-best-practices.s2.claim.quota-session-rate-and-tps"></a>Runtime 会话创建速率与数据面 API 速率
`官方` `易变：使用前复核` · 来源：§2.7（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`new_session_tps`=`25`、`data_plane_tps`=`1000`、`adjustable`=`true` · 相关：另见：[每账号活跃会话数：us-east-1 / us-west-2 为 5,000，其他 Regio…](quota.md#agentcore-e-layer-best-practices.s2.claim.quota-active-sessions) · 原表：[sec-2.7.tbl1](../tables/sec-2.7.tbl1.md) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.quota-session-rate-and-tps render: verbatim -->
新会话创建速率默认每账号 25 TPS；数据面 API 速率（InvokeAgentRuntime 等共享）默认每账号 1,000 TPS；两者都可以提升。

### <a id="agentcore-e-layer-best-practices.s3.claim.header-allowlist-limits"></a>`requestHeaderAllowlist`
`官方` `易变：使用前复核` · 来源：§3.8（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`max_headers_per_runtime`=`20`、`max_value_kb`=`4` · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.header-allowlist-limits render: verbatim -->
通过 requestHeaderAllowlist 把自定义 header 传进 Agent；每个 Runtime 最多配 20 个 header，每个值最大 4 KB。

### <a id="agentcore-e-layer-best-practices.s6.claim.byo-fs-config-limits"></a>Runtime 文件系统配置数
`官方` `易变：使用前复核` · 来源：§6.1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`total`=`5`、`s3_files`=`2`、`efs`=`2`、`session_storage`=`1` · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.byo-fs-config-limits render: verbatim -->
一个 Runtime 最多 5 个文件系统配置：S3 Files 最多 2 个、EFS 最多 2 个、Session storage 最多 1 个。挂载路径必须是 /mnt/ 下的一级目录。

### <a id="agentcore-e-layer-best-practices.s6.claim.s3files-access-point-quota"></a>S3 Files access point 数量 / 文件系统
`官方` `易变：使用前复核` · 来源：§6.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`25000` · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.s3files-access-point-quota render: verbatim -->
每个 S3 Files 文件系统最多 25,000 个 access point。用户更多时，按用户分到多个文件系统，映射表里记下每个用户在哪个文件系统，broker 读到哪个就挂哪个。

### <a id="agentcore-e-layer-best-practices.s8.claim.ci-quotas"></a>Code Interpreter Service Quotas
`官方` `易变：使用前复核` · 来源：§8.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`concurrent_sessions_per_account`=`1000`、`configs_per_account`=`1000`、`per_session_vcpu`=`2`、`per_session_memory_gb`=`8` · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.claim.ci-quotas render: verbatim -->
每账号并发活跃会话 1,000 个（可以提工单提升）；每账号最多 1,000 个 Code Interpreter 配置；单会话最多 2 vCPU / 8 GB（不可调整）。

### <a id="agentcore-e-layer-best-practices.s9.claim.browser-concurrency-quotas"></a>Browser 并发会话配额
`官方` `易变：使用前复核` · 来源：§9.1、§9.4（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`sessions_per_browser_resource`=`500`、`active_sessions_per_account`=`1000`、`account_quota_adjustable`=`true` · 被引用于：[上线前检查清单 · 配额与成本](../checks/prelaunch-quota-cost.md#agentcore-e-layer-best-practices.s12.check.prelaunch-quota-cost) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.browser-concurrency-quotas render: verbatim -->
一个 Browser 资源最多同时 500 个会话；每账号并发活跃会话 1,000 个，可以提工单提升。

## 相关原表

- [sec-2.7.tbl1](../tables/sec-2.7.tbl1.md)：需要事先知道的配额
