---
title: "原表 sec-6.1.tbl1：托管方案（优先推荐）"
type: table
source: ["§6.1"]
---

# 原表 sec-6.1.tbl1：托管方案（优先推荐）

来源：§6.1 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[Runtime 存储选项一览：Session storage、capacity provide…](../decisions/runtime-storage-options.md#agentcore-e-layer-best-practices.s6.decision.runtime-storage-options)

| 类别 | 类型 | 隔离 | 持久性 | 计算类型 | 需要 VPC | 适合 |
|---|---|---|---|---|---|---|
| 托管 | Session storage 〔Preview〕 | 按会话 | 停止和恢复后还在；14 天不调用就过期；Runtime 版本更新后重置 | 只限 microVM | 否 | 临时空间、已安装的包、代码、项目文件、Agent 状态 |
| 托管 | Capacity provider volume | 按会话 | 停止和恢复后还在；保留到你删除这个会话 | 只限 Instances | 是（在 capacity provider 上配置） | 长时间运行的 Instances 会话的临时空间、工作区文件、缓存、检查点 |
| 自带（BYO） | Amazon S3 Files | **共享**：多个会话、多个 Agent 访问同一份数据 | 客户管理（永久保存，和 S3 桶双向同步） | microVM | 是 | 既要用文件操作、又要用 S3 API 访问的数据集 |
| 自带（BYO） | Amazon EFS | **共享**：多个会话、多个 Agent 访问同一份数据 | 客户管理（保留到你删除它） | microVM | 是 | 共享的工具库、模型权重、多个 Agent 读写协作 |
