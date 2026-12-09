---
title: "从 Demo 到 10 万用户：AgentCore 执行环境（Runtime / Code Interpreter / Browser）最佳实践与参考架构 · agent wiki"
type: index
src: agentcore-e-layer-best-practices
version: "版本 v2 · 2026-10-29"
as_of: "2026-10-28"
lang: zh
---

# 从 Demo 到 10 万用户：AgentCore 执行环境（Runtime / Code Interpreter / Browser）最佳实践与参考架构 · agent wiki

素材：从 Demo 到 10 万用户：AgentCore 执行环境（Runtime / Code Interpreter / Browser）最佳实践与参考架构（素材版本 版本 v2 · 2026-10-29，核对于 2026-10-28）。
本 wiki 只包含素材里写明的事实，每个条目都带依据（官方 / 实测 / 推断 / 建议）和来源锚点。一件事一页；按下面的导航只读需要的页面，不要整个目录加载。

## 使用前必读

1. **必须问人的决策**：遇到下列决策先停下来问人，附上选项和代价（全部决策见 [decisions.md](decisions.md)）。
   - `escalate: always`（必须问人）：
     - [多渠道共用一个 Runtime：入站认证统一选 SigV4 还是 JWT](decisions/multichannel-inbound-auth.md#agentcore-e-layer-best-practices.s3.decision.multichannel-inbound-auth)：各渠道必须访问同一个 Runtime 才能共享 microVM，而 IM 消息不携带用户 JWT，这个 Runtime 的入站认证统一选 SigV4 还是 JWT？
     - [客户已有自建鉴权系统：Cognito 联邦，还是接入层换 OIDC token（推断）](decisions/existing-auth-integration.md#agentcore-e-layer-best-practices.s10.decision.existing-auth-integration)：客户已经有自己的鉴权系统（企业自有的用户中心或内部 SSO）时，怎么接入企业身份？
   - `escalate: if_unclear`（用户意图不明确时问人）：
     - [用户直接调用执行环境，还是经 AgentCore Gateway 作为唯一入口](decisions/gateway-or-direct-invoke.md#agentcore-e-layer-best-practices.s0.decision.gateway-or-direct-invoke)：经企业 IdP 认证后的用户，直接调用执行环境，还是把 AgentCore Gateway 作为调用 Runtime 的唯一入口？
     - [状态外置：先用托管方案，有自有 S3 / 按用户隔离要求再自建](decisions/state-managed-or-self-built.md#agentcore-e-layer-best-practices.s0.decision.state-managed-or-self-built)：Runtime 没有状态，Agent 的状态放到 Runtime 外面时，用托管方案还是自建方案？
     - [idleRuntimeSessionTimeout 设多长：交互式 Agent 保持默认](decisions/idle-timeout-length.md#agentcore-e-layer-best-practices.s2.decision.idle-timeout-length)：idleRuntimeSessionTimeout 保持默认，还是调短或调长？
     - [7×24 的四种场景分别怎么做](decisions/always-on-by-scenario.md#agentcore-e-layer-best-practices.s2.decision.always-on-by-scenario)：交互式对话、超过 8 小时的长任务、无人值守的定时任务、单个实例需连续运行数天，分别怎么实现 7×24？
     - [计算类型选 microVM（默认）还是 Instances](decisions/microvm-or-instances.md#agentcore-e-layer-best-practices.s2.decision.microvm-or-instances)：Runtime 会话用 microVM（默认）计算类型还是 Instances 计算类型？
     - [Runtime 入站认证：IAM SigV4 还是 JWT](decisions/inbound-auth.md#agentcore-e-layer-best-practices.s3.decision.inbound-auth)：Runtime 的入站认证用 IAM SigV4 还是 JWT Bearer Token？
     - [Web 端流式连接：WebSocket 的三种接法](decisions/web-websocket-auth.md#agentcore-e-layer-best-practices.s3.decision.web-websocket-auth)：浏览器无法在 WebSocket 握手里设置 Authorization header，Web 端流式连接选哪种接法？
     - [什么时候在 Runtime 前面加 Gateway](decisions/when-to-add-gateway.md#agentcore-e-layer-best-practices.s3.decision.when-to-add-gateway)：是否需要在 Runtime 前面加 AgentCore Gateway？
     - [有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement)：Agent 的各类状态（会话内临时状态、对话、记忆、工作区文件、SQLite、浏览器登录态）分别放在哪里？
     - [Runtime 存储选项一览：Session storage、capacity provider volume、S3…](decisions/runtime-storage-options.md#agentcore-e-layer-best-practices.s6.decision.runtime-storage-options)：Runtime 上的存储用托管的 Session storage / capacity provider volume，还是自带的 S3 Files / EFS？
     - [Code Interpreter 网络模式：Sandbox、VPC 还是 Public](decisions/ci-network-mode.md#agentcore-e-layer-best-practices.s8.decision.ci-network-mode)：Code Interpreter 的网络模式选 Sandbox、Public 还是 VPC？
     - [Code Interpreter 文件系统按用户隔离：会话级挂载只是编排层面的隔离](decisions/ci-filesystem-isolation.md#agentcore-e-layer-best-practices.s8.decision.ci-filesystem-isolation)：Code Interpreter 怎样给不同用户挂不同的目录，并做到严格隔离？
     - [进入 Runtime：接入层直接调用（主路径）还是经过 Gateway（可选）](decisions/gateway-optional.md#agentcore-e-layer-best-practices.s10.decision.gateway-optional)：进入 Runtime 的路径二选一：由接入层直接调用，还是经过 Gateway？
     - [Runtime 平台版本 V1 还是 V2（成本视角）](decisions/runtime-v1-vs-v2-cost.md#agentcore-e-layer-best-practices.s11.decision.runtime-v1-vs-v2-cost)：Runtime 用 V1 还是 V2 平台版本，成本上怎么取舍？
     - [持续高负载的长任务：按量 microVM 还是 Runtime Instances + Savings Plans](decisions/consumption-vs-instances.md#agentcore-e-layer-best-practices.s11.decision.consumption-vs-instances)：持续高负载、要跑好几天的任务，继续用按量计费的 microVM，还是改用 Runtime Instances？
2. 标有 `易变：使用前复核`、`preview` 或 `development` 的条目（本 wiki 96 条），使用前先按 [sources.md](sources.md) 的复核指引核对上游文档。
3. 标有 `演示数据` 的数字是素材里的示例，不能当作基准值。
4. 标有 `推断` 的条目是素材作者的推断；标有 `社区示例（非官方）` 的条目只有社区来源支撑。

## 导航：什么问题读哪里

| 你要做什么 | 读这里 |
|---|---|
| 按任务实现（6 个任务，一个任务一页） | [tasks.md](tasks.md) |
| 排查报错或异常现象（60 个坑，按严重度） | [pitfalls.md](pitfalls.md) |
| 做选型，或遇到需要人拍板的决定（22 个决策） | [decisions.md](decisions.md) |
| 查环境变量、权限、配额、价格等具体值（156 条事实，按类别） | [reference.md](reference.md)：[iam_action](reference/iam_action.md)、[iam_policy](reference/iam_policy.md)、[api](reference/api.md)、[sdk](reference/sdk.md)、[config](reference/config.md)、[quota](reference/quota.md)、[limit](reference/limit.md)、[price](reference/price.md)、[log_group](reference/log_group.md)、[metric](reference/metric.md)、[header](reference/header.md)、[region](reference/region.md)、[feature](reference/feature.md)、[behavior](reference/behavior.md)、[other](reference/other.md) |
| 看素材原表（无损保留，28 张） | [tables.md](tables.md) |
| 验收：确认做对了、要交回哪些证据（24 项检查） | [checks.md](checks.md) |
| 术语含义、容易混淆的概念（18 个概念） | [concepts.md](concepts.md) |
| 成本或容量估算（3 个算例，附可运行的计算器） | [estimates.md](estimates.md) |
| 参考代码（8 个文件） | [code/README.md](code/README.md) |
| 素材版本、上游文档和复核方法 | [sources.md](sources.md) |
| 按素材章节浏览（14 章） | [topics.md](topics.md) |
| 素材版本记录 | [log.md](log.md) |

**按章节**

- [front](topics/front.md)（6）
- [0 一页结论](topics/s0.md)（16）
- [1 客户的问题：从 Demo 到上线需要补齐的 8 项能力](topics/s1.md)（9）
- [2 底座：用户会话与 microVM 一对一](topics/s2.md)（43）
- [3 企业特征一：单点登录、多渠道接入与用户身份](topics/s3.md)（47）
- [4 企业特征二：访问控制与最小权限](topics/s4.md)（29）
- [5 企业特征三：审计](topics/s5.md)（9）
- [6 有状态的 Agent 和无状态的 Runtime](topics/s6.md)（36）
- [7 生命周期管理的常见问题](topics/s7.md)（14）
- [8 Code Interpreter 企业化](topics/s8.md)（13）
- [9 Browser 企业化](topics/s9.md)（26）
- [10 参考架构：OpenClaw 类 Agent 的企业化改造](topics/s10.md)（18）
- [11 计费：按实际消耗付费](topics/s11.md)（15）
- [12 上线前检查清单](topics/s12.md)（8）

**任务索引**

- [V2 代码结构：启动阶段建客户端并预热，每请求不同的值放进 handler](tasks/v2-startup-vs-handler-code.md)
- [配置 JWT 授权器，只允许指定的 Gateway 调用](tasks/jwt-authorizer-gateway-only.md)
- [自建方案：每用户一个 S3 Files access point](tasks/per-user-s3files-access-point.md)
- [V2 冷启动：将冷启动所需文件保留在快照中（page pin）](tasks/v2-page-pin.md)
- [用 Router Lambda 异步自调用，把"收消息"和"处理消息"拆开](tasks/async-self-invoke.md)
- [Code Interpreter 调用链路：开会话 → 执行 → 访问数据 → 返回结果 → 停会话 → 审计](tasks/code-interpreter-session-flow.md)

## 完成定义

完成实现或排障后，交回下面这些证据：
1. [checks.md](checks.md) 中与本次改动相关的每项检查：执行了什么、实际结果，与「预期」对照；检查要求的「证据」一并附上。
2. 涉及 [decisions.md](decisions.md) 中 `escalate` 决策的：问了谁、选了哪个选项、理由。
3. 用到 `易变：使用前复核` 条目的：复核了哪个上游文档、复核日期。

## 接入方式

本目录是纯 Markdown，可以直接读文件，也可以用 Obsidian 打开浏览。要让 agent 在相关工作中用到它，把下面这段贴进项目的 AGENTS.md 或 CLAUDE.md，并把 `<wiki 路径>` 换成本目录的实际路径：

```markdown
## 从 Demo 到 10 万用户：AgentCore 执行环境（Runtime / Code Interpreter / Browser）最佳实践与参考架构 知识库
做与这个主题相关的实现、排障、选型或验收时，先读 `<wiki 路径>/index.md`：遵守其中的"使用前必读"，再按导航只读需要的页面，不要整个目录加载。
```
