---
title: "原表 sec-7.4.tbl1：其他常见问题"
type: table
source: ["§7.4"]
---

# 原表 sec-7.4.tbl1：其他常见问题

来源：§7.4 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[发版后部分用户还在用旧代码](../pitfalls/stale-code-after-deploy.md#agentcore-e-layer-best-practices.s7.pitfall.stale-code-after-deploy)、[同一会话的第二个请求返回 409](../pitfalls/same-session-409.md#agentcore-e-layer-best-practices.s7.pitfall.same-session-409)、[客户端收到 424，看不到具体原因](../pitfalls/opaque-424.md#agentcore-e-layer-best-practices.s7.pitfall.opaque-424)、[镜像层数超过 53 层且 USER 用用户名，启动报 424](../pitfalls/image-layers-user-name-424.md#agentcore-e-layer-best-practices.s7.pitfall.image-layers-user-name-424)、[启动代码读不到挂载点上的文件](../pitfalls/mount-not-ready-at-init.md#agentcore-e-layer-best-practices.s7.pitfall.mount-not-ready-at-init)、[V2 创建失败，报健康检查错误（120 秒内没有报告健康）](../pitfalls/v2-create-health-check.md#agentcore-e-layer-best-practices.s7.pitfall.v2-create-health-check)、[用户退出后，会话还占着配额 15 分钟](../pitfalls/logout-session-holds-quota.md#agentcore-e-layer-best-practices.s7.pitfall.logout-session-holds-quota)、[镜像构建失败，报 exec format error（Runtime 要求 ARM64）](../pitfalls/exec-format-error-arm64.md#agentcore-e-layer-best-practices.s7.pitfall.exec-format-error-arm64)

| 现象 | 原因 | 处理 |
|---|---|---|
| 发版后，部分用户还在用旧代码 | 文档说明：已经存在的会话一直使用创建时的代码版本，直到会话终止。文档给出的处理方式是换一个新的 Session ID | 用固定 Session ID（[3.3](§3.3)）的，**推荐**在发版后对活跃会话调用 `StopRuntimeSession`，等用户下一次请求时再起新实例。〔推断〕AWS 文档写明"版本更新后再次调用会话，会拿到全新的 Session storage"，说明停止后恢复的会话用的是新版本；上线前请在你的环境里验证一次。如果验证结果不是这样，再把部署版本号算进 Session ID 公式，代价是运维排查时也要知道版本号 |
| 同一会话的第二个请求返回 409 | 会话正在创建或销毁 | `RetryableConflictException` 是可以重试的，用较短的指数退避重试 |
| 客户端收到 424，看不到具体原因 | 挂载失败时平台返回 424；〔推断〕容器自己返回的非 2xx 响应也会被包装成 424，响应体会丢失 | 业务错误改成返回 HTTP 200，加上 `{"error": …, "status": …}`，由前端按 error 字段处理（[R4] 的实测经验） |
| 镜像层数超过 53 层，启动报 424 | 层数多，同时 Dockerfile 里的 USER 用的是用户名而不是数字 | 把 `USER myuser` 改成 `USER 1000` |
| 启动代码读不到挂载点上的文件 | 挂载点只在调用时可用，初始化阶段还看不到 | 依赖挂载点的初始化，放到第一个请求里做 |
| V2 创建失败，报健康检查错误 | 启动后 120 秒内没有报告健康 | 缩短初始化时间；耗时的加载放到后台线程 |
| 用户退出后，会话还占着配额 15 分钟 | 只能等空闲超时 | 用户登出或关闭应用时，后端调用 `StopRuntimeSession` |
| 镜像构建失败，报 `exec format error` | Runtime 要求 ARM64 镜像 | 用 `--platform linux/arm64` 构建 |
