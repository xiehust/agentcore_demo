---
title: "状态外置：先用托管方案，有自有 S3 / 按用户隔离要求再自建"
type: decision
id: agentcore-e-layer-best-practices.s0.decision.state-managed-or-self-built
chapter: s0
basis: recommendation
tags: [decision, escalate-if-unclear, preview, volatile]
source: [s0-1, "§0"]
---

# <a id="agentcore-e-layer-best-practices.s0.decision.state-managed-or-self-built"></a>状态外置：先用托管方案，有自有 S3 / 按用户隔离要求再自建
`escalate: if_unclear（意图不明确时问人）` `建议` `preview` `易变：使用前复核` · 来源：s0-1、§0（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：另见：[有状态的 Agent 和无状态的 Runtime：按状态类型选存放位置](state-placement.md#agentcore-e-layer-best-practices.s6.decision.state-placement)、缓解：[状态写本地磁盘：microVM 被回收后本地文件和内存一起消失](../pitfalls/local-state-lost-on-reclaim.md#agentcore-e-layer-best-practices.s1.pitfall.local-state-lost-on-reclaim) · 被引用于：[同一 Session ID 再次调用会新起 microVM：会话还在，内存和本地盘没了](../reference/behavior.md#agentcore-e-layer-best-practices.s2.claim.session-resume-new-microvm) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.decision.state-managed-or-self-built,agentcore-e-layer-best-practices.s6.decision.state-placement,agentcore-e-layer-best-practices.s1.pitfall.local-state-lost-on-reclaim render: paraphrase -->
**问题**：Runtime 没有状态，Agent 的状态放到 Runtime 外面时，用托管方案还是自建方案？

**选项**：
- `managed`：会话内的临时文件用 Session storage〔Preview〕，对话和长期记忆用 Memory，浏览器登录态用 Browser profile
  - 适用：先用
  - 代价：用 Session storage 要能接受 1 GB 上限、14 天不用就清空、发版就清空；对话和记忆、浏览器登录态有现成的托管能力，不用自建
- `self-built`：每用户一个 S3 Files access point，加上只能挂这个 access point 的 STS 凭证
  - 适用：要满足"数据在自己的 S3、按用户隔离、跨会话保留"
  - 代价：要自建

**推荐**：先用托管方案；要满足"数据在自己的 S3、按用户隔离、跨会话保留"时再用自建方案（建议）

**何时问人**：取决于是否要求数据在自己的 S3、按用户隔离、跨会话保留
