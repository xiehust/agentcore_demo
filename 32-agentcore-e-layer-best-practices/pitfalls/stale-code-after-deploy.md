---
title: "发版后部分用户还在用旧代码"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.stale-code-after-deploy
chapter: s7
basis: inference
tags: [pitfall, severity-medium, volatile]
source: ["§7.4"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.stale-code-after-deploy"></a>发版后部分用户还在用旧代码
`严重度：中` `推断` `易变：使用前复核` · 来源：§7.4（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4) · 素材核对于 2026-10-28
相关：另见 §3.3、另见：[Session storage 什么时候被清空：14 天不调用、Runtime 版本更新、删除…](../reference/behavior.md#agentcore-e-layer-best-practices.s6.claim.session-storage-reset) · 原表：[sec-7.4.tbl1](../tables/sec-7.4.tbl1.md) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.stale-code-after-deploy,agentcore-e-layer-best-practices.s6.claim.session-storage-reset render: paraphrase -->
**说明**：以下为推断
**现象**：发版后，部分用户还在用旧代码
**原因**：已经存在的会话一直使用创建时的代码版本，直到会话终止
**处理**：文档给出的处理方式是换一个新的 Session ID；用固定 Session ID 的，推荐在发版后对活跃会话调用 StopRuntimeSession，等用户下一次请求时再起新实例（停止后恢复的会话用新版本是推断，上线前请在你的环境里验证一次）；验证结果不是这样，再把部署版本号算进 Session ID 公式，代价是运维排查时也要知道版本号
