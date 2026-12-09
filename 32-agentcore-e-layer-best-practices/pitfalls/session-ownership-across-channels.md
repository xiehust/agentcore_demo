---
title: "多渠道用户标识不通、Session ID 未与用户绑定"
type: pitfall
id: agentcore-e-layer-best-practices.s1.pitfall.session-ownership-across-channels
chapter: s1
basis: recommendation
tags: [pitfall]
source: ["§1"]
---

# <a id="agentcore-e-layer-best-practices.s1.pitfall.session-ownership-across-channels"></a>多渠道用户标识不通、Session ID 未与用户绑定
`建议` · 来源：§1（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[用户与会话的对应关系由客户服务端维护](../reference/behavior.md#agentcore-e-layer-best-practices.s0.claim.session-id-owned-by-server)、另见 §3.3、另见 §3.5 · 原表：[sec-1.tbl1](../tables/sec-1.tbl1.md) · 章节：[1 客户的问题：从 Demo 到上线需要补齐的 8 项能力](../topics/s1.md)
<!-- unit: agentcore-e-layer-best-practices.s1.pitfall.session-ownership-across-channels,agentcore-e-layer-best-practices.s0.claim.session-id-owned-by-server render: paraphrase -->
**现象**：客户从飞书、Slack、Web、API 等多个渠道进入，各渠道用户标识互不相通，难以指向同一台 microVM；Session ID 未与用户绑定时，持有他人 Session ID 即可进入其 microVM
**原因**：单机 Agent 是单进程服务单用户，没有会话归属的概念
**处理**：各渠道统一为企业身份，用户与会话一一对应，由客户服务端维护
