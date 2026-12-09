---
title: "参考：限制（`limit`）"
type: reference
kind: limit
---

# 参考：限制（`limit`）

<!-- unit: agentcore-e-layer-best-practices.s2.claim.session-id-min-length,agentcore-e-layer-best-practices.s2.claim.microvm-session-resource-limit,agentcore-e-layer-best-practices.s2.claim.instances-no-byo-filesystem,agentcore-e-layer-best-practices.s2.claim.v2-env-var-size-limit,agentcore-e-layer-best-practices.s2.claim.limit-sync-request-timeout,agentcore-e-layer-best-practices.s2.claim.limits-stream-payload-image,agentcore-e-layer-best-practices.s3.claim.one-inbound-auth-per-runtime,agentcore-e-layer-best-practices.s3.claim.session-id-min-length,agentcore-e-layer-best-practices.s4.claim.command-timeout,agentcore-e-layer-best-practices.s6.claim.session-storage-capacity,agentcore-e-layer-best-practices.s6.claim.session-storage-posix-limits,agentcore-e-layer-best-practices.s6.claim.page-pin-limits,agentcore-e-layer-best-practices.s8.claim.ci-data-size-limits,agentcore-e-layer-best-practices.s8.claim.ci-session-timeout,agentcore-e-layer-best-practices.s9.claim.browser-session-limits,agentcore-e-layer-best-practices.s9.claim.policy-file-limits render: paraphrase -->
这张表列出各项上限和限制；使用某个值之前，先看对应条目里写明的适用条件，例如计算类型、是否可以提升。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [runtimeSessionId 最小长度](#agentcore-e-layer-best-practices.s2.claim.session-id-min-length) | `min_chars`=`33` |  | `官方` `易变：使用前复核` | §2.1 |
| [microVM 单会话资源上限](#agentcore-e-layer-best-practices.s2.claim.microvm-session-resource-limit) | `vcpu`=`2`、`memory_gb`=`8` |  | `官方` `易变：使用前复核` | §2.4 |
| [Instances 自带文件系统](#agentcore-e-layer-best-practices.s2.claim.instances-no-byo-filesystem) |  |  | `官方` `易变：使用前复核` | §2.4 |
| [环境变量总大小上限](#agentcore-e-layer-best-practices.s2.claim.v2-env-var-size-limit) | `v2_direct_code_kb`=`1.5`、`v2_container_kb`=`2.5`、`v1_kb`=`4` | Runtime V1、Runtime V2 | `官方` `易变：使用前复核` | §2.5 |
| [同步请求超时](#agentcore-e-layer-best-practices.s2.claim.limit-sync-request-timeout) | `sync_timeout_min`=`15`、`async_max_h`=`8`、`adjustable`=`false` |  | `官方` `易变：使用前复核` | §2.7 |
| [流式连接时长、payload 与容器镜像大小](#agentcore-e-layer-best-practices.s2.claim.limits-stream-payload-image) | `streaming_max_min`=`60`、`payload_mb`=`100`、`container_image_gb`=`2`、`adjustable`=`false` |  | `官方` `易变：使用前复核` | §2.7 |
| [Runtime 入站认证方式数](#agentcore-e-layer-best-practices.s3.claim.one-inbound-auth-per-runtime) | `1` |  | `官方` `易变：使用前复核` | §3.1、§3.6 |
| [Session ID 最小长度](#agentcore-e-layer-best-practices.s3.claim.session-id-min-length) | `min_chars`=`33`、`uuid5_chars`=`36` |  | `官方` `易变：使用前复核` | §3.3 |
| [InvokeAgentRuntimeCommand 超时](#agentcore-e-layer-best-practices.s4.claim.command-timeout) | `min_s`=`1`、`max_s`=`3600`、`default_s`=`300` |  | `官方` `易变：使用前复核` | §4.3 |
| [Session storage 容量](#agentcore-e-layer-best-practices.s6.claim.session-storage-capacity) | `per_session_gb`=`1`、`metadata_mb`=`50`、`approx_files`=`100000-200000` |  | `官方` `preview` `易变：使用前复核` | §6.1、§6 |
| [Session storage 不支持的操作](#agentcore-e-layer-best-practices.s6.claim.session-storage-posix-limits) | `硬链接`、`设备文件`、`FIFO`、`UNIX socket`、`xattr`、`fallocate` |  | `官方` `preview` `易变：使用前复核` | §6.1 |
| [page pin](#agentcore-e-layer-best-practices.s6.claim.page-pin-limits) |  |  | `实测` `易变：使用前复核` | §6.4 |
| [Code Interpreter 文件大小](#agentcore-e-layer-best-practices.s8.claim.ci-data-size-limits) | `inline_upload_mb`=`100`、`via_s3_gb`=`5` |  | `官方` `易变：使用前复核` | §8 |
| [Code Interpreter 会话超时](#agentcore-e-layer-best-practices.s8.claim.ci-session-timeout) | `default_s`=`900`、`max_h`=`8` |  | `官方` `易变：使用前复核` | §8.1、§8 |
| [Browser 会话超时与规格](#agentcore-e-layer-best-practices.s9.claim.browser-session-limits) | `session_timeout_default_min`=`15`、`session_timeout_max_h`=`8`、`vcpu_per_session`=`1`、`memory_gb_per_session`=`4` |  | `官方` `易变：使用前复核` | §9.1、§9.4 |
| [Browser 企业策略文件](#agentcore-e-layer-best-practices.s9.claim.policy-file-limits) | `max_policy_files`=`10`、`max_file_size_mb`=`5`、`bucket_same_region`=`true` |  | `官方` `易变：使用前复核` | §9.2、§9 |

## 条目

### <a id="agentcore-e-layer-best-practices.s2.claim.session-id-min-length"></a>runtimeSessionId 最小长度
`官方` `易变：使用前复核` · 来源：§2.1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`min_chars`=`33` · 相关：属于：[Runtime 会话生命周期（microVM 计算类型）](../concepts/runtime-session-lifecycle.md#agentcore-e-layer-best-practices.s2.concept.runtime-session-lifecycle) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.session-id-min-length render: verbatim -->
Runtime 的 Session ID（runtimeSessionId）至少 33 个字符。

### <a id="agentcore-e-layer-best-practices.s2.claim.microvm-session-resource-limit"></a>microVM 单会话资源上限
`官方` `易变：使用前复核` · 来源：§2.4（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`vcpu`=`2`、`memory_gb`=`8` · 相关：属于：[计算类型选 microVM（默认）还是 Instances](../decisions/microvm-or-instances.md#agentcore-e-layer-best-practices.s2.decision.microvm-or-instances) · 原表：[sec-2.4.tbl1](../tables/sec-2.4.tbl1.md) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.microvm-session-resource-limit render: verbatim -->
microVM 计算类型下单个会话的资源上限是 2 vCPU / 8 GB；Instances 下由所选实例类型决定。

### <a id="agentcore-e-layer-best-practices.s2.claim.instances-no-byo-filesystem"></a>Instances 自带文件系统
`官方` `易变：使用前复核` · 来源：§2.4（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：属于：[计算类型选 microVM（默认）还是 Instances](../decisions/microvm-or-instances.md#agentcore-e-layer-best-practices.s2.decision.microvm-or-instances) · 原表：[sec-2.4.tbl1](../tables/sec-2.4.tbl1.md) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.instances-no-byo-filesystem render: verbatim -->
自带文件系统（S3 Files / EFS）只在 microVM 计算类型下支持；Instances 计算类型不支持，配置时会报 ValidationException。

### <a id="agentcore-e-layer-best-practices.s2.claim.v2-env-var-size-limit"></a>环境变量总大小上限
`官方` `易变：使用前复核` · 来源：§2.5（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28 · 适用：Runtime V1、Runtime V2
值：`v2_direct_code_kb`=`1.5`、`v2_container_kb`=`2.5`、`v1_kb`=`4` · 相关：属于：[平台版本 V2（platformVersion）](../concepts/platform-version-v2-snapshot.md#agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.v2-env-var-size-limit render: verbatim -->
V2 下环境变量总大小上限是 1.5 KB（直接代码部署）或 2.5 KB（容器），比 V1 的 4 KB 小。

### <a id="agentcore-e-layer-best-practices.s2.claim.limit-sync-request-timeout"></a>同步请求超时
`官方` `易变：使用前复核` · 来源：§2.7（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`sync_timeout_min`=`15`、`async_max_h`=`8`、`adjustable`=`false` · 相关：另见：[每账号活跃会话数：us-east-1 / us-west-2 为 5,000，其他 Regio…](quota.md#agentcore-e-layer-best-practices.s2.claim.quota-active-sessions) · 原表：[sec-2.7.tbl1](../tables/sec-2.7.tbl1.md) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.limit-sync-request-timeout render: verbatim -->
同步请求超时 15 分钟，不可以提升；更长的任务走异步，最长 8 小时。

### <a id="agentcore-e-layer-best-practices.s2.claim.limits-stream-payload-image"></a>流式连接时长、payload 与容器镜像大小
`官方` `易变：使用前复核` · 来源：§2.7（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`streaming_max_min`=`60`、`payload_mb`=`100`、`container_image_gb`=`2`、`adjustable`=`false` · 相关：另见：[每账号活跃会话数：us-east-1 / us-west-2 为 5,000，其他 Regio…](quota.md#agentcore-e-layer-best-practices.s2.claim.quota-active-sessions) · 原表：[sec-2.7.tbl1](../tables/sec-2.7.tbl1.md) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.limits-stream-payload-image render: verbatim -->
流式连接最长 60 分钟；请求、响应的 payload 大小上限 100 MB；容器镜像大小上限 2 GB；三者都不可以提升。

### <a id="agentcore-e-layer-best-practices.s3.claim.one-inbound-auth-per-runtime"></a>Runtime 入站认证方式数
`官方` `易变：使用前复核` · 来源：§3.1、§3.6（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`1` · 相关：另见 §3.5、另见 §3.6 · 原表：[sec-3.6.tbl1](../tables/sec-3.6.tbl1.md) · 被引用于：[Runtime 入站认证：IAM SigV4 还是 JWT](../decisions/inbound-auth.md#agentcore-e-layer-best-practices.s3.decision.inbound-auth)、[多渠道共用一个 Runtime：入站认证统一选 SigV4 还是 JWT](../decisions/multichannel-inbound-auth.md#agentcore-e-layer-best-practices.s3.decision.multichannel-inbound-auth)、[浏览器的 WebSocket API 无法设置 Authorization header](behavior.md#agentcore-e-layer-best-practices.s3.claim.browser-websocket-no-auth-header) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.one-inbound-auth-per-runtime render: verbatim -->
一个 Runtime 同一时间只能用 SigV4 或 JWT 其中一种入站认证；两种都需要的话，分别建不同的版本或不同的 Runtime。这条限制也决定了多渠道接入和 Web 端 WebSocket 的接法。

### <a id="agentcore-e-layer-best-practices.s3.claim.session-id-min-length"></a>Session ID 最小长度
`官方` `易变：使用前复核` · 来源：§3.3（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`min_chars`=`33`、`uuid5_chars`=`36` · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.session-id-min-length render: verbatim -->
Session ID 要求至少 33 个字符；uuid5 的结果是 36 个字符，满足要求。

### <a id="agentcore-e-layer-best-practices.s4.claim.command-timeout"></a>InvokeAgentRuntimeCommand 超时
`官方` `易变：使用前复核` · 来源：§4.3（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`min_s`=`1`、`max_s`=`3600`、`default_s`=`300` · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.command-timeout render: verbatim -->
命令执行要设置合理的超时（取值 1–3600 秒，默认 300 秒），防止失控的进程一直占着资源。

### <a id="agentcore-e-layer-best-practices.s6.claim.session-storage-capacity"></a>Session storage 容量
`官方` `preview` `易变：使用前复核` · 来源：§6.1、§6（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`per_session_gb`=`1`、`metadata_mb`=`50`、`approx_files`=`100000-200000` · 原表：[sec-6.tbl1](../tables/sec-6.tbl1.md) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.session-storage-capacity render: verbatim -->
Session storage 每个会话最多 1 GB；文件系统元数据约 50 MB，大约对应 10 万到 20 万个文件。只在一个会话里用的工作区文件可以放在 Session storage。

### <a id="agentcore-e-layer-best-practices.s6.claim.session-storage-posix-limits"></a>Session storage 不支持的操作
`官方` `preview` `易变：使用前复核` · 来源：§6.1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`硬链接`、`设备文件`、`FIFO`、`UNIX socket`、`xattr`、`fallocate` · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.session-storage-posix-limits render: verbatim -->
Session storage 不支持硬链接、设备文件、FIFO、UNIX socket、扩展属性（xattr）、fallocate；advisory lock 只在一个运行中的会话里有效，停止和恢复后不保留，git 不受影响。chmod 和 stat 能正常工作，但访问检查总是通过，因为 microVM 里只有 Agent 这一个用户。

### <a id="agentcore-e-layer-best-practices.s6.claim.page-pin-limits"></a>page pin
`实测` `易变：使用前复核` · 来源：§6.4（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28 · 失效条件：后续平台版本优化了快照恢复的冷读
相关：属于：[V2 冷启动：将冷启动所需文件保留在快照中（page pin）](../tasks/v2-page-pin.md#agentcore-e-layer-best-practices.s6.recipe.v2-page-pin) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.page-pin-limits render: verbatim -->
pin 只能保住文件内容，保不住目录项和 inode；清缓存同时清掉了这些元数据，所以 pin 之后挂载仍有 1.7–3.4 s 的 IO wait，客户侧没有办法消除。后续平台版本若优化了快照恢复的冷读，可以整体移除这项优化。

### <a id="agentcore-e-layer-best-practices.s8.claim.ci-data-size-limits"></a>Code Interpreter 文件大小
`官方` `易变：使用前复核` · 来源：§8（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`inline_upload_mb`=`100`、`via_s3_gb`=`5` · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.claim.ci-data-size-limits render: verbatim -->
直接上传的文件最大 100 MB；更大的数据通过执行角色从 S3 读写，最大 5 GB。

### <a id="agentcore-e-layer-best-practices.s8.claim.ci-session-timeout"></a>Code Interpreter 会话超时
`官方` `易变：使用前复核` · 来源：§8.1、§8（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`default_s`=`900`、`max_h`=`8` · 原表：[sec-8.1.tbl1](../tables/sec-8.1.tbl1.md) · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.claim.ci-session-timeout render: verbatim -->
Code Interpreter 会话超时默认 900 秒，最长 8 小时；按任务的实际长度设置，用完主动停止。

### <a id="agentcore-e-layer-best-practices.s9.claim.browser-session-limits"></a>Browser 会话超时与规格
`官方` `易变：使用前复核` · 来源：§9.1、§9.4（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`session_timeout_default_min`=`15`、`session_timeout_max_h`=`8`、`vcpu_per_session`=`1`、`memory_gb_per_session`=`4` · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.browser-session-limits render: verbatim -->
Browser 会话超时默认 15 分钟，最长 8 小时；单会话 1 vCPU / 4 GB。

### <a id="agentcore-e-layer-best-practices.s9.claim.policy-file-limits"></a>Browser 企业策略文件
`官方` `易变：使用前复核` · 来源：§9.2、§9（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`max_policy_files`=`10`、`max_file_size_mb`=`5`、`bucket_same_region`=`true` · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.policy-file-limits render: verbatim -->
Browser 企业策略文件最多 10 个，每个最大 5 MB；存放策略的 S3 桶必须和 Browser 在同一个 Region。

## 相关原表

- [sec-2.4.tbl1](../tables/sec-2.4.tbl1.md)：两种计算类型
- [sec-2.7.tbl1](../tables/sec-2.7.tbl1.md)：需要事先知道的配额
- [sec-3.6.tbl1](../tables/sec-3.6.tbl1.md)：Web 端流式连接：WebSocket 的三种接法
- [sec-6.tbl1](../tables/sec-6.tbl1.md)：有状态的 Agent 和无状态的 Runtime
- [sec-8.1.tbl1](../tables/sec-8.1.tbl1.md)：企业配置要点
