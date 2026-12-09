---
title: "原表 sec-11.3.tbl1：怎么写代码才能真正省钱"
type: table
source: ["§11.3"]
---

# 原表 sec-11.3.tbl1：怎么写代码才能真正省钱

来源：§11.3 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[Runtime 平台版本 V1 还是 V2（成本视角）](../decisions/runtime-v1-vs-v2-cost.md#agentcore-e-layer-best-practices.s11.decision.runtime-v1-vs-v2-cost)、[怎么写代码才能真正省钱：省钱做法一览](../reference/other.md#agentcore-e-layer-best-practices.s11.claim.cost-saving-practices)、[持续高负载的长任务：按量 microVM 还是 Runtime Instances + Sav…](../decisions/consumption-vs-instances.md#agentcore-e-layer-best-practices.s11.decision.consumption-vs-instances)

| 做法 | 省在哪里 |
|---|---|
| 正确上报 `/ping`，不让空闲会话活到 8 小时（[7.1](§7.1)） | 空闲会话的内存费，以及被占用的会话配额 |
| 用户登出时调用 `StopRuntimeSession`；Code Interpreter 和 Browser 用完马上停 | Runtime 15 分钟空闲尾巴的内存费；工具会话占用的配额，以及后台进程可能产生的消耗 |
| 用 V2，并及时释放大对象 | V2 会回收已释放的内存 |
| 确定性的工作用 `InvokeAgentRuntimeCommand`，不让 LLM 去做 | 模型 token，以及等模型的时间 |
| 持续高负载、要跑好几天的任务改用 Instances，叠加 Savings Plans | 长时间满负载时，按量计费不一定更便宜 |
| VPC 模式配 S3 gateway endpoint | NAT 网关处理镜像层流量的费用 |
