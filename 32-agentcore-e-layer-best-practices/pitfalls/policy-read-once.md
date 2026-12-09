---
title: "修改 S3 上的企业策略文件不会生效"
type: pitfall
id: agentcore-e-layer-best-practices.s9.pitfall.policy-read-once
chapter: s9
basis: official
tags: [pitfall]
source: ["§9.2"]
---

# <a id="agentcore-e-layer-best-practices.s9.pitfall.policy-read-once"></a>修改 S3 上的企业策略文件不会生效
`官方` · 来源：§9.2（从 Demo 到 10 万用户：AgentC…）
章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.pitfall.policy-read-once render: paraphrase -->
**现象**：修改 S3 上的企业策略文件后，修改不会生效
**原因**：策略只在调用 API 时从 S3 读一次
**处理**：素材未给出修复方法（素材没有写修改策略文件后如何让新策略生效）
