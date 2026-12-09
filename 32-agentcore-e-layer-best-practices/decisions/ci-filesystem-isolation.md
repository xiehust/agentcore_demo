---
title: "Code Interpreter 文件系统按用户隔离：会话级挂载只是编排层面的隔离"
type: decision
id: agentcore-e-layer-best-practices.s8.decision.ci-filesystem-isolation
chapter: s8
basis: inference
tags: [decision, escalate-if-unclear]
source: ["§8.1"]
---

# <a id="agentcore-e-layer-best-practices.s8.decision.ci-filesystem-isolation"></a>Code Interpreter 文件系统按用户隔离：会话级挂载只是编排层面的隔离
`escalate: if_unclear（意图不明确时问人）` `推断` · 来源：§8.1（从 Demo 到 10 万用户：AgentC…）
相关：另见：[自建方案：每用户一个 S3 Files access point](../tasks/per-user-s3files-access-point.md#agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point) · 原表：[sec-8.1.tbl1](../tables/sec-8.1.tbl1.md) · 被引用于：[Code Interpreter 没有托管的 Session storage，只能挂自带的 S…](../reference/feature.md#agentcore-e-layer-best-practices.s6.claim.ci-no-session-storage) · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.decision.ci-filesystem-isolation,agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point render: paraphrase -->
**问题**：Code Interpreter 怎样给不同用户挂不同的目录，并做到严格隔离？

**选项**：
- `create-time`：在 CreateCodeInterpreter 时配置自带的 S3 Files / EFS
  - 适用：所有会话都挂载同一份文件系统
  - 代价：素材未给出代价
- `session-time-ap`：在 StartCodeInterpreterSession 时传入这个用户的 access point（只对这个会话生效），让不同会话挂不同的目录
  - 代价：只是编排层面的隔离：Code Interpreter 的执行角色必须有权挂载所有用户的 access point，而沙箱里的代码能从 MMDS 拿到这个角色
- `per-tenant-resource`：按租户（或按用户）各建一个 Code Interpreter 资源和执行角色
  - 适用：要做到严格隔离
  - 代价：素材未给出代价
- `runtime-broker`：把按用户的数据访问留在 Runtime 里，用 broker 模式
  - 适用：要做到严格隔离
  - 代价：素材未给出代价

**推荐**：要做到严格隔离，按租户（或按用户）各建一个 Code Interpreter 资源和执行角色，或者把按用户的数据访问留在 Runtime 里，用 broker 模式（推断）

**何时问人**：取决于是否要求严格的按用户隔离
