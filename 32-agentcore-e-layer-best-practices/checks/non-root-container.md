---
title: "容器以非 root 用户运行，需要 root 的初始化拆到单独进程"
type: check
id: agentcore-e-layer-best-practices.s4.check.non-root-container
chapter: s4
basis: official
tags: [check]
source: ["§4.4"]
---

# <a id="agentcore-e-layer-best-practices.s4.check.non-root-container"></a>容器以非 root 用户运行，需要 root 的初始化拆到单独进程
`官方` · 来源：§4.4（从 Demo 到 10 万用户：AgentC…）
相关：另见 §6.2 · 章节：[4 企业特征二：访问控制与最小权限](../topics/s4.md)
<!-- unit: agentcore-e-layer-best-practices.s4.check.non-root-container render: paraphrase -->
**方法**：检查 Agent 进程的运行用户；如果挂载等初始化步骤必须用 root，确认已拆成两个进程：以 root 运行的「存储与凭证进程」只做挂载和凭证相关的工作，Agent 进程降权后再启动。

**预期结果**：Agent 进程以非 root 用户运行。

**要交回的证据**：素材未写。**失败时**：素材未写。
