---
title: "没开 MMDSv2 的 Runtime 调用返回 ValidationException"
type: pitfall
id: agentcore-e-layer-best-practices.s4.pitfall.mmdsv2-not-enabled
chapter: s4
basis: official
tags: [pitfall, severity-high, volatile]
source: ["§4.2"]
---

# <a id="agentcore-e-layer-best-practices.s4.pitfall.mmdsv2-not-enabled"></a>没开 MMDSv2 的 Runtime 调用返回 ValidationException
`严重度：高` `官方` `易变：使用前复核` · 来源：§4.2（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.pitfall.mmdsv2-not-enabled render: paraphrase -->
**现象**：调用 Runtime 返回 ValidationException（"This runtime is not MMDSv2-enabled"）
**原因**：从 2026 年 6 月 30 日起，没有开启 MMDSv2 的 Runtime 调用时会被拒绝
**处理**：调用 UpdateAgentRuntime，把 metadataConfiguration.requireMMDSV2 设为 true；在 IaC 里显式写上这个字段，不要依赖默认值。已经在跑的会话不受影响
**如何发现**：调用返回的 ValidationException 消息为 "This runtime is not MMDSv2-enabled"
