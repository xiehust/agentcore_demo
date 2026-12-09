---
title: X-Amzn-Bedrock-AgentCore-Runtime-User-Id
type: concept
id: agentcore-e-layer-best-practices.s3.concept.user-id-header
chapter: s3
basis: official
tags: [concept]
aliases: ["User-Id header"]
source: ["§3.4"]
---

# <a id="agentcore-e-layer-best-practices.s3.concept.user-id-header"></a>X-Amzn-Bedrock-AgentCore-Runtime-User-Id
`官方` · 来源：§3.4（从 Demo 到 10 万用户：AgentC…）
别名：User-Id header · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.concept.user-id-header render: verbatim -->
调用方用这个 header 告诉平台「这个请求代表哪个用户」，平台据此给 Agent 绑定这个用户的出站凭证；平台把这个值当成不透明的字符串，不会去核实它。
