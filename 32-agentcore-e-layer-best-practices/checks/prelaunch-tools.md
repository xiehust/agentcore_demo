---
title: "上线前检查清单 · 工具"
type: check
id: agentcore-e-layer-best-practices.s12.check.prelaunch-tools
chapter: s12
basis: recommendation
tags: [check]
source: ["§12"]
---

# <a id="agentcore-e-layer-best-practices.s12.check.prelaunch-tools"></a>上线前检查清单 · 工具
`建议` · 来源：§12（从 Demo 到 10 万用户：AgentC…）
相关：另见 §8、验证对象：[系统默认 aws.browser.v1 还是自定义 Browser](../decisions/default-vs-custom-browser.md#agentcore-e-layer-best-practices.s9.decision.default-vs-custom-browser)、验证对象：[多个用户共用一个 Browser profile，等于冒用他人身份](../pitfalls/shared-browser-profile.md#agentcore-e-layer-best-practices.s9.pitfall.shared-browser-profile)、另见：[录制桶按敏感数据管理：KMS 加密、访问控制、生命周期规则](recording-bucket-sensitive.md#agentcore-e-layer-best-practices.s9.check.recording-bucket-sensitive) · 原表：[sec-12.tbl1](../tables/sec-12.tbl1.md) · 章节：[12 上线前检查清单](../topics/s12.md)
<!-- unit: agentcore-e-layer-best-practices.s12.check.prelaunch-tools,agentcore-e-layer-best-practices.s9.decision.default-vs-custom-browser,agentcore-e-layer-best-practices.s9.pitfall.shared-browser-profile,agentcore-e-layer-best-practices.s9.check.recording-bucket-sensitive render: paraphrase -->
**方法**：逐项核对上线前检查清单的"工具"类检查项。

**预期结果**：Code Interpreter 和 Browser 用的是自定义资源，网络模式经过评估，会话按用户分开，用完就停；Browser profile 一个用户一个，用 IAM 限制访问；录制桶按敏感数据管理。

**要交回的证据**：素材未写。**失败时**：素材未写。
