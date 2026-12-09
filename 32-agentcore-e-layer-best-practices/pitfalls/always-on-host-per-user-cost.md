---
title: "每用户一台常驻主机：用户量大时成本过高，资源长期闲置"
type: pitfall
id: agentcore-e-layer-best-practices.s1.pitfall.always-on-host-per-user-cost
chapter: s1
basis: recommendation
tags: [pitfall]
source: ["§1"]
---

# <a id="agentcore-e-layer-best-practices.s1.pitfall.always-on-host-per-user-cost"></a>每用户一台常驻主机：用户量大时成本过高，资源长期闲置
`建议` · 来源：§1（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[按实际消耗计费是 AgentCore 和常驻 EC2 最大的成本差异](../reference/price.md#agentcore-e-layer-best-practices.s0.claim.pay-per-use-vs-ec2)、另见 §11 · 原表：[sec-1.tbl1](../tables/sec-1.tbl1.md) · 章节：[1 客户的问题：从 Demo 到上线需要补齐的 8 项能力](../topics/s1.md)
<!-- unit: agentcore-e-layer-best-practices.s1.pitfall.always-on-host-per-user-cost,agentcore-e-layer-best-practices.s0.claim.pay-per-use-vs-ec2 render: paraphrase -->
**现象**：沿用单机单用户模式即每个用户一台常驻主机，用户量较大时成本过高；Agent 大部分时间在等待模型返回，资源长期闲置
**原因**：单机 Agent 的模式是一台常驻的机器
**处理**：按实际消耗付费
