---
title: "原表 sec-3.1.tbl1：选 SigV4 还是 JWT"
type: table
source: ["§3.1"]
---

# 原表 sec-3.1.tbl1：选 SigV4 还是 JWT

来源：§3.1 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[Runtime 入站认证：IAM SigV4 还是 JWT](../decisions/inbound-auth.md#agentcore-e-layer-best-practices.s3.decision.inbound-auth)、[代表用户取第三方 token 的两个 API：ForUserId 不校验用户，ForJWT 校验](../reference/api.md#agentcore-e-layer-best-practices.s3.claim.workload-access-token-apis)

|  | IAM SigV4（默认） | JWT Bearer Token |
|---|---|---|
| 谁来调用 | AWS 内的服务（Lambda、ECS 上的后端） | 拿到 IdP token 的客户端或后端 |
| 用户身份从哪来 | IAM 身份只代表调用方服务，不代表最终用户；最终用户要用 `User-Id` header 另外传 | JWT 本身就是用户身份，由 IdP 签名，平台会校验 |
| Agent 代表用户取第三方 token | `GetWorkloadAccessTokenForUserId`（不校验用户） | `GetWorkloadAccessTokenForJWT`（校验签发方、签名、有效期） |
| 适合 | 上游已经解析过用户身份的服务间调用 | **生产环境的单点登录** |
