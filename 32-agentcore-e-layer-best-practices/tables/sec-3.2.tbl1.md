---
title: "原表 sec-3.2.tbl1：JWT 授权器：校验字段都配上"
type: table
source: ["§3.2"]
---

# 原表 sec-3.2.tbl1：JWT 授权器：校验字段都配上

来源：§3.2 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[JWT 授权器：校验字段都配上](../checks/jwt-authorizer-fields.md#agentcore-e-layer-best-practices.s3.check.jwt-authorizer-fields)、[discoveryUrl：平台由 discovery 文档找 issuer 和公钥（必填）](../reference/config.md#agentcore-e-layer-best-practices.s3.claim.discovery-url)、[不配 allowedAudience / allowedClients：同一 IdP 给别的应…](../pitfalls/audience-client-unset.md#agentcore-e-layer-best-practices.s3.pitfall.audience-client-unset)、[allowedWorkloadConfiguration：只接受经过指定 Gateway 的请求](../reference/config.md#agentcore-e-layer-best-practices.s3.claim.allowed-workload-configuration)

| 配置字段 | 校验 token 里的哪个 claim | 不配会怎样 |
|---|---|---|
| `discoveryUrl` | `iss`（必须和 discovery 文档里的 issuer 一致） | 必填项 |
| `allowedAudience` | `aud` | 同一个 IdP 给其他应用签发的 token 也能调用你的 Agent |
| `allowedClients` | `client_id` | 同上；client 和 audience 都配了时，两个都会校验 |
| `allowedScopes` | `scope` | 没法区分"能用 Agent"和"只能登录门户"的用户 |
| 必需的自定义 claim | 指定的 claim 名和值 | 没法把访问限制在某个部门、某个租户或某个角色 |
| `allowedWorkloadConfiguration` | 请求经过的工作负载链 | 可选。只允许经过指定 Gateway 的请求（[3.7](§3.7)） |
