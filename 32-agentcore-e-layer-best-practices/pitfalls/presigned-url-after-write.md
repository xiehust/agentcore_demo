---
title: "写完马上用预签名 URL 下载，返回 403 或 404"
type: pitfall
id: agentcore-e-layer-best-practices.s6.pitfall.presigned-url-after-write
chapter: s6
basis: recommendation
tags: [pitfall, severity-medium, volatile]
source: ["§6.3"]
---

# <a id="agentcore-e-layer-best-practices.s6.pitfall.presigned-url-after-write"></a>写完马上用预签名 URL 下载，返回 403 或 404
`严重度：中` `建议` `易变：使用前复核` · 来源：§6.3（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4) · 素材核对于 2026-10-28
原表：[sec-6.3.tbl1](../tables/sec-6.3.tbl1.md) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.pitfall.presigned-url-after-write render: paraphrase -->
**现象**：写完马上用预签名 URL 下载，返回 403 或 404
**原因**：S3 Files 停止写入约 60 秒后才同步到 S3 桶
**处理**：下载加重试和退避；兜底方案是直接从文件系统读
