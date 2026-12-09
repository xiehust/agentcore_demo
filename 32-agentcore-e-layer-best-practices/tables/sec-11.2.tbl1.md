---
title: "原表 sec-11.2.tbl1：算例：和每用户一台常驻 EC2 对比"
type: table
source: ["§11.2"]
---

# 原表 sec-11.2.tbl1：算例：和每用户一台常驻 EC2 对比

来源：§11.2 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[算例 场景 A（工作日深度会话）：Runtime V2 对比每用户一台常驻 EC2（单用户每月…](../estimates/v2-vs-ec2-scenario-a.md#agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a)、[算例 场景 B（定时自主任务）：Runtime V2 对比每用户一台常驻 EC2（单用户每月计…](../estimates/v2-vs-ec2-scenario-b.md#agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-b)、[算例 场景 A 的下调上界：计入 V2 空闲回收后总价降到 $10.40（推断）](../estimates/scenario-a-idle-reclaim-bound.md#agentcore-e-layer-best-practices.s11.estimate.scenario-a-idle-reclaim-bound)、[EC2 对比选型偏大会夸大节省比例](../pitfalls/ec2-sizing-inflates-savings.md#agentcore-e-layer-best-practices.s11.pitfall.ec2-sizing-inflates-savings)

|  | 场景 A：工作日深度会话 | 场景 B：定时自主任务 |
|---|---|---|
| 用户行为 | 每天 1 个会话 × 8 小时 × 22 天；CPU 活跃 40%；平均内存 1 GB | 工作时间每 2 小时一次，每天 4 次 × 20 分钟 × 22 天；CPU 活跃 80%；平均内存 2 GB |
| 会话时长 | 176 h | 29.3 h |
| vCPU-h（按 1 vCPU 活跃） | 176 × 40% = 70.4 | 29.3 × 80% = 23.5 |
| GB-h | 176 × 1.0 = 176 | 29.3 × 2.0 = 58.7 |
| **AgentCore V2** | 70.4 × 0.1276 + 176 × 0.0169 = **$11.96** | 23.5 × 0.1276 + 58.7 × 0.0169 = **$3.99** |
| AgentCore V1（参考） | $7.96 | $2.65 |
| 常驻 EC2 | t4g.large $49.06 + gp3 30 GB $2.40 + 公网 IPv4 $3.65 = **$55.11** | t4g.small $12.26 + $2.40 + $3.65 = **$18.31** |
| **节省（V2 对 EC2）** | **78.3%** | **78.2%** |
| 100 用户每月 | $1,196 对 $5,511 | $399 对 $1,831 |
