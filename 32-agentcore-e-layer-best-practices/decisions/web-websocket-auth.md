---
title: "Web 端流式连接：WebSocket 的三种接法"
type: decision
id: agentcore-e-layer-best-practices.s3.decision.web-websocket-auth
chapter: s3
basis: inference
tags: [decision, escalate-if-unclear]
source: ["§3.6"]
---

# <a id="agentcore-e-layer-best-practices.s3.decision.web-websocket-auth"></a>Web 端流式连接：WebSocket 的三种接法
`escalate: if_unclear（意图不明确时问人）` `推断` · 来源：§3.6（从 Demo 到 10 万用户：AgentC…） · 上游：[walkley/acruntime-s3files-isola…](../sources.md#agentcore-e-layer-best-practices:doc-acruntime-s3files-isolation)、[Connect using pre-signed URL](../sources.md#agentcore-e-layer-best-practices:doc-runtime-get-started-websocket)、[Python client with OAuth](../sources.md#agentcore-e-layer-best-practices:doc-runtime-get-started-websocket-2)、[Browser JavaScript client with…](../sources.md#agentcore-e-layer-best-practices:doc-runtime-get-started-websocket-3)
相关：依赖：[microVM 里再校验一次：本会话绑定的 sub 与本请求的 sub 一致](../checks/microvm-sub-binding.md#agentcore-e-layer-best-practices.s3.check.microvm-sub-binding)、另见 §6.2 · 原表：[sec-3.6.tbl1](../tables/sec-3.6.tbl1.md) · 被引用于：[浏览器的 WebSocket API 无法设置 Authorization header](../reference/behavior.md#agentcore-e-layer-best-practices.s3.claim.browser-websocket-no-auth-header) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.decision.web-websocket-auth,agentcore-e-layer-best-practices.s3.check.microvm-sub-binding render: paraphrase -->
**问题**：浏览器无法在 WebSocket 握手里设置 Authorization header，Web 端流式连接选哪种接法？

**选项**：
- `a-sigv4-presigned-url`：浏览器携带 JWT 向接入层申请连接；接入层校验 JWT、确定 Session ID，用 SigV4 生成短期有效的预签名 wss URL 返回；浏览器直连 Runtime
  - 适用：已建多渠道接入层并采用 SigV4
  - 代价：少一跳代理，Session ID 由接入层控制；Runtime 为 IAM 入站认证，microVM 内没有用户 JWT，broker 需改为校验接入层签发的短期票据
- `b-access-layer-proxy`：浏览器与接入层建立 WebSocket；接入层校验 JWT 后，以带 Authorization header 的握手连接 Runtime，并转发双向消息
  - 适用：需要 microVM 获得用户 JWT 并统一管控会话
  - 代价：Runtime 保持 JWT 入站认证，接入层统一控制 Session ID；多一跳代理
- `c-browser-jwt-direct`：浏览器把 base64url 编码后的 token 放入 Sec-WebSocket-Protocol（格式 base64UrlBearerAuthorization.<token>，并附加 sentinel 子协议 base64UrlBearerAuthorization），直连 Runtime，不经过接入层
  - 适用：仅有 Web 通道、追求架构最简，且必须实现 microVM 内的 sub 校验
  - 代价：少一跳代理且保留 JWT；Session ID 由浏览器携带，接入层无法控制，会话与用户的绑定完全依赖 microVM 内的 sub 校验

**推荐**：已建多渠道接入层并采用 SigV4 时选 (a)；需要 microVM 获得用户 JWT 并统一管控会话时选 (b)；仅有 Web 通道、追求架构最简时选 (c)，且必须实现 microVM 内的 sub 校验（推断）

**何时问人**：取决于是否已有多渠道接入层、microVM 是否需要用户 JWT；(b) 由接入层代为携带 token 是基于文档能力的架构组合，文档未单独描述
