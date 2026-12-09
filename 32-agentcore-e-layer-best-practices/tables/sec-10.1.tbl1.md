---
title: "原表 sec-10.1.tbl1：三个关键时序"
type: table
source: ["§10.1"]
---

# 原表 sec-10.1.tbl1：三个关键时序

来源：§10.1 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[时序二：第二天回来，历史从 DynamoDB 读，新 microVM 再走一遍 ④–⑧](../reference/behavior.md#agentcore-e-layer-best-practices.s10.claim.next-day-return)、[时序三：对话中途 microVM 被回收，WebSocket 断开](../pitfalls/mid-conversation-reclaim.md#agentcore-e-layer-best-practices.s10.pitfall.mid-conversation-reclaim)、[重连超过 5 分钟才提示中断；在途工具调用幂等或可从检查点继续（推断）](../checks/reconnect-timeout-idempotent-tools.md#agentcore-e-layer-best-practices.s10.check.reconnect-timeout-idempotent-tools)

| 时序 | 发生了什么 | 关键点 |
|---|---|---|
| **时序二：第二天回来** | 前一天的 microVM 已经被回收。用户打开对话列表，接入层直接从 DynamoDB 读历史，不需要唤醒 microVM。发送后续消息时，用同一个 Session ID 调用，平台新起一台 microVM，再走一遍图 16 的 ④–⑧ | 对话历史以 DynamoDB 为准；工作区文件和 SQLite 从持久化层恢复，用户感觉不到中间换过一台机器 |
| **时序三：对话中途 microVM 被回收** | 空闲超时、发版、崩溃，都按回收处理。客户端发现 WebSocket 断开后先冻结界面，再按逐次加长的间隔重连，间隔最长 30 秒。重连时用同一个 Session ID，触发冷启动恢复 | 超过 5 分钟还没恢复，才提示"响应已中断"。正在执行的工具调用要设计成幂等的，或者能从检查点继续 〔推断〕 |
