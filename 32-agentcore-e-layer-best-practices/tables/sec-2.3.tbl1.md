---
title: "原表 sec-2.3.tbl1：7×24 运行：多台 microVM 接续同一会话"
type: table
source: ["§2.3"]
---

# 原表 sec-2.3.tbl1：7×24 运行：多台 microVM 接续同一会话

来源：§2.3 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[7×24 的四种场景分别怎么做](../decisions/always-on-by-scenario.md#agentcore-e-layer-best-practices.s2.decision.always-on-by-scenario)

| 场景 | 做法 |
|---|---|
| 交互式对话 | 状态持续外置；同一 Session ID 再次调用即由新实例接续，无需单台实例长期运行 |
| 超过 8 小时的长任务 | 按步骤写检查点；实例回收后由后端以同一 Session ID 从检查点续跑〔推断〕 |
| 无人值守的定时任务 | EventBridge Scheduler 按时触发后端，后端以对应用户的 Session ID 调用 Runtime（例如每天早上生成日报）〔推断〕 |
| 单个实例需连续运行数天 | 选择 Instances 计算类型，会话最长 14 天（[2.4](§2.4)） |
