---
title: "被锁定的文件不能在锁定之后被替换（sed -i 会换 inode）"
type: pitfall
id: agentcore-e-layer-best-practices.s6.pitfall.pinned-file-replaced
chapter: s6
basis: recommendation
tags: [pitfall, severity-low]
source: ["§6.4"]
---

# <a id="agentcore-e-layer-best-practices.s6.pitfall.pinned-file-replaced"></a>被锁定的文件不能在锁定之后被替换（sed -i 会换 inode）
`严重度：低` `建议` · 来源：§6.4（从 Demo 到 10 万用户：AgentC…）
相关：另见：[V2 冷启动：将冷启动所需文件保留在快照中（page pin）](../tasks/v2-page-pin.md#agentcore-e-layer-best-practices.s6.recipe.v2-page-pin) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.pitfall.pinned-file-replaced,agentcore-e-layer-best-practices.s6.recipe.v2-page-pin render: paraphrase -->
**现象**：在拉起 pinner、文件被锁定之后再替换被锁定的文件（例如用 sed -i 改配置）
**原因**：sed -i 这类操作会换 inode，被锁定的文件不能在锁定之后被替换
**处理**：改配置的步骤必须在拉起 pinner 之前
