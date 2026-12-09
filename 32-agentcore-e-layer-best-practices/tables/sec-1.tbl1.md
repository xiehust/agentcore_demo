---
title: "原表 sec-1.tbl1：客户的问题：从 Demo 到上线需要补齐的 8 项能力"
type: table
source: ["§1"]
---

# 原表 sec-1.tbl1：客户的问题：从 Demo 到上线需要补齐的 8 项能力

来源：§1 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[单机 Agent 的前提在多用户、按需启停的平台上不再成立](../reference/other.md#agentcore-e-layer-best-practices.s1.claim.single-machine-assumptions)、[单机 Agent 没有用户身份，上平台后无法按人授权、计费、审计](../pitfalls/no-user-identity.md#agentcore-e-layer-best-practices.s1.pitfall.no-user-identity)、[多渠道用户标识不通、Session ID 未与用户绑定](../pitfalls/session-ownership-across-channels.md#agentcore-e-layer-best-practices.s1.pitfall.session-ownership-across-channels)、[共享执行角色与明文第三方 Token：一次泄露波及全部用户](../pitfalls/shared-execution-role-credentials.md#agentcore-e-layer-best-practices.s1.pitfall.shared-execution-role-credentials)、[状态写本地磁盘：microVM 被回收后本地文件和内存一起消失](../pitfalls/local-state-lost-on-reclaim.md#agentcore-e-layer-best-practices.s1.pitfall.local-state-lost-on-reclaim)、[只有本地日志：出了问题说不清谁在何时通过哪个会话执行了什么](../pitfalls/no-audit-trail.md#agentcore-e-layer-best-practices.s1.pitfall.no-audit-trail)、[模型生成的代码在本机执行、用本机浏览器：共用权限边界和登录态](../pitfalls/code-exec-shares-host-boundary.md#agentcore-e-layer-best-practices.s1.pitfall.code-exec-shares-host-boundary)、[每用户一台常驻主机：用户量大时成本过高，资源长期闲置](../pitfalls/always-on-host-per-user-cost.md#agentcore-e-layer-best-practices.s1.pitfall.always-on-host-per-user-cost)、[把"最长生命周期 8 小时"误读为 Runtime 无法 7×24 运行](../pitfalls/eight-hour-misread-as-no-24x7.md#agentcore-e-layer-best-practices.s2.pitfall.eight-hour-misread-as-no-24x7)

| 维度 | 单机 Agent 的默认做法 | 放到多用户平台后会出什么问题 | 企业要求 | 本文 |
|---|---|---|---|---|
| 用户身份 | 没有身份，或者用本地配置文件里的一个 API key | 分不清请求是谁发的，也就没法按人授权、按人计费、按人审计 | 接企业 IdP 单点登录，每个请求都能追溯到具体的人 | [3](§3) |
| 会话归属 | 单进程服务单用户 | 客户从飞书、Slack、Web、API 等多个渠道进入，各渠道用户标识互不相通，难以指向同一台 microVM；Session ID 未与用户绑定时，持有他人 Session ID 即可进入其 microVM | 各渠道统一为企业身份，用户与会话一一对应，由客户服务端维护 | [3.3](§3.3)、[3.5](§3.5) |
| 凭证 | `~/.aws` 与明文 Token 存于本机 | 执行角色由整个 Runtime 共享，VM 内任何代码均可获取，为其授予 S3 权限等同于每个用户都能读取所有人的数据；第三方 Token 写在配置、镜像或日志中，一次泄露波及全部用户 | 执行角色最小权限，用户数据使用按用户签发的凭证；第三方凭证托管，区分代表用户访问与 Agent 自主访问 | [4](§4)、[4.4](§4.4) |
| 状态 | 写本地磁盘，进程常驻 | microVM 空闲 15 分钟或运行满 8 小时就会被回收，本地文件和内存跟着消失 | 对话、文件、数据库都能跨会话、跨设备保留 | [6](§6) |
| 7×24 运行 | 进程常驻，随时响应 | 单台 microVM 最长运行 8 小时，易被误解为无法提供 7×24 服务 | 任何时间发消息均能得到回复，长任务可续跑 | [2.3](§2.3) |
| 审计 | 本地日志，或者没有 | 出了问题说不清谁、在什么时间、通过哪个会话、执行了什么 | API 调用、执行的命令、浏览器操作都可以追溯 | [5](§5) |
| 代码执行与上网 | 直接在本机执行，用本机浏览器 | 模型生成的代码和本机共用一个权限边界，打开的网页能用到本机的登录态 | 执行环境隔离，网络出口受控，会话可以录屏回放 | [8](§8)、[9](§9) |
| 成本 | 一台常驻的机器 | 沿用单机单用户模式即每个用户一台常驻主机，用户量较大时成本过高；Agent 大部分时间在等待模型返回，资源长期闲置 | 按实际消耗付费 | [11](§11) |
