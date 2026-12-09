---
title: "Runtime 网络配置检查（VPC、终端节点、安全组、localhost）"
type: check
id: agentcore-e-layer-best-practices.s4.check.network-checklist
chapter: s4
basis: official
tags: [check]
source: ["§4.6"]
---

# <a id="agentcore-e-layer-best-practices.s4.check.network-checklist"></a>Runtime 网络配置检查（VPC、终端节点、安全组、localhost）
`官方` · 来源：§4.6（从 Demo 到 10 万用户：AgentC…）
原表：[sec-4.6.tbl1](../tables/sec-4.6.tbl1.md) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.check.network-checklist render: paraphrase -->
**方法**：按「做法 / 说明」表逐项检查 Runtime 的网络配置。

**预期结果**：访问内网资源时用 VPC 模式、ENI 放在私有子网，出公网走 NAT 网关；容器部署配好 ECR（dkr、api）、S3 gateway endpoint、CloudWatch Logs 终端节点；S3 gateway endpoint policy 已收紧；Agent 访问 localhost 受限制。

**要交回的证据**：素材未写。**失败时**：ENI 放在公有子网时，Runtime 出不了公网：公有子网不能给 Runtime 提供出公网的能力，要出公网就走 NAT 网关；没配 S3 gateway endpoint 时，省不掉 NAT 处理镜像层的流量费。
