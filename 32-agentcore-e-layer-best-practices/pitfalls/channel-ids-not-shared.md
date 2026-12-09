---
title: "直接用渠道用户 ID 算 Session ID，同一用户每个渠道各开一个会话"
type: pitfall
id: agentcore-e-layer-best-practices.s3.pitfall.channel-ids-not-shared
chapter: s3
basis: recommendation
tags: [pitfall, severity-medium]
source: ["§3.5"]
---

# <a id="agentcore-e-layer-best-practices.s3.pitfall.channel-ids-not-shared"></a>直接用渠道用户 ID 算 Session ID，同一用户每个渠道各开一个会话
`严重度：中` `建议` · 来源：§3.5（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[按人确定 Session ID：各渠道汇合到同一规则 uuid5(tenant:sub)](../reference/behavior.md#agentcore-e-layer-best-practices.s3.claim.session-id-per-person) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.pitfall.channel-ids-not-shared,agentcore-e-layer-best-practices.s3.claim.session-id-per-person render: paraphrase -->
**现象**：同一用户在每个渠道各开一个会话，工作区和上下文互不可见
**原因**：渠道用户 ID 互不相通（飞书用 open_id，Slack 用 user ID，企业 IdP 用 sub），却直接以渠道 ID 计算 Session ID
**处理**：由接入层把渠道身份统一为企业身份，再按同一规则确定 Session ID
