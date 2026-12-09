---
title: "IM 回调不带用户 JWT，渠道 ID 不能直接当企业身份"
type: pitfall
id: agentcore-e-layer-best-practices.s3.pitfall.im-callback-no-user-jwt
chapter: s3
basis: recommendation
tags: [pitfall, severity-high]
source: ["§3.5"]
---

# <a id="agentcore-e-layer-best-practices.s3.pitfall.im-callback-no-user-jwt"></a>IM 回调不带用户 JWT，渠道 ID 不能直接当企业身份
`严重度：高` `建议` · 来源：§3.5（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[身份映射表（DynamoDB）+ 首次使用时账号绑定](../reference/config.md#agentcore-e-layer-best-practices.s3.claim.identity-mapping-table) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.pitfall.im-callback-no-user-jwt,agentcore-e-layer-best-practices.s3.claim.identity-mapping-table render: paraphrase -->
**现象**：飞书 / Slack 回调签名只能证明消息来自该平台，不能证明发送者是企业中的哪位员工
**原因**：IM 回调不携带用户的 JWT
**处理**：接入层用身份映射表记录渠道用户 ID 与 sub 的对应关系；映射不存在时让用户在企业 IdP 登录一次完成账号绑定
