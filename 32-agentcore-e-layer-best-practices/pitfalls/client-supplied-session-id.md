---
title: "客户端能自己指定 Session ID，A 用户就能进入 B 的 microVM"
type: pitfall
id: agentcore-e-layer-best-practices.s3.pitfall.client-supplied-session-id
chapter: s3
basis: official
tags: [pitfall, severity-high]
source: ["§3.3"]
---

# <a id="agentcore-e-layer-best-practices.s3.pitfall.client-supplied-session-id"></a>客户端能自己指定 Session ID，A 用户就能进入 B 的 microVM
`严重度：高` `官方` · 来源：§3.3（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[Session ID 用已认证的用户标识算出：uuid5(NAMESPACE, tenant…](../reference/config.md#agentcore-e-layer-best-practices.s3.claim.session-id-from-sub)、缓解措施：[microVM 里再校验一次：本会话绑定的 sub 与本请求的 sub 一致](../checks/microvm-sub-binding.md#agentcore-e-layer-best-practices.s3.check.microvm-sub-binding) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.pitfall.client-supplied-session-id,agentcore-e-layer-best-practices.s3.claim.session-id-from-sub,agentcore-e-layer-best-practices.s3.check.microvm-sub-binding render: paraphrase -->
**现象**：A 用户只要拿到 B 的 Session ID，就能进入 B 的 microVM，读到 B 在内存和本地盘上的数据
**原因**：Session ID 只是一个字符串；平台会把同一个 ID 的请求送到同一台 microVM，但不会检查这个 ID 是不是属于当前用户，而客户端可以自己指定 Session ID
**处理**：Session ID 由服务端确定，不接受客户端传入；由服务端用已认证的用户标识算出；再在 microVM 里校验一次：Agent 代码记下会话第一个请求的 sub，之后每个请求都和它比对，sub 不一致的请求一律被拒绝
