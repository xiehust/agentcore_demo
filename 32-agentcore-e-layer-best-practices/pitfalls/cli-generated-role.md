---
title: "生产环境用 CLI 自动生成的执行角色，Agent 能调用没打算开放的模型"
type: pitfall
id: agentcore-e-layer-best-practices.s4.pitfall.cli-generated-role
chapter: s4
basis: official
tags: [pitfall, severity-high, volatile]
source: ["§4.1"]
---

# <a id="agentcore-e-layer-best-practices.s4.pitfall.cli-generated-role"></a>生产环境用 CLI 自动生成的执行角色，Agent 能调用没打算开放的模型
`严重度：高` `官方` `易变：使用前复核` · 来源：§4.1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
原表：[sec-4.1.tbl1](../tables/sec-4.1.tbl1.md) · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.pitfall.cli-generated-role render: paraphrase -->
**现象**：Agent 能调用你没打算开放的模型，费用和合规都不受控
**原因**：CLI 默认生成的角色可以调用账号里所有基础模型和推理配置
**处理**：生产环境不要用 CLI 自动生成的角色；用 agentcore build 生成模板，审查 agentcore/cdk/cdk.out/ 后，再用 --role-arn 传入自己维护的最小权限角色
