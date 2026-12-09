---
title: "平台版本 V2（platformVersion）"
type: concept
id: agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot
chapter: s2
basis: official
tags: [concept, volatile]
aliases: [platformVersion, "V2 快照启动"]
source: ["§2.5"]
---

# <a id="agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot"></a>平台版本 V2（platformVersion）
`官方` `易变：使用前复核` · 来源：§2.5（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28 · 适用：Runtime V2
别名：`platformVersion`、V2 快照启动 · 被引用于：[V2 在第一次健康的 /ping 时打快照，120 秒内必须报告健康](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.v2-snapshot-timing)、[V2 下在启动阶段生成的随机数、时间、凭证会被写进快照](../pitfalls/v2-startup-values-frozen.md#agentcore-e-layer-best-practices.s2.pitfall.v2-startup-values-frozen)、[V2 快照恢复后加密库随机数状态不会重新播种](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.v2-crypto-rng-not-reseeded)、[V2 目前只在 5 个 Region 可用](../reference/region.md#agentcore-e-layer-best-practices.s2.claim.v2-regions)、[V2 环境变量总大小上限 1.5 KB（代码部署）/ 2.5 KB（容器），小于 V1 的 4…](../reference/limit.md#agentcore-e-layer-best-practices.s2.claim.v2-env-var-size-limit)、[V2 下启动时缓存工具目录，工具清单冻结在打快照的那一刻](../pitfalls/v2-cached-tool-catalog-frozen.md#agentcore-e-layer-best-practices.s2.pitfall.v2-cached-tool-catalog-frozen)、[V2 挂载路径只在调用时可用，启动代码不能依赖挂载点上的文件](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.v2-mount-path-invoke-only)、[V2 恢复后首个请求要冷读挂载工具、CLI、惰性 import 的模块](../pitfalls/v2-page-cache-cold-read.md#agentcore-e-layer-best-practices.s2.pitfall.v2-page-cache-cold-read) 等 3 处 · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot render: verbatim -->
平台版本由 platformVersion 字段指定，默认是 V1。V2 从快照启动：平台把初始化好的环境打成快照，每个新会话都从快照恢复，不再重新初始化，冷启动时间更稳定、和镜像大小及并发量关系不大；V2 还会在会话中途回收已释放的内存。代价是代码结构要跟着调整。

## 不要混淆
<!-- unit: agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot render: paraphrase -->
容易和平台版本 V1 混淆。V1 是 `platformVersion` 的默认值；V2 才从快照启动，每个新会话从快照恢复而不重新初始化。
