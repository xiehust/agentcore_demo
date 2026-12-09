---
title: "原表 sec-4.1.tbl1：执行角色"
type: table
source: ["§4.1"]
---

# 原表 sec-4.1.tbl1：执行角色

来源：§4.1 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[执行角色最小权限审查](../checks/execution-role-least-privilege.md#agentcore-e-layer-best-practices.s4.check.execution-role-least-privilege)、[生产环境用 CLI 自动生成的执行角色，Agent 能调用没打算开放的模型](../pitfalls/cli-generated-role.md#agentcore-e-layer-best-practices.s4.pitfall.cli-generated-role)、[执行角色 trust policy 带 aws:SourceAccount 和 aws:Sou…](../checks/trust-policy-confused-deputy.md#agentcore-e-layer-best-practices.s4.check.trust-policy-confused-deputy)、[执行角色权限高于调用方，低权限用户借 Agent 提权](../pitfalls/execution-role-escalation.md#agentcore-e-layer-best-practices.s4.pitfall.execution-role-escalation)、[不用 VPC condition key，有人建出公网模式的 Runtime 绕开网络管控](../pitfalls/runtime-outside-approved-vpc.md#agentcore-e-layer-best-practices.s4.pitfall.runtime-outside-approved-vpc)

| 做法 | 为什么 | 不这样做会怎样 |
|---|---|---|
| 生产环境不要用 CLI 自动生成的角色。用 `agentcore build` 生成模板，审查 `agentcore/cdk/cdk.out/` 后，再用 `--role-arn` 传入自己维护的最小权限角色 | CLI 默认生成的角色可以调用账号里所有基础模型和推理配置 | Agent 能调用你没打算开放的模型，费用和合规都不受控 |
| Resource 写具体 ARN，不用通配符 | 最小权限 | 权限会随账号里资源的增加而自动扩大 |
| trust policy 加 `aws:SourceAccount` 和 `aws:SourceArn` | 防止 confused deputy：别的 AgentCore 资源不能冒用你的执行角色 | 同账号或跨账号的其他 Runtime 可以 assume 这个角色 |
| 执行角色的权限 ≤ 能调用这个 Runtime 的主体的权限 | 防止权限提升 | 权限低的用户通过调用 Agent，间接用上了执行角色更高的权限 |
| 用 `bedrock-agentcore:subnets` 和 `bedrock-agentcore:securityGroups` condition key，要求 Runtime 必须部署在批准的 VPC 里 | 把网络合规写进 IAM，不靠人工检查 | 有人建出公网模式的 Runtime，绕开网络管控 |
| 用 IAM Access Analyzer 校验策略 | 自动发现过宽的权限 | — |
