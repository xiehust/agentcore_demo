---
title: "Runtime 不拒收直接调用，Gateway 上配的策略全被绕过"
type: pitfall
id: agentcore-e-layer-best-practices.s3.pitfall.direct-invoke-bypasses-gateway
chapter: s3
basis: official
tags: [pitfall, severity-high]
source: ["§3.7"]
---

# <a id="agentcore-e-layer-best-practices.s3.pitfall.direct-invoke-bypasses-gateway"></a>Runtime 不拒收直接调用，Gateway 上配的策略全被绕过
`严重度：高` `官方` · 来源：§3.7（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[allowedWorkloadConfiguration：只接受经过指定 Gateway 的请求](../reference/config.md#agentcore-e-layer-best-practices.s3.claim.allowed-workload-configuration) · 原表：[sec-3.7.tbl1](../tables/sec-3.7.tbl1.md) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.pitfall.direct-invoke-bypasses-gateway,agentcore-e-layer-best-practices.s3.claim.allowed-workload-configuration render: paraphrase -->
**现象**：调用方直接调 Runtime，前面在 Gateway 上配的所有策略都会被绕过
**原因**：Runtime 没有拒收绕过 Gateway 的直接调用
**处理**：按 Runtime 的入站认证只让 Gateway 调用：IAM（SigV4）给 Runtime 加 resource-based policy，Allow Gateway 的执行角色，对 aws:PrincipalArn 不等于这个角色的主体显式 Deny；OAuth（JWT）在 customJWTAuthorizer 里配 allowedWorkloadConfiguration
