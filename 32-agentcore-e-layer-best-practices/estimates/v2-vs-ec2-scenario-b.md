---
title: "算例 场景 B（定时自主任务）：Runtime V2 对比每用户一台常驻 EC2（单用户每月计算费用）"
type: estimate
id: agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-b
chapter: s11
basis: official
tags: [estimate, volatile]
source: ["§11.2", "§11.1"]
as_of: "2026-10-28"
---

# <a id="agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-b"></a>算例 场景 B（定时自主任务）：Runtime V2 对比每用户一台常驻 EC2（单用户每月计算费用）
`官方` `易变：使用前复核` · 来源：§11.2、§11.1（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28 · 适用：us-east-1、Runtime V2
计算器：[v2-vs-ec2-scenario-b.py](v2-vs-ec2-scenario-b.py) · 原表：[sec-11.2.tbl1](../tables/sec-11.2.tbl1.md)、[sec-11.1.tbl1](../tables/sec-11.1.tbl1.md) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-b render: paraphrase -->
**算什么**：场景 B（定时自主任务）下，单用户每月的计算费用，对比 Runtime V2 与每用户一台常驻 EC2。

**结论**：Runtime V2 为 3.99 USD/用户/月，EC2 方案 `ec2_month` 为 18.31 USD/月，`savings_vs_ec2` 为 0.782。Runtime V1 为 `v1_month` 2.65 USD/用户/月。按 100 个用户算，`agentcore_v2_100_users` 为 399 USD/月，`ec2_100_users` 为 1831 USD/月。

**关键输入**：每天 4 次、每次 20 分钟、每月 22 天，对应 `session_hours` 29.3 h、`vcpu_hours` 23.5 vCPU-h、`gb_hours` 58.7 GB-h；`cpu_active_ratio` 0.8、`mem_gb` 2.0 GB；V2 单价 0.1276 USD/vCPU-h 和 0.0169 USD/GB-h；EC2 由实例 12.26、EBS 2.4、IPv4 3.65（USD/月）组成。

**假设**：只比较计算费用，模型 token、Memory、Gateway、日志、数据传输两种方案都要付，不计入；EC2 按每用户一台实例、730 小时常驻计算，价格来自 Price List API；假设活跃时只用 1 个 vCPU；没有计入 AgentCore 计费里包含的系统开销（AWS 未公布具体数值）、EC2 的 t4g 突发积分超额费用和运维人力。

**敏感性**：活跃时用 2 个 vCPU，CPU 费用翻倍。场景 B 用 t4g.small（2 GiB），几乎没有余量。

## 输入

| 参数 | 默认值 | 单位 | 素材原文 |
|---|---|---|---|
| `sessions_per_day` | 4 | 次/天 | §11.2：用户行为 \| 工作时间每 2 小时一次，每天 4 次 × 20 分钟 × 22 天；CPU 活跃 80%；平均内存 2 GB |
| `session_minutes` | 20 | min | §11.2：用户行为 \| 工作时间每 2 小时一次，每天 4 次 × 20 分钟 × 22 天；CPU 活跃 80%；平均内存 2 GB |
| `days` | 22 | 天 | §11.2：用户行为 \| 工作时间每 2 小时一次，每天 4 次 × 20 分钟 × 22 天；CPU 活跃 80%；平均内存 2 GB |
| `cpu_active_ratio` | 0.8 | ratio | §11.2：用户行为 \| 工作时间每 2 小时一次，每天 4 次 × 20 分钟 × 22 天；CPU 活跃 80%；平均内存 2 GB |
| `mem_gb` | 2.0 | GB | §11.2：用户行为 \| 工作时间每 2 小时一次，每天 4 次 × 20 分钟 × 22 天；CPU 活跃 80%；平均内存 2 GB |
| `price_vcpu_h` | 0.1276 | USD/vCPU-h | §11.2：AgentCore V2 \| 23.5 × 0.1276 + 58.7 × 0.0169 = $3.99 |
| `price_gb_h` | 0.0169 | USD/GB-h | §11.2：AgentCore V2 \| 23.5 × 0.1276 + 58.7 × 0.0169 = $3.99 |
| `price_v1_vcpu_h` | 0.0895 | USD/vCPU-h | §11.1：Runtime microVM V1 \| $0.0895 / vCPU-h \| $0.00945 / GB-h |
| `price_v1_gb_h` | 0.00945 | USD/GB-h | §11.1：Runtime microVM V1 \| $0.0895 / vCPU-h \| $0.00945 / GB-h |
| `ec2_instance_month` | 12.26 | USD/月 | §11.2：常驻 EC2 \| t4g.small $12.26 + $2.40 + $3.65 = $18.31 |
| `ebs_month` | 2.4 | USD/月 | §11.2：常驻 EC2 \| t4g.small $12.26 + $2.40 + $3.65 = $18.31 |
| `ipv4_month` | 3.65 | USD/月 | §11.2：常驻 EC2 \| t4g.small $12.26 + $2.40 + $3.65 = $18.31 |
| `users` | 100 | 用户 | §11.2：100 用户每月 \| $399 对 $1,831 |

## 公式

```text
result = sessions_per_day * session_minutes / 60 * days * cpu_active_ratio * price_vcpu_h + sessions_per_day * session_minutes / 60 * days * mem_gb * price_gb_h
session_hours = sessions_per_day * session_minutes / 60 * days
vcpu_hours = sessions_per_day * session_minutes / 60 * days * cpu_active_ratio
gb_hours = sessions_per_day * session_minutes / 60 * days * mem_gb
ec2_month = ec2_instance_month + ebs_month + ipv4_month
savings_vs_ec2 = 1 - result / (ec2_instance_month + ebs_month + ipv4_month)
v1_month = sessions_per_day * session_minutes / 60 * days * cpu_active_ratio * price_v1_vcpu_h + sessions_per_day * session_minutes / 60 * days * mem_gb * price_v1_gb_h
agentcore_v2_100_users = result * users
ec2_100_users = (ec2_instance_month + ebs_month + ipv4_month) * users
```
（结果保留 2 位小数）

## 假设
<!-- unit: agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-b render: verbatim -->
- 只比较计算费用，模型 token、Memory、Gateway、日志、数据传输两种方案都要付，不计入；
- EC2 方案按每个用户一台实例、730 小时常驻计算，价格来自 Price List API；
- 假设活跃时只用 1 个 vCPU；
- 没有计入 AgentCore 计费里包含的系统开销（AWS 未公布具体数值）、EC2 的 t4g 突发积分超额费用、EC2 方案的运维人力；

## 敏感性
<!-- unit: agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-b render: verbatim -->
- 活跃时用 2 个 vCPU，CPU 费用翻倍；
- 场景 B 用 t4g.small（2 GiB），几乎没有余量；

## 运行

```bash
python3 estimates/v2-vs-ec2-scenario-b.py
python3 estimates/v2-vs-ec2-scenario-b.py --json
python3 estimates/v2-vs-ec2-scenario-b.py --param sessions_per_day=<value>
python3 estimates/v2-vs-ec2-scenario-b.py --selftest
```
