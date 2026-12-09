---
title: "V2 下启动时缓存工具目录，工具清单冻结在打快照的那一刻"
type: pitfall
id: agentcore-e-layer-best-practices.s2.pitfall.v2-cached-tool-catalog-frozen
chapter: s2
basis: official
tags: [pitfall]
source: ["§2.5"]
---

# <a id="agentcore-e-layer-best-practices.s2.pitfall.v2-cached-tool-catalog-frozen"></a>V2 下启动时缓存工具目录，工具清单冻结在打快照的那一刻
`官方` · 来源：§2.5（从 Demo 到 10 万用户：AgentC…） · 适用：Runtime V2
相关：属于：[平台版本 V2（platformVersion）](../concepts/platform-version-v2-snapshot.md#agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.pitfall.v2-cached-tool-catalog-frozen,agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot render: paraphrase -->
**现象**：Agent 的工具清单冻结在打快照的那一刻
**原因**：启动时从 Gateway 拉取工具目录并缓存下来，被写进快照
**处理**：不要在启动阶段缓存会变化的数据
