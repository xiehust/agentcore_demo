---
title: "参考：API（`api`）"
type: reference
kind: api
---

# 参考：API（`api`）

本页汇总素材中 `api` 类的 9 条事实，同一对象的事实排在一起。值和名称照抄素材；总表下面是每条的原文陈述。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [`/ping`](#agentcore-e-layer-best-practices.s2.claim.ping-healthybusy) | `busy`=`HealthyBusy`、`idle`=`Healthy` |  | `官方` | §2.1 |
| [GetWorkloadAccessTokenForUserId / GetWorkloadAccessTokenForJWT](#agentcore-e-layer-best-practices.s3.claim.workload-access-token-apis) |  |  | `官方` | §3.1 |
| [`StopRuntimeSession`](#agentcore-e-layer-best-practices.s3.claim.stop-runtime-session) | `idle_timeout_min`=`15` |  | `建议` `易变：使用前复核` | §3.3 |
| [`StopRuntimeSession`](#agentcore-e-layer-best-practices.s6.claim.session-storage-stop-before-resume) |  |  | `官方` `preview` `易变：使用前复核` | §6.1 |
| [InvokeAgentRuntimeCommand / InvokeAgentRuntimeCommandShell](#agentcore-e-layer-best-practices.s4.claim.command-interfaces) | `command_transport`=`HTTP/2`、`shell_transport`=`WebSocket`、`max_concurrent_shells_per_runtime`=`10` |  | `官方` `易变：使用前复核` | §4.3、§4 |
| [`InvokeAgentRuntimeCommand`](#agentcore-e-layer-best-practices.s4.claim.deterministic-ops-via-command) |  |  | `官方` | §4.3 |
| [`InvokeAgentRuntime`](#agentcore-e-layer-best-practices.s5.claim.cloudtrail-invoke-apis) | `InvokeAgentRuntime`、`InvokeAgentRuntimeCommand`、`InvokeAgentRuntimeCommandShell` |  | `官方` `易变：使用前复核` | §5 |
| [`InvokeBrowser`](#agentcore-e-layer-best-practices.s9.claim.invoke-browser-os-actions) |  |  | `官方` `易变：使用前复核` | §9 |
| [`UpdateBrowserStream`](#agentcore-e-layer-best-practices.s9.claim.take-control-disables-automation) | `DISABLED` |  | `官方` `易变：使用前复核` | §9 |

## 条目

### <a id="agentcore-e-layer-best-practices.s2.claim.ping-healthybusy"></a>`/ping`
`官方` · 来源：§2.1（从 Demo 到 10 万用户：AgentC…）
值：`busy`=`HealthyBusy`、`idle`=`Healthy` · 相关：属于：[Runtime 会话生命周期（microVM 计算类型）](../concepts/runtime-session-lifecycle.md#agentcore-e-layer-best-practices.s2.concept.runtime-session-lifecycle)、另见：[状态没变也更新 time_of_last_update，空闲会话不被释放](../pitfalls/time-of-last-update-keeps-idle.md#agentcore-e-layer-best-practices.s0.pitfall.time-of-last-update-keeps-idle) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.ping-healthybusy render: verbatim -->
平台会自动跟踪同步调用和命令执行；后台任务需要 Agent 自己报告：/ping 返回 HealthyBusy 表示还在忙，返回 Healthy 表示空闲。

### <a id="agentcore-e-layer-best-practices.s3.claim.workload-access-token-apis"></a>GetWorkloadAccessTokenForUserId / GetWorkloadAccessTokenForJWT
`官方` · 来源：§3.1（从 Demo 到 10 万用户：AgentC…）
原表：[sec-3.1.tbl1](../tables/sec-3.1.tbl1.md) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.workload-access-token-apis render: verbatim -->
Agent 代表用户取第三方 token 时，SigV4 路径用 GetWorkloadAccessTokenForUserId（不校验用户），JWT 路径用 GetWorkloadAccessTokenForJWT（校验签发方、签名、有效期）。

### <a id="agentcore-e-layer-best-practices.s3.claim.stop-runtime-session"></a>`StopRuntimeSession`
`建议` `易变：使用前复核` · 来源：§3.3（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`idle_timeout_min`=`15` · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.stop-runtime-session render: verbatim -->
用户登出或离开时调用 StopRuntimeSession，不要等 15 分钟的空闲超时，这样能更早释放资源和配额。

### <a id="agentcore-e-layer-best-practices.s6.claim.session-storage-stop-before-resume"></a>`StopRuntimeSession`
`官方` `preview` `易变：使用前复核` · 来源：§6.1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.claim.session-storage-stop-before-resume render: verbatim -->
显式停止后再恢复时，要等 StopRuntimeSession 返回后再恢复会话，这样 Session storage 的数据才确定已经写回持久存储。

### <a id="agentcore-e-layer-best-practices.s4.claim.command-interfaces"></a>InvokeAgentRuntimeCommand / InvokeAgentRuntimeCommandShell
`官方` `易变：使用前复核` · 来源：§4.3、§4（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`command_transport`=`HTTP/2`、`shell_transport`=`WebSocket`、`max_concurrent_shells_per_runtime`=`10` · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.command-interfaces render: verbatim -->
InvokeAgentRuntimeCommand（一次性命令，走 HTTP/2）和 InvokeAgentRuntimeCommandShell（交互式 shell，走 WebSocket，每个 Runtime 最多同时 10 个）都在 Agent 的同一个容器里执行，看到的文件系统、环境变量、安装的包和 Agent 完全一样；命令对容器文件系统和配置的凭证、密钥有完全访问权。

### <a id="agentcore-e-layer-best-practices.s4.claim.deterministic-ops-via-command"></a>`InvokeAgentRuntimeCommand`
`官方` · 来源：§4.3（从 Demo 到 10 万用户：AgentC…）
章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.claim.deterministic-ops-via-command render: verbatim -->
测试、git、构建这类确定性的操作，用命令接口执行，不要让 LLM 去做（文档："Don't route deterministic operations through the LLM"）。

### <a id="agentcore-e-layer-best-practices.s5.claim.cloudtrail-invoke-apis"></a>`InvokeAgentRuntime`
`官方` `易变：使用前复核` · 来源：§5（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`InvokeAgentRuntime`、`InvokeAgentRuntimeCommand`、`InvokeAgentRuntimeCommandShell` · 章节：[5 企业特征三：审计](../topics/s5.md)
<!-- unit: agentcore-e-layer-best-practices.s5.claim.cloudtrail-invoke-apis render: verbatim -->
CloudTrail 记录 InvokeAgentRuntime、InvokeAgentRuntimeCommand、InvokeAgentRuntimeCommandShell 和控制面操作，每条记录包含调用方身份、时间、来源 IP、响应状态。

### <a id="agentcore-e-layer-best-practices.s9.claim.invoke-browser-os-actions"></a>`InvokeBrowser`
`官方` `易变：使用前复核` · 来源：§9（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见：[Agent 通过 Automation 端点（WebSocket + CDP）驱动 Brows…](feature.md#agentcore-e-layer-best-practices.s9.claim.automation-endpoint-cdp) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.invoke-browser-os-actions render: verbatim -->
CDP 处理不了的场景（打印对话框、文件选择框、右键菜单、JavaScript alert、全屏截图），用 InvokeBrowser 在操作系统层面操作（OS 级鼠标 / 键盘 / 截屏）。

### <a id="agentcore-e-layer-best-practices.s9.claim.take-control-disables-automation"></a>`UpdateBrowserStream`
`官方` `易变：使用前复核` · 来源：§9（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`DISABLED` · 相关：另见：[Live View](../concepts/live-view.md#agentcore-e-layer-best-practices.s9.concept.live-view) · 被引用于：[交还控制前不清理页面，敏感输入对 Agent 可见](../pitfalls/handback-page-state-visible.md#agentcore-e-layer-best-practices.s9.pitfall.handback-page-state-visible) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.take-control-disables-automation render: verbatim -->
遇到密码、验证码这类敏感输入，用户可以"接管控制"；接管期间自动化流被禁用（UpdateBrowserStream 设为 DISABLED），Agent 不能实时操作或观察浏览器。

## 相关原表

- [sec-3.1.tbl1](../tables/sec-3.1.tbl1.md)：选 SigV4 还是 JWT
