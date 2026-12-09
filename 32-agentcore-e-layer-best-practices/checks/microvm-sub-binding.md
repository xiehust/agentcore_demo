---
title: "microVM 里再校验一次：本会话绑定的 sub 与本请求的 sub 一致"
type: check
id: agentcore-e-layer-best-practices.s3.check.microvm-sub-binding
chapter: s3
basis: recommendation
tags: [check]
source: ["§3.3", "§3"]
---

# <a id="agentcore-e-layer-best-practices.s3.check.microvm-sub-binding"></a>microVM 里再校验一次：本会话绑定的 sub 与本请求的 sub 一致
`建议` · 来源：§3.3、§3（从 Demo 到 10 万用户：AgentC…）
相关：缓解：[客户端能自己指定 Session ID，A 用户就能进入 B 的 microVM](../pitfalls/client-supplied-session-id.md#agentcore-e-layer-best-practices.s3.pitfall.client-supplied-session-id)、另见 §6.2 · 被引用于：[Web 端流式连接：WebSocket 的三种接法](../decisions/web-websocket-auth.md#agentcore-e-layer-best-practices.s3.decision.web-websocket-auth) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.check.microvm-sub-binding,agentcore-e-layer-best-practices.s3.pitfall.client-supplied-session-id render: paraphrase -->
**方法**：Agent 代码记下会话第一个请求的 sub，之后每个请求都和它比对。

**预期结果**：sub 不一致的请求一律被拒绝。

**要交回的证据**：素材未写。**失败时**：sub 不一致的请求没被拒绝时，挡不住上游路由出错，也挡不住两个用户的首个请求同时打到同一个新会话；这时 A 用户可能进入 B 的 microVM，读到 B 在内存和本地盘上的数据。
