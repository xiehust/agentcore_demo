---
title: "Code Interpreter 网络模式：Sandbox、VPC 还是 Public"
type: decision
id: agentcore-e-layer-best-practices.s8.decision.ci-network-mode
chapter: s8
basis: official
tags: [decision, escalate-if-unclear]
source: ["§8.1"]
---

# <a id="agentcore-e-layer-best-practices.s8.decision.ci-network-mode"></a>Code Interpreter 网络模式：Sandbox、VPC 还是 Public
`escalate: if_unclear（意图不明确时问人）` `官方` · 来源：§8.1（从 Demo 到 10 万用户：AgentC…）
原表：[sec-8.1.tbl1](../tables/sec-8.1.tbl1.md) · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.decision.ci-network-mode render: paraphrase -->
**问题**：Code Interpreter 的网络模式选 Sandbox、Public 还是 VPC？

**选项**：
- `sandbox`：Sandbox：只能有限地访问 AWS 服务，可以访问 S3
  - 适用：默认
  - 代价：只能有限地访问 AWS 服务
- `vpc`：VPC：接入你的 VPC，能访问私有资源，和公网隔离
  - 适用：确实要访问内网数据时
  - 代价：能访问私有资源，和公网隔离
- `public`：Public：可以访问公网
  - 适用：只有确实需要调用外部 API 时
  - 代价：带来数据外泄风险

**推荐**：默认用 Sandbox；确实要访问内网数据时用 VPC；只有确实需要调用外部 API 时才用 Public，并且要清楚它带来的数据外泄风险（建议）

**何时问人**：取决于沙箱里的代码是否要访问内网数据或外部 API
