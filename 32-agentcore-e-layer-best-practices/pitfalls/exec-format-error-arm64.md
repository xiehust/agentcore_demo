---
title: "镜像构建失败，报 exec format error（Runtime 要求 ARM64）"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.exec-format-error-arm64
chapter: s7
basis: official
tags: [pitfall, severity-medium]
source: ["§7.4"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.exec-format-error-arm64"></a>镜像构建失败，报 exec format error（Runtime 要求 ARM64）
`严重度：中` `官方` · 来源：§7.4（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
原表：[sec-7.4.tbl1](../tables/sec-7.4.tbl1.md) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.exec-format-error-arm64 render: paraphrase -->
**现象**：镜像构建失败，报 exec format error
**原因**：Runtime 要求 ARM64 镜像
**处理**：用 --platform linux/arm64 构建
