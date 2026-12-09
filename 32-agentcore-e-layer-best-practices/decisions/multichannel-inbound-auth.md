---
title: "多渠道共用一个 Runtime：入站认证统一选 SigV4 还是 JWT"
type: decision
id: agentcore-e-layer-best-practices.s3.decision.multichannel-inbound-auth
chapter: s3
basis: inference
tags: [decision, escalate-always]
source: ["§3.5"]
---

# <a id="agentcore-e-layer-best-practices.s3.decision.multichannel-inbound-auth"></a>多渠道共用一个 Runtime：入站认证统一选 SigV4 还是 JWT
`escalate: always（必须问人）` `推断` · 来源：§3.5（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3.4、依赖：[一个 Runtime 同一时间只能用一种入站认证](../reference/limit.md#agentcore-e-layer-best-practices.s3.claim.one-inbound-auth-per-runtime) · 原表：[sec-3.5.tbl1](../tables/sec-3.5.tbl1.md) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.decision.multichannel-inbound-auth,agentcore-e-layer-best-practices.s3.claim.one-inbound-auth-per-runtime render: paraphrase -->
**问题**：各渠道必须访问同一个 Runtime 才能共享 microVM，而 IM 消息不携带用户 JWT，这个 Runtime 的入站认证统一选 SigV4 还是 JWT？

**选项**：
- `sigv4`：resource policy 限定接入层为唯一调用方，用户身份由接入层确定的 Session ID 承载；Agent 需代表用户访问第三方服务时，仅接入层持有 InvokeAgentRuntimeForUser，经 User-Id header 传递映射表中的用户标识，并记录调用方与 user-id 的对应关系
  - 代价：microVM 内没有用户 JWT，依赖 JWT 的组件需改为校验接入层签发的短期票据
- `jwt`：接入层在账号绑定时获得用户的刷新令牌，调用时代用户换取 JWT
  - 代价：接入层需安全保管刷新令牌

**推荐**：两种方式的取舍属于架构推断，应结合企业的令牌管理规范确定（推断）

**何时问人**：应结合企业的令牌管理规范确定
