---
title: "自带文件系统是共享存储，不是按用户隔离的存储"
type: pitfall
id: agentcore-e-layer-best-practices.s6.pitfall.byo-fs-shared-directory
chapter: s6
basis: official
tags: [pitfall, severity-high]
source: ["§6.1"]
---

# <a id="agentcore-e-layer-best-practices.s6.pitfall.byo-fs-shared-directory"></a>自带文件系统是共享存储，不是按用户隔离的存储
`严重度：高` `官方` · 来源：§6.1（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[自建方案：每用户一个 S3 Files access point](../tasks/per-user-s3files-access-point.md#agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point) · 被引用于：[没有一个托管选项能同时满足"数据在自己的 S3、按用户隔离、跨会话长期保留"](../reference/feature.md#agentcore-e-layer-best-practices.s6.claim.no-managed-option-meets-three) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.pitfall.byo-fs-shared-directory,agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point render: paraphrase -->
**现象**：多个用户共用一个 Runtime 时，所有人看到的是同一个目录
**原因**：access point 配置在 Runtime 上，平台会把它挂进这个 Runtime 的每一个会话，执行角色也要有挂载这个 access point 的权限
**处理**：用第 6.2 节的自建方案
