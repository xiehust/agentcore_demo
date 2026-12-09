---
title: "算例 场景 A 的下调上界：计入 V2 空闲回收后总价降到 $10.40（推断）"
type: estimate
id: agentcore-e-layer-best-practices.s11.estimate.scenario-a-idle-reclaim-bound
chapter: s11
basis: inference
tags: [estimate, volatile]
source: ["§11.2"]
as_of: "2026-10-28"
---

# <a id="agentcore-e-layer-best-practices.s11.estimate.scenario-a-idle-reclaim-bound"></a>算例 场景 A 的下调上界：计入 V2 空闲回收后总价降到 $10.40（推断）
`推断` `易变：使用前复核` · 来源：§11.2（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28 · 适用：us-east-1、Runtime V2
计算器：[scenario-a-idle-reclaim-bound.py](scenario-a-idle-reclaim-bound.py) · 相关：另见：[算例 场景 A（工作日深度会话）：Runtime V2 对比每用户一台常驻 EC2（单用户每月…](v2-vs-ec2-scenario-a.md#agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a) · 原表：[sec-11.2.tbl1](../tables/sec-11.2.tbl1.md) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.estimate.scenario-a-idle-reclaim-bound,agentcore-e-layer-best-practices.s11.estimate.v2-vs-ec2-scenario-a render: paraphrase -->
**算什么**：推断：在场景 A 的基础上计入 V2 空闲回收后，总价能降到多少，这是下调的上界。

**结论**：总价降到 10.4 USD/用户/月，其中内存费用 `mem_cost` 为 1.41 USD/用户/月，相对 EC2 的 `ec2_month` 55.11 USD/月，`savings_vs_ec2` 为 0.811。实际值在 10.40 和 11.96 USD/用户/月之间。

**关键输入**：`session_hours` 176 h、`cpu_active_ratio` 0.4、`idle_ratio` 0.6、`mem_gb` 1.0 GB、`mem_floor_mb` 128 MB；V2 单价 0.1276 USD/vCPU-h 和 0.0169 USD/GB-h。

**假设**：CPU 不活跃的 60% 时间全是真空闲，内存都降到 128 MB 的计费下限，所以这是上界；I/O 等待期间内存照常计费，只有真正空闲超过 120 秒才回收；128 MB 按 1024 进制折算为 GB，这是抽取时为复算 1.41 USD 所作的换算，素材未写；只比较计算费用，模型 token、Memory、Gateway、日志、数据传输两种方案都要付，不计入；假设活跃时只用 1 个 vCPU。

## 输入

| 参数 | 默认值 | 单位 | 素材原文 |
|---|---|---|---|
| `session_hours` | 176 | h | §11.2：会话时长 \| 176 h |
| `cpu_active_ratio` | 0.4 | ratio | §11.2：vCPU-h（按 1 vCPU 活跃） \| 176 × 40% = 70.4 |
| `idle_ratio` | 0.6 | ratio | §11.2：如果假设 CPU 不活跃的 60% 时间全是真空闲、内存都降到 128 MB 的计费下限，内存费用降到 $1.41，总价降到 $10.40，节省 81.1%。 |
| `mem_gb` | 1.0 | GB | §11.2：上表按全程 1 GB 计算，没有算 V2 的空闲回收。I/O 等待期间内存照常计费，只有真正空闲超过 120 秒才回收。 |
| `mem_floor_mb` | 128 | MB | §11.2：如果假设 CPU 不活跃的 60% 时间全是真空闲、内存都降到 128 MB 的计费下限，内存费用降到 $1.41，总价降到 $10.40，节省 81.1%。 |
| `price_vcpu_h` | 0.1276 | USD/vCPU-h | §11.2：AgentCore V2 \| 70.4 × 0.1276 + 176 × 0.0169 = $11.96 |
| `price_gb_h` | 0.0169 | USD/GB-h | §11.2：AgentCore V2 \| 70.4 × 0.1276 + 176 × 0.0169 = $11.96 |
| `ec2_month` | 55.11 | USD/月 | §11.2：常驻 EC2 \| t4g.large $49.06 + gp3 30 GB $2.40 + 公网 IPv4 $3.65 = $55.11 |

## 公式

```text
result = session_hours * cpu_active_ratio * price_vcpu_h + session_hours * (cpu_active_ratio * mem_gb + idle_ratio * mem_floor_mb / 1024) * price_gb_h
mem_cost = session_hours * (cpu_active_ratio * mem_gb + idle_ratio * mem_floor_mb / 1024) * price_gb_h
savings_vs_ec2 = 1 - result / ec2_month
```
（结果保留 2 位小数）

## 假设
<!-- unit: agentcore-e-layer-best-practices.s11.estimate.scenario-a-idle-reclaim-bound render: verbatim -->
- CPU 不活跃的 60% 时间全是真空闲，内存都降到 128 MB 的计费下限；这是上界，实际值在 $10.40 和 $11.96 之间；
- I/O 等待期间内存照常计费，只有真正空闲超过 120 秒才回收；
- 128 MB 按 1024 进制折算为 GB（抽取时为复算 $1.41 所作的换算，素材未写）；
- 只比较计算费用，模型 token、Memory、Gateway、日志、数据传输两种方案都要付，不计入；
- 假设活跃时只用 1 个 vCPU；

## 运行

```bash
python3 estimates/scenario-a-idle-reclaim-bound.py
python3 estimates/scenario-a-idle-reclaim-bound.py --json
python3 estimates/scenario-a-idle-reclaim-bound.py --param session_hours=<value>
python3 estimates/scenario-a-idle-reclaim-bound.py --selftest
```
