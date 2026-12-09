---
title: "V2 快照恢复后首次挂载慢（冷读文件）"
type: pitfall
id: agentcore-e-layer-best-practices.s6.pitfall.v2-first-mount-slow
chapter: s6
basis: tested
tags: [pitfall, severity-medium, volatile]
source: ["§6.3", "§6.4"]
---

# <a id="agentcore-e-layer-best-practices.s6.pitfall.v2-first-mount-slow"></a>V2 快照恢复后首次挂载慢（冷读文件）
`严重度：中` `实测` `易变：使用前复核` · 来源：§6.3、§6.4（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4) · 素材核对于 2026-10-28
相关：缓解措施：[V2 冷启动：将冷启动所需文件保留在快照中（page pin）](../tasks/v2-page-pin.md#agentcore-e-layer-best-practices.s6.recipe.v2-page-pin)、另见 §2.5 · 原表：[sec-6.3.tbl1](../tables/sec-6.3.tbl1.md) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.pitfall.v2-first-mount-slow,agentcore-e-layer-best-practices.s6.recipe.v2-page-pin render: paraphrase -->
**现象**：V2 快照恢复后首次挂载慢、耗时波动很大：以挂载 S3 Files 为例，约 37 MB 要冷读，同一份快照的几次恢复，挂载耗时从不到 1 秒到 24 秒不等
**原因**：首个请求里还会执行一批程序（mount helper 和 efs-proxy、CLI 工具、惰性 import 的 Python 模块、动态链接的 .so）；平台打快照前会清空页缓存，这些文件的内容不在快照里，恢复后要从按需加载的快照盘上冷读
**处理**：开端口之前把这些文件 mmap 住，让它们随内存进快照（page pin）
**依据**：实测
