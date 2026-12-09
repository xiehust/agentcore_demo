---
title: "Runtime 入站认证：IAM SigV4 还是 JWT"
type: decision
id: agentcore-e-layer-best-practices.s3.decision.inbound-auth
chapter: s3
basis: official
tags: [decision, escalate-if-unclear]
source: ["§3.1", "§3.4"]
---

# <a id="agentcore-e-layer-best-practices.s3.decision.inbound-auth"></a>Runtime 入站认证：IAM SigV4 还是 JWT
`escalate: if_unclear（意图不明确时问人）` `官方` · 来源：§3.1、§3.4（从 Demo 到 10 万用户：AgentC…）
相关：另见：[JWT 授权器：校验字段都配上](../checks/jwt-authorizer-fields.md#agentcore-e-layer-best-practices.s3.check.jwt-authorizer-fields)、另见：[一个 Runtime 同一时间只能用一种入站认证](../reference/limit.md#agentcore-e-layer-best-practices.s3.claim.one-inbound-auth-per-runtime) · 原表：[sec-3.1.tbl1](../tables/sec-3.1.tbl1.md) · 被引用于：[User-Id 直接用客户端传来的值，已登录用户可以冒充别人](../pitfalls/user-id-impersonation.md#agentcore-e-layer-best-practices.s3.pitfall.user-id-impersonation) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.decision.inbound-auth,agentcore-e-layer-best-practices.s3.check.jwt-authorizer-fields,agentcore-e-layer-best-practices.s3.claim.one-inbound-auth-per-runtime render: paraphrase -->
**问题**：Runtime 的入站认证用 IAM SigV4 还是 JWT Bearer Token？

**选项**：
- `sigv4`：AWS 内的服务（Lambda、ECS 上的后端）用 IAM SigV4 调用（默认）；最终用户要用 User-Id header 另外传
  - 适用：上游已经解析过用户身份的服务间调用；User-Id 路径只适合开发测试，或上游服务已经确认过用户身份的企业架构
  - 代价：IAM 身份只代表调用方服务，不代表最终用户；代表用户取第三方 token 用 GetWorkloadAccessTokenForUserId，不校验用户
- `jwt`：拿到 IdP token 的客户端或后端用 JWT Bearer Token 调用；JWT 本身就是用户身份，由 IdP 签名，平台会校验
  - 适用：生产环境的单点登录
  - 代价：素材未给出代价

**推荐**：生产环境有 IdP 时用 JWT 路径（生产环境的单点登录）（官方）

**何时问人**：取决于上游是否已经解析过用户身份；一个 Runtime 同一时间只能用其中一种入站认证，两种都需要就分别建不同的版本或 Runtime
