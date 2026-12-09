---
title: "Runtime 存储选项一览：Session storage、capacity provider volume、S3 Files、EFS"
type: decision
id: agentcore-e-layer-best-practices.s6.decision.runtime-storage-options
chapter: s6
basis: official
tags: [decision, escalate-if-unclear, volatile]
source: ["§6.1", "§6"]
---

# <a id="agentcore-e-layer-best-practices.s6.decision.runtime-storage-options"></a>Runtime 存储选项一览：Session storage、capacity provider volume、S3 Files、EFS
`escalate: if_unclear（意图不明确时问人）` `官方` `易变：使用前复核` · 来源：§6.1、§6（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement) · 原表：[sec-6.1.tbl1](../tables/sec-6.1.tbl1.md) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.decision.runtime-storage-options,agentcore-e-layer-best-practices.s6.decision.state-placement render: paraphrase -->
**问题**：Runtime 上的存储用托管的 Session storage / capacity provider volume，还是自带的 S3 Files / EFS？

**选项**：
- `session-storage`：托管，按会话隔离；只限 microVM，不需要 VPC（Preview）
  - 适用：临时空间、已安装的包、代码、项目文件、Agent 状态
  - 代价：停止和恢复后还在，但 14 天不调用就过期，Runtime 版本更新后重置
- `capacity-provider-volume`：托管，按会话隔离；只限 Instances，在 capacity provider 上配置 VPC
  - 适用：长时间运行的 Instances 会话的临时空间、工作区文件、缓存、检查点
  - 代价：停止和恢复后还在，保留到你删除这个会话；只能用在 Instances 上
- `s3-files`：自带（BYO）Amazon S3 Files，microVM，需要 VPC
  - 适用：既要用文件操作、又要用 S3 API 访问的数据集
  - 代价：客户管理（永久保存，和 S3 桶双向同步）；共享存储：多个会话、多个 Agent 访问同一份数据
- `efs`：自带（BYO）Amazon EFS，microVM，需要 VPC
  - 适用：共享的工具库、模型权重、多个 Agent 读写协作
  - 代价：客户管理（保留到你删除它）；共享存储：多个会话、多个 Agent 访问同一份数据

**推荐**：托管方案优先推荐（建议）。Instances 上不能用 Session storage，也不能挂自带的文件系统。

**何时问人**：取决于计算类型（microVM 还是 Instances）、是否需要按用户隔离、是否要用 S3 API 访问
