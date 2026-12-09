---
title: "不用 VPC condition key，有人建出公网模式的 Runtime 绕开网络管控"
type: pitfall
id: agentcore-e-layer-best-practices.s4.pitfall.runtime-outside-approved-vpc
chapter: s4
basis: official
tags: [pitfall, severity-medium]
source: ["§4.1"]
---

# <a id="agentcore-e-layer-best-practices.s4.pitfall.runtime-outside-approved-vpc"></a>不用 VPC condition key，有人建出公网模式的 Runtime 绕开网络管控
`严重度：中` `官方` · 来源：§4.1（从 Demo 到 10 万用户：AgentC…）
原表：[sec-4.1.tbl1](../tables/sec-4.1.tbl1.md) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.pitfall.runtime-outside-approved-vpc render: paraphrase -->
**现象**：有人建出公网模式的 Runtime，绕开网络管控
**原因**：没有在 IAM 里要求 Runtime 必须部署在批准的 VPC 里，网络合规靠人工检查
**处理**：用 bedrock-agentcore:subnets 和 bedrock-agentcore:securityGroups condition key，要求 Runtime 必须部署在批准的 VPC 里，把网络合规写进 IAM
