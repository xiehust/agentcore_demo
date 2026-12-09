---
title: "原表 sec-3.7.tbl1：可选：把 AgentCore Gateway 放在 Runtime 前面"
type: table
source: ["§3.7"]
---

# 原表 sec-3.7.tbl1：可选：把 AgentCore Gateway 放在 Runtime 前面

来源：§3.7 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[allowedWorkloadConfiguration：只接受经过指定 Gateway 的请求](../reference/config.md#agentcore-e-layer-best-practices.s3.claim.allowed-workload-configuration)、[Runtime 不拒收直接调用，Gateway 上配的策略全被绕过](../pitfalls/direct-invoke-bypasses-gateway.md#agentcore-e-layer-best-practices.s3.pitfall.direct-invoke-bypasses-gateway)、[能 assume Gateway 执行角色的主体都可以冒充 Gateway](../pitfalls/gateway-role-impersonation.md#agentcore-e-layer-best-practices.s3.pitfall.gateway-role-impersonation)、[Gateway 出站认证可选 token passthrough，把用户 JWT 原样传给 R…](../reference/feature.md#agentcore-e-layer-best-practices.s3.claim.gateway-token-passthrough)

| Runtime 的入站认证 | 怎么只让 Gateway 调用 | 还要注意什么 |
|---|---|---|
| IAM（SigV4） | 给 Runtime 加 resource-based policy：Allow Gateway 的执行角色；对 `aws:PrincipalArn` 不等于这个角色的主体显式 Deny | 能 assume Gateway 执行角色的主体都可以冒充 Gateway。要在这个角色的 trust policy 里加 `aws:SourceArn`（设为 Gateway ARN）和 `aws:SourceAccount` |
| OAuth（JWT） | 在 `customJWTAuthorizer` 里配 `allowedWorkloadConfiguration`，按 Gateway ARN 或 workload identity 名称指定允许的 Gateway | Gateway 的出站认证可以选 token passthrough，把用户的 JWT 原样传给 Runtime，Runtime 自己做授权 |
