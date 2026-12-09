---
title: "Code Interpreter 执行角色：只给指定 S3 前缀，trust policy 带 SourceAccount / SourceArn"
type: check
id: agentcore-e-layer-best-practices.s8.check.ci-execution-role-least-privilege
chapter: s8
basis: official
tags: [check]
source: ["§8.1"]
---

# <a id="agentcore-e-layer-best-practices.s8.check.ci-execution-role-least-privilege"></a>Code Interpreter 执行角色：只给指定 S3 前缀，trust policy 带 SourceAccount / SourceArn
`官方` · 来源：§8.1（从 Demo 到 10 万用户：AgentC…）
相关：另见 §4 · 原表：[sec-8.1.tbl1](../tables/sec-8.1.tbl1.md) · 章节：[8 Code Interpreter 企业化](../topics/s8.md)
<!-- unit: agentcore-e-layer-best-practices.s8.check.ci-execution-role-least-privilege render: paraphrase -->
**方法**：检查 Code Interpreter 执行角色的权限策略和 trust policy（执行角色通过 MMDS 下发，沙箱里任何代码都能拿到它）。

**预期结果**：只有读写指定 S3 前缀的权限；trust policy 加了 aws:SourceAccount 和 aws:SourceArn。

**要交回的证据**：素材未写。**失败时**：素材未写。
