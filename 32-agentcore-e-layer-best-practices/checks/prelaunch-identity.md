---
title: "上线前检查清单 · 身份"
type: check
id: agentcore-e-layer-best-practices.s12.check.prelaunch-identity
chapter: s12
basis: recommendation
tags: [check]
source: ["§12"]
---

# <a id="agentcore-e-layer-best-practices.s12.check.prelaunch-identity"></a>上线前检查清单 · 身份
`建议` · 来源：§12（从 Demo 到 10 万用户：AgentC…）
相关：另见 §3.2、另见 §3.3、另见 §3.4、另见 §3.7、另见 §3.5、另见 §3.6、验证对象：[企业身份：登录接企业 IdP，接入层从已认证身份确定 Session ID 并记录对应关系](../reference/other.md#agentcore-e-layer-best-practices.s10.claim.enterprise-identity-session-mapping) · 原表：[sec-12.tbl1](../tables/sec-12.tbl1.md) · 章节：[12 上线前检查清单](../topics/s12.md)
<!-- unit: agentcore-e-layer-best-practices.s12.check.prelaunch-identity,agentcore-e-layer-best-practices.s10.claim.enterprise-identity-session-mapping render: paraphrase -->
**方法**：逐项核对上线前检查清单的"身份"类检查项。

**预期结果**：入站认证用 JWT，discoveryUrl、audience、client、scope、自定义 claim 都已配置；Session ID 由后端从已认证的身份算出，客户端不能指定；服务端记录用户与 Session ID 的对应关系并限制每个用户的会话数，microVM 里校验 sub，不一致返回 403；不用 user-id 委托的 Runtime 已经显式 Deny InvokeAgentRuntimeForUser；用了 Gateway 的，Runtime 已经配置成只接受来自 Gateway 的调用；多渠道接入的回调签名已校验，渠道用户 ID 经账号绑定映射为 tenant:sub，各渠道按同一规则确定 Session ID；Web 端 WebSocket 接法（SigV4 预签名、接入层代理或 JWT 直连）已确定，与 Runtime 的入站认证一致。

**要交回的证据**：素材未写。**失败时**：素材未写。
