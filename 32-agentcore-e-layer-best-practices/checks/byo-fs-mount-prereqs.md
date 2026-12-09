---
title: "自带文件系统的挂载前提：同账号、同 VPC、同可用区、UID/GID 一致"
type: check
id: agentcore-e-layer-best-practices.s6.check.byo-fs-mount-prereqs
chapter: s6
basis: official
tags: [check]
source: ["§6.1"]
---

# <a id="agentcore-e-layer-best-practices.s6.check.byo-fs-mount-prereqs"></a>自带文件系统的挂载前提：同账号、同 VPC、同可用区、UID/GID 一致
`官方` · 来源：§6.1（从 Demo 到 10 万用户：AgentC…）
章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.check.byo-fs-mount-prereqs render: paraphrase -->
**方法**：核对文件系统与 Runtime 所在的账号和 VPC、Runtime 子网与 mount target 的可用区，以及 access point 上的 POSIX UID/GID 与容器进程用户。

**预期结果**：同一个账号、同一个 VPC，至少有一个 Runtime 子网和 mount target 在同一个可用区；access point 的 UID 和 GID 与容器进程的用户一致（非 root 容器通常是 1000:1000，root 是 0:0）。

**要交回的证据**：素材未写。**失败时**：素材未写。
