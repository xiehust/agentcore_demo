---
title: "JWT 入站认证下，用户拿自己的 JWT 也能调命令接口，在自己的 microVM 里拿到 root"
type: pitfall
id: agentcore-e-layer-best-practices.s4.pitfall.jwt-user-command-root
chapter: s4
basis: tested
tags: [pitfall, severity-high]
source: ["§4.3"]
---

# <a id="agentcore-e-layer-best-practices.s4.pitfall.jwt-user-command-root"></a>JWT 入站认证下，用户拿自己的 JWT 也能调命令接口，在自己的 microVM 里拿到 root
`严重度：高` `实测` · 来源：§4.3（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
相关：另见 §3.7、缓解措施：[即使拿到 root 和自己的凭证，挂别人的 access point 或文件系统根目录也会被服…](../reference/behavior.md#agentcore-e-layer-best-practices.s4.claim.root-cannot-mount-others)、另见：[Gateway 的 Runtime target 走 /invocations 路径，用户到不…](../reference/behavior.md#agentcore-e-layer-best-practices.s4.claim.gateway-target-invocations-path) · 被引用于：[InvokeAgentRuntime 与 InvokeAgentRuntimeCommand…](../reference/iam_action.md#agentcore-e-layer-best-practices.s4.claim.separate-command-authorization) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.pitfall.jwt-user-command-root,agentcore-e-layer-best-practices.s4.claim.root-cannot-mount-others,agentcore-e-layer-best-practices.s4.claim.gateway-target-invocations-path render: paraphrase -->
**现象**：Runtime 用 JWT 入站认证时，用户拿自己的 JWT 也能调用 InvokeAgentRuntimeCommand，命令以容器的 root 身份执行，用户能在自己的 microVM 里拿到 root
**原因**：IAM action 的分离只对 SigV4 调用方生效，对 JWT 用户不起作用
**处理**：可选的收紧办法：面向用户的 Runtime 前置 Gateway 并配置 allowedWorkloadConfiguration，让用户没法直连 Runtime；运维用的命令执行放到另一个 SigV4 认证的 Runtime 或版本上，只授权给运维角色；按「用户可能拿到自己 VM 的 root」来设计
**如何发现**：用用户的 JWT 直接调用 InvokeAgentRuntimeCommand，看是否能执行命令
**依据**：自建参考实现的实测
