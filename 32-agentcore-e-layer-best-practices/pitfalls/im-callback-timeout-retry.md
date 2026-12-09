---
title: "IM 回调处理太慢，IM 平台超时重试"
type: pitfall
id: agentcore-e-layer-best-practices.s3.pitfall.im-callback-timeout-retry
chapter: s3
basis: recommendation
tags: [pitfall, severity-medium]
source: ["§3.5"]
---

# <a id="agentcore-e-layer-best-practices.s3.pitfall.im-callback-timeout-retry"></a>IM 回调处理太慢，IM 平台超时重试
`严重度：中` `建议` · 来源：§3.5（从 Demo 到 10 万用户：AgentC…）
相关：另见 §7.3 · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.pitfall.im-callback-timeout-retry render: paraphrase -->
**现象**：IM 平台因回调超时而重试
**原因**：渠道适配器没有在校验回调签名后立即返回，而是同步处理完才响应
**处理**：渠道适配器校验回调签名（Slack 的 signing secret、飞书的事件校验与加密配置），校验通过后立即返回 200，再异步处理
