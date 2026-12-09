---
title: "原表 sec-8.1.tbl1：企业配置要点"
type: table
source: ["§8.1"]
---

# 原表 sec-8.1.tbl1：企业配置要点

来源：§8.1 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[Code Interpreter 用系统默认资源还是自定义资源](../decisions/ci-system-vs-custom.md#agentcore-e-layer-best-practices.s8.decision.ci-system-vs-custom)、[Code Interpreter 网络模式：Sandbox、VPC 还是 Public](../decisions/ci-network-mode.md#agentcore-e-layer-best-practices.s8.decision.ci-network-mode)、[Code Interpreter 执行角色：只给指定 S3 前缀，trust policy 带…](../checks/ci-execution-role-least-privilege.md#agentcore-e-layer-best-practices.s8.check.ci-execution-role-least-privilege)、[Code Interpreter 会话超时：默认 900 秒，最长 8 小时](../reference/limit.md#agentcore-e-layer-best-practices.s8.claim.ci-session-timeout)、[Code Interpreter 文件系统按用户隔离：会话级挂载只是编排层面的隔离](../decisions/ci-filesystem-isolation.md#agentcore-e-layer-best-practices.s8.decision.ci-filesystem-isolation)、[Code Interpreter 可以配置自定义根 CA](../reference/config.md#agentcore-e-layer-best-practices.s8.claim.ci-custom-root-ca)、[Code Interpreter 数据保留：会话终止后清理，会话数据 TTL 30 天](../reference/behavior.md#agentcore-e-layer-best-practices.s8.claim.ci-data-retention)

| 配置项 | 选项 | 建议 |
|---|---|---|
| 系统资源还是自定义资源 | 系统默认资源不能选网络模式和执行角色；自定义资源可以 | 生产环境用自定义资源，配置写进 IaC |
| 网络模式 | **Sandbox**：只能有限地访问 AWS 服务，可以访问 S3；**Public**：可以访问公网；**VPC**：接入你的 VPC，能访问私有资源，和公网隔离 | 默认用 Sandbox。确实要访问内网数据时用 VPC。只有确实需要调用外部 API 时才用 Public，并且要清楚它带来的数据外泄风险 |
| 执行角色 | 决定沙箱里的代码能访问哪些 AWS 资源，通过 MMDS 下发 | 和 Runtime 一样，**沙箱里任何代码都能拿到它**（[第 4 节](§4)）。只给读写指定 S3 前缀的权限，trust policy 加 `aws:SourceAccount` 和 `aws:SourceArn` |
| 会话超时 | 默认 900 秒，最长 8 小时 | 按任务的实际长度设置，用完主动停止 |
| 文件系统 | 只支持自带的 S3 Files / EFS（没有托管的 Session storage）。可以在 `CreateCodeInterpreter` 时配（所有会话都挂载），也可以在 `StartCodeInterpreterSession` 时配（只对这个会话生效） | 在开会话时传入这个用户的 access point，可以让不同会话挂不同的目录，**但这只是编排层面的隔离**：Code Interpreter 的执行角色必须有权挂载所有用户的 access point，而沙箱里的代码能从 MMDS 拿到这个角色。要做到严格隔离，按租户（或按用户）各建一个 Code Interpreter 资源和执行角色，或者把按用户的数据访问留在 Runtime 里，用 6.2 的 broker 模式 〔推断〕 |
| 根 CA | 可以配置自定义根证书 | 企业有 TLS 拦截代理或私有 CA 时需要配 |
| 数据保留 | 会话终止后数据被清理；文档写明会话数据的 TTL 保留策略为 30 天 | 需要留存的结果，主动写回 S3 |
