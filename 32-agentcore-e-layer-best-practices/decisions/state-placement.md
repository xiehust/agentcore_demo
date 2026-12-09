---
title: "有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置"
type: decision
id: agentcore-e-layer-best-practices.s6.decision.state-placement
chapter: s6
basis: recommendation
tags: [decision, escalate-if-unclear, preview]
source: ["§6"]
---

# <a id="agentcore-e-layer-best-practices.s6.decision.state-placement"></a>有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置
`escalate: if_unclear（意图不明确时问人）` `建议` `preview` · 来源：§6（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
原表：[sec-6.tbl1](../tables/sec-6.tbl1.md) · 被引用于：[对话历史和长期记忆放在 AgentCore Memory，microVM 不保留](../reference/feature.md#agentcore-e-layer-best-practices.s0.claim.memory-handoff)、[状态外置：先用托管方案，有自有 S3 / 按用户隔离要求再自建](state-managed-or-self-built.md#agentcore-e-layer-best-practices.s0.decision.state-managed-or-self-built)、[状态写本地磁盘：microVM 被回收后本地文件和内存一起消失](../pitfalls/local-state-lost-on-reclaim.md#agentcore-e-layer-best-practices.s1.pitfall.local-state-lost-on-reclaim)、[同一 Session ID 再次调用会新起 microVM：会话还在，内存和本地盘没了](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.session-resume-new-microvm)、[7×24 运行：同一会话由多台 microVM 接续，状态持续外置](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.multi-microvm-session-continuation)、[Runtime 存储选项一览：Session storage、capacity provide…](runtime-storage-options.md#agentcore-e-layer-best-practices.s6.decision.runtime-storage-options)、[AgentCore Memory：对话历史和长期记忆的托管存放位置](../reference/feature.md#agentcore-e-layer-best-practices.s6.claim.agentcore-memory)、[Browser profile 保存浏览器登录态，新会话带着登录态启动](../reference/feature.md#agentcore-e-layer-best-practices.s6.claim.browser-profile) 等 3 处 · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.decision.state-placement render: paraphrase -->
**问题**：Agent 的各类状态（会话内临时状态、对话、记忆、工作区文件、SQLite、浏览器登录态）分别放在哪里？

**选项**：
- `microvm-memory`：放在 microVM 内存，不需要持久化
  - 适用：会话内的临时状态（Agent 循环的中间变量、已加载的模型客户端）
  - 代价：丢了重建一次就好，只是慢一点
- `agentcore-memory`：对话和记忆是结构化的，交给 Memory
  - 适用：对话历史、长期记忆（对话历史也可以自建 DynamoDB）
  - 代价：有现成的托管能力，不用自建
- `browser-profile`：浏览器登录态交给 Browser profile
  - 适用：浏览器登录态（cookie、localStorage）
  - 代价：有现成的托管能力，不用自建
- `session-storage`：文件类数据用 Session storage〔Preview〕
  - 适用：只需要撑过一个会话里的几次停止和恢复
  - 代价：要能接受 1 GB 上限、14 天不用就清空、发版就清空
- `per-user-s3files-ap`：自建每用户一个 S3 Files access point
  - 适用：要按用户长期保存、数据要放在自己的 S3 里、要能用 S3 API 读
  - 代价：要自建
- `local-disk-litestream`：SQLite 放 microVM 本地盘，用 Litestream 复制到 S3
  - 适用：Agent 自带的 SQLite 数据库
  - 代价：素材未给出代价
- `capacity-provider-volume`：文件类数据统一用 capacity provider volume（EBS），按会话保留，删除会话才删除
  - 适用：计算类型是 Instances（Instances 上不能用 Session storage，也不能挂自带的文件系统）
  - 代价：素材未给出代价

**推荐**：Runtime 只负责计算，需要保留的数据均存放于 Runtime 之外；先把状态分类，每一类单独决定放在哪里（建议）

**何时问人**：取决于数据类型、要保留多久、是否要放在自己的 S3 里、是否要用 S3 API 读，以及计算类型是否为 Instances
