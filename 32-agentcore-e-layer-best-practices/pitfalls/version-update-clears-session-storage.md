---
title: "版本更新会清空 Session storage"
type: pitfall
id: agentcore-e-layer-best-practices.s2.pitfall.version-update-clears-session-storage
chapter: s2
basis: official
tags: [pitfall]
source: ["§2.6"]
---

# <a id="agentcore-e-layer-best-practices.s2.pitfall.version-update-clears-session-storage"></a>版本更新会清空 Session storage
`官方` · 来源：§2.6（从 Demo 到 10 万用户：AgentC…）
相关：另见：[同一 Session ID 再次调用会新起 microVM：会话还在，内存和本地盘没了](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.session-resume-new-microvm)、另见 §6.1 · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.pitfall.version-update-clears-session-storage,agentcore-e-layer-best-practices.s2.claim.session-resume-new-microvm render: paraphrase -->
**现象**：Runtime 版本更新后，托管 Session storage 重置成空的文件系统
**原因**：版本更新会清空 Session storage
**处理**：频繁发版的团队，把需要长期保存的数据放在其他地方
