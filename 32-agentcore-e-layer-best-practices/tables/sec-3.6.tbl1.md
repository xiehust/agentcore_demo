---
title: "原表 sec-3.6.tbl1：Web 端流式连接：WebSocket 的三种接法"
type: table
source: ["§3.6"]
---

# 原表 sec-3.6.tbl1：Web 端流式连接：WebSocket 的三种接法

来源：§3.6 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[一个 Runtime 同一时间只能用一种入站认证](../reference/limit.md#agentcore-e-layer-best-practices.s3.claim.one-inbound-auth-per-runtime)、[Web 端流式连接：WebSocket 的三种接法](../decisions/web-websocket-auth.md#agentcore-e-layer-best-practices.s3.decision.web-websocket-auth)

| 接法 | 步骤（对应图中编号） | 取舍 | 文档依据 |
|---|---|---|---|
| (a) SigV4 预签名 URL | ① 浏览器携带 JWT 向接入层申请连接；② 接入层校验 JWT、确定 Session ID，用 SigV4 生成短期有效的预签名 wss URL 返回；③ 浏览器直连 Runtime | 少一跳代理，Session ID 由接入层控制；Runtime 为 IAM 入站认证，microVM 内没有用户 JWT，6.2 的 broker 需改为校验接入层签发的短期票据（可参考 [walkley/acruntime-s3files-isolation](https://github.com/walkley/acruntime-s3files-isolation) 的 KMS 签名票据） | [Connect using pre-signed URL](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-websocket.html#websocket-sigv4-presigned) |
| (b) 接入层代理 | ① 浏览器与接入层建立 WebSocket；② 接入层校验 JWT 后，以带 `Authorization` header 的握手连接 Runtime，并转发双向消息 | Runtime 保持 JWT 入站认证，接入层统一控制 Session ID；多一跳代理 | 文档给出非浏览器客户端在 `Authorization` header 中携带 Bearer token 的方式（[Python client with OAuth](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-websocket.html#websocket-oauth-python)）。由接入层代理并代为携带 token 是基于该能力的架构组合，文档未单独描述〔推断〕 |
| (c) 浏览器携带 JWT 直连 | ① 浏览器把 base64url 编码后的 token 放入 `Sec-WebSocket-Protocol`（格式 `base64UrlBearerAuthorization.<token>`，并附加 sentinel 子协议 `base64UrlBearerAuthorization`），直连 Runtime | 少一跳代理且保留 JWT；Session ID 由浏览器携带，接入层无法控制，会话与用户的绑定完全依赖 microVM 内的 sub 校验（[6.2](§6.2) 第 6 步） | [Browser JavaScript client with OAuth](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-websocket.html#websocket-oauth-browser)，文档说明该方式专为浏览器无法设置 header 的场景提供 |
