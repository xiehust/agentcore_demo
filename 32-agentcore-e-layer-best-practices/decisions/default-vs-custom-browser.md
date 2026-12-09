---
title: "系统默认 aws.browser.v1 还是自定义 Browser"
type: decision
id: agentcore-e-layer-best-practices.s9.decision.default-vs-custom-browser
chapter: s9
basis: official
tags: [decision, escalate-never]
source: ["§9.1"]
---

# <a id="agentcore-e-layer-best-practices.s9.decision.default-vs-custom-browser"></a>系统默认 aws.browser.v1 还是自定义 Browser
`escalate: never（可自行决定）` `官方` · 来源：§9.1（从 Demo 到 10 万用户：AgentC…）
相关：验证方法：[上线前检查清单 · 工具](../checks/prelaunch-tools.md#agentcore-e-layer-best-practices.s12.check.prelaunch-tools) · 被引用于：[工具：自定义 Code Interpreter 和自定义 Browser，都按用户开会话](../reference/other.md#agentcore-e-layer-best-practices.s10.claim.tools-per-user-sessions) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.decision.default-vs-custom-browser,agentcore-e-layer-best-practices.s12.check.prelaunch-tools render: paraphrase -->
**问题**：用系统默认的 aws.browser.v1，还是创建自定义 Browser？

**选项**：
- `default`：用系统默认的 aws.browser.v1
  - 适用：快速上手
  - 代价：素材未给出代价
- `custom`：创建自定义 Browser
  - 适用：需要录制、自定义网络、指定执行角色、托管企业策略、Web Bot Auth 时
  - 代价：素材未给出代价

**推荐**：需要录制、自定义网络、指定执行角色、托管企业策略、Web Bot Auth 时，创建自定义 Browser（官方）
