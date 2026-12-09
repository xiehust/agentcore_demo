---
title: "原表 sec-12.tbl1：上线前检查清单"
type: table
source: ["§12"]
---

# 原表 sec-12.tbl1：上线前检查清单

来源：§12 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[上线前检查清单 · 身份](../checks/prelaunch-identity.md#agentcore-e-layer-best-practices.s12.check.prelaunch-identity)、[上线前检查清单 · 权限](../checks/prelaunch-permissions.md#agentcore-e-layer-best-practices.s12.check.prelaunch-permissions)、[上线前检查清单 · 网络](../checks/prelaunch-network.md#agentcore-e-layer-best-practices.s12.check.prelaunch-network)、[上线前检查清单 · 状态](../checks/prelaunch-state.md#agentcore-e-layer-best-practices.s12.check.prelaunch-state)、[上线前检查清单 · 生命周期](../checks/prelaunch-lifecycle.md#agentcore-e-layer-best-practices.s12.check.prelaunch-lifecycle)、[上线前检查清单 · 工具](../checks/prelaunch-tools.md#agentcore-e-layer-best-practices.s12.check.prelaunch-tools)、[上线前检查清单 · 审计](../checks/prelaunch-audit.md#agentcore-e-layer-best-practices.s12.check.prelaunch-audit)、[上线前检查清单 · 配额与成本](../checks/prelaunch-quota-cost.md#agentcore-e-layer-best-practices.s12.check.prelaunch-quota-cost)

| 类别 | 检查项 | 见 |
|---|---|---|
| 身份 | ☐ 入站认证用 JWT，discoveryUrl、audience、client、scope、自定义 claim 都已配置 | [3.2](§3.2) |
| ☐ Session ID 由后端从已认证的身份算出，客户端不能指定 | [3.3](§3.3) |  |
| ☐ 服务端记录用户与 Session ID 的对应关系，并限制每个用户的会话数；microVM 里校验 sub，不一致返回 403 | [3.3](§3.3) |  |
| ☐ 不用 user-id 委托的 Runtime，已经显式 Deny `InvokeAgentRuntimeForUser` | [3.4](§3.4) |  |
| ☐ 用了 Gateway 的，Runtime 已经配置成只接受来自 Gateway 的调用 | [3.7](§3.7) |  |
| ☐ 多渠道接入：回调签名已校验；渠道用户 ID 经账号绑定映射为 tenant:sub，各渠道按同一规则确定 Session ID | [3.5](§3.5) |  |
| ☐ Web 端 WebSocket 接法已确定（SigV4 预签名、接入层代理或 JWT 直连），与 Runtime 的入站认证一致 | [3.6](§3.6) |  |
| 权限 | ☐ 执行角色是自己维护的最小权限角色，不是 CLI 默认生成的；Resource 写的是具体 ARN | [4.1](§4.1) |
| ☐ 执行角色上**没有**任何能读到某个用户数据的权限 | [4](§4) |  |
| ☐ trust policy 有 `aws:SourceAccount` 和 `aws:SourceArn` | [4.1](§4.1) |  |
| ☐ `requireMMDSV2 = true` 已经显式写在 IaC 里 | [4.2](§4.2) |  |
| ☐ `InvokeAgentRuntimeCommand` / `…Shell` 只授予了可信主体；JWT 入站的 Runtime 已评估用户能否直连命令接口 | [4.3](§4.3) |  |
| ☐ 第三方凭证在 Identity 或 Secrets Manager 里，不在镜像和环境变量里；容器以非 root 运行 | [4.4](§4.4) |  |
| ☐ entrypoint 校验 `prompt` 是字符串，并剔除 `toolUse` 块 | [4.5](§4.5) |  |
| 网络 | ☐ VPC 模式，私有子网 + NAT；ECR、S3、Logs、AgentCore 的终端节点都已建好 | [4.6](§4.6) |
| ☐ S3 gateway endpoint 的 policy 已收紧；安全组出站按最小需要配置 | [4.6](§4.6) |  |
| 状态 | ☐ 每一类状态都明确了放在哪里；microVM 全部丢失也能恢复 | [6](§6) |
| ☐ 用 Session storage 的，已经评估过 1 GB 上限、14 天过期、发版清空这三条限制 | [6.1](§6.1) |  |
| ☐ 按用户隔离的文件，没有直接用 Runtime 级的 `filesystemConfigurations`（那是共享目录） | [6.1](§6.1) |  |
| ☐ SQLite 不在 NFS 上；恢复完成之前不提供服务 | [6.3](§6.3) |  |
| ☐ 挂载失败或凭证签发失败时拒绝服务，不退回执行角色，也不退回本地盘 | [6.2](§6.2) |  |
| 生命周期 | ☐ `/ping` 的 `time_of_last_update` 只在状态变化时更新 | [7.1](§7.1) |
| ☐ 阻塞操作不在 entrypoint 线程里；后台任务用 async task 登记 | [7.2](§7.2) |  |
| ☐ 用户登出时 Stop 会话；发版后处理好仍在使用旧代码的活跃会话 | [7.4](§7.4) |  |
| ☐ V2：随机值、时间、凭证都在 handler 里生成；120 秒内报告健康 | [2.5](§2.5) |  |
| ☐ V2：首个请求要执行的程序（挂载工具、CLI）已经做了 page pin，并追踪过一次冷启动核对清单 | [6.4](§6.4) |  |
| ☐ 7×24：状态持续外置；长任务写检查点，可在新实例上以同一 Session ID 续跑 | [2.3](§2.3) |  |
| 工具 | ☐ Code Interpreter 和 Browser 用的是自定义资源；网络模式经过评估；会话按用户分开，用完就停 | [8](§8)、[9](§9) |
| ☐ Browser profile 一个用户一个，用 IAM 限制访问；录制桶按敏感数据管理 | [9.3](§9.3) |  |
| 审计 | ☐ 后端记录 sub ↔ Session ID ↔ request ID；sidecar 的日志都转发到了 stdout | [5](§5) |
| ☐ CloudTrail、VPC Flow Logs 已开启，metric filter 告警已配置 | [5](§5) |  |
| 配额与成本 | ☐ 已经按峰值核对活跃会话数和新会话创建速率的配额；成本按客户实际使用的平台版本（V1 或 V2）的单价测算 | [2.7](§2.7)、[11](§11) |
