---
title: "参考：配置项（`config`）"
type: reference
kind: config
---

# 参考：配置项（`config`）

本页汇总素材中 `config` 类的 15 条事实，同一对象的事实排在一起。值和名称照抄素材；总表下面是每条的原文陈述。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [`lifecycleConfiguration`](#agentcore-e-layer-best-practices.s2.claim.lifecycle-configuration) | `termination_grace_s_max`=`15` |  | `官方` `易变：使用前复核` | §2.2 |
| [`idleRuntimeSessionTimeout`](#agentcore-e-layer-best-practices.s2.claim.idle-runtime-session-timeout) | `microvm_range_s`=`60`、`28800`、`instances_range_s`=`60`、`1209600`、`default_s`=`900` |  | `官方` `易变：使用前复核` | §2.2 |
| [`maxLifetime`](#agentcore-e-layer-best-practices.s2.claim.max-lifetime) | `microvm_range_s`=`60`、`28800`、`instances_range_s`=`60`、`1209600`、`default_s`=`28800` |  | `官方` `易变：使用前复核` | §2.2 |
| [`customJWTAuthorizer.discoveryUrl`](#agentcore-e-layer-best-practices.s3.claim.discovery-url) |  |  | `官方` | §3.2 |
| [`customJWTAuthorizer.allowedWorkloadConfiguration`](#agentcore-e-layer-best-practices.s3.claim.allowed-workload-configuration) |  |  | `官方` | §3.2、§3.7 |
| [Session ID 计算公式](#agentcore-e-layer-best-practices.s3.claim.session-id-from-sub) | `uuid5(NAMESPACE, tenant + ":" + sub)` |  | `建议` | §3.3、§3 |
| [多对话 Session ID](#agentcore-e-layer-best-practices.s3.claim.multi-conversation-session) |  |  | `建议` | §3.3、§3.5 |
| [渠道身份映射表](#agentcore-e-layer-best-practices.s3.claim.identity-mapping-table) |  |  | `建议` | §3.5 |
| [com.amazonaws.region.bedrock-agentcore / bedrock-agentcore-control](#agentcore-e-layer-best-practices.s4.claim.privatelink-endpoints) |  |  | `官方` | §4.6 |
| [安全组出站规则](#agentcore-e-layer-best-practices.s4.claim.sg-egress-nfs) | `protocol`=`TCP`、`port`=`2049` |  | `官方` | §4.6 |
| [`filesystemConfigurations`](#agentcore-e-layer-best-practices.s6.claim.filesystem-configurations) |  |  | `官方` | §6.1、§6 |
| [`acr-storage-*-region-an`](#agentcore-e-layer-best-practices.s6.claim.session-storage-vpc-s3-access) |  |  | `官方` `preview` `易变：使用前复核` | §6.1 |
| [Code Interpreter 根 CA](#agentcore-e-layer-best-practices.s8.claim.ci-custom-root-ca) |  |  | `官方` | §8.1 |
| [Browser 网络模式（VPC）](#agentcore-e-layer-best-practices.s9.claim.browser-vpc-network) |  |  | `官方` | §9.1 |
| [Browser 代理 domainPatterns](#agentcore-e-layer-best-practices.s9.claim.browser-proxy) |  |  | `官方` | §9.2、§9 |

## 条目

### <a id="agentcore-e-layer-best-practices.s2.claim.lifecycle-configuration"></a>`lifecycleConfiguration`
`官方` `易变：使用前复核` · 来源：§2.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`termination_grace_s_max`=`15` · 原表：[sec-2.2.tbl1](../tables/sec-2.2.tbl1.md) · 被引用于：[idleRuntimeSessionTimeout：microVM 60–28800 秒，In…](config.md#agentcore-e-layer-best-practices.s2.claim.idle-runtime-session-timeout)、[maxLifetime：microVM 最长 28800 秒（8 h），Instances 最…](config.md#agentcore-e-layer-best-practices.s2.claim.max-lifetime) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.lifecycle-configuration render: verbatim -->
idleRuntimeSessionTimeout 与 maxLifetime 两个参数都在 lifecycleConfiguration 里设置；§2.2 表列出两者在 microVM / Instances 下的取值范围、默认值和建议。到期后的终止过程最长需要 15 秒，用于写完日志、结束进程。

### <a id="agentcore-e-layer-best-practices.s2.claim.idle-runtime-session-timeout"></a>`idleRuntimeSessionTimeout`
`官方` `易变：使用前复核` · 来源：§2.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`microvm_range_s`=`60`、`28800`、`instances_range_s`=`60`、`1209600`、`default_s`=`900` · 相关：属于：[生命周期参数都在 lifecycleConfiguration 里设置，到期终止最长 15 秒](config.md#agentcore-e-layer-best-practices.s2.claim.lifecycle-configuration) · 原表：[sec-2.2.tbl1](../tables/sec-2.2.tbl1.md) · 被引用于：[idleRuntimeSessionTimeout 设多长：交互式 Agent 保持默认](../decisions/idle-timeout-length.md#agentcore-e-layer-best-practices.s2.decision.idle-timeout-length) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.idle-runtime-session-timeout render: verbatim -->
idleRuntimeSessionTimeout 在 microVM 计算类型下取值范围 60–28800 秒，Instances 下 60–1209600 秒，默认 900 秒（15 min）。

### <a id="agentcore-e-layer-best-practices.s2.claim.max-lifetime"></a>`maxLifetime`
`官方` `易变：使用前复核` · 来源：§2.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`microvm_range_s`=`60`、`28800`、`instances_range_s`=`60`、`1209600`、`default_s`=`28800` · 相关：属于：[生命周期参数都在 lifecycleConfiguration 里设置，到期终止最长 15 秒](config.md#agentcore-e-layer-best-practices.s2.claim.lifecycle-configuration) · 原表：[sec-2.2.tbl1](../tables/sec-2.2.tbl1.md) · 被引用于：[maxLifetime 必须 ≥ idleRuntimeSessionTimeout](../checks/max-lifetime-ge-idle.md#agentcore-e-layer-best-practices.s2.check.max-lifetime-ge-idle)、[把"最长生命周期 8 小时"误读为 Runtime 无法 7×24 运行](../pitfalls/eight-hour-misread-as-no-24x7.md#agentcore-e-layer-best-practices.s2.pitfall.eight-hour-misread-as-no-24x7) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.max-lifetime render: verbatim -->
maxLifetime 在 microVM 计算类型下取值范围 60–28800 秒（8 h），Instances 下 60–1209600 秒（14 天），默认 28800 秒（8 h）。到期后 microVM 被回收，但会话可以用新实例继续。

### <a id="agentcore-e-layer-best-practices.s3.claim.discovery-url"></a>`customJWTAuthorizer.discoveryUrl`
`官方` · 来源：§3.2（从 Demo 到 10 万用户：AgentC…）
原表：[sec-3.2.tbl1](../tables/sec-3.2.tbl1.md) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.discovery-url render: verbatim -->
discoveryUrl 是必填项；平台通过 discovery 文档找到 issuer 和公钥，用来校验签名和 iss，iss 必须和 discovery 文档里的 issuer 一致。

### <a id="agentcore-e-layer-best-practices.s3.claim.allowed-workload-configuration"></a>`customJWTAuthorizer.allowedWorkloadConfiguration`
`官方` · 来源：§3.2、§3.7（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3.7、缓解：[Runtime 不拒收直接调用，Gateway 上配的策略全被绕过](../pitfalls/direct-invoke-bypasses-gateway.md#agentcore-e-layer-best-practices.s3.pitfall.direct-invoke-bypasses-gateway) · 原表：[sec-3.2.tbl1](../tables/sec-3.2.tbl1.md)、[sec-3.7.tbl1](../tables/sec-3.7.tbl1.md) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.allowed-workload-configuration render: verbatim -->
在 customJWTAuthorizer 里配 allowedWorkloadConfiguration（可选），按 Gateway ARN 或 workload identity 名称指定允许的 Gateway；只接受工作负载链里包含这个 Gateway 的请求，直接调用 Runtime 的请求会被拒绝。这个字段只能用于 Runtime target，被允许的工作负载只能是 AgentCore Gateway。

### <a id="agentcore-e-layer-best-practices.s3.claim.session-id-from-sub"></a>Session ID 计算公式
`建议` · 来源：§3.3、§3（从 Demo 到 10 万用户：AgentC…）
值：`uuid5(NAMESPACE, tenant + ":" + sub)` · 相关：缓解：[客户端能自己指定 Session ID，A 用户就能进入 B 的 microVM](../pitfalls/client-supplied-session-id.md#agentcore-e-layer-best-practices.s3.pitfall.client-supplied-session-id) · 被引用于：[按人确定 Session ID：各渠道汇合到同一规则 uuid5(tenant:sub)](behavior.md#agentcore-e-layer-best-practices.s3.claim.session-id-per-person) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.session-id-from-sub render: verbatim -->
Session ID 由服务端用已认证的用户标识算出，例如 uuid5(NAMESPACE, tenant + ":" + sub)，结果是 36 个字符，满足至少 33 个字符的要求；同一个用户每次算出来都一样，所以不需要建映射表，运维排查时也可以用同一个公式算出来。

### <a id="agentcore-e-layer-best-practices.s3.claim.multi-conversation-session"></a>多对话 Session ID
`建议` · 来源：§3.3、§3.5（从 Demo 到 10 万用户：AgentC…）
相关：另见 §6.3 · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.multi-conversation-session render: verbatim -->
想让一个用户同时开多个对话，就把对话 ID 也算进去，例如 uuid5(NS, sub + ":" + conversationId)，并在后端限制每个用户最多同时有几个会话。注意同一个用户的多个会话会挂载同一个 access point，同名文件可能互相覆盖。

### <a id="agentcore-e-layer-best-practices.s3.claim.identity-mapping-table"></a>渠道身份映射表
`建议` · 来源：§3.5（从 Demo 到 10 万用户：AgentC…）
相关：缓解：[IM 回调不带用户 JWT，渠道 ID 不能直接当企业身份](../pitfalls/im-callback-no-user-jwt.md#agentcore-e-layer-best-practices.s3.pitfall.im-callback-no-user-jwt) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.identity-mapping-table render: verbatim -->
身份映射表记录「渠道 + 渠道用户 ID」到「tenant:sub」的对应关系，存放于 DynamoDB。映射不存在时，接入层向用户发送绑定链接，用户在企业 IdP 完成一次登录，接入层把渠道用户 ID 与 sub 的对应关系写入映射表；此后该渠道的消息无需再次登录。

### <a id="agentcore-e-layer-best-practices.s4.claim.privatelink-endpoints"></a>com.amazonaws.region.bedrock-agentcore / bedrock-agentcore-control
`官方` · 来源：§4.6（从 Demo 到 10 万用户：AgentC…）
原表：[sec-4.6.tbl1](../tables/sec-4.6.tbl1.md) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.privatelink-endpoints render: verbatim -->
为数据面和控制面建 PrivateLink 接口终端节点 com.amazonaws.region.bedrock-agentcore 和 com.amazonaws.region.bedrock-agentcore-control，调用 API 时不经过公网。

### <a id="agentcore-e-layer-best-practices.s4.claim.sg-egress-nfs"></a>安全组出站规则
`官方` · 来源：§4.6（从 Demo 到 10 万用户：AgentC…）
值：`protocol`=`TCP`、`port`=`2049` · 原表：[sec-4.6.tbl1](../tables/sec-4.6.tbl1.md) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.sg-egress-nfs render: verbatim -->
安全组出站规则按最小需要配置；用 S3 Files 或 EFS 时，只开放到 mount target 的 TCP 2049。

### <a id="agentcore-e-layer-best-practices.s6.claim.filesystem-configurations"></a>`filesystemConfigurations`
`官方` · 来源：§6.1、§6（从 Demo 到 10 万用户：AgentC…）
原表：[sec-6.tbl1](../tables/sec-6.tbl1.md) · 被引用于：[启动代码读不到挂载点上的文件](../pitfalls/mount-not-ready-at-init.md#agentcore-e-layer-best-practices.s7.pitfall.mount-not-ready-at-init) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.filesystem-configurations render: verbatim -->
Runtime 通过 filesystemConfigurations 参数挂载持久化存储，不需要写挂载代码，也不需要特权容器；共享的只读资源（工具库、模型权重、参考数据集）推荐用它挂 EFS 或 S3 Files。

### <a id="agentcore-e-layer-best-practices.s6.claim.session-storage-vpc-s3-access"></a>`acr-storage-*-region-an`
`官方` `preview` `易变：使用前复核` · 来源：§6.1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.session-storage-vpc-s3-access render: verbatim -->
VPC 模式下，Agent 要能访问 S3，Session storage 的数据才能同步；如果 S3 gateway endpoint 用了自定义 policy，要放行 acr-storage-*-region-an 这个桶。

### <a id="agentcore-e-layer-best-practices.s8.claim.ci-custom-root-ca"></a>Code Interpreter 根 CA
`官方` · 来源：§8.1（从 Demo 到 10 万用户：AgentC…）
原表：[sec-8.1.tbl1](../tables/sec-8.1.tbl1.md) · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.claim.ci-custom-root-ca render: verbatim -->
Code Interpreter 可以配置自定义根证书；企业有 TLS 拦截代理或私有 CA 时需要配。

### <a id="agentcore-e-layer-best-practices.s9.claim.browser-vpc-network"></a>Browser 网络模式（VPC）
`官方` · 来源：§9.1（从 Demo 到 10 万用户：AgentC…）
章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.browser-vpc-network render: verbatim -->
Browser 的网络模式支持 VPC，可以访问内网的系统。

### <a id="agentcore-e-layer-best-practices.s9.claim.browser-proxy"></a>Browser 代理 domainPatterns
`官方` · 来源：§9.2、§9（从 Demo 到 10 万用户：AgentC…）
原表：[sec-9.2.tbl1](../tables/sec-9.2.tbl1.md) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.browser-proxy render: verbatim -->
Browser 代理是会话级配置，可以用 domainPatterns 按域名路由；代理凭证放在 Secrets Manager。企业场景：经过企业出口代理访问；内网域名走专门的代理。

## 相关原表

- [sec-2.2.tbl1](../tables/sec-2.2.tbl1.md)：生命周期参数
- [sec-3.2.tbl1](../tables/sec-3.2.tbl1.md)：JWT 授权器：校验字段都配上
- [sec-3.7.tbl1](../tables/sec-3.7.tbl1.md)：可选：把 AgentCore Gateway 放在 Runtime 前面
- [sec-4.6.tbl1](../tables/sec-4.6.tbl1.md)：网络
- [sec-6.tbl1](../tables/sec-6.tbl1.md)：有状态的 Agent 和无状态的 Runtime
- [sec-8.1.tbl1](../tables/sec-8.1.tbl1.md)：企业配置要点
- [sec-9.2.tbl1](../tables/sec-9.2.tbl1.md)：企业策略和代理
