---
title: "原表 sec-11.1.tbl1：价格（us-east-1，2026-10-28 核实）"
type: table
source: ["§11.1"]
---

# 原表 sec-11.1.tbl1：价格（us-east-1，2026-10-28 核实）

来源：§11.1 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[profile 存在 S3，按 S3 Standard 计费；cookie 按网站设定的有效期…](../reference/price.md#agentcore-e-layer-best-practices.s9.claim.profile-storage-billing)、[AgentCore 计算单价表（us-east-1，2026-10-28 核实）](../reference/price.md#agentcore-e-layer-best-practices.s11.claim.agentcore-unit-prices)、[Runtime V2 committed baseline：$0.0997 / vCPU-h、…](../reference/price.md#agentcore-e-layer-best-practices.s11.claim.v2-committed-baseline-price)、[Browser 和 Code Interpreter 的计费规则：内存按每秒峰值，无后台进程时…](../reference/price.md#agentcore-e-layer-best-practices.s11.claim.browser-code-interpreter-billing)、[Runtime Instances：EC2 按需价 + 管理费（12%，G 系列 7.8%）](../reference/price.md#agentcore-e-layer-best-practices.s11.claim.runtime-instances-pricing)、[Session storage 公开预览期间不收费，GA 价格未公布](../reference/price.md#agentcore-e-layer-best-practices.s11.claim.session-storage-pricing)、[Runtime 平台版本 V1 还是 V2（成本视角）](../decisions/runtime-v1-vs-v2-cost.md#agentcore-e-layer-best-practices.s11.decision.runtime-v1-vs-v2-cost)、[算例 场景 A（工作日深度会话）：Runtime V2 对比每用户一台常驻 EC2（单用户每月…](../estimates/v2-vs-ec2-scenario-a.md#agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a)、[算例 场景 B（定时自主任务）：Runtime V2 对比每用户一台常驻 EC2（单用户每月计…](../estimates/v2-vs-ec2-scenario-b.md#agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-b)、[持续高负载的长任务：按量 microVM 还是 Runtime Instances + Sav…](../decisions/consumption-vs-instances.md#agentcore-e-layer-best-practices.s11.decision.consumption-vs-instances)

| 项目 | CPU | 内存 | 说明 |
|---|---|---|---|
| Runtime microVM **V2**（按量） | $0.1276 / vCPU-h | $0.0169 / GB-h | Price List API：`Runtime:Consumption-based:vCPU-v2` / `Memory-v2` |
| Runtime microVM V2（committed baseline） | $0.0997 / vCPU-h | $0.0132 / GB-h | 比按量低 21.9%。价格页写"launching by October 2026"，核实时 Price List API 里还没有这一项 |
| Runtime microVM V1 | $0.0895 / vCPU-h | $0.00945 / GB-h | V1 没有会话中途回收内存的能力 |
| Browser | $0.0895 / vCPU-h | $0.00945 / GB-h | 内存按截至每一秒的峰值计；没有其他后台进程时，I/O 等待和空闲不计费；profile 按 S3 Standard 计费 |
| Code Interpreter | $0.0895 / vCPU-h | $0.00945 / GB-h | 计费规则同 Browser |
| Runtime Instances | EC2 按需价 + 管理费：管理费是 EC2 公开按需价的 12%，G 系列（含 gr6）为 7.8% |  | 按实例小时计，最少约 1 分钟；Savings Plans、预留实例、按需容量预留（ODCR）适用于 EC2 部分，不适用于管理费；EBS 卷在会话停止期间也计费 |
| Session storage | 公开预览期间不收费 |  | GA 后的价格未公布 |
