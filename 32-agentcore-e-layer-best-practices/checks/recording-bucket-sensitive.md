---
title: "录制桶按敏感数据管理：KMS 加密、访问控制、生命周期规则"
type: check
id: agentcore-e-layer-best-practices.s9.check.recording-bucket-sensitive
chapter: s9
basis: inference
tags: [check]
source: ["§9.4"]
---

# <a id="agentcore-e-layer-best-practices.s9.check.recording-bucket-sensitive"></a>录制桶按敏感数据管理：KMS 加密、访问控制、生命周期规则
`推断` · 来源：§9.4（从 Demo 到 10 万用户：AgentC…）
相关：验证对象：[录制和回放：自定义 Browser 记录 DOM、操作、日志、CDP 事件、网络请求并存到 S3](../reference/feature.md#agentcore-e-layer-best-practices.s9.claim.browser-session-recording) · 被引用于：[上线前检查清单 · 工具](prelaunch-tools.md#agentcore-e-layer-best-practices.s12.check.prelaunch-tools) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.check.recording-bucket-sensitive,agentcore-e-layer-best-practices.s9.claim.browser-session-recording render: paraphrase -->
这条检查是推断，不是官方给出的要求。

**方法**：检查存放 Browser 会话录制的 S3 桶配置。

**预期结果**：录制桶按敏感数据的标准管理：已配置 KMS 加密、访问控制、生命周期规则。

**要交回的证据**：素材未写。**失败时**：素材未写。
