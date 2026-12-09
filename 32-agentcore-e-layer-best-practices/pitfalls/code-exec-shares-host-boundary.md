---
title: "模型生成的代码在本机执行、用本机浏览器：共用权限边界和登录态"
type: pitfall
id: agentcore-e-layer-best-practices.s1.pitfall.code-exec-shares-host-boundary
chapter: s1
basis: recommendation
tags: [pitfall]
source: ["§1"]
---

# <a id="agentcore-e-layer-best-practices.s1.pitfall.code-exec-shares-host-boundary"></a>模型生成的代码在本机执行、用本机浏览器：共用权限边界和登录态
`建议` · 来源：§1（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[Code Interpreter 和 Browser 用自定义资源，不用系统默认资源](../decisions/ci-browser-custom-resources.md#agentcore-e-layer-best-practices.s0.decision.ci-browser-custom-resources)、另见 §8、另见 §9 · 原表：[sec-1.tbl1](../tables/sec-1.tbl1.md) · 章节：[1 客户的问题：从 Demo 到上线需要补齐的 8 项能力](../topics/s1.md)
<!-- unit: agentcore-e-layer-best-practices.s1.pitfall.code-exec-shares-host-boundary,agentcore-e-layer-best-practices.s0.decision.ci-browser-custom-resources render: paraphrase -->
**现象**：模型生成的代码和本机共用一个权限边界，打开的网页能用到本机的登录态
**原因**：单机 Agent 直接在本机执行代码，用本机浏览器
**处理**：执行环境隔离，网络出口受控，会话可以录屏回放
