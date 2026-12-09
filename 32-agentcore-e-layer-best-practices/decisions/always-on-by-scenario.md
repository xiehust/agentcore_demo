---
title: "7×24 的四种场景分别怎么做"
type: decision
id: agentcore-e-layer-best-practices.s2.decision.always-on-by-scenario
chapter: s2
basis: inference
tags: [decision, escalate-if-unclear]
source: ["§2.3"]
---

# <a id="agentcore-e-layer-best-practices.s2.decision.always-on-by-scenario"></a>7×24 的四种场景分别怎么做
`escalate: if_unclear（意图不明确时问人）` `推断` · 来源：§2.3（从 Demo 到 10 万用户：AgentC…）
相关：另见：[超过 8 小时的长任务：按检查点由后端以同一 Session ID 续跑（推断）](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.long-task-checkpoint-resume)、另见 §2.4 · 原表：[sec-2.3.tbl1](../tables/sec-2.3.tbl1.md) · 被引用于：[计算类型选 microVM（默认）还是 Instances](microvm-or-instances.md#agentcore-e-layer-best-practices.s2.decision.microvm-or-instances) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.decision.always-on-by-scenario,agentcore-e-layer-best-practices.s2.claim.long-task-checkpoint-resume render: paraphrase -->
**问题**：交互式对话、超过 8 小时的长任务、无人值守的定时任务、单个实例需连续运行数天，分别怎么实现 7×24？

**选项**：
- `interactive`：状态持续外置；同一 Session ID 再次调用即由新实例接续，无需单台实例长期运行
  - 适用：交互式对话
  - 代价：素材未给出代价
- `long-task-checkpoint`：按步骤写检查点；实例回收后由后端以同一 Session ID 从检查点续跑〔推断〕
  - 适用：超过 8 小时的长任务
  - 代价：素材未给出代价
- `scheduled`：EventBridge Scheduler 按时触发后端，后端以对应用户的 Session ID 调用 Runtime（例如每天早上生成日报）〔推断〕
  - 适用：无人值守的定时任务
  - 代价：素材未给出代价
- `instances`：选择 Instances 计算类型，会话最长 14 天
  - 适用：单个实例需连续运行数天
  - 代价：素材未给出代价

**推荐**：按场景选做法（见各选项的适用场景）（推断）
