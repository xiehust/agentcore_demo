---
title: "参考：其他（`other`）"
type: reference
kind: other
---

# 参考：其他（`other`）

<!-- unit: agentcore-e-layer-best-practices.front.claim.audience-and-scope,agentcore-e-layer-best-practices.front.claim.fact-and-price-sources,agentcore-e-layer-best-practices.s1.claim.single-machine-assumptions,agentcore-e-layer-best-practices.s1.claim.three-main-lines,agentcore-e-layer-best-practices.s2.claim.shared-responsibility-patching,agentcore-e-layer-best-practices.s10.claim.reference-arch-principle,agentcore-e-layer-best-practices.s10.claim.multi-channel-access-layer,agentcore-e-layer-best-practices.s10.claim.enterprise-identity-session-mapping,agentcore-e-layer-best-practices.s10.claim.microvm-three-processes,agentcore-e-layer-best-practices.s10.claim.tools-per-user-sessions,agentcore-e-layer-best-practices.s10.claim.persistence-layout,agentcore-e-layer-best-practices.s10.claim.audit-sources,agentcore-e-layer-best-practices.s10.claim.control-plane-outside-vm,agentcore-e-layer-best-practices.s11.claim.cost-saving-practices render: paraphrase -->
这张表列出其他类别的条目；引用某一条时，连同条目里写明的条件和限定一起使用。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [目标读者与范围](#agentcore-e-layer-best-practices.front.claim.audience-and-scope) |  |  | `建议` | front |
| [素材依据与版本](#agentcore-e-layer-best-practices.front.claim.fact-and-price-sources) | `version`=`v2`、`published`=`2026-10-29`、`docs_read`=`2026-10-28`、`price_region`=`us-east-1` |  | `官方` | front |
| [单机 Agent 迁移到多用户平台的差距](#agentcore-e-layer-best-practices.s1.claim.single-machine-assumptions) |  |  | `建议` | §1 |
| [本材料三条主线](#agentcore-e-layer-best-practices.s1.claim.three-main-lines) |  |  | `建议` | §1 |
| [Runtime 共享责任模型](#agentcore-e-layer-best-practices.s2.claim.shared-responsibility-patching) |  |  | `官方` | §2 |
| [OpenClaw 类 Agent 企业化改造原则](#agentcore-e-layer-best-practices.s10.claim.reference-arch-principle) |  |  | `建议` | §10 |
| [客户接入层](#agentcore-e-layer-best-practices.s10.claim.multi-channel-access-layer) |  |  | `建议` | §10 |
| [企业身份与 Session ID 映射](#agentcore-e-layer-best-practices.s10.claim.enterprise-identity-session-mapping) |  |  | `建议` | §10 |
| [microVM 三进程拆分](#agentcore-e-layer-best-practices.s10.claim.microvm-three-processes) | `service_contract_endpoints`=`/ping`、`/invocations`、`/ws`、`service_contract_port`=`8080`、`storage_credential_process_user`=`root`、`openclaw_user`=`non-root` |  | `建议` | §10 |
| [参考架构的工具层](#agentcore-e-layer-best-practices.s10.claim.tools-per-user-sessions) |  |  | `建议` | §10 |
| [参考架构持久化层](#agentcore-e-layer-best-practices.s10.claim.persistence-layout) | `workspace_files`=`每用户 S3 Files access point`、`sqlite`=`本地盘并复制到 S3`、`conversation_history_and_user_mapping`=`DynamoDB`、`long_term_memory`=`AgentCore Memory`、`secrets`=`Secrets Manager + KMS` |  | `建议` | §10 |
| [参考架构审计与观测](#agentcore-e-layer-best-practices.s10.claim.audit-sources) |  |  | `建议` | §10 |
| [参考架构控制面](#agentcore-e-layer-best-practices.s10.claim.control-plane-outside-vm) |  |  | `建议` | §10 |
| [AgentCore 省钱做法](#agentcore-e-layer-best-practices.s11.claim.cost-saving-practices) |  |  | `建议` | §11.3、§11 |

## 条目

### <a id="agentcore-e-layer-best-practices.front.claim.audience-and-scope"></a>目标读者与范围
`建议` · 来源：front（从 Demo 到 10 万用户：AgentC…）
章节：[front](../topics/front.md)
<!-- unit: agentcore-e-layer-best-practices.front.claim.audience-and-scope render: verbatim -->
本材料讲 AgentCore 执行环境（Runtime / Code Interpreter / Browser）从 Demo 到 10 万用户的最佳实践与参考架构，面向将 OpenClaw 这类单机 Agent 迁移到 Amazon Bedrock AgentCore，并补齐单点登录、多渠道接入、访问控制、审计、状态持久化与 7×24 运行能力的客户。

### <a id="agentcore-e-layer-best-practices.front.claim.fact-and-price-sources"></a>素材依据与版本
`官方` · 来源：front（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28
值：`version`=`v2`、`published`=`2026-10-29`、`docs_read`=`2026-10-28`、`price_region`=`us-east-1` · 章节：[front](../topics/front.md)
<!-- unit: agentcore-e-layer-best-practices.front.claim.fact-and-price-sources render: verbatim -->
材料版本 v2（2026-10-29），作者为 AWS GenAI 解决方案架构师团队；事实以 AWS 英文文档为准，读取日期 2026-10-28；价格取 us-east-1，经 AWS Price List API 核实。

### <a id="agentcore-e-layer-best-practices.s1.claim.single-machine-assumptions"></a>单机 Agent 迁移到多用户平台的差距
`建议` · 来源：§1（从 Demo 到 10 万用户：AgentC…）
原表：[sec-1.tbl1](../tables/sec-1.tbl1.md) · 章节：[1 客户的问题：从 Demo 到上线需要补齐的 8 项能力](../topics/s1.md)
<!-- unit: agentcore-e-layer-best-practices.s1.claim.single-machine-assumptions render: verbatim -->
OpenClaw、Claude Code、各类桌面 Agent 都按"一个人、一台机器"设计，默认机器上只有一个用户、进程一直在跑、本地磁盘一直都在、凭证放在用户自己的 home 目录里；迁移到 AgentCore 这类多用户、按需启停的平台后，这些前提均不再成立。§1 表按维度列出单机默认做法、上平台后的问题、企业要求和对应章节，从 Demo 到上线需要补齐 8 项能力。

### <a id="agentcore-e-layer-best-practices.s1.claim.three-main-lines"></a>本材料三条主线
`建议` · 来源：§1（从 Demo 到 10 万用户：AgentC…）
章节：[1 客户的问题：从 Demo 到上线需要补齐的 8 项能力](../topics/s1.md)
<!-- unit: agentcore-e-layer-best-practices.s1.claim.three-main-lines render: verbatim -->
第 2 节先说明执行环境的底座，后续各节围绕三条主线展开：企业身份与权限（以经过认证、绑定到会话、遵循最小权限的身份替代"单一用户"，第 3–5 节）；状态外置（Runtime 只负责计算，需要保留的数据均存放于 Runtime 之外，第 6–7 节）；按用量付费（理解计费规则，按规则管理生命周期，避免空闲会话持续占用资源，第 7、11 节）。

### <a id="agentcore-e-layer-best-practices.s2.claim.shared-responsibility-patching"></a>Runtime 共享责任模型
`官方` · 来源：§2（从 Demo 到 10 万用户：AgentC…）
章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.shared-responsibility-patching render: verbatim -->
microVM、宿主机和虚拟化层的补丁由 AWS 运维，客户无需自建并维护执行不可信代码的沙箱集群；容器镜像内的依赖仍由客户负责更新，按共享责任模型划分。

### <a id="agentcore-e-layer-best-practices.s10.claim.reference-arch-principle"></a>OpenClaw 类 Agent 企业化改造原则
`建议` · 来源：§10（从 Demo 到 10 万用户：AgentC…）
被引用于：[时序一：用户登录后的第一条消息（冷启动）](behavior.md#agentcore-e-layer-best-practices.s10.claim.cold-start-sequence) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.reference-arch-principle render: verbatim -->
把前面各节合在一起就是图 15 的参考架构。改造的原则是 Agent 本体（OpenClaw）尽量不改，企业能力加在它外面：身份、会话路由、存储挂载、凭证注入这些事，都由 Agent 外面的组件来做。

### <a id="agentcore-e-layer-best-practices.s10.claim.multi-channel-access-layer"></a>客户接入层
`建议` · 来源：§10（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3.5、另见 §3.6 · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.multi-channel-access-layer render: verbatim -->
飞书、Slack 等 IM 渠道与 Web、API 先进入客户接入层，渠道身份映射为企业身份后按人确定 Session ID（会话 = uuid5(tenant:sub)）；Web 端流式输出走 WebSocket；定时任务由 EventBridge Scheduler 触发，经同一个后端入口，以对应用户的 Session ID 调用 Runtime。

### <a id="agentcore-e-layer-best-practices.s10.claim.enterprise-identity-session-mapping"></a>企业身份与 Session ID 映射
`建议` · 来源：§10（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3.3、验证方法：[上线前检查清单 · 身份](../checks/prelaunch-identity.md#agentcore-e-layer-best-practices.s12.check.prelaunch-identity) · 被引用于：[客户已有自建鉴权系统：Cognito 联邦，还是接入层换 OIDC token（推断）](../decisions/existing-auth-integration.md#agentcore-e-layer-best-practices.s10.decision.existing-auth-integration) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.enterprise-identity-session-mapping render: verbatim -->
登录接企业 IdP（如 Okta、Entra、自有 SSO）；接入层的 Web API Lambda 验 JWT，从已认证的身份确定 Session ID，并维护用户与会话的对应关系；用户登出时调用 StopRuntimeSession。

### <a id="agentcore-e-layer-best-practices.s10.claim.microvm-three-processes"></a>microVM 三进程拆分
`建议` · 来源：§10（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
值：`service_contract_endpoints`=`/ping`、`/invocations`、`/ws`、`service_contract_port`=`8080`、`storage_credential_process_user`=`root`、`openclaw_user`=`non-root` · 相关：另见：[空闲会话不被释放，产生额外成本（time_of_last_update 每次都设成当前时间）](../pitfalls/idle-session-not-released.md#agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released)、另见 §6.2 · 被引用于：[时序一：用户登录后的第一条消息（冷启动）](behavior.md#agentcore-e-layer-best-practices.s10.claim.cold-start-sequence) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.microvm-three-processes render: verbatim -->
(a) 服务契约适配进程实现 AgentCore 的服务契约（/ping、/invocations、/ws，端口 8080），把请求转给 OpenClaw，并正确上报忙或闲；(b) 存储与凭证进程以 root 运行，负责挂载用户的 access point、轮换凭证、恢复 SQLite、绑定 sub；(c) OpenClaw 本体以非 root 运行（NoNewPrivs）。开源参考实现里 (a) 和 (b) 是同一个 root 进程；这里把 (a) 拆出来单独成为一个进程，是为了让 OpenClaw 原有的接口不用改。Runtime 跑在 VPC、V2 平台版本上。

### <a id="agentcore-e-layer-best-practices.s10.claim.tools-per-user-sessions"></a>参考架构的工具层
`建议` · 来源：§10（从 Demo 到 10 万用户：AgentC…）
相关：另见 §8、另见：[系统默认 aws.browser.v1 还是自定义 Browser](../decisions/default-vs-custom-browser.md#agentcore-e-layer-best-practices.s9.decision.default-vs-custom-browser)、另见：[多个用户共用一个 Browser profile，等于冒用他人身份](../pitfalls/shared-browser-profile.md#agentcore-e-layer-best-practices.s9.pitfall.shared-browser-profile) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.tools-per-user-sessions render: verbatim -->
代码执行用自定义 Code Interpreter，网页操作用自定义 Browser；两者都按用户开会话，Browser 按用户加载 profile（并带企业策略和录制）。

### <a id="agentcore-e-layer-best-practices.s10.claim.persistence-layout"></a>参考架构持久化层
`建议` · 来源：§10（从 Demo 到 10 万用户：AgentC…）
值：`workspace_files`=`每用户 S3 Files access point`、`sqlite`=`本地盘并复制到 S3`、`conversation_history_and_user_mapping`=`DynamoDB`、`long_term_memory`=`AgentCore Memory`、`secrets`=`Secrets Manager + KMS` · 相关：验证方法：[上线前检查清单 · 状态](../checks/prelaunch-state.md#agentcore-e-layer-best-practices.s12.check.prelaunch-state) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.persistence-layout render: verbatim -->
工作区文件放在每用户的 S3 Files access point 上；SQLite 放在本地盘，复制到 S3（Litestream，副本放在挂载看不到的前缀）；对话历史和用户映射放在 DynamoDB；长期记忆放在 Memory；密钥放在 Secrets Manager，用 KMS 加密。这些都在客户账号内，microVM 全部丢失，也能恢复每一个用户的状态。

### <a id="agentcore-e-layer-best-practices.s10.claim.audit-sources"></a>参考架构审计与观测
`建议` · 来源：§10（从 Demo 到 10 万用户：AgentC…）
相关：另见 §5、使用：[录制和回放：自定义 Browser 记录 DOM、操作、日志、CDP 事件、网络请求并存到 S3](feature.md#agentcore-e-layer-best-practices.s9.claim.browser-session-recording)、验证方法：[上线前检查清单 · 审计](../checks/prelaunch-audit.md#agentcore-e-layer-best-practices.s12.check.prelaunch-audit) · 章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.audit-sources render: verbatim -->
审计依靠 CloudTrail、CloudWatch（Logs / 指标）、VPC Flow Logs、Browser 录制，再加上接入层记录的 sub ↔ Session ID 对应关系；观测还有 AgentCore Observability。

### <a id="agentcore-e-layer-best-practices.s10.claim.control-plane-outside-vm"></a>参考架构控制面
`建议` · 来源：§10（从 Demo 到 10 万用户：AgentC…）
章节：[10 参考架构：OpenClaw 类 Agent 的企业化改造](../topics/s10.md)
<!-- unit: agentcore-e-layer-best-practices.s10.claim.control-plane-outside-vm render: verbatim -->
控制面在 microVM 之外：开户（建 AP、写映射）、broker（验 token 签凭证）、停用 / 销户，以及 AgentCore Identity。

### <a id="agentcore-e-layer-best-practices.s11.claim.cost-saving-practices"></a>AgentCore 省钱做法
`建议` · 来源：§11.3、§11（从 Demo 到 10 万用户：AgentC…）
相关：另见：[空闲会话不被释放，产生额外成本（time_of_last_update 每次都设成当前时间）](../pitfalls/idle-session-not-released.md#agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released)、另见：[计费：microVM 按会话实际消耗的 CPU 和内存付费，四个阶段各自怎么计](price.md#agentcore-e-layer-best-practices.s11.claim.consumption-billing-phases) · 原表：[sec-11.3.tbl1](../tables/sec-11.3.tbl1.md) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.claim.cost-saving-practices render: verbatim -->
§11.3 的表按"做法 / 省在哪里"列出省钱做法：正确上报 /ping，不让空闲会话活到 8 小时（省空闲会话的内存费和被占用的会话配额）；用户登出时调用 StopRuntimeSession，Code Interpreter 和 Browser 用完马上停（省 Runtime 15 分钟空闲尾巴的内存费、工具会话占用的配额，以及后台进程可能产生的消耗）；确定性的工作用 InvokeAgentRuntimeCommand，不让 LLM 去做（省模型 token 和等模型的时间）；VPC 模式配 S3 gateway endpoint（省 NAT 网关处理镜像层流量的费用）。

## 相关原表

- [sec-1.tbl1](../tables/sec-1.tbl1.md)：客户的问题：从 Demo 到上线需要补齐的 8 项能力
- [sec-11.3.tbl1](../tables/sec-11.3.tbl1.md)：怎么写代码才能真正省钱
