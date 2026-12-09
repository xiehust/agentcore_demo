---
title: "上线前检查清单 · 网络"
type: check
id: agentcore-e-layer-best-practices.s12.check.prelaunch-network
chapter: s12
basis: recommendation
tags: [check]
source: ["§12"]
---

# <a id="agentcore-e-layer-best-practices.s12.check.prelaunch-network"></a>上线前检查清单 · 网络
`建议` · 来源：§12（从 Demo 到 10 万用户：AgentC…）
相关：另见 §4.6 · 原表：[sec-12.tbl1](../tables/sec-12.tbl1.md) · 章节：[12 上线前检查清单](../topics/s12.md)
<!-- unit: agentcore-e-layer-best-practices.s12.check.prelaunch-network render: paraphrase -->
**方法**：逐项核对上线前检查清单的"网络"类检查项。

**预期结果**：VPC 模式，私有子网 + NAT；ECR、S3、Logs、AgentCore 的终端节点都已建好；S3 gateway endpoint 的 policy 已收紧；安全组出站按最小需要配置。

**要交回的证据**：素材未写。**失败时**：素材未写。
