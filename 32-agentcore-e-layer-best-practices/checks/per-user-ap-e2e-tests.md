---
title: "每用户 AP 参考实现：端到端测试 33/33 通过"
type: check
id: agentcore-e-layer-best-practices.s6.check.per-user-ap-e2e-tests
chapter: s6
basis: tested
tags: [check, volatile]
source: ["§6.2"]
as_of: "2026-10-21"
---

# <a id="agentcore-e-layer-best-practices.s6.check.per-user-ap-e2e-tests"></a>每用户 AP 参考实现：端到端测试 33/33 通过
`实测` `易变：使用前复核` · 来源：§6.2（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4) · 核对于 2026-10-21 · 适用：us-west-2
相关：验证对象：[自建方案：每用户一个 S3 Files access point](../tasks/per-user-s3files-access-point.md#agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.check.per-user-ap-e2e-tests,agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point render: paraphrase -->
**方法**：运行参考实现的端到端测试，覆盖入口认证、没开户的用户被拒绝、agent 读不到凭证文件、跨用户的文件不可见、会话和用户绑定（包括两个用户并发抢同一个新会话）、执行角色的攻击面、STS 轮换、停用和恢复、跨 microVM 持久化。

**预期结果**：33/33 通过。这是自建方案的参考实现在 2026-10-21、us-west-2 的测试结果，摘自测试报告。

**要交回的证据**：素材未写。**失败时**：素材未写。
