---
title: "算例 场景 A（工作日深度会话）：Runtime V2 对比每用户一台常驻 EC2（单用户每月计算费用）"
type: estimate
id: agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a
chapter: s11
basis: official
tags: [estimate, volatile]
source: ["§11.2", "§11.1"]
as_of: "2026-10-28"
---

# <a id="agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a"></a>算例 场景 A（工作日深度会话）：Runtime V2 对比每用户一台常驻 EC2（单用户每月计算费用）
`官方` `易变：使用前复核` · 来源：§11.2、§11.1（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28 · 适用：us-east-1、Runtime V2
计算器：[v2-vs-ec2-scenario-a.py](v2-vs-ec2-scenario-a.py) · 原表：[sec-11.2.tbl1](../tables/sec-11.2.tbl1.md)、[sec-11.1.tbl1](../tables/sec-11.1.tbl1.md) · 被引用于：[算例 场景 A 的下调上界：计入 V2 空闲回收后总价降到 $10.40（推断）](scenario-a-idle-reclaim-bound.md#agentcore-e-layer-best-practices.s11.estimate.scenario-a-idle-reclaim-bound)、[EC2 对比选型偏大会夸大节省比例](../pitfalls/ec2-sizing-inflates-savings.md#agentcore-e-layer-best-practices.s11.pitfall.ec2-sizing-inflates-savings) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a render: paraphrase -->
**算什么**：场景 A（工作日深度会话）下，单用户每月的计算费用，对比 Runtime V2 与每用户一台常驻 EC2。

**结论**：Runtime V2 为 11.96 USD/用户/月，EC2 方案 `ec2_month` 为 55.11 USD/月，`savings_vs_ec2` 为 0.783。Runtime V1 为 `v1_month` 7.96 USD/用户/月。按 100 个用户算，`agentcore_v2_100_users` 为 1196 USD/月，`ec2_100_users` 为 5511 USD/月。

**关键输入**：`session_hours` 176 h、`cpu_active_ratio` 0.4、`mem_gb` 1.0 GB；V2 单价 0.1276 USD/vCPU-h 和 0.0169 USD/GB-h；EC2 由实例 49.06、EBS 2.4、IPv4 3.65（USD/月）组成。

**假设**：只比较计算费用，模型 token、Memory、Gateway、日志、数据传输两种方案都要付，不计入；EC2 按每用户一台实例、730 小时常驻计算，价格来自 Price List API；假设活跃时只用 1 个 vCPU；没有计入 AgentCore 计费里包含的系统开销（AWS 未公布具体数值）、EC2 的 t4g 突发积分超额费用和运维人力。

**敏感性**：活跃时用 2 个 vCPU，CPU 费用翻倍。改用 t4g.medium（4 GiB，0.0336 USD/h）时，`ec2_t4g_medium_month` 为 30.58 USD/月，`savings_vs_t4g_medium` 降到 0.61，即约 61%。

## 输入

| 参数 | 默认值 | 单位 | 素材原文 |
|---|---|---|---|
| `session_hours` | 176 | h | §11.2：会话时长 \| 176 h |
| `cpu_active_ratio` | 0.4 | ratio | §11.2：vCPU-h（按 1 vCPU 活跃） \| 176 × 40% = 70.4 |
| `mem_gb` | 1.0 | GB | §11.2：GB-h \| 176 × 1.0 = 176 |
| `price_vcpu_h` | 0.1276 | USD/vCPU-h | §11.2：AgentCore V2 \| 70.4 × 0.1276 + 176 × 0.0169 = $11.96 |
| `price_gb_h` | 0.0169 | USD/GB-h | §11.2：AgentCore V2 \| 70.4 × 0.1276 + 176 × 0.0169 = $11.96 |
| `price_v1_vcpu_h` | 0.0895 | USD/vCPU-h | §11.1：Runtime microVM V1 \| $0.0895 / vCPU-h \| $0.00945 / GB-h |
| `price_v1_gb_h` | 0.00945 | USD/GB-h | §11.1：Runtime microVM V1 \| $0.0895 / vCPU-h \| $0.00945 / GB-h |
| `ec2_instance_month` | 49.06 | USD/月 | §11.2：常驻 EC2 \| t4g.large $49.06 + gp3 30 GB $2.40 + 公网 IPv4 $3.65 = $55.11 |
| `ebs_month` | 2.4 | USD/月 | §11.2：常驻 EC2 \| t4g.large $49.06 + gp3 30 GB $2.40 + 公网 IPv4 $3.65 = $55.11 |
| `ipv4_month` | 3.65 | USD/月 | §11.2：常驻 EC2 \| t4g.large $49.06 + gp3 30 GB $2.40 + 公网 IPv4 $3.65 = $55.11 |
| `users` | 100 | 用户 | §11.2：100 用户每月 \| $1,196 对 $5,511 |
| `hours_month` | 730 | h | §11.2：只比较计算费用，模型 token、Memory、Gateway、日志、数据传输两种方案都要付，不计入。EC2 方案按每个用户一台实例、730 小时常驻计算，价格来自 Price List API。 |
| `t4g_medium_price_h` | 0.0336 | USD/h | §11.2：如果场景 A 改用 t4g.medium（4 GiB，$0.0336/h），EC2 是 $30.58，节省降到约 61%。 |

## 公式

```text
result = session_hours * cpu_active_ratio * price_vcpu_h + session_hours * mem_gb * price_gb_h
ec2_month = ec2_instance_month + ebs_month + ipv4_month
savings_vs_ec2 = 1 - result / (ec2_instance_month + ebs_month + ipv4_month)
v1_month = session_hours * cpu_active_ratio * price_v1_vcpu_h + session_hours * mem_gb * price_v1_gb_h
agentcore_v2_100_users = result * users
ec2_100_users = (ec2_instance_month + ebs_month + ipv4_month) * users
ec2_t4g_medium_month = t4g_medium_price_h * hours_month + ebs_month + ipv4_month
savings_vs_t4g_medium = 1 - result / (t4g_medium_price_h * hours_month + ebs_month + ipv4_month)
```
（结果保留 2 位小数）

## 假设
<!-- unit: agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a render: verbatim -->
- 只比较计算费用，模型 token、Memory、Gateway、日志、数据传输两种方案都要付，不计入；
- EC2 方案按每个用户一台实例、730 小时常驻计算，价格来自 Price List API；
- 假设活跃时只用 1 个 vCPU；
- 没有计入 AgentCore 计费里包含的系统开销（AWS 未公布具体数值）、EC2 的 t4g 突发积分超额费用、EC2 方案的运维人力；

## 敏感性
<!-- unit: agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a render: verbatim -->
- 活跃时用 2 个 vCPU，CPU 费用翻倍；
- 场景 A 改用 t4g.medium（4 GiB，$0.0336/h），EC2 是 $30.58，节省降到约 61%；

## 运行

```bash
python3 estimates/v2-vs-ec2-scenario-a.py
python3 estimates/v2-vs-ec2-scenario-a.py --json
python3 estimates/v2-vs-ec2-scenario-a.py --param session_hours=<value>
python3 estimates/v2-vs-ec2-scenario-a.py --selftest
```
