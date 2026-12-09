---
title: "Browser profile"
type: concept
id: agentcore-e-layer-best-practices.s9.concept.browser-profile
chapter: s9
basis: official
tags: [concept]
aliases: [profile]
source: ["§9.3", "§9"]
---

# <a id="agentcore-e-layer-best-practices.s9.concept.browser-profile"></a>Browser profile
`官方` · 来源：§9.3、§9（从 Demo 到 10 万用户：AgentC…）
别名：`profile` · 被引用于：[多个用户共用一个 Browser profile，等于冒用他人身份](../pitfalls/shared-browser-profile.md#agentcore-e-layer-best-practices.s9.pitfall.shared-browser-profile)、[会话结束前没调 SaveBrowserSessionProfile，登录状态丢失](../pitfalls/profile-not-saved.md#agentcore-e-layer-best-practices.s9.pitfall.profile-not-saved) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.concept.browser-profile render: verbatim -->
保存 cookie 和 localStorage；在一个会话里登录目标网站后保存成 profile，之后的新会话带着这个 profile 启动，就不用再登录。
