---
title: "客户端收到 424，看不到具体原因"
type: pitfall
id: agentcore-e-layer-best-practices.s7.pitfall.opaque-424
chapter: s7
basis: inference
tags: [pitfall, severity-medium, volatile]
source: ["§7.4"]
---

# <a id="agentcore-e-layer-best-practices.s7.pitfall.opaque-424"></a>客户端收到 424，看不到具体原因
`严重度：中` `推断` `易变：使用前复核` · 来源：§7.4（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4) · 素材核对于 2026-10-28
相关：另见：[每个挂载点超时 30 秒，任一挂载失败整次调用返回 HTTP 424](../reference/behavior.md#agentcore-e-layer-best-practices.s6.claim.mount-timeout-http-424) · 原表：[sec-7.4.tbl1](../tables/sec-7.4.tbl1.md) · 章节：[7 生命周期管理的常见问题](../topics/s7.md)
<!-- unit: agentcore-e-layer-best-practices.s7.pitfall.opaque-424,agentcore-e-layer-best-practices.s6.claim.mount-timeout-http-424 render: paraphrase -->
**说明**：以下为推断
**现象**：客户端收到 424，看不到具体原因
**原因**：挂载失败时平台返回 424；容器自己返回的非 2xx 响应也会被包装成 424，响应体会丢失
**处理**：业务错误改成返回 HTTP 200，加上 {"error": …, "status": …}，由前端按 error 字段处理（实测经验）
