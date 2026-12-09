---
title: "原表 sec-3.5.tbl1：多渠道接入：渠道身份映射为企业身份"
type: table
source: ["§3.5"]
---

# 原表 sec-3.5.tbl1：多渠道接入：渠道身份映射为企业身份

来源：§3.5 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[多渠道共用一个 Runtime：入站认证统一选 SigV4 还是 JWT](../decisions/multichannel-inbound-auth.md#agentcore-e-layer-best-practices.s3.decision.multichannel-inbound-auth)

| 入站认证 | 做法 | 代价 |
|---|---|---|
| SigV4 | resource policy 限定接入层为唯一调用方，用户身份由接入层确定的 Session ID 承载。Agent 需代表用户访问第三方服务时，仅接入层持有 `InvokeAgentRuntimeForUser`，经 `User-Id` header 传递映射表中的用户标识，并记录调用方与 user-id 的对应关系（[3.4](§3.4)） | microVM 内没有用户 JWT，依赖 JWT 的组件需改为校验接入层签发的短期票据 |
| JWT | 接入层在账号绑定时获得用户的刷新令牌，调用时代用户换取 JWT | 接入层需安全保管刷新令牌 |
