---
title: "上线前检查清单 · 状态"
type: check
id: agentcore-e-layer-best-practices.s12.check.prelaunch-state
chapter: s12
basis: recommendation
tags: [check]
source: ["§12"]
---

# <a id="agentcore-e-layer-best-practices.s12.check.prelaunch-state"></a>上线前检查清单 · 状态
`建议` · 来源：§12（从 Demo 到 10 万用户：AgentC…）
相关：另见：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](../decisions/state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement)、另见 §6.1、另见 §6.3、另见 §6.2、验证对象：[持久化分层：microVM 全部丢失，也能恢复每一个用户的状态](../reference/other.md#agentcore-e-layer-best-practices.s10.claim.persistence-layout)、验证对象：[时序一：用户登录后的第一条消息（冷启动）](../reference/behavior.md#agentcore-e-layer-best-practices.s10.claim.cold-start-sequence) · 原表：[sec-12.tbl1](../tables/sec-12.tbl1.md) · 章节：[12 上线前检查清单](../topics/s12.md)
<!-- unit: agentcore-e-layer-best-practices.s12.check.prelaunch-state,agentcore-e-layer-best-practices.s6.decision.state-placement,agentcore-e-layer-best-practices.s10.claim.persistence-layout,agentcore-e-layer-best-practices.s10.claim.cold-start-sequence render: paraphrase -->
**方法**：逐项核对上线前检查清单的"状态"类检查项。

**预期结果**：每一类状态都明确了放在哪里，microVM 全部丢失也能恢复；用 Session storage 的，已经评估过 1 GB 上限、14 天过期、发版清空这三条限制；按用户隔离的文件没有直接用 Runtime 级的 filesystemConfigurations（那是共享目录）；SQLite 不在 NFS 上，恢复完成之前不提供服务；挂载失败或凭证签发失败时拒绝服务，不退回执行角色，也不退回本地盘。

**要交回的证据**：素材未写。**失败时**：素材未写。
