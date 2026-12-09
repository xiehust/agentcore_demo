---
title: "多个用户共用一个 Browser profile，等于冒用他人身份"
type: pitfall
id: agentcore-e-layer-best-practices.s9.pitfall.shared-browser-profile
chapter: s9
basis: official
tags: [pitfall]
source: ["§9.3"]
---

# <a id="agentcore-e-layer-best-practices.s9.pitfall.shared-browser-profile"></a>多个用户共用一个 Browser profile，等于冒用他人身份
`官方` · 来源：§9.3（从 Demo 到 10 万用户：AgentC…）
相关：另见：[Browser profile](../concepts/browser-profile.md#agentcore-e-layer-best-practices.s9.concept.browser-profile)、缓解措施：[StartBrowserSession 和 SaveBrowserSessionProfile…](../reference/iam_action.md#agentcore-e-layer-best-practices.s9.claim.profile-iam-authz)、验证方法：[上线前检查清单 · 工具](../checks/prelaunch-tools.md#agentcore-e-layer-best-practices.s12.check.prelaunch-tools) · 被引用于：[工具：自定义 Code Interpreter 和自定义 Browser，都按用户开会话](../reference/other.md#agentcore-e-layer-best-practices.s10.claim.tools-per-user-sessions) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.pitfall.shared-browser-profile,agentcore-e-layer-best-practices.s9.concept.browser-profile,agentcore-e-layer-best-practices.s9.claim.profile-iam-authz,agentcore-e-layer-best-practices.s12.check.prelaunch-tools render: paraphrase -->
**现象**：多个用户共用一个 profile，就等于 A 用户用 B 的身份在操作
**原因**：profile 里就是这个用户在目标网站的登录凭证；文档说明 profile 可能包含认证 cookie 等敏感数据
**处理**：一个用户一个 profile，并用 IAM 限制谁能加载哪个 profile
