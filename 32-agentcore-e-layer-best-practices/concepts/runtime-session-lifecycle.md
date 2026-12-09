---
title: "Runtime 会话生命周期（microVM 计算类型）"
type: concept
id: agentcore-e-layer-best-practices.s2.concept.runtime-session-lifecycle
chapter: s2
basis: official
tags: [concept]
aliases: [Active, Idle, Stopped, runtimeSessionId]
source: ["§2.1"]
---

# <a id="agentcore-e-layer-best-practices.s2.concept.runtime-session-lifecycle"></a>Runtime 会话生命周期（microVM 计算类型）
`官方` · 来源：§2.1（从 Demo 到 10 万用户：AgentC…）
别名：`Active`、`Idle`、`Stopped`、`runtimeSessionId` · 被引用于：[Session ID 至少 33 个字符](../reference/limit.md#agentcore-e-layer-best-practices.s2.claim.session-id-min-length)、[后台任务要靠 /ping 返回 HealthyBusy 自己报告"还在忙"](../reference/api.md#agentcore-e-layer-best-practices.s2.claim.ping-healthybusy)、[进入 Stopped 的四种情况：空闲超时、maxLifetime、StopRuntimeSe…](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.microvm-stop-triggers)、[同一 Session ID 再次调用会新起 microVM：会话还在，内存和本地盘没了](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.session-resume-new-microvm)、[会话创建或销毁中再发操作返回 HTTP 409 RetryableConflictExcept…](../pitfalls/retryable-conflict-409.md#agentcore-e-layer-best-practices.s2.pitfall.retryable-conflict-409) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.concept.runtime-session-lifecycle render: verbatim -->
后端第一次用某个 runtimeSessionId 调用时，平台为这个会话分配一台独立的 microVM（CPU、内存、文件系统都和其他会话隔离），之后用同一个 ID 调用都路由到这台 microVM；会话在 Active（处理请求 / 执行命令）与 Idle（内存和本地盘都还在）之间切换，超时等条件下进入 Stopped（microVM 销毁、内存清零、本地盘丢失）；用同一个 runtimeSessionId 再次调用时新起一台 microVM（冷启动）恢复会话。
