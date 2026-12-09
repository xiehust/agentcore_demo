---
title: "决策：哪些要问人"
type: hub
---

# 决策：哪些要问人

素材中的全部决策，一个决策一页，按 `escalate` 分组：`always` 必须停下来问人；`if_unclear` 在用户意图不明确时问人；`never` 可按推荐做法自行决定。问人时附上选项和代价。

## 必须问人

- [多渠道共用一个 Runtime：入站认证统一选 SigV4 还是 JWT](decisions/multichannel-inbound-auth.md#agentcore-e-layer-best-practices.s3.decision.multichannel-inbound-auth)：各渠道必须访问同一个 Runtime 才能共享 microVM，而 IM 消息不携带用户 JWT，这个 Runtime 的入站认证统一选 SigV4 还是 JWT？
- [客户已有自建鉴权系统：Cognito 联邦，还是接入层换 OIDC token（推断）](decisions/existing-auth-integration.md#agentcore-e-layer-best-practices.s10.decision.existing-auth-integration)：客户已经有自己的鉴权系统（企业自有的用户中心或内部 SSO）时，怎么接入企业身份？

## 意图不明确时问人

- [用户直接调用执行环境，还是经 AgentCore Gateway 作为唯一入口](decisions/gateway-or-direct-invoke.md#agentcore-e-layer-best-practices.s0.decision.gateway-or-direct-invoke)：经企业 IdP 认证后的用户，直接调用执行环境，还是把 AgentCore Gateway 作为调用 Runtime 的唯一入口？
- [状态外置：先用托管方案，有自有 S3 / 按用户隔离要求再自建](decisions/state-managed-or-self-built.md#agentcore-e-layer-best-practices.s0.decision.state-managed-or-self-built)：Runtime 没有状态，Agent 的状态放到 Runtime 外面时，用托管方案还是自建方案？
- [idleRuntimeSessionTimeout 设多长：交互式 Agent 保持默认](decisions/idle-timeout-length.md#agentcore-e-layer-best-practices.s2.decision.idle-timeout-length)：idleRuntimeSessionTimeout 保持默认，还是调短或调长？
- [7×24 的四种场景分别怎么做](decisions/always-on-by-scenario.md#agentcore-e-layer-best-practices.s2.decision.always-on-by-scenario)：交互式对话、超过 8 小时的长任务、无人值守的定时任务、单个实例需连续运行数天，分别怎么实现 7×24？
- [计算类型选 microVM（默认）还是 Instances](decisions/microvm-or-instances.md#agentcore-e-layer-best-practices.s2.decision.microvm-or-instances)：Runtime 会话用 microVM（默认）计算类型还是 Instances 计算类型？
- [Runtime 入站认证：IAM SigV4 还是 JWT](decisions/inbound-auth.md#agentcore-e-layer-best-practices.s3.decision.inbound-auth)：Runtime 的入站认证用 IAM SigV4 还是 JWT Bearer Token？
- [Web 端流式连接：WebSocket 的三种接法](decisions/web-websocket-auth.md#agentcore-e-layer-best-practices.s3.decision.web-websocket-auth)：浏览器无法在 WebSocket 握手里设置 Authorization header，Web 端流式连接选哪种接法？
- [什么时候在 Runtime 前面加 Gateway](decisions/when-to-add-gateway.md#agentcore-e-layer-best-practices.s3.decision.when-to-add-gateway)：是否需要在 Runtime 前面加 AgentCore Gateway？
- [有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement)：Agent 的各类状态（会话内临时状态、对话、记忆、工作区文件、SQLite、浏览器登录态）分别放在哪里？
- [Runtime 存储选项一览：Session storage、capacity provider volume、S3 Files、EFS](decisions/runtime-storage-options.md#agentcore-e-layer-best-practices.s6.decision.runtime-storage-options)：Runtime 上的存储用托管的 Session storage / capacity provider volume，还是自带的 S3 Files / EFS？
- [Code Interpreter 网络模式：Sandbox、VPC 还是 Public](decisions/ci-network-mode.md#agentcore-e-layer-best-practices.s8.decision.ci-network-mode)：Code Interpreter 的网络模式选 Sandbox、Public 还是 VPC？
- [Code Interpreter 文件系统按用户隔离：会话级挂载只是编排层面的隔离](decisions/ci-filesystem-isolation.md#agentcore-e-layer-best-practices.s8.decision.ci-filesystem-isolation)：Code Interpreter 怎样给不同用户挂不同的目录，并做到严格隔离？
- [进入 Runtime：接入层直接调用（主路径）还是经过 Gateway（可选）](decisions/gateway-optional.md#agentcore-e-layer-best-practices.s10.decision.gateway-optional)：进入 Runtime 的路径二选一：由接入层直接调用，还是经过 Gateway？
- [Runtime 平台版本 V1 还是 V2（成本视角）](decisions/runtime-v1-vs-v2-cost.md#agentcore-e-layer-best-practices.s11.decision.runtime-v1-vs-v2-cost)：Runtime 用 V1 还是 V2 平台版本，成本上怎么取舍？
- [持续高负载的长任务：按量 microVM 还是 Runtime Instances + Savings Plans](decisions/consumption-vs-instances.md#agentcore-e-layer-best-practices.s11.decision.consumption-vs-instances)：持续高负载、要跑好几天的任务，继续用按量计费的 microVM，还是改用 Runtime Instances？

## 可自行决定

- [Code Interpreter 和 Browser 用自定义资源，不用系统默认资源](decisions/ci-browser-custom-resources.md#agentcore-e-layer-best-practices.s0.decision.ci-browser-custom-resources)：Code Interpreter 和 Browser 用系统默认资源还是自定义资源？
- [Agent 取第三方凭证：Authorization Code Grant 还是 Client Credentials Grant](decisions/oauth-grant-type.md#agentcore-e-layer-best-practices.s4.decision.oauth-grant-type)：Agent 访问第三方服务时用哪种 OAuth 授权方式？
- [Code Interpreter 用系统默认资源还是自定义资源](decisions/ci-system-vs-custom.md#agentcore-e-layer-best-practices.s8.decision.ci-system-vs-custom)：Code Interpreter 用系统默认资源还是自定义资源？
- [系统默认 aws.browser.v1 还是自定义 Browser](decisions/default-vs-custom-browser.md#agentcore-e-layer-best-practices.s9.decision.default-vs-custom-browser)：用系统默认的 aws.browser.v1，还是创建自定义 Browser？
- [Chromium 企业策略：managed 还是 recommended](decisions/managed-vs-recommended-policy.md#agentcore-e-layer-best-practices.s9.decision.managed-vs-recommended-policy)：Browser 的 Chromium 企业策略用 managed 还是 recommended？
