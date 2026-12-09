---
title: "root 攻击测试：拿到 root 也只能看到自己的数据"
type: check
id: agentcore-e-layer-best-practices.s6.check.root-attack-test
chapter: s6
basis: tested
tags: [check, volatile]
source: ["§6.2"]
as_of: "2026-10-21"
---

# <a id="agentcore-e-layer-best-practices.s6.check.root-attack-test"></a>root 攻击测试：拿到 root 也只能看到自己的数据
`实测` `易变：使用前复核` · 来源：§6.2（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4) · 核对于 2026-10-21 · 适用：us-west-2
相关：验证对象：[每用户 access point 的隔离靠四层](../reference/iam_policy.md#agentcore-e-layer-best-practices.s6.claim.four-layer-isolation) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.check.root-attack-test,agentcore-e-layer-best-practices.s6.claim.four-layer-isolation render: paraphrase -->
**方法**：在 alice 的 microVM 里以 root 身份、拿着 alice 的凭证，去挂 bob 的 AP 和文件系统根目录。

**预期结果**：服务端都返回 access denied by server（5/5 通过）；即使拿到 root，最多也只能看到 alice 自己的数据。这是自建方案的参考实现在 2026-10-21、us-west-2 的测试结果，摘自测试报告。

**要交回的证据**：素材未写。**失败时**：拿着 alice 的凭证能挂上 bob 的 AP，或能绕过 AP 挂上根目录、看到所有用户的数据；这两种情况分别是第 1 层会话策略和第 2 层文件系统策略（显式 Deny）要挡住的风险。
