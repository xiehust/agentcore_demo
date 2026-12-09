---
title: "凭证轮换 soak 测试：挂载一直可写"
type: check
id: agentcore-e-layer-best-practices.s6.check.credential-rotation-soak
chapter: s6
basis: tested
tags: [check, volatile]
source: ["§6.2"]
as_of: "2026-10-21"
---

# <a id="agentcore-e-layer-best-practices.s6.check.credential-rotation-soak"></a>凭证轮换 soak 测试：挂载一直可写
`实测` `易变：使用前复核` · 来源：§6.2（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4) · 核对于 2026-10-21 · 适用：us-west-2
相关：验证对象：[自建方案：每用户一个 S3 Files access point](../tasks/per-user-s3files-access-point.md#agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.check.credential-rotation-soak,agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point render: paraphrase -->
**方法**：900 秒 TTL 跑 28 分钟、3600 秒 TTL 跑 70 分钟的轮换 soak 测试。

**预期结果**：全程没有手动干预，挂载一直可写；watchdog 续签 TLS 证书时用的是轮换后的新凭证。这是自建方案的参考实现在 2026-10-21、us-west-2 的测试结果，摘自测试报告。

**要交回的证据**：素材未写。**失败时**：素材未写。
