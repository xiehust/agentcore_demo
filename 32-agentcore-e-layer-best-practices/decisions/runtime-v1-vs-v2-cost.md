---
title: "Runtime 平台版本 V1 还是 V2（成本视角）"
type: decision
id: agentcore-e-layer-best-practices.s11.decision.runtime-v1-vs-v2-cost
chapter: s11
basis: official
tags: [decision, escalate-if-unclear, volatile]
source: ["§11.1", "§11", "§11.3"]
as_of: "2026-10-28"
---

# <a id="agentcore-e-layer-best-practices.s11.decision.runtime-v1-vs-v2-cost"></a>Runtime 平台版本 V1 还是 V2（成本视角）
`escalate: if_unclear（意图不明确时问人）` `官方` `易变：使用前复核` · 来源：§11.1、§11、§11.3（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28 · 适用：us-east-1
相关：另见：[AgentCore 计算单价表（us-east-1，2026-10-28 核实）](../reference/price.md#agentcore-e-layer-best-practices.s11.claim.agentcore-unit-prices)、验证方法：[上线前检查清单 · 配额与成本](../checks/prelaunch-quota-cost.md#agentcore-e-layer-best-practices.s12.check.prelaunch-quota-cost) · 原表：[sec-11.1.tbl1](../tables/sec-11.1.tbl1.md)、[sec-11.3.tbl1](../tables/sec-11.3.tbl1.md) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.decision.runtime-v1-vs-v2-cost,agentcore-e-layer-best-practices.s11.claim.agentcore-unit-prices,agentcore-e-layer-best-practices.s12.check.prelaunch-quota-cost render: paraphrase -->
**问题**：Runtime 用 V1 还是 V2 平台版本，成本上怎么取舍？

**选项**：
- `v1`：用 Runtime microVM V1（$0.0895 / vCPU-h、$0.00945 / GB-h）
  - 代价：V1 没有会话中途回收内存的能力；空闲时内存一直按工作集计费
- `v2`：用 Runtime microVM V2（按量 $0.1276 / vCPU-h、$0.0169 / GB-h）
  - 代价：单价更高（CPU 高 42.6%，内存高 78.8%），换来的是更稳定的冷启动和会话中途的内存回收

**推荐**：用 V2，并及时释放大对象（V2 会回收已释放的内存）；为客户测算成本时按客户实际要用的平台版本取价（建议）

**何时问人**：为客户测算成本时，要按客户实际要用的平台版本取价
