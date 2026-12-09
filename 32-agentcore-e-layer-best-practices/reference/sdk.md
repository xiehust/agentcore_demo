---
title: "参考：SDK（`sdk`）"
type: reference
kind: sdk
---

# 参考：SDK（`sdk`）

本页汇总素材中 `sdk` 类的 2 条事实，同一对象的事实排在一起。值和名称照抄素材；总表下面是每条的原文陈述。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [V2 快照中的客户端缓存](#agentcore-e-layer-best-practices.s2.claim.v2-client-cache-in-snapshot) |  | Runtime V2 | `官方` | §2.5 |
| [`context.request_headers`](#agentcore-e-layer-best-practices.s3.claim.sdk-request-headers) |  |  | `官方` `易变：使用前复核` | §3.8 |

## 条目

### <a id="agentcore-e-layer-best-practices.s2.claim.v2-client-cache-in-snapshot"></a>V2 快照中的客户端缓存
`官方` · 来源：§2.5（从 Demo 到 10 万用户：AgentC…） · 适用：Runtime V2
相关：属于：[平台版本 V2（platformVersion）](../concepts/platform-version-v2-snapshot.md#agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot) · 代码：[sec-2.5.code1.py](../code/sec-2.5.code1.py) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.claim.v2-client-cache-in-snapshot render: verbatim -->
客户端里缓存的端点解析、凭证解析、连接池会进入快照，能缩短恢复后第一个请求的耗时；快照恢复后 socket 不可用，SDK 会自动重新建连。

### <a id="agentcore-e-layer-best-practices.s3.claim.sdk-request-headers"></a>`context.request_headers`
`官方` `易变：使用前复核` · 来源：§3.8（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.claim.sdk-request-headers render: verbatim -->
SDK 里的 context.request_headers 只包含 Authorization 和 Custom- 前缀的 header；allowlist 里的其他 header 要从 context.request.headers 读。
