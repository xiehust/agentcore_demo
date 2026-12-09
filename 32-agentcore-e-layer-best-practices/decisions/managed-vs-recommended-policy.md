---
title: "Chromium 企业策略：managed 还是 recommended"
type: decision
id: agentcore-e-layer-best-practices.s9.decision.managed-vs-recommended-policy
chapter: s9
basis: official
tags: [decision, escalate-never]
source: ["§9.2", "§9"]
---

# <a id="agentcore-e-layer-best-practices.s9.decision.managed-vs-recommended-policy"></a>Chromium 企业策略：managed 还是 recommended
`escalate: never（可自行决定）` `官方` · 来源：§9.2、§9（从 Demo 到 10 万用户：AgentC…）
原表：[sec-9.2.tbl1](../tables/sec-9.2.tbl1.md) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.decision.managed-vs-recommended-policy render: paraphrase -->
**问题**：Browser 的 Chromium 企业策略用 managed 还是 recommended？

**选项**：
- `managed`：CreateBrowser 时指定 S3 上的 JSON 策略文件
  - 适用：禁用密码管理器和自动填充、限制可访问的 URL、禁止下载
  - 代价：这个 Browser 的所有会话都生效，不能被覆盖
- `recommended`：StartBrowserSession 时指定
  - 适用：按任务调整的用户级偏好
  - 代价：只对这个会话生效，优先级低于 managed

**推荐**：禁用密码管理器和自动填充、限制可访问的 URL、禁止下载这类企业约束用 managed；按任务调整的用户级偏好用 recommended（建议）
