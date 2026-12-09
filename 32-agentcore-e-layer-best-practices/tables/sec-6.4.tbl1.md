---
title: "原表 sec-6.4.tbl1：V2 冷启动：将冷启动所需文件保留在快照中"
type: table
source: ["§6.4"]
---

# 原表 sec-6.4.tbl1：V2 冷启动：将冷启动所需文件保留在快照中

来源：§6.4 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[page pin 实测效果：首次挂载冷读量和耗时大幅下降](../reference/metric.md#agentcore-e-layer-best-practices.s6.claim.page-pin-measured-effect)

| 指标（实测） | 不 pin | pin |
|---|---|---|
| 首次挂载 S3 Files 的冷读量 | 约 37 MB，225 次 major fault | 3–4 MB，5–6 次 major fault |
| 首次挂载耗时 | 0.8–24 s | 0.7–4.6 s |
| 挂载耗时 p50（上线前后各 2 天） | 1.96 s | 0.80 s |
| 开端口前多花的时间 | — | 约 30–40 ms |
