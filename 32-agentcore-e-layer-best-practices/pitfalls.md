---
title: "排障：按症状查"
type: hub
---

# 排障：按症状查

一个坑一页，按严重度分组；每页依次写现象、原因、处理和如何发现。

## 严重度高

- [不配 allowedAudience / allowedClients：同一 IdP 给别的应用签的 token 也能调你的 Agent](pitfalls/audience-client-unset.md#agentcore-e-layer-best-practices.s3.pitfall.audience-client-unset)：同一个 IdP 给其他应用签发的 token 也能调用你的 Agent
- [客户端能自己指定 Session ID，A 用户就能进入 B 的 microVM](pitfalls/client-supplied-session-id.md#agentcore-e-layer-best-practices.s3.pitfall.client-supplied-session-id)：A 用户只要拿到 B 的 Session ID，就能进入 B 的 microVM，读到 B 在内存和本地盘上的数据
- [User-Id 直接用客户端传来的值，已登录用户可以冒充别人](pitfalls/user-id-impersonation.md#agentcore-e-layer-best-practices.s3.pitfall.user-id-impersonation)：已登录的用户可以冒充别人
- [IM 回调不带用户 JWT，渠道 ID 不能直接当企业身份](pitfalls/im-callback-no-user-jwt.md#agentcore-e-layer-best-practices.s3.pitfall.im-callback-no-user-jwt)：飞书 / Slack 回调签名只能证明消息来自该平台，不能证明发送者是企业中的哪位员工
- [Runtime 不拒收直接调用，Gateway 上配的策略全被绕过](pitfalls/direct-invoke-bypasses-gateway.md#agentcore-e-layer-best-practices.s3.pitfall.direct-invoke-bypasses-gateway)：调用方直接调 Runtime，前面在 Gateway 上配的所有策略都会被绕过
- [能 assume Gateway 执行角色的主体都可以冒充 Gateway](pitfalls/gateway-role-impersonation.md#agentcore-e-layer-best-practices.s3.pitfall.gateway-role-impersonation)：能 assume Gateway 执行角色的主体都可以冒充 Gateway 调用 Runtime
- [把能读用户数据的权限放在执行角色上，任何一个会话都能读到所有人的数据](pitfalls/user-data-on-execution-role.md#agentcore-e-layer-best-practices.s4.pitfall.user-data-on-execution-role)：任何一个用户的会话都能读到所有人的数据
- [生产环境用 CLI 自动生成的执行角色，Agent 能调用没打算开放的模型](pitfalls/cli-generated-role.md#agentcore-e-layer-best-practices.s4.pitfall.cli-generated-role)：Agent 能调用你没打算开放的模型，费用和合规都不受控
- [执行角色权限高于调用方，低权限用户借 Agent 提权](pitfalls/execution-role-escalation.md#agentcore-e-layer-best-practices.s4.pitfall.execution-role-escalation)：权限低的用户通过调用 Agent，间接用上了执行角色更高的权限
- [没开 MMDSv2 的 Runtime 调用返回 ValidationException](pitfalls/mmdsv2-not-enabled.md#agentcore-e-layer-best-practices.s4.pitfall.mmdsv2-not-enabled)：调用 Runtime 返回 ValidationException（"This runtime is not MMDSv2-enabled"）
- [JWT 入站认证下，用户拿自己的 JWT 也能调命令接口，在自己的 microVM 里拿到 root](pitfalls/jwt-user-command-root.md#agentcore-e-layer-best-practices.s4.pitfall.jwt-user-command-root)：Runtime 用 JWT 入站认证时，用户拿自己的 JWT 也能调用 InvokeAgentRuntimeCommand，命令以容器的 root 身份执行，用户能在自己的 microVM 里拿到…
- [启动阶段读按用户的配置，V2 下被写进快照、所有用户共用一份](pitfalls/per-user-config-in-snapshot.md#agentcore-e-layer-best-practices.s4.pitfall.per-user-config-in-snapshot)：每个用户各自的配置（如模型网关地址和 API key）变成所有用户共用同一份
- [prompt 里塞 toolUse 结构，可能跳过模型推理直接执行工具](pitfalls/tooluse-in-prompt-bypass.md#agentcore-e-layer-best-practices.s4.pitfall.tooluse-in-prompt-bypass)：Agent 框架跳过模型推理，直接执行调用方塞进来的工具，同时绕过 guardrail 和 system prompt
- [自带文件系统是共享存储，不是按用户隔离的存储](pitfalls/byo-fs-shared-directory.md#agentcore-e-layer-best-practices.s6.pitfall.byo-fs-shared-directory)：多个用户共用一个 Runtime 时，所有人看到的是同一个目录
- [SQLite 不要放在 NFS（S3 Files / EFS）上](pitfalls/sqlite-on-nfs.md#agentcore-e-layer-best-practices.s6.pitfall.sqlite-on-nfs)：SQLite 放在 S3 Files 或 EFS 上会损坏数据库
- [新旧两台 microVM 同时写同一个副本](pitfalls/dual-microvm-writers.md#agentcore-e-layer-best-practices.s6.pitfall.dual-microvm-writers)：新旧两台 microVM 同时写同一个副本
- [空闲会话不被释放，产生额外成本（time_of_last_update 每次都设成当前时间）](pitfalls/idle-session-not-released.md#agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released)：会话已空闲，过了空闲超时仍不释放，持续占用资源并计费，直至 maxLifetime（默认 8 小时）；会话数随之累积，突发调用时触及配额上限，出现 ServiceQuotaExceededExcep…
- [长任务被中断（一）：阻塞调用卡住 /ping，会话被当成空闲回收](pitfalls/idle-timeout-blocking-ping.md#agentcore-e-layer-best-practices.s7.pitfall.idle-timeout-blocking-ping)：长任务被中断：会话被当成空闲，在 idleRuntimeSessionTimeout 到期时回收（默认 900 秒，可以配置）
- [长任务被中断（二）：单次同步请求最长 15 分钟，不可调整](pitfalls/sync-request-15min-limit.md#agentcore-e-layer-best-practices.s7.pitfall.sync-request-15min-limit)：单次同步请求超过 15 分钟被中断（这个上限不可调整）
- [上游超时比冷启动短：IM webhook 等不到 Agent 冷启动](pitfalls/webhook-timeout-vs-cold-start.md#agentcore-e-layer-best-practices.s7.pitfall.webhook-timeout-vs-cold-start)：IM 平台（Telegram、Slack、飞书等）的 webhook 一般只等 3–10 秒，没收到响应就会重试或报错

## 严重度中

- [直接用渠道用户 ID 算 Session ID，同一用户每个渠道各开一个会话](pitfalls/channel-ids-not-shared.md#agentcore-e-layer-best-practices.s3.pitfall.channel-ids-not-shared)：同一用户在每个渠道各开一个会话，工作区和上下文互不可见
- [IM 回调处理太慢，IM 平台超时重试](pitfalls/im-callback-timeout-retry.md#agentcore-e-layer-best-practices.s3.pitfall.im-callback-timeout-retry)：IM 平台因回调超时而重试
- [不用 VPC condition key，有人建出公网模式的 Runtime 绕开网络管控](pitfalls/runtime-outside-approved-vpc.md#agentcore-e-layer-best-practices.s4.pitfall.runtime-outside-approved-vpc)：有人建出公网模式的 Runtime，绕开网络管控
- [写在 microVM 本地文件里的日志会随 microVM 一起消失](pitfalls/microvm-local-logs-lost.md#agentcore-e-layer-best-practices.s5.pitfall.microvm-local-logs-lost)：写到 microVM 本地文件的日志会随 microVM 一起消失
- [同一个用户开了多个并发会话，同名文件互相覆盖](pitfalls/concurrent-sessions-same-ap.md#agentcore-e-layer-best-practices.s6.pitfall.concurrent-sessions-same-ap)：同一个用户开了多个并发会话，同名文件会互相覆盖
- [V2 快照恢复后首次挂载慢（冷读文件）](pitfalls/v2-first-mount-slow.md#agentcore-e-layer-best-practices.s6.pitfall.v2-first-mount-slow)：V2 快照恢复后首次挂载慢、耗时波动很大：以挂载 S3 Files 为例，约 37 MB 要冷读，同一份快照的几次恢复，挂载耗时从不到 1 秒到 24 秒不等
- [对话历史依赖 microVM 里的数据库，实例没了对话列表也没了](pitfalls/chat-history-in-microvm.md#agentcore-e-layer-best-practices.s6.pitfall.chat-history-in-microvm)：microVM 里的数据库没了，对话列表也跟着没了
- [写完马上用预签名 URL 下载，返回 403 或 404](pitfalls/presigned-url-after-write.md#agentcore-e-layer-best-practices.s6.pitfall.presigned-url-after-write)：写完马上用预签名 URL 下载，返回 403 或 404
- [发版后部分用户还在用旧代码](pitfalls/stale-code-after-deploy.md#agentcore-e-layer-best-practices.s7.pitfall.stale-code-after-deploy)：发版后，部分用户还在用旧代码
- [客户端收到 424，看不到具体原因](pitfalls/opaque-424.md#agentcore-e-layer-best-practices.s7.pitfall.opaque-424)：客户端收到 424，看不到具体原因
- [镜像层数超过 53 层且 USER 用用户名，启动报 424](pitfalls/image-layers-user-name-424.md#agentcore-e-layer-best-practices.s7.pitfall.image-layers-user-name-424)：镜像层数超过 53 层，启动报 424
- [启动代码读不到挂载点上的文件](pitfalls/mount-not-ready-at-init.md#agentcore-e-layer-best-practices.s7.pitfall.mount-not-ready-at-init)：启动代码读不到挂载点上的文件
- [V2 创建失败，报健康检查错误（120 秒内没有报告健康）](pitfalls/v2-create-health-check.md#agentcore-e-layer-best-practices.s7.pitfall.v2-create-health-check)：V2 创建失败，报健康检查错误
- [用户退出后，会话还占着配额 15 分钟](pitfalls/logout-session-holds-quota.md#agentcore-e-layer-best-practices.s7.pitfall.logout-session-holds-quota)：用户退出后，会话还占着配额 15 分钟
- [镜像构建失败，报 exec format error（Runtime 要求 ARM64）](pitfalls/exec-format-error-arm64.md#agentcore-e-layer-best-practices.s7.pitfall.exec-format-error-arm64)：镜像构建失败，报 exec format error
- [Code Interpreter 会话用完不停，会一直占着配额直到超时](pitfalls/ci-session-not-stopped.md#agentcore-e-layer-best-practices.s8.pitfall.ci-session-not-stopped)：会话会一直占着配额，直到超时；有后台进程时，空闲期间仍然可能计费

## 严重度低

- [被锁定的文件不能在锁定之后被替换（sed -i 会换 inode）](pitfalls/pinned-file-replaced.md#agentcore-e-layer-best-practices.s6.pitfall.pinned-file-replaced)：在拉起 pinner、文件被锁定之后再替换被锁定的文件（例如用 sed -i 改配置）
- [同一会话的第二个请求返回 409](pitfalls/same-session-409.md#agentcore-e-layer-best-practices.s7.pitfall.same-session-409)：同一会话的第二个请求返回 409

## 未标严重度

- [状态没变也更新 time_of_last_update，空闲会话不被释放](pitfalls/time-of-last-update-keeps-idle.md#agentcore-e-layer-best-practices.s0.pitfall.time-of-last-update-keeps-idle)：空闲会话不被释放，持续计费直至 8 小时上限，并占用会话配额；活跃会话数只增不减，通常不是因为流量大
- [阻塞操作放在 entrypoint 线程里，/ping 被卡住，会话按空闲被回收](pitfalls/blocking-entrypoint-ping.md#agentcore-e-layer-best-practices.s0.pitfall.blocking-entrypoint-ping)：会话被当成空闲，在空闲超时（默认 15 分钟）时被回收
- [单机 Agent 没有用户身份，上平台后无法按人授权、计费、审计](pitfalls/no-user-identity.md#agentcore-e-layer-best-practices.s1.pitfall.no-user-identity)：分不清请求是谁发的，也就没法按人授权、按人计费、按人审计
- [多渠道用户标识不通、Session ID 未与用户绑定](pitfalls/session-ownership-across-channels.md#agentcore-e-layer-best-practices.s1.pitfall.session-ownership-across-channels)：客户从飞书、Slack、Web、API 等多个渠道进入，各渠道用户标识互不相通，难以指向同一台 microVM；Session ID 未与用户绑定时，持有他人 Session ID 即可进入其 mi…
- [共享执行角色与明文第三方 Token：一次泄露波及全部用户](pitfalls/shared-execution-role-credentials.md#agentcore-e-layer-best-practices.s1.pitfall.shared-execution-role-credentials)：执行角色由整个 Runtime 共享，VM 内任何代码均可获取，为其授予 S3 权限等同于每个用户都能读取所有人的数据；第三方 Token 写在配置、镜像或日志中，一次泄露波及全部用户
- [状态写本地磁盘：microVM 被回收后本地文件和内存一起消失](pitfalls/local-state-lost-on-reclaim.md#agentcore-e-layer-best-practices.s1.pitfall.local-state-lost-on-reclaim)：microVM 空闲 15 分钟或运行满 8 小时就会被回收，本地文件和内存跟着消失
- [只有本地日志：出了问题说不清谁在何时通过哪个会话执行了什么](pitfalls/no-audit-trail.md#agentcore-e-layer-best-practices.s1.pitfall.no-audit-trail)：出了问题说不清谁、在什么时间、通过哪个会话、执行了什么
- [模型生成的代码在本机执行、用本机浏览器：共用权限边界和登录态](pitfalls/code-exec-shares-host-boundary.md#agentcore-e-layer-best-practices.s1.pitfall.code-exec-shares-host-boundary)：模型生成的代码和本机共用一个权限边界，打开的网页能用到本机的登录态
- [每用户一台常驻主机：用户量大时成本过高，资源长期闲置](pitfalls/always-on-host-per-user-cost.md#agentcore-e-layer-best-practices.s1.pitfall.always-on-host-per-user-cost)：沿用单机单用户模式即每个用户一台常驻主机，用户量较大时成本过高；Agent 大部分时间在等待模型返回，资源长期闲置
- [会话创建或销毁中再发操作返回 HTTP 409 RetryableConflictException](pitfalls/retryable-conflict-409.md#agentcore-e-layer-best-practices.s2.pitfall.retryable-conflict-409)：同一会话的第二个操作返回 HTTP 409 RetryableConflictException
- [把"最长生命周期 8 小时"误读为 Runtime 无法 7×24 运行](pitfalls/eight-hour-misread-as-no-24x7.md#agentcore-e-layer-best-practices.s2.pitfall.eight-hour-misread-as-no-24x7)：客户评估时看到"最长生命周期 8 小时"，据此认为 Runtime 无法支持 7×24 运行
- [V2 下在启动阶段生成的随机数、时间、凭证会被写进快照](pitfalls/v2-startup-values-frozen.md#agentcore-e-layer-best-practices.s2.pitfall.v2-startup-values-frozen)：所有从同一个快照恢复的实例拿到同一个随机数、请求 ID、当前时间、临时凭证；启动阶段读到的凭证到实例恢复时可能已经过期；启动阶段取的时间就是打快照的时间；time.monotonic() 在恢复前后…
- [V2 下启动时缓存工具目录，工具清单冻结在打快照的那一刻](pitfalls/v2-cached-tool-catalog-frozen.md#agentcore-e-layer-best-practices.s2.pitfall.v2-cached-tool-catalog-frozen)：Agent 的工具清单冻结在打快照的那一刻
- [V2 恢复后首个请求要冷读挂载工具、CLI、惰性 import 的模块](pitfalls/v2-page-cache-cold-read.md#agentcore-e-layer-best-practices.s2.pitfall.v2-page-cache-cold-read)：快照恢复后，首个请求要执行的挂载工具、CLI 工具、惰性 import 的模块都要冷读
- [版本更新会清空 Session storage](pitfalls/version-update-clears-session-storage.md#agentcore-e-layer-best-practices.s2.pitfall.version-update-clears-session-storage)：Runtime 版本更新后，托管 Session storage 重置成空的文件系统
- [交还控制前不清理页面，敏感输入对 Agent 可见](pitfalls/handback-page-state-visible.md#agentcore-e-layer-best-practices.s9.pitfall.handback-page-state-visible)：用户接管控制输入密码、验证码等敏感信息后交还控制，页面状态（包括已经填写的字段和 cookie）对 Agent 可见
- [修改 S3 上的企业策略文件不会生效](pitfalls/policy-read-once.md#agentcore-e-layer-best-practices.s9.pitfall.policy-read-once)：修改 S3 上的企业策略文件后，修改不会生效
- [多个用户共用一个 Browser profile，等于冒用他人身份](pitfalls/shared-browser-profile.md#agentcore-e-layer-best-practices.s9.pitfall.shared-browser-profile)：多个用户共用一个 profile，就等于 A 用户用 B 的身份在操作
- [会话结束前没调 SaveBrowserSessionProfile，登录状态丢失](pitfalls/profile-not-saved.md#agentcore-e-layer-best-practices.s9.pitfall.profile-not-saved)：这次会话的登录状态丢失，新会话还要重新登录
- [强制 Runtime 只接受 Gateway 调用后，Web 端 WebSocket 直连被拒绝（推断）](pitfalls/gateway-only-blocks-websocket.md#agentcore-e-layer-best-practices.s10.pitfall.gateway-only-blocks-websocket)：强制 Runtime 只接受 Gateway 的调用后，Web 端 WebSocket 直连 Runtime 的路径被拒绝
- [时序三：对话中途 microVM 被回收，WebSocket 断开](pitfalls/mid-conversation-reclaim.md#agentcore-e-layer-best-practices.s10.pitfall.mid-conversation-reclaim)：对话中途 microVM 被回收（空闲超时、发版、崩溃），客户端的 WebSocket 断开
- [EC2 对比选型偏大会夸大节省比例](pitfalls/ec2-sizing-inflates-savings.md#agentcore-e-layer-best-practices.s11.pitfall.ec2-sizing-inflates-savings)：场景 A 用 t4g.large（8 GiB）对比，对平均 1 GB 的内存来说偏大，算出节省 78.3%；改用 t4g.medium（4 GiB，$0.0336/h）后 EC2 是 $30.58，…
