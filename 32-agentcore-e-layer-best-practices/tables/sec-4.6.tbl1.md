---
title: "原表 sec-4.6.tbl1：网络"
type: table
source: ["§4.6"]
---

# 原表 sec-4.6.tbl1：网络

来源：§4.6 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[VM 里的其他入口：localhost platform server 和命令执行接口](../reference/behavior.md#agentcore-e-layer-best-practices.s4.claim.vm-internal-entrypoints)、[Runtime 网络配置检查（VPC、终端节点、安全组、localhost）](../checks/network-checklist.md#agentcore-e-layer-best-practices.s4.check.network-checklist)、[公有子网不能给 Runtime 提供出公网的能力，出公网走 NAT 网关](../reference/behavior.md#agentcore-e-layer-best-practices.s4.claim.public-subnet-no-egress)、[数据面和控制面的 PrivateLink 接口终端节点](../reference/config.md#agentcore-e-layer-best-practices.s4.claim.privatelink-endpoints)、[用 S3 Files 或 EFS 时，安全组出站只开放到 mount target 的 TCP…](../reference/config.md#agentcore-e-layer-best-practices.s4.claim.sg-egress-nfs)、[VPC 终端节点 policy 只能按 IAM 主体限制，OAuth 调用要把 Princip…](../reference/iam_policy.md#agentcore-e-layer-best-practices.s4.claim.vpce-policy-oauth)

| 做法 | 说明 |
|---|---|
| 访问内网资源时，用 VPC 模式，ENI 放在私有子网 | 公有子网不能给 Runtime 提供出公网的能力。要出公网，就走 NAT 网关 |
| 为数据面和控制面建 PrivateLink 接口终端节点 | `com.amazonaws.region.bedrock-agentcore` 和 `…bedrock-agentcore-control`，调用 API 时不经过公网 |
| 容器部署时配好依赖的终端节点 | ECR（dkr、api）、S3 gateway endpoint、CloudWatch Logs。S3 gateway endpoint 还能省掉 NAT 处理镜像层的流量费 |
| 收紧 S3 gateway endpoint 的 policy | 容器部署只允许 ECR 镜像层所在的桶；直接代码部署只允许 AgentCore 的代码桶，并加 `aws:PrincipalServiceName` 条件；用了 Session storage 的，再加上它的存储桶 |
| 安全组出站规则按最小需要配置 | 用 S3 Files 或 EFS 时，只开放到 mount target 的 TCP 2049 |
| VPC 终端节点 policy 按认证方式配置 | 终端节点 policy 只能按 IAM 主体限制。OAuth 调用要把 Principal 设为 `*`，靠 JWT 授权器把关 |
| 限制 Agent 访问 localhost | HTTP 请求类工具要做 URL 过滤；sidecar 只放行实际用到的端口 |
