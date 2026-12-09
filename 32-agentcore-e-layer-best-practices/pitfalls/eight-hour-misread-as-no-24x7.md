---
title: "把\"最长生命周期 8 小时\"误读为 Runtime 无法 7×24 运行"
type: pitfall
id: agentcore-e-layer-best-practices.s2.pitfall.eight-hour-misread-as-no-24x7
chapter: s2
basis: official
tags: [pitfall]
source: ["§2.3", s0-1, "§1"]
---

# <a id="agentcore-e-layer-best-practices.s2.pitfall.eight-hour-misread-as-no-24x7"></a>把"最长生命周期 8 小时"误读为 Runtime 无法 7×24 运行
`官方` · 来源：§2.3、s0-1、§1（从 Demo 到 10 万用户：AgentC…） · 上游：[Configure lifecycle settings](../sources.md#agentcore-e-layer-best-practices:doc-runtime-lifecycle-settings)
相关：缓解措施：[7×24 运行：同一会话由多台 microVM 接续，状态持续外置](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.multi-microvm-session-continuation)、另见：[maxLifetime：microVM 最长 28800 秒（8 h），Instances 最…](../reference/config.md#agentcore-e-layer-best-practices.s2.claim.max-lifetime) · 原表：[sec-1.tbl1](../tables/sec-1.tbl1.md) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.pitfall.eight-hour-misread-as-no-24x7,agentcore-e-layer-best-practices.s2.claim.multi-microvm-session-continuation,agentcore-e-layer-best-practices.s2.claim.max-lifetime render: paraphrase -->
**现象**：客户评估时看到"最长生命周期 8 小时"，据此认为 Runtime 无法支持 7×24 运行
**原因**：8 小时（maxLifetime）约束的是单台 microVM 实例，会话本身不受此限制
**处理**：以同一 Session ID 再次调用，平台新建一台 microVM 承接该会话；配合状态外置即可 7×24 运行
