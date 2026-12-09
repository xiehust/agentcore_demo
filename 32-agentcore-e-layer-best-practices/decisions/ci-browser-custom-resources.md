---
title: "Code Interpreter 和 Browser 用自定义资源，不用系统默认资源"
type: decision
id: agentcore-e-layer-best-practices.s0.decision.ci-browser-custom-resources
chapter: s0
basis: recommendation
tags: [decision, escalate-never]
source: [s0-1]
---

# <a id="agentcore-e-layer-best-practices.s0.decision.ci-browser-custom-resources"></a>Code Interpreter 和 Browser 用自定义资源，不用系统默认资源
`escalate: never（可自行决定）` `建议` · 来源：s0-1（从 Demo 到 10 万用户：AgentC…）
相关：另见 §8、另见 §9、缓解：[模型生成的代码在本机执行、用本机浏览器：共用权限边界和登录态](../pitfalls/code-exec-shares-host-boundary.md#agentcore-e-layer-best-practices.s1.pitfall.code-exec-shares-host-boundary) · 被引用于：[浏览器登录态（profile）按用户隔离](../reference/feature.md#agentcore-e-layer-best-practices.s0.claim.browser-profile-per-user) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.decision.ci-browser-custom-resources,agentcore-e-layer-best-practices.s1.pitfall.code-exec-shares-host-boundary render: paraphrase -->
**问题**：Code Interpreter 和 Browser 用系统默认资源还是自定义资源？

**选项**：
- `custom`：为 Code Interpreter 和 Browser 使用自定义资源，可以选网络模式、执行角色、录屏和企业策略
  - 代价：素材未给出代价
- `system-default`：使用系统默认资源
  - 代价：只有自定义资源才能选网络模式、执行角色、录屏和企业策略，默认资源做不到

**推荐**：Code Interpreter 和 Browser 用自定义资源，不用系统默认资源（建议）
