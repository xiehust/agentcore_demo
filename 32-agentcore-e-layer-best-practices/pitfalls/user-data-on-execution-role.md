---
title: "把能读用户数据的权限放在执行角色上，任何一个会话都能读到所有人的数据"
type: pitfall
id: agentcore-e-layer-best-practices.s4.pitfall.user-data-on-execution-role
chapter: s4
basis: recommendation
tags: [pitfall, severity-high]
source: ["§4"]
---

# <a id="agentcore-e-layer-best-practices.s4.pitfall.user-data-on-execution-role"></a>把能读用户数据的权限放在执行角色上，任何一个会话都能读到所有人的数据
`严重度：高` `建议` · 来源：§4（从 Demo 到 10 万用户：AgentC…）
相关：另见 §6.2、依赖：[执行角色凭证对 microVM 里所有代码可见（MMDS）](../reference/behavior.md#agentcore-e-layer-best-practices.s4.claim.execution-role-via-mmds) · 被引用于：[MMDSv2 只能挡住部分 SSRF，挡不住 VM 内代码取凭证](../reference/feature.md#agentcore-e-layer-best-practices.s4.claim.mmdsv2-limits) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.pitfall.user-data-on-execution-role,agentcore-e-layer-best-practices.s4.claim.execution-role-via-mmds render: paraphrase -->
**现象**：任何一个用户的会话都能读到所有人的数据
**原因**：能读到某个用户数据的权限放在了执行角色上，而 microVM 里运行的任何代码或主体都能通过元数据端点（MMDS）取到执行角色的临时凭证
**处理**：执行角色只放所有用户共用的权限（调用模型、写日志、拉镜像）；用户数据用按用户签发的凭证访问：由 VM 外部的组件（broker）验证用户 token，再签发只能访问这个用户数据的短期凭证
