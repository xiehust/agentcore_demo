---
title: "参考：行为（`behavior`）"
type: reference
kind: behavior
---

# 参考：行为（`behavior`）

<!-- unit: agentcore-e-layer-best-practices.s0.claim.session-id-owned-by-server,agentcore-e-layer-best-practices.s2.claim.why-one-to-one-stateful,agentcore-e-layer-best-practices.s2.claim.why-one-to-one-security,agentcore-e-layer-best-practices.s2.claim.reclaim-cost-session-valid,agentcore-e-layer-best-practices.s2.claim.microvm-stop-triggers,agentcore-e-layer-best-practices.s2.claim.session-resume-new-microvm,agentcore-e-layer-best-practices.s2.claim.multi-microvm-session-continuation,agentcore-e-layer-best-practices.s2.claim.long-task-checkpoint-resume,agentcore-e-layer-best-practices.s2.claim.v2-snapshot-timing,agentcore-e-layer-best-practices.s2.claim.v2-crypto-rng-not-reseeded,agentcore-e-layer-best-practices.s2.claim.v2-mount-path-invoke-only,agentcore-e-layer-best-practices.s2.claim.endpoint-canary-rollback,agentcore-e-layer-best-practices.s2.claim.v2-snapshot-per-version,agentcore-e-layer-best-practices.s3.claim.sso-request-path,agentcore-e-layer-best-practices.s3.claim.jwt-authorizer-rejects,agentcore-e-layer-best-practices.s3.claim.sso-audit-trail,agentcore-e-layer-best-practices.s3.claim.session-user-mapping-by-customer,agentcore-e-layer-best-practices.s3.claim.multichannel-access-layer,agentcore-e-layer-best-practices.s3.claim.session-id-per-person,agentcore-e-layer-best-practices.s3.claim.browser-websocket-no-auth-header,agentcore-e-layer-best-practices.s4.claim.microvm-permission-boundary,agentcore-e-layer-best-practices.s4.claim.execution-role-via-mmds,agentcore-e-layer-best-practices.s4.claim.vm-internal-entrypoints,agentcore-e-layer-best-practices.s4.claim.root-cannot-mount-others,agentcore-e-layer-best-practices.s4.claim.gateway-target-invocations-path,agentcore-e-layer-best-practices.s4.claim.public-subnet-no-egress,agentcore-e-layer-best-practices.s5.claim.backend-log-user-mapping,agentcore-e-layer-best-practices.s6.claim.session-storage-reset,agentcore-e-layer-best-practices.s6.claim.mount-timeout-http-424,agentcore-e-layer-best-practices.s6.claim.v2-ready-http-200-only,agentcore-e-layer-best-practices.s7.claim.microvm-reclaim-by-ping,agentcore-e-layer-best-practices.s8.claim.ci-session-not-bound-to-user,agentcore-e-layer-best-practices.s8.claim.ci-data-retention,agentcore-e-layer-best-practices.s9.claim.session-start-enterprise-config,agentcore-e-layer-best-practices.s9.claim.running-session-ignores-new-profile,agentcore-e-layer-best-practices.s10.claim.router-lambda-webhook,agentcore-e-layer-best-practices.s10.claim.per-request-model-credentials,agentcore-e-layer-best-practices.s10.claim.cold-start-sequence,agentcore-e-layer-best-practices.s10.claim.cold-start-sigv4-variant,agentcore-e-layer-best-practices.s10.claim.next-day-return render: paraphrase -->
这张表列出各项行为；引用某一条时，连同条目里写明的条件和限定一起使用。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [Session ID 与用户的对应关系](#agentcore-e-layer-best-practices.s0.claim.session-id-owned-by-server) |  |  | `建议` | s0-1 |
| [Agent 会话状态复用](#agentcore-e-layer-best-practices.s2.claim.why-one-to-one-stateful) |  |  | `官方` | §2、s0-1 |
| [microVM 会话隔离](#agentcore-e-layer-best-practices.s2.claim.why-one-to-one-security) |  |  | `官方` | §2、s0-1 |
| [microVM 回收](#agentcore-e-layer-best-practices.s2.claim.reclaim-cost-session-valid) |  |  | `官方` | §2.1 |
| [microVM 回收触发条件](#agentcore-e-layer-best-practices.s2.claim.microvm-stop-triggers) |  |  | `官方` | §2.1 |
| [会话恢复](#agentcore-e-layer-best-practices.s2.claim.session-resume-new-microvm) |  |  | `官方` | §2.1 |
| [多台 microVM 接续同一会话](#agentcore-e-layer-best-practices.s2.claim.multi-microvm-session-continuation) |  |  | `官方` | §2.3 |
| [长任务检查点续跑](#agentcore-e-layer-best-practices.s2.claim.long-task-checkpoint-resume) |  |  | `推断` | §2.3 |
| [V2 快照时机](#agentcore-e-layer-best-practices.s2.claim.v2-snapshot-timing) | `health_report_deadline_s`=`120`、`port`=`8080` | Runtime V2 | `官方` `易变：使用前复核` | §2.5 |
| [V2 加密库随机数状态](#agentcore-e-layer-best-practices.s2.claim.v2-crypto-rng-not-reseeded) |  | Runtime V2 | `官方` `易变：使用前复核` | §2.5 |
| [V2 挂载路径可见时机](#agentcore-e-layer-best-practices.s2.claim.v2-mount-path-invoke-only) |  | Runtime V2 | `官方` | §2.5 |
| [自定义 endpoint 灰度与回滚](#agentcore-e-layer-best-practices.s2.claim.endpoint-canary-rollback) |  |  | `建议` | §2.6 |
| [V2 版本快照保留](#agentcore-e-layer-best-practices.s2.claim.v2-snapshot-per-version) |  | Runtime V2 | `官方` `易变：使用前复核` | §2.6 |
| [单点登录请求路径](#agentcore-e-layer-best-practices.s3.claim.sso-request-path) |  |  | `建议` | §3 |
| [customJWTAuthorizer 校验](#agentcore-e-layer-best-practices.s3.claim.jwt-authorizer-rejects) |  |  | `官方` | §3 |
| [单点登录审计记录](#agentcore-e-layer-best-practices.s3.claim.sso-audit-trail) |  |  | `建议` | §3 |
| [Session 与用户的对应关系](#agentcore-e-layer-best-practices.s3.claim.session-user-mapping-by-customer) |  |  | `官方` | §3.3、§3 |
| [多渠道接入层](#agentcore-e-layer-best-practices.s3.claim.multichannel-access-layer) |  |  | `建议` | §3.5 |
| [跨渠道 Session ID](#agentcore-e-layer-best-practices.s3.claim.session-id-per-person) |  |  | `建议` | §3.5 |
| [浏览器 WebSocket API](#agentcore-e-layer-best-practices.s3.claim.browser-websocket-no-auth-header) |  |  | `官方` | §3.5、§3.6 |
| [microVM 权限边界](#agentcore-e-layer-best-practices.s4.claim.microvm-permission-boundary) |  |  | `建议` | §4 |
| [MMDS 下发执行角色凭证](#agentcore-e-layer-best-practices.s4.claim.execution-role-via-mmds) |  |  | `官方` | §4 |
| [microVM 内 platform server 与命令执行接口](#agentcore-e-layer-best-practices.s4.claim.vm-internal-entrypoints) |  |  | `官方` | §4、§4.6 |
| [按用户隔离的存储挂载](#agentcore-e-layer-best-practices.s4.claim.root-cannot-mount-others) |  |  | `实测` | §4.3 |
| [Gateway Runtime target 路径](#agentcore-e-layer-best-practices.s4.claim.gateway-target-invocations-path) |  |  | `推断` | §4.3 |
| [Runtime VPC 模式出公网](#agentcore-e-layer-best-practices.s4.claim.public-subnet-no-egress) |  |  | `官方` | §4.6 |
| [后端审计日志中的用户映射](#agentcore-e-layer-best-practices.s5.claim.backend-log-user-mapping) |  |  | `官方` | §5 |
| [Session storage 清空时机](#agentcore-e-layer-best-practices.s6.claim.session-storage-reset) |  |  | `官方` `preview` `易变：使用前复核` | §6.1、§6 |
| [文件系统挂载超时与 HTTP 424](#agentcore-e-layer-best-practices.s6.claim.mount-timeout-http-424) | `mount_timeout_s`=`30`、`http_status`=`424` |  | `官方` `易变：使用前复核` | §6.1 |
| [V2 /ping ready 判定与快照时机](#agentcore-e-layer-best-practices.s6.claim.v2-ready-http-200-only) |  |  | `官方` `易变：使用前复核` | §6.4 |
| [Runtime microVM 回收](#agentcore-e-layer-best-practices.s7.claim.microvm-reclaim-by-ping) |  |  | `官方` | §7 |
| [Code Interpreter 会话与最终用户](#agentcore-e-layer-best-practices.s8.claim.ci-session-not-bound-to-user) |  |  | `推断` | §8 |
| [Code Interpreter 会话数据保留](#agentcore-e-layer-best-practices.s8.claim.ci-data-retention) | `session_data_ttl_days`=`30` |  | `官方` `易变：使用前复核` | §8.1 |
| [Browser 会话启动时加载企业配置](#agentcore-e-layer-best-practices.s9.claim.session-start-enterprise-config) |  |  | `官方` | §9 |
| [Browser profile 加载时机](#agentcore-e-layer-best-practices.s9.claim.running-session-ignores-new-profile) |  |  | `官方` | §9.3 |
| [Router Lambda 处理 IM webhook](#agentcore-e-layer-best-practices.s10.claim.router-lambda-webhook) |  |  | `建议` | §10 |
| [按请求注入用户模型凭证](#agentcore-e-layer-best-practices.s10.claim.per-request-model-credentials) |  |  | `建议` | §10 |
| [冷启动请求时序](#agentcore-e-layer-best-practices.s10.claim.cold-start-sequence) |  |  | `建议` | §10.1 |
| [冷启动时序（SigV4 入站认证）](#agentcore-e-layer-best-practices.s10.claim.cold-start-sigv4-variant) |  |  | `建议` | §10.1 |
| [时序二 第二天回来](#agentcore-e-layer-best-practices.s10.claim.next-day-return) |  |  | `建议` | §10.1 |

## 条目

### <a id="agentcore-e-layer-best-practices.s0.claim.session-id-owned-by-server"></a>Session ID 与用户的对应关系
`建议` · 来源：s0-1（从 Demo 到 10 万用户：AgentC…）
相关：依赖：[用户会话与 microVM 一对一](../concepts/session-microvm-one-to-one.md#agentcore-e-layer-best-practices.s2.concept.session-microvm-one-to-one)、另见 §3.3、另见 §3.5、缓解：[多渠道用户标识不通、Session ID 未与用户绑定](../pitfalls/session-ownership-across-channels.md#agentcore-e-layer-best-practices.s1.pitfall.session-ownership-across-channels) · 被引用于：[7×24 运行：同一会话由多台 microVM 接续，状态持续外置](behavior.md#agentcore-e-layer-best-practices.s2.claim.multi-microvm-session-continuation) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.claim.session-id-owned-by-server render: verbatim -->
AgentCore 不维护"会话属于哪个用户"。客户服务端从已认证的用户身份确定 Session ID（例如对 tenant:sub 做 uuid5）并记录二者的对应关系，客户端不能自行指定；用户从飞书、Slack、Web 等多个渠道进入时，先把渠道身份映射为企业身份，再按同一规则确定 Session ID，才能回到同一台 microVM。

### <a id="agentcore-e-layer-best-practices.s2.claim.why-one-to-one-stateful"></a>Agent 会话状态复用
`官方` · 来源：§2、s0-1（从 Demo 到 10 万用户：AgentC…）
相关：属于：[用户会话与 microVM 一对一](../concepts/session-microvm-one-to-one.md#agentcore-e-layer-best-practices.s2.concept.session-microvm-one-to-one) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.why-one-to-one-stateful render: verbatim -->
一次任务通常跨越多轮对话，过程中累积对话上下文、工作区文件、安装的依赖和后台进程。沿用共享实例时，每次请求都要重新加载这些状态，多个用户的文件和进程还会在同一实例上相互干扰；会话独占一台 microVM 后，状态在会话内直接复用，无需在请求之间搬运。

### <a id="agentcore-e-layer-best-practices.s2.claim.why-one-to-one-security"></a>microVM 会话隔离
`官方` · 来源：§2、s0-1（从 Demo 到 10 万用户：AgentC…）
相关：属于：[用户会话与 microVM 一对一](../concepts/session-microvm-one-to-one.md#agentcore-e-layer-best-practices.s2.concept.session-microvm-one-to-one) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.why-one-to-one-security render: verbatim -->
Agent 执行模型生成的代码和工具调用，无法在发布前逐一审核；在共享实例上，一次提示注入就可能读取其他用户的数据。每个会话一台 microVM，CPU、内存和文件系统相互隔离，影响范围限于单个用户；会话结束后 microVM 销毁、内存清除，不会残留给下一个用户。

### <a id="agentcore-e-layer-best-practices.s2.claim.reclaim-cost-session-valid"></a>microVM 回收
`官方` · 来源：§2.1（从 Demo 到 10 万用户：AgentC…）
相关：依赖：[用户会话与 microVM 一对一](../concepts/session-microvm-one-to-one.md#agentcore-e-layer-best-practices.s2.concept.session-microvm-one-to-one) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.reclaim-cost-session-valid render: verbatim -->
一对一意味着每个活跃用户占用一台 microVM；用户离开后 microVM 若继续运行，资源与费用随用户数线性增长，因此平台必须及时回收空闲实例。由此带来的约束是：microVM 随时可能被回收，会话本身却一直有效。

### <a id="agentcore-e-layer-best-practices.s2.claim.microvm-stop-triggers"></a>microVM 回收触发条件
`官方` · 来源：§2.1（从 Demo 到 10 万用户：AgentC…）
相关：属于：[Runtime 会话生命周期（microVM 计算类型）](../concepts/runtime-session-lifecycle.md#agentcore-e-layer-best-practices.s2.concept.runtime-session-lifecycle) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.microvm-stop-triggers render: verbatim -->
空闲达到超时（默认 15 min）、运行达到 maxLifetime（默认 8 h）、调用 StopRuntimeSession、健康检查判定 Unhealthy，都会让 microVM 被销毁、内存被清零、本地盘丢失；这是 AgentCore 隔离模型的一部分，并不是故障。

### <a id="agentcore-e-layer-best-practices.s2.claim.session-resume-new-microvm"></a>会话恢复
`官方` · 来源：§2.1（从 Demo 到 10 万用户：AgentC…）
相关：属于：[Runtime 会话生命周期（microVM 计算类型）](../concepts/runtime-session-lifecycle.md#agentcore-e-layer-best-practices.s2.concept.runtime-session-lifecycle)、另见：[状态外置：先用托管方案，有自有 S3 / 按用户隔离要求再自建](../decisions/state-managed-or-self-built.md#agentcore-e-layer-best-practices.s0.decision.state-managed-or-self-built)、另见：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](../decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement) · 被引用于：[7×24 运行：同一会话由多台 microVM 接续，状态持续外置](behavior.md#agentcore-e-layer-best-practices.s2.claim.multi-microvm-session-continuation)、[版本更新会清空 Session storage](../pitfalls/version-update-clears-session-storage.md#agentcore-e-layer-best-practices.s2.pitfall.version-update-clears-session-storage) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.session-resume-new-microvm render: verbatim -->
用同一个 Session ID 再次调用时，平台新起一台 microVM（冷启动），生命周期按配置重新计时，又可以再跑最多 8 小时。会话本身一直有效（直到 Runtime 被删除），但内存和本地盘上的东西都没了；Session storage 数据还在（14 天内、未发版），自己挂的 S3 Files / EFS 也还在，所以要留下来的数据必须放在 Runtime 之外。

### <a id="agentcore-e-layer-best-practices.s2.claim.multi-microvm-session-continuation"></a>多台 microVM 接续同一会话
`官方` · 来源：§2.3（从 Demo 到 10 万用户：AgentC…）
相关：依赖：[同一 Session ID 再次调用会新起 microVM：会话还在，内存和本地盘没了](behavior.md#agentcore-e-layer-best-practices.s2.claim.session-resume-new-microvm)、使用：[用户与会话的对应关系由客户服务端维护](behavior.md#agentcore-e-layer-best-practices.s0.claim.session-id-owned-by-server)、另见：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](../decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement)、缓解：[把"最长生命周期 8 小时"误读为 Runtime 无法 7×24 运行](../pitfalls/eight-hour-misread-as-no-24x7.md#agentcore-e-layer-best-practices.s2.pitfall.eight-hour-misread-as-no-24x7) · 被引用于：[超过 8 小时的长任务：按检查点由后端以同一 Session ID 续跑（推断）](behavior.md#agentcore-e-layer-best-practices.s2.claim.long-task-checkpoint-resume) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.multi-microvm-session-continuation render: verbatim -->
示意流程：第 1 天 09:00 用户从任意渠道发来消息，后端按 tenant:sub 确定 Session ID，平台创建 microVM #1，10:10 的第二条消息仍路由到这台 microVM；处理过程中 Agent 把工作区文件、对话和任务进度持续写入外置存储（Session storage、按用户隔离的 S3 Files access point、AgentCore Memory、记录任务检查点的 DynamoDB）；空闲 15 分钟后 microVM #1 被回收，到下一条消息之前没有实例运行，也不产生计算费用；第 2 天 08:30 用户再发消息，请求携带同一 Session ID，平台新建 microVM #2（V2 平台版本从快照启动），Agent 从外置存储恢复工作区与对话，用户感知不到实例已经更换。

### <a id="agentcore-e-layer-best-practices.s2.claim.long-task-checkpoint-resume"></a>长任务检查点续跑
`推断` · 来源：§2.3（从 Demo 到 10 万用户：AgentC…）
相关：属于：[7×24 运行：同一会话由多台 microVM 接续，状态持续外置](behavior.md#agentcore-e-layer-best-practices.s2.claim.multi-microvm-session-continuation) · 被引用于：[7×24 的四种场景分别怎么做](../decisions/always-on-by-scenario.md#agentcore-e-layer-best-practices.s2.decision.always-on-by-scenario) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.long-task-checkpoint-resume render: verbatim -->
长任务运行中 microVM #2 满 8 小时被回收，任务进度已按检查点写入外置存储；后端检测到任务未完成，以同一 Session ID 再次调用，microVM #3 从检查点继续执行。续跑机制由客户后端实现，属于推荐的设计模式，文档未直接描述。

### <a id="agentcore-e-layer-best-practices.s2.claim.v2-snapshot-timing"></a>V2 快照时机
`官方` `易变：使用前复核` · 来源：§2.5（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28 · 适用：Runtime V2
值：`health_report_deadline_s`=`120`、`port`=`8080` · 相关：属于：[平台版本 V2（platformVersion）](../concepts/platform-version-v2-snapshot.md#agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot) · 代码：[sec-2.5.code1.py](../code/sec-2.5.code1.py) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.v2-snapshot-timing render: verbatim -->
V2 要求 120 秒内报告健康；平台在第一次收到健康的 /ping 时打快照。用 SDK 时 app.run() 之前不会监听 8080 端口，端口没有开始监听时 /ping 不会成功，所以模块级的初始化代码一定在快照之前执行完，不需要额外控制快照时机。

### <a id="agentcore-e-layer-best-practices.s2.claim.v2-crypto-rng-not-reseeded"></a>V2 加密库随机数状态
`官方` `易变：使用前复核` · 来源：§2.5（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28 · 适用：Runtime V2
相关：属于：[平台版本 V2（platformVersion）](../concepts/platform-version-v2-snapshot.md#agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot) · 代码：[sec-2.5.code1.py](../code/sec-2.5.code1.py) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.v2-crypto-rng-not-reseeded render: verbatim -->
V2 快照恢复后，加密库的随机数状态不会重新播种（文档列为当前限制）；密钥和 token 要在处理请求时用 os.urandom 或 secrets 生成。

### <a id="agentcore-e-layer-best-practices.s2.claim.v2-mount-path-invoke-only"></a>V2 挂载路径可见时机
`官方` · 来源：§2.5（从 Demo 到 10 万用户：AgentC…） · 适用：Runtime V2
相关：属于：[平台版本 V2（platformVersion）](../concepts/platform-version-v2-snapshot.md#agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.v2-mount-path-invoke-only render: verbatim -->
V2 下挂载路径只在调用时可用，初始化阶段还看不到，所以启动代码不能依赖挂载点上的文件。

### <a id="agentcore-e-layer-best-practices.s2.claim.endpoint-canary-rollback"></a>自定义 endpoint 灰度与回滚
`建议` · 来源：§2.6（从 Demo 到 10 万用户：AgentC…）
相关：依赖：[Runtime 版本与 endpoint](../concepts/runtime-version-endpoint.md#agentcore-e-layer-best-practices.s2.concept.runtime-version-endpoint) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.endpoint-canary-rollback render: verbatim -->
上线时先更新自定义 endpoint 指向新版本，出了问题再指回旧版本，就是零停机的灰度和回滚。

### <a id="agentcore-e-layer-best-practices.s2.claim.v2-snapshot-per-version"></a>V2 版本快照保留
`官方` `易变：使用前复核` · 来源：§2.6（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28 · 适用：Runtime V2
相关：另见：[平台版本 V2（platformVersion）](../concepts/platform-version-v2-snapshot.md#agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot)、另见：[Runtime 版本与 endpoint](../concepts/runtime-version-endpoint.md#agentcore-e-layer-best-practices.s2.concept.runtime-version-endpoint) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.v2-snapshot-per-version render: verbatim -->
V2 下每个被 endpoint 引用的版本各有一个快照；不再被引用的快照在已有会话结束后删除，最长要等 8 小时。

### <a id="agentcore-e-layer-best-practices.s3.claim.sso-request-path"></a>单点登录请求路径
`建议` · 来源：§3（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3.3 · 被引用于：[Runtime 以 OAuth 2.0 / OIDC 集成企业 IdP：平台校验身份，客户后端…](feature.md#agentcore-e-layer-best-practices.s3.claim.sso-oidc-jwt-authorizer) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.sso-request-path render: verbatim -->
推荐路径：① 客户端跳转企业 IdP，按 OIDC 标准流程登录拿到 JWT；② 客户端把 JWT 放在 Authorization: Bearer 里发给自己的后端（BFF）；③ 后端从 JWT 取稳定标识（通常是 sub），按固定公式算出 Session ID 并记录对应关系；④ 后端把 JWT 原样传给 Runtime，同时带上 X-Amzn-Bedrock-AgentCore-Runtime-Session-Id；⑤ Runtime 的 JWT 授权器校验 token；⑥ Agent 代码读 token、解出 claim，需要时用它向 AgentCore Identity 换出站 token；⑦ 后端记下 sub、Session ID、request ID 的对应关系，供审计。

### <a id="agentcore-e-layer-best-practices.s3.claim.jwt-authorizer-rejects"></a>customJWTAuthorizer 校验
`官方` · 来源：§3（从 Demo 到 10 万用户：AgentC…）
相关：另见：[JWT 授权器：校验字段都配上](../checks/jwt-authorizer-fields.md#agentcore-e-layer-best-practices.s3.check.jwt-authorizer-fields)、另见 §3.7 · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.jwt-authorizer-rejects render: verbatim -->
Runtime 的 JWT 授权器校验签发方、受众、client、scope 和自定义 claim；不通过就直接拒绝，请求进不了 microVM。配了 allowedWorkloadConfiguration 时，还要求请求必须经过指定的 Gateway。

### <a id="agentcore-e-layer-best-practices.s3.claim.sso-audit-trail"></a>单点登录审计记录
`建议` · 来源：§3（从 Demo 到 10 万用户：AgentC…）
相关：另见 §5 · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.sso-audit-trail render: verbatim -->
后端记下 sub、Session ID、request ID 的对应关系，和 CloudTrail（谁调用了 InvokeAgentRuntime、用的哪个 Session ID）一起，可以把每个操作追溯到具体的人；用 request ID 串起 CloudWatch 命令日志。

### <a id="agentcore-e-layer-best-practices.s3.claim.session-user-mapping-by-customer"></a>Session 与用户的对应关系
`官方` · 来源：§3.3、§3（从 Demo 到 10 万用户：AgentC…）
章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.session-user-mapping-by-customer render: verbatim -->
AgentCore 不强制会话与用户的对应关系；客户后端必须维护用户与 Session ID 的关系，并实现生命周期管理（例如每个用户最多几个会话）。

### <a id="agentcore-e-layer-best-practices.s3.claim.multichannel-access-layer"></a>多渠道接入层
`建议` · 来源：§3.5（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3.3 · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.multichannel-access-layer render: verbatim -->
企业用户往往从飞书 / Slack、Web 页面、内部系统 API 等多个入口访问同一个 Agent，期望共享同一份上下文和工作区，即落到同一台 microVM。推荐结构（图 6）：所有渠道的请求先进入客户自有的接入层，由接入层把渠道身份统一为企业身份，再按同一规则确定 Session ID；Web 与 API 路径由客户端按 OIDC 获取 JWT，接入层校验签名、签发方和受众后直接取出 tenant:sub。

### <a id="agentcore-e-layer-best-practices.s3.claim.session-id-per-person"></a>跨渠道 Session ID
`建议` · 来源：§3.5（从 Demo 到 10 万用户：AgentC…）
相关：依赖：[Session ID 用已认证的用户标识算出：uuid5(NAMESPACE, tenant…](config.md#agentcore-e-layer-best-practices.s3.claim.session-id-from-sub)、缓解：[直接用渠道用户 ID 算 Session ID，同一用户每个渠道各开一个会话](../pitfalls/channel-ids-not-shared.md#agentcore-e-layer-best-practices.s3.pitfall.channel-ids-not-shared) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.session-id-per-person render: verbatim -->
IM 路径和 Web / API 路径汇合于同一规则 uuid5(tenant:sub)；同一用户无论从哪个入口、第几次访问，结果都相同，请求路由到同一台 microVM，各渠道共享上下文与工作区；microVM 已回收时，平台以同一 Session ID 新建一台，并从外置存储恢复状态。

### <a id="agentcore-e-layer-best-practices.s3.claim.browser-websocket-no-auth-header"></a>浏览器 WebSocket API
`官方` · 来源：§3.5、§3.6（从 Demo 到 10 万用户：AgentC…）
相关：另见：[Web 端流式连接：WebSocket 的三种接法](../decisions/web-websocket-auth.md#agentcore-e-layer-best-practices.s3.decision.web-websocket-auth)、另见：[一个 Runtime 同一时间只能用一种入站认证](limit.md#agentcore-e-layer-best-practices.s3.claim.one-inbound-auth-per-runtime) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.browser-websocket-no-auth-header render: verbatim -->
Web 端需要流式输出，但浏览器的 WebSocket API 无法设置 Authorization header；加上一个 Runtime 同一时间只能配置一种入站认证，Web 端要在三种 WebSocket 接法里选一种。

### <a id="agentcore-e-layer-best-practices.s4.claim.microvm-permission-boundary"></a>microVM 权限边界
`建议` · 来源：§4（从 Demo 到 10 万用户：AgentC…）
章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.microvm-permission-boundary render: verbatim -->
单机 Agent 的权限边界就是「这台电脑的主人」；搬到 Runtime 上之后，边界变成了一个会话的 microVM。microVM 里的 Agent 代码和模型生成的代码（工具、shell、插件）要按「不可信」对待；执行角色是共享的，用户数据要用按用户签发的凭证。

### <a id="agentcore-e-layer-best-practices.s4.claim.execution-role-via-mmds"></a>MMDS 下发执行角色凭证
`官方` · 来源：§4（从 Demo 到 10 万用户：AgentC…）
被引用于：[把能读用户数据的权限放在执行角色上，任何一个会话都能读到所有人的数据](../pitfalls/user-data-on-execution-role.md#agentcore-e-layer-best-practices.s4.pitfall.user-data-on-execution-role) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.execution-role-via-mmds render: verbatim -->
microVM 里运行的任何代码或主体都能通过元数据端点（MMDS）取到执行角色的临时凭证；Agent 会执行模型生成的代码，所以执行角色上的每一项权限都要按「这个用户自己也拿得到」来评估。

### <a id="agentcore-e-layer-best-practices.s4.claim.vm-internal-entrypoints"></a>microVM 内 platform server 与命令执行接口
`官方` · 来源：§4、§4.6（从 Demo 到 10 万用户：AgentC…）
原表：[sec-4.6.tbl1](../tables/sec-4.6.tbl1.md) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.vm-internal-entrypoints render: verbatim -->
localhost 上的 platform server 管理会话生命周期和存储操作，Agent 代码不应随意访问；命令执行接口在同一个容器里执行命令，看得到容器里的所有文件和凭证。两者的影响都限于当前会话，但会话里被注入的代码可以借它们破坏当前会话，或拿到当前会话里的 shell。要限制 Agent 访问 localhost：HTTP 请求类工具做 URL 过滤，sidecar 只放行实际用到的端口。

### <a id="agentcore-e-layer-best-practices.s4.claim.root-cannot-mount-others"></a>按用户隔离的存储挂载
`实测` · 来源：§4.3（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
相关：另见 §6.2、缓解：[JWT 入站认证下，用户拿自己的 JWT 也能调命令接口，在自己的 microVM 里拿到 r…](../pitfalls/jwt-user-command-root.md#agentcore-e-layer-best-practices.s4.pitfall.jwt-user-command-root) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.root-cannot-mount-others render: verbatim -->
自建参考实现 [R4] 的 root 攻击测试表明，即使用户在自己的 microVM 里拿到 root 和自己的凭证，挂别人的 access point 或文件系统根目录也都会被服务端拒绝。

### <a id="agentcore-e-layer-best-practices.s4.claim.gateway-target-invocations-path"></a>Gateway Runtime target 路径
`推断` · 来源：§4.3（从 Demo 到 10 万用户：AgentC…）
被引用于：[JWT 入站认证下，用户拿自己的 JWT 也能调命令接口，在自己的 microVM 里拿到 r…](../pitfalls/jwt-user-command-root.md#agentcore-e-layer-best-practices.s4.pitfall.jwt-user-command-root) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.gateway-target-invocations-path render: verbatim -->
Gateway 的 Runtime target 走的是 /invocations 路径，因此前置 Gateway 并配置 allowedWorkloadConfiguration 后，用户也就到不了命令接口。

### <a id="agentcore-e-layer-best-practices.s4.claim.public-subnet-no-egress"></a>Runtime VPC 模式出公网
`官方` · 来源：§4.6（从 Demo 到 10 万用户：AgentC…）
原表：[sec-4.6.tbl1](../tables/sec-4.6.tbl1.md) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.public-subnet-no-egress render: verbatim -->
Runtime 访问内网资源时用 VPC 模式，ENI 放在私有子网；公有子网不能给 Runtime 提供出公网的能力，要出公网就走 NAT 网关。

### <a id="agentcore-e-layer-best-practices.s5.claim.backend-log-user-mapping"></a>后端审计日志中的用户映射
`官方` · 来源：§5（从 Demo 到 10 万用户：AgentC…）
章节：[5 企业特征三：审计](../topics/s5.md)
<!-- unit: agentcore-e-layer-best-practices.s5.claim.backend-log-user-mapping render: verbatim -->
平台只认识 IAM 主体和 Session ID，不知道最终用户是谁；"哪个人对应哪个 Session ID、哪个 request ID"这层对应关系只能由你的后端记录。用了 User-Id header 时，文档要求同时记录"IAM 调用方 ↔ user-id"的对应关系。

### <a id="agentcore-e-layer-best-practices.s6.claim.session-storage-reset"></a>Session storage 清空时机
`官方` `preview` `易变：使用前复核` · 来源：§6.1、§6（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
被引用于：[发版后部分用户还在用旧代码](../pitfalls/stale-code-after-deploy.md#agentcore-e-layer-best-practices.s7.pitfall.stale-code-after-deploy) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.session-storage-reset render: verbatim -->
会话 14 天没有被调用，或者 Runtime 版本更新后，之后第一次调用拿到的是一个全新的空文件系统；删除 Runtime 或 endpoint 时，相关的数据也会被删除。

### <a id="agentcore-e-layer-best-practices.s6.claim.mount-timeout-http-424"></a>文件系统挂载超时与 HTTP 424
`官方` `易变：使用前复核` · 来源：§6.1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`mount_timeout_s`=`30`、`http_status`=`424` · 被引用于：[客户端收到 424，看不到具体原因](../pitfalls/opaque-424.md#agentcore-e-layer-best-practices.s7.pitfall.opaque-424) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.mount-timeout-http-424 render: verbatim -->
每个挂载点的超时是 30 秒，所有挂载并行进行；只要有一个挂载失败，整次调用就失败，返回 HTTP 424。

### <a id="agentcore-e-layer-best-practices.s6.claim.v2-ready-http-200-only"></a>V2 /ping ready 判定与快照时机
`官方` `易变：使用前复核` · 来源：§6.4（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：属于：[V2 冷启动：将冷启动所需文件保留在快照中（page pin）](../tasks/v2-page-pin.md#agentcore-e-layer-best-practices.s6.recipe.v2-page-pin) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.v2-ready-http-200-only render: verbatim -->
V2 平台在 /ping 返回 200 时判定 ready 并打快照；V2 只看 HTTP 200，返回 503 挡不住快照，只能靠"端口不开"。

### <a id="agentcore-e-layer-best-practices.s7.claim.microvm-reclaim-by-ping"></a>Runtime microVM 回收
`官方` · 来源：§7（从 Demo 到 10 万用户：AgentC…）
被引用于：[状态没变也更新 time_of_last_update，空闲会话不被释放](../pitfalls/time-of-last-update-keeps-idle.md#agentcore-e-layer-best-practices.s0.pitfall.time-of-last-update-keeps-idle)、[阻塞操作放在 entrypoint 线程里，/ping 被卡住，会话按空闲被回收](../pitfalls/blocking-entrypoint-ping.md#agentcore-e-layer-best-practices.s0.pitfall.blocking-entrypoint-ping)、[空闲会话不被释放，产生额外成本（time_of_last_update 每次都设成当前时间）](../pitfalls/idle-session-not-released.md#agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.claim.microvm-reclaim-by-ping render: verbatim -->
单机 Agent 的进程一直在跑；到了 Runtime 上，平台根据 /ping 的返回和请求活动来决定什么时候回收 microVM。7.1 和 7.2 的问题出在 Active 和 Idle 之间的上报，7.4 的多数问题出在 Stopped 和恢复之间。

### <a id="agentcore-e-layer-best-practices.s8.claim.ci-session-not-bound-to-user"></a>Code Interpreter 会话与最终用户
`推断` · 来源：§8（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3.3 · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.claim.ci-session-not-bound-to-user render: verbatim -->
平台不会把 Code Interpreter 会话绑定到最终用户，所以 Agent 要自己维护"用户 → Code Interpreter 会话"的对应关系，不同用户之间不要共用同一个会话，原因和 Runtime 会话一样。

### <a id="agentcore-e-layer-best-practices.s8.claim.ci-data-retention"></a>Code Interpreter 会话数据保留
`官方` `易变：使用前复核` · 来源：§8.1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`session_data_ttl_days`=`30` · 原表：[sec-8.1.tbl1](../tables/sec-8.1.tbl1.md) · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.claim.ci-data-retention render: verbatim -->
Code Interpreter 会话终止后数据被清理；文档写明会话数据的 TTL 保留策略为 30 天。需要留存的结果，主动写回 S3。

### <a id="agentcore-e-layer-best-practices.s9.claim.session-start-enterprise-config"></a>Browser 会话启动时加载企业配置
`官方` · 来源：§9（从 Demo 到 10 万用户：AgentC…）
相关：另见 §9.2、另见 §9.3 · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.session-start-enterprise-config render: verbatim -->
企业策略、登录态（profile）、代理都在 Browser 会话启动时注入。

### <a id="agentcore-e-layer-best-practices.s9.claim.running-session-ignores-new-profile"></a>Browser profile 加载时机
`官方` · 来源：§9.3（从 Demo 到 10 万用户：AgentC…）
章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.running-session-ignores-new-profile render: verbatim -->
已经在跑的会话看不到之后保存的 profile 改动，只有新会话才会加载新的 profile。

### <a id="agentcore-e-layer-best-practices.s10.claim.router-lambda-webhook"></a>Router Lambda 处理 IM webhook
`建议` · 来源：§10（从 Demo 到 10 万用户：AgentC…）
相关：另见 §7.3 · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.router-lambda-webhook render: verbatim -->
IM 渠道的 webhook 由 Router Lambda 接收，先回 200，再异步自调用处理。

### <a id="agentcore-e-layer-best-practices.s10.claim.per-request-model-credentials"></a>按请求注入用户模型凭证
`建议` · 来源：§10（从 Demo 到 10 万用户：AgentC…）
相关：另见 §4.4 · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.per-request-model-credentials render: verbatim -->
每个用户自己的模型地址和 API key 在请求时注入，不写进镜像，也不在启动阶段读取；调用模型用执行角色或用户自己的 key。

### <a id="agentcore-e-layer-best-practices.s10.claim.cold-start-sequence"></a>冷启动请求时序
`建议` · 来源：§10.1（从 Demo 到 10 万用户：AgentC…）
相关：属于：[企业化改造原则：Agent 本体（OpenClaw）尽量不改，企业能力加在外面](other.md#agentcore-e-layer-best-practices.s10.claim.reference-arch-principle)、另见：[microVM 内部拆成三个进程：服务契约适配、存储与凭证（root）、OpenClaw 本体…](other.md#agentcore-e-layer-best-practices.s10.claim.microvm-three-processes)、验证方法：[上线前检查清单 · 状态](../checks/prelaunch-state.md#agentcore-e-layer-best-practices.s12.check.prelaunch-state) · 被引用于：[时序一在做法 (a)（SigV4）下的差异](behavior.md#agentcore-e-layer-best-practices.s10.claim.cold-start-sigv4-variant)、[时序二：第二天回来，历史从 DynamoDB 读，新 microVM 再走一遍 ④–⑧](behavior.md#agentcore-e-layer-best-practices.s10.claim.next-day-return)、[时序三：对话中途 microVM 被回收，WebSocket 断开](../pitfalls/mid-conversation-reclaim.md#agentcore-e-layer-best-practices.s10.pitfall.mid-conversation-reclaim) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.cold-start-sequence render: verbatim -->
① 客户端把消息和 JWT 发给接入层；② 接入层按用户算出 Session ID（uuid5(tenant:sub)），调用 Runtime；③ Runtime 校验 JWT，这个 Session ID 还没有 microVM 时，平台从 V2 快照恢复一台；④ 到 ⑦ 把这台 microVM 变成这个用户的 microVM：先用用户 token 换凭证（只能挂本用户 AP，≤1 h），再挂载用户 AP，再从 S3 恢复 SQLite，任何一步失败都不提供服务；⑧ 存储与凭证进程记下 sub，把请求转给 OpenClaw，同时去掉 Authorization；⑨ 回答按原路流式返回。之后的请求如果会话还活着，直接从 ⑧ 开始，后台在凭证过期前原地轮换。OpenClaw 对前面这些步骤完全不知情，所以 Agent 本体不需要改。

### <a id="agentcore-e-layer-best-practices.s10.claim.cold-start-sigv4-variant"></a>冷启动时序（SigV4 入站认证）
`建议` · 来源：§10.1（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3.6、另见：[时序一：用户登录后的第一条消息（冷启动）](behavior.md#agentcore-e-layer-best-practices.s10.claim.cold-start-sequence) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.cold-start-sigv4-variant render: verbatim -->
图 16 以 JWT 入站认证为例，对应 Web 通道的做法 (b) 和 (c)；用做法 (a) 时，③ 是 SigV4 校验，⑤ 里 broker 校验的不是用户 JWT，而是接入层签发的票据。

### <a id="agentcore-e-layer-best-practices.s10.claim.next-day-return"></a>时序二 第二天回来
`建议` · 来源：§10.1（从 Demo 到 10 万用户：AgentC…）
相关：另见：[时序一：用户登录后的第一条消息（冷启动）](behavior.md#agentcore-e-layer-best-practices.s10.claim.cold-start-sequence) · 原表：[sec-10.1.tbl1](../tables/sec-10.1.tbl1.md) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.next-day-return render: verbatim -->
§10.1 的表列出时序二、三。时序二：前一天的 microVM 已经被回收；用户打开对话列表时，接入层直接从 DynamoDB 读历史，不需要唤醒 microVM；发送后续消息时用同一个 Session ID 调用，平台新起一台 microVM，再走一遍图 16 的 ④–⑧。对话历史以 DynamoDB 为准；工作区文件和 SQLite 从持久化层恢复，用户感觉不到中间换过一台机器。

## 相关原表

- [sec-4.6.tbl1](../tables/sec-4.6.tbl1.md)：网络
- [sec-8.1.tbl1](../tables/sec-8.1.tbl1.md)：企业配置要点
- [sec-10.1.tbl1](../tables/sec-10.1.tbl1.md)：三个关键时序
