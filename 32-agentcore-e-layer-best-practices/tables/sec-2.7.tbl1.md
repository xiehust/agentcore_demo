---
title: "原表 sec-2.7.tbl1：需要事先知道的配额"
type: table
source: ["§2.7"]
---

# 原表 sec-2.7.tbl1：需要事先知道的配额

来源：§2.7 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[每账号活跃会话数：us-east-1 / us-west-2 为 5,000，其他 Regio…](../reference/quota.md#agentcore-e-layer-best-practices.s2.claim.quota-active-sessions)、[新会话创建 25 TPS、数据面 API 1,000 TPS（每账号，可提升）](../reference/quota.md#agentcore-e-layer-best-practices.s2.claim.quota-session-rate-and-tps)、[同步请求超时 15 分钟，不可提升；更长的任务走异步，最长 8 小时](../reference/limit.md#agentcore-e-layer-best-practices.s2.claim.limit-sync-request-timeout)、[流式连接 60 分钟、payload 100 MB、容器镜像 2 GB，均不可提升](../reference/limit.md#agentcore-e-layer-best-practices.s2.claim.limits-stream-payload-image)

| 配额 | 默认值 | 能否提升 |
|---|---|---|
| 每账号活跃会话数 | us-east-1、us-west-2 为 5,000，其他 Region 为 2,500 | 可以 |
| 新会话创建速率 | 每账号 25 TPS | 可以 |
| 数据面 API 速率（InvokeAgentRuntime 等共享） | 每账号 1,000 TPS | 可以 |
| 同步请求超时 | 15 分钟 | 不可以（更长的任务走异步，最长 8 小时） |
| 流式连接最长时长 | 60 分钟 | 不可以 |
| 请求、响应的 payload 大小 | 100 MB | 不可以 |
| 容器镜像大小 | 2 GB | 不可以 |
