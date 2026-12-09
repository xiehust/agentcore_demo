---
title: "Code Interpreter 用系统默认资源还是自定义资源"
type: decision
id: agentcore-e-layer-best-practices.s8.decision.ci-system-vs-custom
chapter: s8
basis: official
tags: [decision, escalate-never]
source: ["§8.1", "§8"]
---

# <a id="agentcore-e-layer-best-practices.s8.decision.ci-system-vs-custom"></a>Code Interpreter 用系统默认资源还是自定义资源
`escalate: never（可自行决定）` `官方` · 来源：§8.1、§8（从 Demo 到 10 万用户：AgentC…）
原表：[sec-8.1.tbl1](../tables/sec-8.1.tbl1.md) · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.decision.ci-system-vs-custom render: paraphrase -->
**问题**：Code Interpreter 用系统默认资源还是自定义资源？

**选项**：
- `system`：用系统默认资源
  - 代价：不能选网络模式和执行角色
- `custom`：用自定义资源，配置写进 IaC
  - 代价：可以选网络模式和执行角色

**推荐**：生产环境用自定义资源，配置写进 IaC（建议）
