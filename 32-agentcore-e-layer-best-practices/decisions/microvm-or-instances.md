---
title: "计算类型选 microVM（默认）还是 Instances"
type: decision
id: agentcore-e-layer-best-practices.s2.decision.microvm-or-instances
chapter: s2
basis: official
tags: [decision, escalate-if-unclear, volatile]
source: ["§2.4"]
---

# <a id="agentcore-e-layer-best-practices.s2.decision.microvm-or-instances"></a>计算类型选 microVM（默认）还是 Instances
`escalate: if_unclear（意图不明确时问人）` `官方` `易变：使用前复核` · 来源：§2.4（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见：[7×24 的四种场景分别怎么做](always-on-by-scenario.md#agentcore-e-layer-best-practices.s2.decision.always-on-by-scenario) · 原表：[sec-2.4.tbl1](../tables/sec-2.4.tbl1.md) · 被引用于：[托管持久化存储：microVM 用 Session storage〔Preview〕，Inst…](../reference/feature.md#agentcore-e-layer-best-practices.s2.claim.managed-persistent-storage-by-type)、[microVM 单会话资源上限 2 vCPU / 8 GB](../reference/limit.md#agentcore-e-layer-best-practices.s2.claim.microvm-session-resource-limit)、[Instances 计算类型不支持自带 S3 Files / EFS，会报 Validatio…](../reference/limit.md#agentcore-e-layer-best-practices.s2.claim.instances-no-byo-filesystem) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.decision.microvm-or-instances,agentcore-e-layer-best-practices.s2.decision.always-on-by-scenario render: paraphrase -->
**问题**：Runtime 会话用 microVM（默认）计算类型还是 Instances 计算类型？

**选项**：
- `microvm`：一个会话是一台 Firecracker microVM（默认）；按 CPU、内存的实际消耗按秒计费；支持自带文件系统（S3 Files / EFS）
  - 适用：交互式、突发、多租户的 Agent
  - 代价：会话最长 8 小时（可以用同一 ID 恢复）；单会话资源上限 2 vCPU / 8 GB
- `instances`：一个会话是一台 EC2 托管实例，跑在客户自己的账号里；资源由所选实例类型决定；托管持久化存储是 Capacity provider 上定义的 EBS 卷
  - 适用：要跑好几天的自动化任务、多个 Agent 在同一台实例上协作、需要特定实例类型
  - 代价：不支持自带文件系统（S3 Files / EFS，会报 ValidationException）；计费为 EC2 实例费加管理费

**推荐**：交互式、突发、多租户的 Agent 用默认的 microVM；要跑好几天的自动化任务、多 Agent 同实例协作、需要特定实例类型时用 Instances（会话最长 14 天）（官方）

**何时问人**：取决于单个会话要连续运行多久、是否需要特定实例类型或自带文件系统
