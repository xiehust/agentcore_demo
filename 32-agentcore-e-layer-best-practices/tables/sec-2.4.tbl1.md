---
title: "原表 sec-2.4.tbl1：两种计算类型"
type: table
source: ["§2.4"]
---

# 原表 sec-2.4.tbl1：两种计算类型

来源：§2.4 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[计算类型选 microVM（默认）还是 Instances](../decisions/microvm-or-instances.md#agentcore-e-layer-best-practices.s2.decision.microvm-or-instances)、[托管持久化存储：microVM 用 Session storage〔Preview〕，Inst…](../reference/feature.md#agentcore-e-layer-best-practices.s2.claim.managed-persistent-storage-by-type)、[microVM 单会话资源上限 2 vCPU / 8 GB](../reference/limit.md#agentcore-e-layer-best-practices.s2.claim.microvm-session-resource-limit)、[Instances 计算类型不支持自带 S3 Files / EFS，会报 Validatio…](../reference/limit.md#agentcore-e-layer-best-practices.s2.claim.instances-no-byo-filesystem)

|  | microVM（默认） | Instances |
|---|---|---|
| 一个会话是什么 | 一台 Firecracker microVM | 一台 EC2 托管实例，跑在客户自己的账号里 |
| 会话最长多久 | 8 小时（可以用同一 ID 恢复） | 14 天 |
| 单会话资源上限 | 2 vCPU / 8 GB | 由所选实例类型决定 |
| 托管持久化存储 | Session storage 〔Preview〕 | Capacity provider 上定义的 EBS 卷 |
| 自带文件系统（S3 Files / EFS） | 支持 | 不支持（会报 ValidationException） |
| 计费 | 按 CPU、内存的实际消耗，按秒计 | EC2 实例费加管理费 |
| 适合 | 交互式、突发、多租户的 Agent | 要跑好几天的自动化任务、多个 Agent 在同一台实例上协作、需要特定实例类型 |
