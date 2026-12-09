---
title: "原表 sec-6.tbl1：有状态的 Agent 和无状态的 Runtime"
type: table
source: ["§6"]
---

# 原表 sec-6.tbl1：有状态的 Agent 和无状态的 Runtime

来源：§6 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](../decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement)、[Runtime 用 filesystemConfigurations 挂载持久化存储](../reference/config.md#agentcore-e-layer-best-practices.s6.claim.filesystem-configurations)、[Session storage 容量：每会话 1 GB，元数据约 50 MB](../reference/limit.md#agentcore-e-layer-best-practices.s6.claim.session-storage-capacity)、[AgentCore Memory：对话历史和长期记忆的托管存放位置](../reference/feature.md#agentcore-e-layer-best-practices.s6.claim.agentcore-memory)、[Browser profile 保存浏览器登录态，新会话带着登录态启动](../reference/feature.md#agentcore-e-layer-best-practices.s6.claim.browser-profile)、[SQLite 不要放在 NFS（S3 Files / EFS）上](../pitfalls/sqlite-on-nfs.md#agentcore-e-layer-best-practices.s6.pitfall.sqlite-on-nfs)

| 状态 | 举例 | 丢了会怎样 | 推荐放在哪里 |
|---|---|---|---|
| 会话内的临时状态 | Agent 循环的中间变量、已加载的模型客户端 | 重建一次就好，只是慢一点 | microVM 内存，不需要持久化 |
| 对话历史 | 用户和 Agent 的消息、工具调用记录 | 用户隔天回来看不到之前的对话 | 〔托管〕Memory 短期记忆；或 〔自建〕DynamoDB |
| 长期记忆 | 用户偏好、事实、会话摘要 | Agent 每次都像第一次见到这个用户 | 〔托管〕Memory 长期记忆 |
| 工作区文件 | 代码仓库、生成的文档、已安装的依赖包 | 任务做到一半，回来要从头再做 | 只在一个会话里用：〔Preview〕Session storage；要按用户长期保存：〔自建〕每用户一个 S3 Files access point |
| Agent 自带的数据库 | OpenClaw 这类 Agent 的 SQLite | 会话索引、事件日志、知识图谱全部丢失 | 〔自建〕放 microVM 本地盘，用 Litestream 复制到 S3（[6.3](§6.3)） |
| 浏览器登录态 | cookie、localStorage | 每次都要重新登录目标网站 | 〔托管〕Browser profile（[9.3](§9.3)） |
| 共享的只读资源 | 工具库、模型权重、参考数据集 | — | 〔托管〕用 `filesystemConfigurations` 挂 EFS 或 S3 Files |
