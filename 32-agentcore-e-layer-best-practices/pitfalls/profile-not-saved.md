---
title: "会话结束前没调 SaveBrowserSessionProfile，登录状态丢失"
type: pitfall
id: agentcore-e-layer-best-practices.s9.pitfall.profile-not-saved
chapter: s9
basis: official
tags: [pitfall]
source: ["§9.3"]
---

# <a id="agentcore-e-layer-best-practices.s9.pitfall.profile-not-saved"></a>会话结束前没调 SaveBrowserSessionProfile，登录状态丢失
`官方` · 来源：§9.3（从 Demo 到 10 万用户：AgentC…）
相关：另见：[Browser profile](../concepts/browser-profile.md#agentcore-e-layer-best-practices.s9.concept.browser-profile) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.pitfall.profile-not-saved,agentcore-e-layer-best-practices.s9.concept.browser-profile render: paraphrase -->
**现象**：这次会话的登录状态丢失，新会话还要重新登录
**原因**：会话结束前没有显式调用 SaveBrowserSessionProfile
**处理**：会话结束前调用 SaveBrowserSessionProfile 显式保存；注意保存会覆盖之前的 profile 数据
