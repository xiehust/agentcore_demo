---
title: "AgentCore Browser"
type: concept
id: agentcore-e-layer-best-practices.s9.concept.agentcore-browser
chapter: s9
basis: official
tags: [concept]
source: ["§9", "§9.4"]
---

# <a id="agentcore-e-layer-best-practices.s9.concept.agentcore-browser"></a>AgentCore Browser
`官方` · 来源：§9、§9.4（从 Demo 到 10 万用户：AgentC…）
被引用于：[Agent 通过 Automation 端点（WebSocket + CDP）驱动 Brows…](../reference/feature.md#agentcore-e-layer-best-practices.s9.claim.automation-endpoint-cdp) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.concept.agentcore-browser render: verbatim -->
跑在云端、隔离的 Chromium；每个会话一台 microVM，用完就重置。

## 不要混淆
<!-- unit: agentcore-e-layer-best-practices.s9.concept.agentcore-browser render: paraphrase -->
容易和单机 Agent 用的本机浏览器混淆。单机 Agent 操作网页时用的是用户本机的浏览器，也就带上了这台电脑上所有网站的登录态；AgentCore Browser 是跑在云端、隔离的 Chromium，每个会话一台 microVM，用完就重置。
