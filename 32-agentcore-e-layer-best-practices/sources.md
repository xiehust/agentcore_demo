---
title: "来源与复核"
type: sources
---

# 来源与复核

## 素材

- 标题：从 Demo 到 10 万用户：AgentCore 执行环境（Runtime / Code Interpreter / Browser）最佳实践与参考架构
- 副标题：面向将 OpenClaw 这类单机 Agent 迁移到 Amazon Bedrock AgentCore，并补齐单点登录、多渠道接入、访问控制、审计、状态持久化与 7×24 运行能力的客户。
- 版本：版本 v2 · 2026-10-29
- 核对日期：2026-10-28
- 事实依据：事实以 AWS 英文文档为准（读取日期 2026-10-28）
- 作者团队：AWS GenAI 解决方案架构师团队
- Region 范围：us-east-1
- 文件：agentcore-e-layer-best-practices.html
- sha256：89f4a8d708fa

## 使用前复核

下列条目标为易变（有失效条件，或 volatility 为 high / medium），或处于 preview / development。使用前按「复核上游」打开文档核对；没有上游链接的，按素材的事实依据复核。

| 条目 | 标记 | 核对日期 | 复核上游 |
|---|---|---|---|
| [〔Preview〕](concepts/label-preview.md#agentcore-e-layer-best-practices.front.concept.label-preview) | `preview` | 2026-10-28 | - |
| [状态外置：先用托管方案，有自有 S3 / 按用户隔离要求再自建](decisions/state-managed-or-self-built.md#agentcore-e-layer-best-practices.s0.decision.state-managed-or-self-built) | `preview` `易变：使用前复核` | 2026-10-28 | - |
| [按实际消耗计费是 AgentCore 和常驻 EC2 最大的成本差异](reference/price.md#agentcore-e-layer-best-practices.s0.claim.pay-per-use-vs-ec2) | `易变：使用前复核` | 2026-10-28 | - |
| [Session ID 至少 33 个字符](reference/limit.md#agentcore-e-layer-best-practices.s2.claim.session-id-min-length) | `易变：使用前复核` | 2026-10-28 | - |
| [生命周期参数都在 lifecycleConfiguration 里设置，到期终止最长 15 秒](reference/config.md#agentcore-e-layer-best-practices.s2.claim.lifecycle-configuration) | `易变：使用前复核` | 2026-10-28 | - |
| [idleRuntimeSessionTimeout：microVM 60–28800 秒，In…](reference/config.md#agentcore-e-layer-best-practices.s2.claim.idle-runtime-session-timeout) | `易变：使用前复核` | 2026-10-28 | - |
| [idleRuntimeSessionTimeout 设多长：交互式 Agent 保持默认](decisions/idle-timeout-length.md#agentcore-e-layer-best-practices.s2.decision.idle-timeout-length) | `易变：使用前复核` | 2026-10-28 | - |
| [maxLifetime：microVM 最长 28800 秒（8 h），Instances 最…](reference/config.md#agentcore-e-layer-best-practices.s2.claim.max-lifetime) | `易变：使用前复核` | 2026-10-28 | - |
| [计算类型选 microVM（默认）还是 Instances](decisions/microvm-or-instances.md#agentcore-e-layer-best-practices.s2.decision.microvm-or-instances) | `易变：使用前复核` | 2026-10-28 | - |
| [托管持久化存储：microVM 用 Session storage〔Preview〕，Inst…](reference/feature.md#agentcore-e-layer-best-practices.s2.claim.managed-persistent-storage-by-type) | `preview` `易变：使用前复核` | 2026-10-28 | - |
| [microVM 单会话资源上限 2 vCPU / 8 GB](reference/limit.md#agentcore-e-layer-best-practices.s2.claim.microvm-session-resource-limit) | `易变：使用前复核` | 2026-10-28 | - |
| [Instances 计算类型不支持自带 S3 Files / EFS，会报 Validatio…](reference/limit.md#agentcore-e-layer-best-practices.s2.claim.instances-no-byo-filesystem) | `易变：使用前复核` | 2026-10-28 | - |
| [平台版本 V2（platformVersion）](concepts/platform-version-v2-snapshot.md#agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot) | `易变：使用前复核` | 2026-10-28 | - |
| [V2 在第一次健康的 /ping 时打快照，120 秒内必须报告健康](reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.v2-snapshot-timing) | `易变：使用前复核` | 2026-10-28 | - |
| [V2 快照恢复后加密库随机数状态不会重新播种](reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.v2-crypto-rng-not-reseeded) | `易变：使用前复核` | 2026-10-28 | - |
| [V2 目前只在 5 个 Region 可用](reference/region.md#agentcore-e-layer-best-practices.s2.claim.v2-regions) | `易变：使用前复核` | 2026-10-28 | - |
| [V2 环境变量总大小上限 1.5 KB（代码部署）/ 2.5 KB（容器），小于 V1 的 4…](reference/limit.md#agentcore-e-layer-best-practices.s2.claim.v2-env-var-size-limit) | `易变：使用前复核` | 2026-10-28 | - |
| [V2 每个被 endpoint 引用的版本各有一个快照，不再引用的最长 8 小时后删除](reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.v2-snapshot-per-version) | `易变：使用前复核` | 2026-10-28 | - |
| [每账号活跃会话数：us-east-1 / us-west-2 为 5,000，其他 Regio…](reference/quota.md#agentcore-e-layer-best-practices.s2.claim.quota-active-sessions) | `易变：使用前复核` | 2026-10-28 | - |
| [新会话创建 25 TPS、数据面 API 1,000 TPS（每账号，可提升）](reference/quota.md#agentcore-e-layer-best-practices.s2.claim.quota-session-rate-and-tps) | `易变：使用前复核` | 2026-10-28 | - |
| [同步请求超时 15 分钟，不可提升；更长的任务走异步，最长 8 小时](reference/limit.md#agentcore-e-layer-best-practices.s2.claim.limit-sync-request-timeout) | `易变：使用前复核` | 2026-10-28 | - |
| [流式连接 60 分钟、payload 100 MB、容器镜像 2 GB，均不可提升](reference/limit.md#agentcore-e-layer-best-practices.s2.claim.limits-stream-payload-image) | `易变：使用前复核` | 2026-10-28 | - |
| [一个 Runtime 同一时间只能用一种入站认证](reference/limit.md#agentcore-e-layer-best-practices.s3.claim.one-inbound-auth-per-runtime) | `易变：使用前复核` | 2026-10-28 | - |
| [Session ID 至少 33 个字符](reference/limit.md#agentcore-e-layer-best-practices.s3.claim.session-id-min-length) | `易变：使用前复核` | 2026-10-28 | - |
| [用户登出或离开时调用 StopRuntimeSession，不等 15 分钟空闲超时](reference/api.md#agentcore-e-layer-best-practices.s3.claim.stop-runtime-session) | `易变：使用前复核` | 2026-10-28 | - |
| [Runtime 原生支持 WebSocket：容器 8080 端口 /ws，握手支持三种认证](reference/feature.md#agentcore-e-layer-best-practices.s3.claim.runtime-websocket) | `易变：使用前复核` | 2026-10-28 | - |
| [自定义 header：每个 Runtime 最多 20 个，每个值最大 4 KB（reques…](reference/quota.md#agentcore-e-layer-best-practices.s3.claim.header-allowlist-limits) | `易变：使用前复核` | 2026-10-28 | - |
| [x-amzn- 开头的 header 不能用，Custom- 前缀除外](reference/header.md#agentcore-e-layer-best-practices.s3.claim.header-prefix-rules) | `易变：使用前复核` | 2026-10-28 | - |
| [SDK 的 context.request_headers 只含 Authorization…](reference/sdk.md#agentcore-e-layer-best-practices.s3.claim.sdk-request-headers) | `易变：使用前复核` | 2026-10-28 | - |
| [生产环境用 CLI 自动生成的执行角色，Agent 能调用没打算开放的模型](pitfalls/cli-generated-role.md#agentcore-e-layer-best-practices.s4.pitfall.cli-generated-role) | `易变：使用前复核` | 2026-10-28 | - |
| [没开 MMDSv2 的 Runtime 调用返回 ValidationException](pitfalls/mmdsv2-not-enabled.md#agentcore-e-layer-best-practices.s4.pitfall.mmdsv2-not-enabled) | `易变：使用前复核` | 2026-10-28 | - |
| [命令执行接口在 Agent 的同一个容器里执行，能访问全部文件系统和凭证](reference/api.md#agentcore-e-layer-best-practices.s4.claim.command-interfaces) | `易变：使用前复核` | 2026-10-28 | - |
| [命令超时 1–3600 秒，默认 300 秒](reference/limit.md#agentcore-e-layer-best-practices.s4.claim.command-timeout) | `易变：使用前复核` | 2026-10-28 | - |
| [CloudTrail 记录 InvokeAgentRuntime 系列调用和控制面操作](reference/api.md#agentcore-e-layer-best-practices.s5.claim.cloudtrail-invoke-apis) | `易变：使用前复核` | 2026-10-28 | - |
| [自定义 Browser 的会话录制：存到你的 S3，按 Browser session ID…](reference/feature.md#agentcore-e-layer-best-practices.s5.claim.browser-session-recording) | `易变：使用前复核` | 2026-10-28 | - |
| [有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement) | `preview` | 2026-10-28 | - |
| [Runtime 存储选项一览：Session storage、capacity provide…](decisions/runtime-storage-options.md#agentcore-e-layer-best-practices.s6.decision.runtime-storage-options) | `易变：使用前复核` | 2026-10-28 | - |
| [Session storage 容量：每会话 1 GB，元数据约 50 MB](reference/limit.md#agentcore-e-layer-best-practices.s6.claim.session-storage-capacity) | `preview` `易变：使用前复核` | 2026-10-28 | - |
| [Session storage 什么时候被清空：14 天不调用、Runtime 版本更新、删除…](reference/behavior.md#agentcore-e-layer-best-practices.s6.claim.session-storage-reset) | `preview` `易变：使用前复核` | 2026-10-28 | - |
| [Session storage 不支持的操作和权限语义](reference/limit.md#agentcore-e-layer-best-practices.s6.claim.session-storage-posix-limits) | `preview` `易变：使用前复核` | 2026-10-28 | - |
| [显式停止后，等 StopRuntimeSession 返回再恢复会话](reference/api.md#agentcore-e-layer-best-practices.s6.claim.session-storage-stop-before-resume) | `preview` `易变：使用前复核` | 2026-10-28 | - |
| [VPC 模式下 Session storage 要能访问 S3，自定义 gateway end…](reference/config.md#agentcore-e-layer-best-practices.s6.claim.session-storage-vpc-s3-access) | `preview` `易变：使用前复核` | 2026-10-28 | - |
| [一个 Runtime 最多 5 个文件系统配置，挂载路径是 /mnt/ 下的一级目录](reference/quota.md#agentcore-e-layer-best-practices.s6.claim.byo-fs-config-limits) | `易变：使用前复核` | 2026-10-28 | - |
| [每个挂载点超时 30 秒，任一挂载失败整次调用返回 HTTP 424](reference/behavior.md#agentcore-e-layer-best-practices.s6.claim.mount-timeout-http-424) | `易变：使用前复核` | 2026-10-28 | - |
| [没有一个托管选项能同时满足"数据在自己的 S3、按用户隔离、跨会话长期保留"](reference/feature.md#agentcore-e-layer-best-practices.s6.claim.no-managed-option-meets-three) | `易变：使用前复核` | 2026-10-28 | - |
| [自建方案：每用户一个 S3 Files access point](tasks/per-user-s3files-access-point.md#agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point) | `易变：使用前复核` | 2026-10-28 | [R4](https://github.com/dashjim/agentcore-s3files-per-user-isolation) |
| [每用户 AP 参考实现：端到端测试 33/33 通过](checks/per-user-ap-e2e-tests.md#agentcore-e-layer-best-practices.s6.check.per-user-ap-e2e-tests) | `易变：使用前复核` | 2026-10-21 | [R4](https://github.com/dashjim/agentcore-s3files-per-user-isolation) |
| [root 攻击测试：拿到 root 也只能看到自己的数据](checks/root-attack-test.md#agentcore-e-layer-best-practices.s6.check.root-attack-test) | `易变：使用前复核` | 2026-10-21 | [R4](https://github.com/dashjim/agentcore-s3files-per-user-isolation) |
| [凭证轮换 soak 测试：挂载一直可写](checks/credential-rotation-soak.md#agentcore-e-layer-best-practices.s6.check.credential-rotation-soak) | `易变：使用前复核` | 2026-10-21 | [R4](https://github.com/dashjim/agentcore-s3files-per-user-isolation) |
| [每用户 AP 的冷启动耗时：broker 中位数 218 ms，mount 中位数 0.94 s](reference/metric.md#agentcore-e-layer-best-practices.s6.claim.per-user-ap-cold-start-latency) | `易变：使用前复核` | 2026-10-21 | [R4](https://github.com/dashjim/agentcore-s3files-per-user-isolation) |
| [每个 S3 Files 文件系统最多 25,000 个 access point，用户更多时分…](reference/quota.md#agentcore-e-layer-best-practices.s6.claim.s3files-access-point-quota) | `易变：使用前复核` | 2026-10-28 | - |
| [V2 快照恢复后首次挂载慢（冷读文件）](pitfalls/v2-first-mount-slow.md#agentcore-e-layer-best-practices.s6.pitfall.v2-first-mount-slow) | `易变：使用前复核` | 2026-10-28 | [R4](https://github.com/dashjim/agentcore-s3files-per-user-isolation) |
| [写完马上用预签名 URL 下载，返回 403 或 404](pitfalls/presigned-url-after-write.md#agentcore-e-layer-best-practices.s6.pitfall.presigned-url-after-write) | `易变：使用前复核` | 2026-10-28 | [R4](https://github.com/dashjim/agentcore-s3files-per-user-isolation) |
| [V2 冷启动：将冷启动所需文件保留在快照中（page pin）](tasks/v2-page-pin.md#agentcore-e-layer-best-practices.s6.recipe.v2-page-pin) | `易变：使用前复核` | 2026-10-28 | - |
| [V2 只看 /ping 的 HTTP 200，返回 503 挡不住快照](reference/behavior.md#agentcore-e-layer-best-practices.s6.claim.v2-ready-http-200-only) | `易变：使用前复核` | 2026-10-28 | - |
| [page pin 实测效果：首次挂载冷读量和耗时大幅下降](reference/metric.md#agentcore-e-layer-best-practices.s6.claim.page-pin-measured-effect) | `易变：使用前复核` | 2026-10-28 | - |
| [page pin 的局限：保不住目录项和 inode，仍有 1.7–3.4 s IO wait](reference/limit.md#agentcore-e-layer-best-practices.s6.claim.page-pin-limits) | `易变：使用前复核` | 2026-10-28 | - |
| [空闲会话不被释放，产生额外成本（time_of_last_update 每次都设成当前时间）](pitfalls/idle-session-not-released.md#agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released) | `易变：使用前复核` | 2026-10-28 | - |
| [长任务被中断（一）：阻塞调用卡住 /ping，会话被当成空闲回收](pitfalls/idle-timeout-blocking-ping.md#agentcore-e-layer-best-practices.s7.pitfall.idle-timeout-blocking-ping) | `易变：使用前复核` | 2026-10-28 | - |
| [长任务被中断（二）：单次同步请求最长 15 分钟，不可调整](pitfalls/sync-request-15min-limit.md#agentcore-e-layer-best-practices.s7.pitfall.sync-request-15min-limit) | `易变：使用前复核` | 2026-10-28 | - |
| [发版后部分用户还在用旧代码](pitfalls/stale-code-after-deploy.md#agentcore-e-layer-best-practices.s7.pitfall.stale-code-after-deploy) | `易变：使用前复核` | 2026-10-28 | [R4](https://github.com/dashjim/agentcore-s3files-per-user-isolation) |
| [客户端收到 424，看不到具体原因](pitfalls/opaque-424.md#agentcore-e-layer-best-practices.s7.pitfall.opaque-424) | `易变：使用前复核` | 2026-10-28 | [R4](https://github.com/dashjim/agentcore-s3files-per-user-isolation) |
| [镜像层数超过 53 层且 USER 用用户名，启动报 424](pitfalls/image-layers-user-name-424.md#agentcore-e-layer-best-practices.s7.pitfall.image-layers-user-name-424) | `易变：使用前复核` | 2026-10-28 | [R4](https://github.com/dashjim/agentcore-s3files-per-user-isolation) |
| [V2 创建失败，报健康检查错误（120 秒内没有报告健康）](pitfalls/v2-create-health-check.md#agentcore-e-layer-best-practices.s7.pitfall.v2-create-health-check) | `易变：使用前复核` | 2026-10-28 | [R4](https://github.com/dashjim/agentcore-s3files-per-user-isolation) |
| [Code Interpreter 调用链路：开会话 → 执行 → 访问数据 → 返回结果 →…](tasks/code-interpreter-session-flow.md#agentcore-e-layer-best-practices.s8.recipe.code-interpreter-session-flow) | `易变：使用前复核` | 2026-10-28 | - |
| [Code Interpreter 数据大小：直接上传最大 100 MB，经 S3 最大 5 GB](reference/limit.md#agentcore-e-layer-best-practices.s8.claim.ci-data-size-limits) | `易变：使用前复核` | 2026-10-28 | - |
| [Code Interpreter 会话用完不停，会一直占着配额直到超时](pitfalls/ci-session-not-stopped.md#agentcore-e-layer-best-practices.s8.pitfall.ci-session-not-stopped) | `易变：使用前复核` | 2026-10-28 | - |
| [Code Interpreter 会话超时：默认 900 秒，最长 8 小时](reference/limit.md#agentcore-e-layer-best-practices.s8.claim.ci-session-timeout) | `易变：使用前复核` | 2026-10-28 | - |
| [Code Interpreter 数据保留：会话终止后清理，会话数据 TTL 30 天](reference/behavior.md#agentcore-e-layer-best-practices.s8.claim.ci-data-retention) | `易变：使用前复核` | 2026-10-28 | - |
| [Code Interpreter 配额：并发会话 1,000、配置 1,000、单会话 2 v…](reference/quota.md#agentcore-e-layer-best-practices.s8.claim.ci-quotas) | `易变：使用前复核` | 2026-10-28 | - |
| [Code Interpreter 没有托管的 Session storage，只能挂自带的 S…](reference/feature.md#agentcore-e-layer-best-practices.s6.claim.ci-no-session-storage) | `易变：使用前复核` | 2026-10-28 | - |
| [CDP 处理不了的场景用 InvokeBrowser 在操作系统层面操作](reference/api.md#agentcore-e-layer-best-practices.s9.claim.invoke-browser-os-actions) | `易变：使用前复核` | 2026-10-28 | - |
| [用户接管控制期间，自动化流被禁用](reference/api.md#agentcore-e-layer-best-practices.s9.claim.take-control-disables-automation) | `易变：使用前复核` | 2026-10-28 | - |
| [Browser 会话超时默认 15 分钟、最长 8 小时；单会话 1 vCPU / 4 GB](reference/limit.md#agentcore-e-layer-best-practices.s9.claim.browser-session-limits) | `易变：使用前复核` | 2026-10-28 | - |
| [Browser 并发会话配额：每资源 500、每账号 1,000（可提升）](reference/quota.md#agentcore-e-layer-best-practices.s9.claim.browser-concurrency-quotas) | `易变：使用前复核` | 2026-10-28 | - |
| [企业策略文件最多 10 个、每个最大 5 MB，S3 桶须与 Browser 同 Region](reference/limit.md#agentcore-e-layer-best-practices.s9.claim.policy-file-limits) | `易变：使用前复核` | 2026-10-28 | - |
| [Browser 企业化能力一览：企业策略、代理、根 CA、Web Bot Auth、扩展](reference/feature.md#agentcore-e-layer-best-practices.s9.claim.browser-enterprise-capabilities) | `易变：使用前复核` | 2026-10-28 | - |
| [Web Bot Auth（Preview）：用私钥给每个 HTTP 请求签名以减少验证码](reference/feature.md#agentcore-e-layer-best-practices.s9.claim.web-bot-auth) | `preview` `易变：使用前复核` | 2026-10-28 | - |
| [StartBrowserSession 和 SaveBrowserSessionProfile…](reference/iam_action.md#agentcore-e-layer-best-practices.s9.claim.profile-iam-authz) | `易变：使用前复核` | 2026-10-28 | - |
| [可以按 profile ID 或 tag 把 profile 访问限定到具体用户（推断）](reference/iam_policy.md#agentcore-e-layer-best-practices.s9.claim.profile-scope-by-id-or-tag) | `易变：使用前复核` | 2026-10-28 | - |
| [profile 存在 S3，按 S3 Standard 计费；cookie 按网站设定的有效期…](reference/price.md#agentcore-e-layer-best-practices.s9.claim.profile-storage-billing) | `易变：使用前复核` | 2026-10-28 | - |
| [录制和回放：自定义 Browser 记录 DOM、操作、日志、CDP 事件、网络请求并存到 S3](reference/feature.md#agentcore-e-layer-best-practices.s9.claim.browser-session-recording) | `易变：使用前复核` | 2026-10-28 | - |
| [强制 Runtime 只接受 Gateway 调用后，Web 端 WebSocket 直连被拒…](pitfalls/gateway-only-blocks-websocket.md#agentcore-e-layer-best-practices.s10.pitfall.gateway-only-blocks-websocket) | `易变：使用前复核` | 2026-10-28 | - |
| [计费：microVM 按会话实际消耗的 CPU 和内存付费，四个阶段各自怎么计](reference/price.md#agentcore-e-layer-best-practices.s11.claim.consumption-billing-phases) | `易变：使用前复核` | 2026-10-28 | - |
| [计费粒度：按秒计费、最少 1 秒，从 microVM 就绪到会话终止，内存最少按 128 MB…](reference/price.md#agentcore-e-layer-best-practices.s11.claim.billing-granularity) | `易变：使用前复核` | 2026-10-28 | - |
| [AgentCore 计算单价表（us-east-1，2026-10-28 核实）](reference/price.md#agentcore-e-layer-best-practices.s11.claim.agentcore-unit-prices) | `易变：使用前复核` | 2026-10-28 | - |
| [Runtime V2 committed baseline：$0.0997 / vCPU-h、…](reference/price.md#agentcore-e-layer-best-practices.s11.claim.v2-committed-baseline-price) | `易变：使用前复核` | 2026-10-28 | - |
| [Browser 和 Code Interpreter 的计费规则：内存按每秒峰值，无后台进程时…](reference/price.md#agentcore-e-layer-best-practices.s11.claim.browser-code-interpreter-billing) | `易变：使用前复核` | 2026-10-28 | - |
| [Runtime Instances：EC2 按需价 + 管理费（12%，G 系列 7.8%）](reference/price.md#agentcore-e-layer-best-practices.s11.claim.runtime-instances-pricing) | `易变：使用前复核` | 2026-10-28 | - |
| [Session storage 公开预览期间不收费，GA 价格未公布](reference/price.md#agentcore-e-layer-best-practices.s11.claim.session-storage-pricing) | `preview` `易变：使用前复核` | 2026-10-28 | - |
| [Runtime 平台版本 V1 还是 V2（成本视角）](decisions/runtime-v1-vs-v2-cost.md#agentcore-e-layer-best-practices.s11.decision.runtime-v1-vs-v2-cost) | `易变：使用前复核` | 2026-10-28 | - |
| [算例 场景 A（工作日深度会话）：Runtime V2 对比每用户一台常驻 EC2（单用户每月…](estimates/v2-vs-ec2-scenario-a.md#agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a) | `易变：使用前复核` | 2026-10-28 | - |
| [算例 场景 B（定时自主任务）：Runtime V2 对比每用户一台常驻 EC2（单用户每月计…](estimates/v2-vs-ec2-scenario-b.md#agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-b) | `易变：使用前复核` | 2026-10-28 | - |
| [算例 场景 A 的下调上界：计入 V2 空闲回收后总价降到 $10.40（推断）](estimates/scenario-a-idle-reclaim-bound.md#agentcore-e-layer-best-practices.s11.estimate.scenario-a-idle-reclaim-bound) | `易变：使用前复核` | 2026-10-28 | - |
| [AWS 价格页的算例：V2 客服会话 $0.006703、Browser 会话 $0.0122…](reference/price.md#agentcore-e-layer-best-practices.s11.claim.pricing-page-examples) | `易变：使用前复核` | 2026-10-28 | - |
| [持续高负载的长任务：按量 microVM 还是 Runtime Instances + Sav…](decisions/consumption-vs-instances.md#agentcore-e-layer-best-practices.s11.decision.consumption-vs-instances) | `易变：使用前复核` | 2026-10-28 | - |

## 上游引用

### <a id="agentcore-e-layer-best-practices:R4"></a>[R4] · AgentCore Runtime × S3 Files 按用户隔离的持久化存储：github.com/dashjim/agentcore-s3files-per-user-isolation（README、docs/…
- 类型：repo
- 链接：<https://github.com/dashjim/agentcore-s3files-per-user-isolation>
- 素材中的位置：§13.2
- 被引用于：[JWT 入站认证下，用户拿自己的 JWT 也能调命令接口，在自己的 microVM 里拿到 r…](pitfalls/jwt-user-command-root.md#agentcore-e-layer-best-practices.s4.pitfall.jwt-user-command-root)、[即使拿到 root 和自己的凭证，挂别人的 access point 或文件系统根目录也会被服…](reference/behavior.md#agentcore-e-layer-best-practices.s4.claim.root-cannot-mount-others)、[写在 microVM 本地文件里的日志会随 microVM 一起消失](pitfalls/microvm-local-logs-lost.md#agentcore-e-layer-best-practices.s5.pitfall.microvm-local-logs-lost)、[自建方案：每用户一个 S3 Files access point](tasks/per-user-s3files-access-point.md#agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point)、[每用户 AP 参考实现：端到端测试 33/33 通过](checks/per-user-ap-e2e-tests.md#agentcore-e-layer-best-practices.s6.check.per-user-ap-e2e-tests)、[root 攻击测试：拿到 root 也只能看到自己的数据](checks/root-attack-test.md#agentcore-e-layer-best-practices.s6.check.root-attack-test)、[凭证轮换 soak 测试：挂载一直可写](checks/credential-rotation-soak.md#agentcore-e-layer-best-practices.s6.check.credential-rotation-soak)、[每用户 AP 的冷启动耗时：broker 中位数 218 ms，mount 中位数 0.94 s](reference/metric.md#agentcore-e-layer-best-practices.s6.claim.per-user-ap-cold-start-latency)、[SQLite 不要放在 NFS（S3 Files / EFS）上](pitfalls/sqlite-on-nfs.md#agentcore-e-layer-best-practices.s6.pitfall.sqlite-on-nfs)、[新旧两台 microVM 同时写同一个副本](pitfalls/dual-microvm-writers.md#agentcore-e-layer-best-practices.s6.pitfall.dual-microvm-writers) 等 13 处

### <a id="agentcore-e-layer-best-practices:doc-acruntime-s3files-isolation"></a>walkley/acruntime-s3files-isolation
- 类型：repo
- 链接：<https://github.com/walkley/acruntime-s3files-isolation>
- 素材中的位置：§3.6
- 被引用于：[Web 端流式连接：WebSocket 的三种接法](decisions/web-websocket-auth.md#agentcore-e-layer-best-practices.s3.decision.web-websocket-auth)

### <a id="agentcore-e-layer-best-practices:doc-gateway-target-http-runtime"></a>Runtime targets
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway-target-http-runtime.html>
- 素材中的位置：§3.7
- 被引用于：[可选：把 Runtime 注册成 Gateway 的 Runtime target，让 Gat…](reference/feature.md#agentcore-e-layer-best-practices.s3.claim.gateway-runtime-target)

### <a id="agentcore-e-layer-best-practices:doc-runtime-get-started-websocket"></a>Connect using pre-signed URL
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-websocket.html#websocket-sigv4-presigned>
- 素材中的位置：§3.6
- 被引用于：[Web 端流式连接：WebSocket 的三种接法](decisions/web-websocket-auth.md#agentcore-e-layer-best-practices.s3.decision.web-websocket-auth)

### <a id="agentcore-e-layer-best-practices:doc-runtime-get-started-websocket-2"></a>Python client with OAuth
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-websocket.html#websocket-oauth-python>
- 素材中的位置：§3.6
- 被引用于：[Web 端流式连接：WebSocket 的三种接法](decisions/web-websocket-auth.md#agentcore-e-layer-best-practices.s3.decision.web-websocket-auth)

### <a id="agentcore-e-layer-best-practices:doc-runtime-get-started-websocket-3"></a>Browser JavaScript client with OAuth
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-websocket.html#websocket-oauth-browser>
- 素材中的位置：§3.6
- 被引用于：[Web 端流式连接：WebSocket 的三种接法](decisions/web-websocket-auth.md#agentcore-e-layer-best-practices.s3.decision.web-websocket-auth)

### <a id="agentcore-e-layer-best-practices:doc-runtime-lifecycle-settings"></a>Configure lifecycle settings
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-lifecycle-settings.html>
- 素材中的位置：§2.3
- 被引用于：[把"最长生命周期 8 小时"误读为 Runtime 无法 7×24 运行](pitfalls/eight-hour-misread-as-no-24x7.md#agentcore-e-layer-best-practices.s2.pitfall.eight-hour-misread-as-no-24x7)

### <a id="agentcore-e-layer-best-practices:doc-amazon-bedrock-agentcore-samples"></a>awslabs/amazon-bedrock-agentcore-samples
- 类型：repo
- 链接：<https://github.com/awslabs/amazon-bedrock-agentcore-samples/>
- 素材中的位置：§13.2

### <a id="agentcore-e-layer-best-practices:doc-bedrock-agentcore-limits"></a>bedrock-agentcore-limits
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/bedrock-agentcore-limits.html>
- 素材中的位置：§2.7

### <a id="agentcore-e-layer-best-practices:doc-bedrock-agentcore-limits-2"></a>Session storage limits
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/bedrock-agentcore-limits.html#session-storage-limits>
- 素材中的位置：§6.1

### <a id="agentcore-e-layer-best-practices:doc-bedrock-agentcore-limits-3"></a>Code Interpreter Service Quotas
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/bedrock-agentcore-limits.html#code-interpreter-service-limits>
- 素材中的位置：§8.2

### <a id="agentcore-e-layer-best-practices:doc-bedrock-agentcore-limits-4"></a>Browser Service Quotas
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/bedrock-agentcore-limits.html#browser-service-limits>
- 素材中的位置：§9.4

### <a id="agentcore-e-layer-best-practices:doc-browser-dcv-integration"></a>Live View
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-dcv-integration.html>
- 素材中的位置：§9.4

### <a id="agentcore-e-layer-best-practices:doc-browser-enterprise-policies"></a>enterprise policies
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-enterprise-policies.html>
- 素材中的位置：§9.4

### <a id="agentcore-e-layer-best-practices:doc-browser-features"></a>browser-features
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-features.html>
- 素材中的位置：§9.4

### <a id="agentcore-e-layer-best-practices:doc-browser-invoke"></a>OS action
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-invoke.html>
- 素材中的位置：§9.4

### <a id="agentcore-e-layer-best-practices:doc-browser-observability"></a>browser-observability
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-observability.html>
- 素材中的位置：§9.4

### <a id="agentcore-e-layer-best-practices:doc-browser-profiles"></a>profiles
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-profiles.html>
- 素材中的位置：§9.4

### <a id="agentcore-e-layer-best-practices:doc-browser-proxies"></a>proxies
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-proxies.html>
- 素材中的位置：§9.4

### <a id="agentcore-e-layer-best-practices:doc-browser-resource-session-management"></a>browser-resource-session-management
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-resource-session-management.html>
- 素材中的位置：§9.4

### <a id="agentcore-e-layer-best-practices:doc-browser-session-recording"></a>Browser Session Recording and Replay
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-session-recording.html>
- 素材中的位置：§5

### <a id="agentcore-e-layer-best-practices:doc-browser-tool"></a>browser-tool
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-tool.html>
- 素材中的位置：§9.4

### <a id="agentcore-e-layer-best-practices:doc-browser-web-bot-auth"></a>Web Bot Auth
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-web-bot-auth.html>
- 素材中的位置：§9.4

### <a id="agentcore-e-layer-best-practices:doc-code-interpreter-filesystem-configurations"></a>code-interpreter-filesystem-configurations
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/code-interpreter-filesystem-configurations.html>
- 素材中的位置：§8.2

### <a id="agentcore-e-layer-best-practices:doc-code-interpreter-resource-management"></a>code-interpreter-resource-management（网络模式）
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/code-interpreter-resource-management.html>
- 素材中的位置：§8.2

### <a id="agentcore-e-layer-best-practices:doc-code-interpreter-resource-session-management"></a>code-interpreter-resource-session-management
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/code-interpreter-resource-session-management.html>
- 素材中的位置：§8.2

### <a id="agentcore-e-layer-best-practices:doc-code-interpreter-session-characteristics"></a>code-interpreter-session-characteristics
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/code-interpreter-session-characteristics.html>
- 素材中的位置：§8.2

### <a id="agentcore-e-layer-best-practices:doc-code-interpreter-tool"></a>code-interpreter-tool
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/code-interpreter-tool.html>
- 素材中的位置：§8.2

### <a id="agentcore-e-layer-best-practices:doc-mmap-2"></a>mmap(2)
- 类型：other
- 链接：<https://man7.org/linux/man-pages/man2/mmap.2.html>
- 素材中的位置：§6.4

### <a id="agentcore-e-layer-best-practices:doc-pricing"></a>AgentCore Pricing
- 类型：aws_pricing
- 链接：<https://aws.amazon.com/bedrock/agentcore/pricing/>
- 素材中的位置：s0-1

### <a id="agentcore-e-layer-best-practices:doc-runtime-execute-command"></a>runtime-execute-command
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-execute-command.html>
- 素材中的位置：§4.6

### <a id="agentcore-e-layer-best-practices:doc-runtime-filesystem-configurations"></a>runtime-filesystem-configurations
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-filesystem-configurations.html>
- 素材中的位置：§2.7

### <a id="agentcore-e-layer-best-practices:doc-runtime-filesystem-configurations-2"></a>File system configurations for AgentCore Runtime — Storage options at a glance
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-filesystem-configurations.html#_storage_options_at_a_glance>
- 素材中的位置：§6.1

### <a id="agentcore-e-layer-best-practices:doc-runtime-get-started-websocket-4"></a>runtime-get-started-websocket
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-websocket.html>
- 素材中的位置：§3.8

### <a id="agentcore-e-layer-best-practices:doc-runtime-header-allowlist"></a>Pass custom headers
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-header-allowlist.html>
- 素材中的位置：§3.8

### <a id="agentcore-e-layer-best-practices:doc-runtime-how-it-works"></a>runtime-how-it-works（Platform versions）
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-how-it-works.html>
- 素材中的位置：§2.7

### <a id="agentcore-e-layer-best-practices:doc-runtime-how-it-works-2"></a>Platform versions
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-how-it-works.html#runtime-platform-versions>
- 素材中的位置：§11.3

### <a id="agentcore-e-layer-best-practices:doc-runtime-http-protocol-contract"></a>runtime-http-protocol-contract.html
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-http-protocol-contract.html>
- 素材中的位置：§13.1

### <a id="agentcore-e-layer-best-practices:doc-runtime-instances-how-it-works"></a>runtime-instances-how-it-works
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-instances-how-it-works.html>
- 素材中的位置：§2.7

### <a id="agentcore-e-layer-best-practices:doc-runtime-long-run"></a>runtime-long-run
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-long-run.html>
- 素材中的位置：§7.4

### <a id="agentcore-e-layer-best-practices:doc-runtime-oauth"></a>runtime-oauth（Inbound Auth / Outbound Auth、Restrict IAM inbound to gateway、allowedWorkloadConfiguration）
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-oauth.html>
- 素材中的位置：§3.8

### <a id="agentcore-e-layer-best-practices:doc-runtime-security-best-practices"></a>Security best practices for AgentCore Runtime
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-security-best-practices.html>
- 素材中的位置：s0-1

### <a id="agentcore-e-layer-best-practices:doc-runtime-security-best-practices-2"></a>Session isolation and data protection
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-security-best-practices.html#security-bp-session-isolation>
- 素材中的位置：§2.7

### <a id="agentcore-e-layer-best-practices:doc-runtime-security-best-practices-3"></a>Shared responsibility model
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-security-best-practices.html#security-bp-shared-responsibility>
- 素材中的位置：§2.7

### <a id="agentcore-e-layer-best-practices:doc-runtime-security-best-practices-4"></a>Authentication best practices
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-security-best-practices.html#security-bp-authentication>
- 素材中的位置：§3.8

### <a id="agentcore-e-layer-best-practices:doc-runtime-security-best-practices-5"></a>Front your runtime with an AgentCore Gateway
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-security-best-practices.html#security-bp-front-with-gateway>
- 素材中的位置：§3.8

### <a id="agentcore-e-layer-best-practices:doc-runtime-security-best-practices-6"></a>Auditing and monitoring
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-security-best-practices.html#security-bp-auditing>
- 素材中的位置：§5

### <a id="agentcore-e-layer-best-practices:doc-runtime-sessions"></a>Use isolated sessions for agents
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-sessions.html>
- 素材中的位置：s0-1

### <a id="agentcore-e-layer-best-practices:doc-runtime-sessions-2"></a>Understanding ephemeral context
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-sessions.html#ephemeral-context>
- 素材中的位置：§6.1

### <a id="agentcore-e-layer-best-practices:doc-runtime-troubleshooting"></a>runtime-troubleshooting（MMDSv2）
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-troubleshooting.html>
- 素材中的位置：§4.6

### <a id="agentcore-e-layer-best-practices:doc-runtime-v2-optimize"></a>runtime-v2-optimize
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-v2-optimize.html>
- 素材中的位置：§2.7

### <a id="agentcore-e-layer-best-practices:doc-s3-files-quotas"></a>S3 Files quotas
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-files-quotas.html>
- 素材中的位置：§6.3

### <a id="agentcore-e-layer-best-practices:doc-sample-agent-platform-with-agentcore"></a>aws-samples/sample-agent-platform-with-agentcore
- 类型：repo
- 链接：<https://github.com/aws-samples/sample-agent-platform-with-agentcore>
- 素材中的位置：§13.2

### <a id="agentcore-e-layer-best-practices:doc-security-credentials-management"></a>security-credentials-management
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/security-credentials-management.html>
- 素材中的位置：§4.6

### <a id="agentcore-e-layer-best-practices:doc-shared-responsibility-model"></a>shared-responsibility-model
- 类型：aws_doc
- 链接：<https://aws.amazon.com/compliance/shared-responsibility-model/>
- 素材中的位置：§13.1

### <a id="agentcore-e-layer-best-practices:doc-wal"></a>SQLite: Write-Ahead Logging
- 类型：other
- 链接：<https://www.sqlite.org/wal.html>
- 素材中的位置：§6.3

### <a id="agentcore-e-layer-best-practices:doc-what-is-scheduler"></a>EventBridge Scheduler
- 类型：aws_doc
- 链接：<https://docs.aws.amazon.com/scheduler/latest/UserGuide/what-is-scheduler.html>
- 素材中的位置：§2.7
