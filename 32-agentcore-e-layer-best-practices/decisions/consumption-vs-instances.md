---
title: "持续高负载的长任务：按量 microVM 还是 Runtime Instances + Savings Plans"
type: decision
id: agentcore-e-layer-best-practices.s11.decision.consumption-vs-instances
chapter: s11
basis: recommendation
tags: [decision, escalate-if-unclear, volatile]
source: ["§11.3", "§11.1", "§11"]
as_of: "2026-10-28"
---

# <a id="agentcore-e-layer-best-practices.s11.decision.consumption-vs-instances"></a>持续高负载的长任务：按量 microVM 还是 Runtime Instances + Savings Plans
`escalate: if_unclear（意图不明确时问人）` `建议` `易变：使用前复核` · 来源：§11.3、§11.1、§11（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28
相关：另见：[Runtime Instances：EC2 按需价 + 管理费（12%，G 系列 7.8%）](../reference/price.md#agentcore-e-layer-best-practices.s11.claim.runtime-instances-pricing) · 原表：[sec-11.3.tbl1](../tables/sec-11.3.tbl1.md)、[sec-11.1.tbl1](../tables/sec-11.1.tbl1.md) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.decision.consumption-vs-instances,agentcore-e-layer-best-practices.s11.claim.runtime-instances-pricing render: paraphrase -->
**问题**：持续高负载、要跑好几天的任务，继续用按量计费的 microVM，还是改用 Runtime Instances？

**选项**：
- `consumption`：用按会话实际消耗的 CPU 和内存计费的 microVM
  - 适用：Agent 大部分时间在等模型返回、等工具调用、等用户输入
  - 代价：长时间满负载时，按量计费不一定更便宜
- `instances`：改用 Runtime Instances，叠加 Savings Plans
  - 适用：持续高负载、要跑好几天的任务
  - 代价：EC2 按需价之外还有管理费（EC2 公开按需价的 12%，G 系列为 7.8%）；Savings Plans、预留实例、ODCR 只适用于 EC2 部分，不适用于管理费；EBS 卷在会话停止期间也计费

**推荐**：持续高负载、要跑好几天的任务改用 Instances，叠加 Savings Plans（建议）

**何时问人**：取决于任务是否长时间满负载
