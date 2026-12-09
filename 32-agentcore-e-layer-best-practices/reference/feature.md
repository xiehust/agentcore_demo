---
title: "参考：功能（`feature`）"
type: reference
kind: feature
---

# 参考：功能（`feature`）

本页汇总素材中 `feature` 类的 25 条事实，同一对象的事实排在一起。值和名称照抄素材；总表下面是每条的原文陈述。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [AgentCore Identity / Policy](#agentcore-e-layer-best-practices.s0.claim.identity-policy-handoff) |  |  | `建议` | §0 |
| [AgentCore Memory](#agentcore-e-layer-best-practices.s0.claim.memory-handoff) |  |  | `建议` | §0 |
| [AgentCore Memory](#agentcore-e-layer-best-practices.s6.claim.agentcore-memory) |  |  | `官方` | §6.1、§6 |
| [AgentCore Observability](#agentcore-e-layer-best-practices.s0.claim.observability-handoff) |  |  | `建议` | §0 |
| [JWT 入站认证](#agentcore-e-layer-best-practices.s0.claim.sso-jwt-five-fields) |  |  | `建议` | s0-1 |
| [Runtime 执行角色](#agentcore-e-layer-best-practices.s0.claim.execution-role-reachable-by-vm-code) |  |  | `建议` | s0-1 |
| [Browser profile](#agentcore-e-layer-best-practices.s0.claim.browser-profile-per-user) |  |  | `建议` | s0-1 |
| [Browser profile](#agentcore-e-layer-best-practices.s6.claim.browser-profile) |  |  | `官方` | §6.1、§6 |
| [托管持久化存储](#agentcore-e-layer-best-practices.s2.claim.managed-persistent-storage-by-type) | `microvm`=`Session storage (Preview)`、`instances`=`Capacity provider 上定义的 EBS 卷` |  | `官方` `preview` `易变：使用前复核` | §2.4 |
| [AgentCore Runtime JWT 授权器（OAuth 2.0 / OIDC 入站认证）](#agentcore-e-layer-best-practices.s3.claim.sso-oidc-jwt-authorizer) |  |  | `官方` | §3 |
| [AgentCore Runtime WebSocket](#agentcore-e-layer-best-practices.s3.claim.runtime-websocket) | `port`=`8080`、`path`=`/ws`、`endpoint`=`wss://bedrock-agentcore.<region>.amazonaws.com/runtimes/<Runtime ARN>/ws` |  | `官方` `易变：使用前复核` | §3.6 |
| [AgentCore Gateway Runtime target](#agentcore-e-layer-best-practices.s3.claim.gateway-runtime-target) |  |  | `官方` | §3.7 |
| [Gateway token passthrough](#agentcore-e-layer-best-practices.s3.claim.gateway-token-passthrough) |  |  | `官方` | §3.7 |
| [`MMDSv2`](#agentcore-e-layer-best-practices.s4.claim.mmdsv2-limits) |  |  | `推断` | §4.2 |
| [AgentCore Identity 凭证管理](#agentcore-e-layer-best-practices.s4.claim.third-party-creds-in-identity) |  |  | `官方` | §4.4 |
| [VPC Flow Logs](#agentcore-e-layer-best-practices.s5.claim.vpc-flow-logs) |  |  | `官方` | §5 |
| [Browser Session Recording](#agentcore-e-layer-best-practices.s5.claim.browser-session-recording) |  |  | `官方` `易变：使用前复核` | §5 |
| [AgentCore Observability / Evaluations](#agentcore-e-layer-best-practices.s5.claim.observability-out-of-scope) |  |  | `官方` | §5 |
| [S3 Files / EFS 挂载协议](#agentcore-e-layer-best-practices.s6.claim.s3files-efs-protocols) |  |  | `官方` | §6.1 |
| [Runtime 托管存储选项](#agentcore-e-layer-best-practices.s6.claim.no-managed-option-meets-three) |  |  | `建议` `易变：使用前复核` | §6.2 |
| [Code Interpreter 文件系统](#agentcore-e-layer-best-practices.s6.claim.ci-no-session-storage) |  |  | `官方` `易变：使用前复核` | §6.1 |
| [Browser Automation 端点](#agentcore-e-layer-best-practices.s9.claim.automation-endpoint-cdp) | `transport`=`WebSocket`、`protocol`=`CDP`、`libraries`=`Playwright`、`Nova Act`、`browser-use`、`Strands` |  | `官方` | §9 |
| [Browser 企业化能力](#agentcore-e-layer-best-practices.s9.claim.browser-enterprise-capabilities) |  |  | `官方` `易变：使用前复核` | §9.2 |
| [Web Bot Auth](#agentcore-e-layer-best-practices.s9.claim.web-bot-auth) |  |  | `官方` `preview` `易变：使用前复核` | §9.2 |
| [Browser 会话录制与回放](#agentcore-e-layer-best-practices.s9.claim.browser-session-recording) |  |  | `推断` `易变：使用前复核` | §9.4、§9 |

## 条目

### <a id="agentcore-e-layer-best-practices.s0.claim.identity-policy-handoff"></a>AgentCore Identity / Policy
`建议` · 来源：§0（从 Demo 到 10 万用户：AgentC…）
相关：属于：[Agent 执行环境](../concepts/agent-execution-environment.md#agentcore-e-layer-best-practices.s0.concept.agent-execution-environment) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.claim.identity-policy-handoff render: verbatim -->
Agent 访问第三方服务的凭证交由 AgentCore Identity 管理，不写进代码或环境变量；工具调用的授权由 Policy 控制。

### <a id="agentcore-e-layer-best-practices.s0.claim.memory-handoff"></a>AgentCore Memory
`建议` · 来源：§0（从 Demo 到 10 万用户：AgentC…）
相关：属于：[Agent 执行环境](../concepts/agent-execution-environment.md#agentcore-e-layer-best-practices.s0.concept.agent-execution-environment)、另见：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](../decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.claim.memory-handoff render: verbatim -->
对话历史和长期记忆存放于 AgentCore Memory，microVM 中不保留这些数据。

### <a id="agentcore-e-layer-best-practices.s6.claim.agentcore-memory"></a>AgentCore Memory
`官方` · 来源：§6.1、§6（从 Demo 到 10 万用户：AgentC…）
相关：所属决策：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](../decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement) · 原表：[sec-6.tbl1](../tables/sec-6.tbl1.md) · 被引用于：[对话历史依赖 microVM 里的数据库，实例没了对话列表也没了](../pitfalls/chat-history-in-microvm.md#agentcore-e-layer-best-practices.s6.pitfall.chat-history-in-microvm) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.agentcore-memory render: verbatim -->
AgentCore Memory 把对话历史存为短期记忆的事件，长期记忆用内置策略自动抽取；AWS 建议需要保留到会话生命周期之外的结构化数据用 AgentCore Memory。对话历史可放 Memory 短期记忆，长期记忆放 Memory 长期记忆。

### <a id="agentcore-e-layer-best-practices.s0.claim.observability-handoff"></a>AgentCore Observability
`建议` · 来源：§0（从 Demo 到 10 万用户：AgentC…）
相关：属于：[Agent 执行环境](../concepts/agent-execution-environment.md#agentcore-e-layer-best-practices.s0.concept.agent-execution-environment)、另见 §5、缓解：[只有本地日志：出了问题说不清谁在何时通过哪个会话执行了什么](../pitfalls/no-audit-trail.md#agentcore-e-layer-best-practices.s1.pitfall.no-audit-trail) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.claim.observability-handoff render: verbatim -->
执行环境负责开启审计所需的日志开关（CloudTrail、命令日志、录屏），trace 与评估由 AgentCore Observability 提供。

### <a id="agentcore-e-layer-best-practices.s0.claim.sso-jwt-five-fields"></a>JWT 入站认证
`建议` · 来源：s0-1（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3、缓解：[单机 Agent 没有用户身份，上平台后无法按人授权、计费、审计](../pitfalls/no-user-identity.md#agentcore-e-layer-best-practices.s1.pitfall.no-user-identity) · 被引用于：[生产环境不靠 User-Id header 传用户身份，不需要时显式 Deny InvokeA…](header.md#agentcore-e-layer-best-practices.s0.claim.no-user-id-header-in-prod) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.claim.sso-jwt-five-fields render: verbatim -->
单点登录基于 OAuth 2.0 / OIDC 标准与企业现有身份系统集成，JWT 入站认证的 5 个校验字段都要配上。

### <a id="agentcore-e-layer-best-practices.s0.claim.execution-role-reachable-by-vm-code"></a>Runtime 执行角色
`建议` · 来源：s0-1（从 Demo 到 10 万用户：AgentC…）
相关：另见 §4、缓解：[共享执行角色与明文第三方 Token：一次泄露波及全部用户](../pitfalls/shared-execution-role-credentials.md#agentcore-e-layer-best-practices.s1.pitfall.shared-execution-role-credentials) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.claim.execution-role-reachable-by-vm-code render: verbatim -->
Agent 会执行模型生成的代码，这些代码可以通过 MMDS 拿到执行角色凭证；所以执行角色只给最小权限，按用户区分的数据权限要用每用户单独签发的凭证，不能靠执行角色。

### <a id="agentcore-e-layer-best-practices.s0.claim.browser-profile-per-user"></a>Browser profile
`建议` · 来源：s0-1（从 Demo 到 10 万用户：AgentC…）
相关：另见：[Code Interpreter 和 Browser 用自定义资源，不用系统默认资源](../decisions/ci-browser-custom-resources.md#agentcore-e-layer-best-practices.s0.decision.ci-browser-custom-resources)、另见 §9 · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.claim.browser-profile-per-user render: verbatim -->
浏览器的登录态（profile）要按用户隔离。

### <a id="agentcore-e-layer-best-practices.s6.claim.browser-profile"></a>Browser profile
`官方` · 来源：§6.1、§6（从 Demo 到 10 万用户：AgentC…）
相关：所属决策：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](../decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement)、另见 §9.3 · 原表：[sec-6.tbl1](../tables/sec-6.tbl1.md) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.browser-profile render: verbatim -->
Browser profile 保存 cookie 和 localStorage，新会话可以带着登录态启动；浏览器登录态推荐放在 Browser profile，按用户一个。

### <a id="agentcore-e-layer-best-practices.s2.claim.managed-persistent-storage-by-type"></a>托管持久化存储
`官方` `preview` `易变：使用前复核` · 来源：§2.4（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`microvm`=`Session storage (Preview)`、`instances`=`Capacity provider 上定义的 EBS 卷` · 相关：属于：[计算类型选 microVM（默认）还是 Instances](../decisions/microvm-or-instances.md#agentcore-e-layer-best-practices.s2.decision.microvm-or-instances) · 原表：[sec-2.4.tbl1](../tables/sec-2.4.tbl1.md) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.managed-persistent-storage-by-type render: verbatim -->
microVM 计算类型的托管持久化存储是 Session storage（Preview）；Instances 计算类型是 Capacity provider 上定义的 EBS 卷。

### <a id="agentcore-e-layer-best-practices.s3.claim.sso-oidc-jwt-authorizer"></a>AgentCore Runtime JWT 授权器（OAuth 2.0 / OIDC 入站认证）
`官方` · 来源：§3（从 Demo 到 10 万用户：AgentC…）
相关：另见：[推荐的单点登录请求路径（图 5，7 步）](behavior.md#agentcore-e-layer-best-practices.s3.claim.sso-request-path) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.sso-oidc-jwt-authorizer render: verbatim -->
AgentCore Runtime 以标准 OAuth 2.0 / OIDC 方式与企业现有身份系统（Okta、Entra ID、Cognito 等）集成，JWT 授权器直接校验企业 IdP 签发的 token，每个请求都携带经过密码学验证的用户身份；平台负责校验身份，用户身份与 Session ID 的对应关系由客户服务端管理。

### <a id="agentcore-e-layer-best-practices.s3.claim.runtime-websocket"></a>AgentCore Runtime WebSocket
`官方` `易变：使用前复核` · 来源：§3.6（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`port`=`8080`、`path`=`/ws`、`endpoint`=`wss://bedrock-agentcore.<region>.amazonaws.com/runtimes/<Runtime ARN>/ws` · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.runtime-websocket render: verbatim -->
AgentCore Runtime 原生支持 WebSocket：容器在 8080 端口的 /ws 路径实现 WebSocket 服务，客户端连接 wss://bedrock-agentcore.<region>.amazonaws.com/runtimes/<Runtime ARN>/ws；握手支持 SigV4 header、SigV4 预签名 URL、OAuth 2.0 Bearer token 三种认证。

### <a id="agentcore-e-layer-best-practices.s3.claim.gateway-runtime-target"></a>AgentCore Gateway Runtime target
`官方` · 来源：§3.7（从 Demo 到 10 万用户：AgentC…） · 上游：[Runtime targets](../sources.md#agentcore-e-layer-best-practices:doc-gateway-target-http-runtime)
相关：另见：[什么时候在 Runtime 前面加 Gateway](../decisions/when-to-add-gateway.md#agentcore-e-layer-best-practices.s3.decision.when-to-add-gateway) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.gateway-runtime-target render: verbatim -->
AWS 安全最佳实践里的一种推荐模式是把 Runtime 注册成 Gateway 的 AgentCore Runtime target，让 Gateway 成为调用 Runtime 的唯一入口。Gateway 原样转发请求，不聚合工具，也不转换协议；这样 Policy 授权、Bedrock Guardrails、请求和响应拦截器、A/B 测试都能在 Agent 环境之外生效（这些能力的配置不在本文范围内）。

### <a id="agentcore-e-layer-best-practices.s3.claim.gateway-token-passthrough"></a>Gateway token passthrough
`官方` · 来源：§3.7（从 Demo 到 10 万用户：AgentC…）
原表：[sec-3.7.tbl1](../tables/sec-3.7.tbl1.md) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.gateway-token-passthrough render: verbatim -->
JWT 入站的 Runtime 前置 Gateway 时，Gateway 的出站认证可以选 token passthrough，把用户的 JWT 原样传给 Runtime，Runtime 自己做授权。

### <a id="agentcore-e-layer-best-practices.s4.claim.mmdsv2-limits"></a>`MMDSv2`
`推断` · 来源：§4.2（从 Demo 到 10 万用户：AgentC…）
相关：另见：[把能读用户数据的权限放在执行角色上，任何一个会话都能读到所有人的数据](../pitfalls/user-data-on-execution-role.md#agentcore-e-layer-best-practices.s4.pitfall.user-data-on-execution-role) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.mmdsv2-limits render: verbatim -->
MMDSv2 与 EC2 的 IMDSv2 类似，取凭证前要先拿会话 token，能挡住一部分 SSRF 类攻击；但它不会让 VM 里的代码拿不到凭证，有效防线仍是让执行角色「拿到了也没用」。

### <a id="agentcore-e-layer-best-practices.s4.claim.third-party-creds-in-identity"></a>AgentCore Identity 凭证管理
`官方` · 来源：§4.4（从 Demo 到 10 万用户：AgentC…）
相关：另见：[AgentCore Identity](../concepts/agentcore-identity.md#agentcore-e-layer-best-practices.s3.concept.agentcore-identity) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.third-party-creds-in-identity render: verbatim -->
第三方凭证（OAuth token 和 API key）交给 AgentCore Identity 管理，不出现在代码、镜像、环境变量和日志里。

### <a id="agentcore-e-layer-best-practices.s5.claim.vpc-flow-logs"></a>VPC Flow Logs
`官方` · 来源：§5（从 Demo 到 10 万用户：AgentC…）
章节：[5 企业特征三：审计](../topics/s5.md)
<!-- unit: agentcore-e-layer-best-practices.s5.claim.vpc-flow-logs render: verbatim -->
VPC 模式的 Runtime 建议开启 VPC Flow Logs，用来发现异常的出站流量（例如被注入的代码在往外传数据）；Flow Logs 里没有 request ID，要按 ENI 和时间窗跟其他审计日志对齐。

### <a id="agentcore-e-layer-best-practices.s5.claim.browser-session-recording"></a>Browser Session Recording
`官方` `易变：使用前复核` · 来源：§5（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见 §9.4 · 章节：[5 企业特征三：审计](../topics/s5.md)
<!-- unit: agentcore-e-layer-best-practices.s5.claim.browser-session-recording render: verbatim -->
自定义 Browser 可以开启会话录制，记录 DOM 变化、用户操作、控制台日志、CDP 事件和网络请求，存到你的 S3 桶，可以在控制台回放；录制按 Browser 的 session ID 归档，后端要记下"用户 ↔ Runtime 会话 ↔ Browser 会话"的对应关系，才能把录屏追溯到人。

### <a id="agentcore-e-layer-best-practices.s5.claim.observability-out-of-scope"></a>AgentCore Observability / Evaluations
`官方` · 来源：§5（从 Demo 到 10 万用户：AgentC…）
章节：[5 企业特征三：审计](../topics/s5.md)
<!-- unit: agentcore-e-layer-best-practices.s5.claim.observability-out-of-scope render: verbatim -->
trace、评估、业务指标由 AgentCore Observability 与 Evaluations 提供，不在执行环境审计的范围内。

### <a id="agentcore-e-layer-best-practices.s6.claim.s3files-efs-protocols"></a>S3 Files / EFS 挂载协议
`官方` · 来源：§6.1（从 Demo 到 10 万用户：AgentC…）
章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.s3files-efs-protocols render: verbatim -->
S3 Files 通过 NFSv4.2 over TLS 挂载，强制使用 IAM 认证，一致性模型是 close-to-open，不支持硬链接；EFS 通过 NFSv4.1 over TLS 挂载，支持完整的 POSIX 语义。

### <a id="agentcore-e-layer-best-practices.s6.claim.no-managed-option-meets-three"></a>Runtime 托管存储选项
`建议` `易变：使用前复核` · 来源：§6.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见：[自带文件系统是共享存储，不是按用户隔离的存储](../pitfalls/byo-fs-shared-directory.md#agentcore-e-layer-best-practices.s6.pitfall.byo-fs-shared-directory) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.no-managed-option-meets-three render: verbatim -->
Session storage 按会话隔离，但有 1 GB 上限、发版就清空，数据也不在你的 S3 里；自带文件系统数据在你的 S3 里，但所有会话共享一个目录。"数据在自己的 S3、按用户隔离、跨会话长期保留"这三个要求，目前没有一个托管选项能同时满足。

### <a id="agentcore-e-layer-best-practices.s6.claim.ci-no-session-storage"></a>Code Interpreter 文件系统
`官方` `易变：使用前复核` · 来源：§6.1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见：[Code Interpreter 文件系统按用户隔离：会话级挂载只是编排层面的隔离](../decisions/ci-filesystem-isolation.md#agentcore-e-layer-best-practices.s8.decision.ci-filesystem-isolation)、另见 §8 · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.ci-no-session-storage render: verbatim -->
Code Interpreter 没有托管的 Session storage，只能挂自带的 S3 Files 或 EFS。

### <a id="agentcore-e-layer-best-practices.s9.claim.automation-endpoint-cdp"></a>Browser Automation 端点
`官方` · 来源：§9（从 Demo 到 10 万用户：AgentC…）
值：`transport`=`WebSocket`、`protocol`=`CDP`、`libraries`=`Playwright`、`Nova Act`、`browser-use`、`Strands` · 相关：另见：[AgentCore Browser](../concepts/agentcore-browser.md#agentcore-e-layer-best-practices.s9.concept.agentcore-browser) · 被引用于：[CDP 处理不了的场景用 InvokeBrowser 在操作系统层面操作](api.md#agentcore-e-layer-best-practices.s9.claim.invoke-browser-os-actions) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.automation-endpoint-cdp render: verbatim -->
Agent 用 Playwright、Nova Act、browser-use、Strands 等库，通过 WebSocket 连到 Automation 端点，用 CDP 驱动浏览器。

### <a id="agentcore-e-layer-best-practices.s9.claim.browser-enterprise-capabilities"></a>Browser 企业化能力
`官方` `易变：使用前复核` · 来源：§9.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
原表：[sec-9.2.tbl1](../tables/sec-9.2.tbl1.md) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.browser-enterprise-capabilities render: verbatim -->
§9.2 的表按"能力 / 怎么用 / 企业场景"列出 Browser 的企业化能力：Chromium 企业策略（managed、recommended）、代理、根 CA、Web Bot Auth、浏览器扩展。根 CA 用于配置自定义根证书，对应企业 TLS 拦截代理、内网私有 CA；浏览器扩展在会话启动时加载，对应企业 SSO 插件、内部工具插件。

### <a id="agentcore-e-layer-best-practices.s9.claim.web-bot-auth"></a>Web Bot Auth
`官方` `preview` `易变：使用前复核` · 来源：§9.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
原表：[sec-9.2.tbl1](../tables/sec-9.2.tbl1.md) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.web-bot-auth render: verbatim -->
Web Bot Auth（Preview）在创建 Browser 时开启，用私钥给每个 HTTP 请求签名（IETF 草案协议），用于减少验证码；效果取决于网站和 bot 防护厂商是否支持，网站仍然可以拦截。

### <a id="agentcore-e-layer-best-practices.s9.claim.browser-session-recording"></a>Browser 会话录制与回放
`推断` `易变：使用前复核` · 来源：§9.4、§9（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：验证方法：[录制桶按敏感数据管理：KMS 加密、访问控制、生命周期规则](../checks/recording-bucket-sensitive.md#agentcore-e-layer-best-practices.s9.check.recording-bucket-sensitive) · 被引用于：[审计：CloudTrail、CloudWatch、VPC Flow Logs、Browser…](other.md#agentcore-e-layer-best-practices.s10.claim.audit-sources) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.browser-session-recording render: verbatim -->
自定义 Browser 开启录制后，平台会记录 DOM 变化、用户操作（点击、滚动、表单）、控制台日志、CDP 事件、网络请求，会话结束时上传到你的 S3 桶；控制台的回放页面支持视频播放、按页面跳转、按操作跳转，可以查看每个页面的 DOM、控制台日志、网络事件；执行角色需要对录制桶有 s3:PutObject 等权限。

## 相关原表

- [sec-6.tbl1](../tables/sec-6.tbl1.md)：有状态的 Agent 和无状态的 Runtime
- [sec-2.4.tbl1](../tables/sec-2.4.tbl1.md)：两种计算类型
- [sec-3.7.tbl1](../tables/sec-3.7.tbl1.md)：可选：把 AgentCore Gateway 放在 Runtime 前面
- [sec-9.2.tbl1](../tables/sec-9.2.tbl1.md)：企业策略和代理
