---
title: "原表 sec-9.2.tbl1：企业策略和代理"
type: table
source: ["§9.2"]
---

# 原表 sec-9.2.tbl1：企业策略和代理

来源：§9.2 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[Browser 企业化能力一览：企业策略、代理、根 CA、Web Bot Auth、扩展](../reference/feature.md#agentcore-e-layer-best-practices.s9.claim.browser-enterprise-capabilities)、[Chromium 企业策略：managed 还是 recommended](../decisions/managed-vs-recommended-policy.md#agentcore-e-layer-best-practices.s9.decision.managed-vs-recommended-policy)、[Browser 代理：会话级配置，domainPatterns 按域名路由，凭证放 Secre…](../reference/config.md#agentcore-e-layer-best-practices.s9.claim.browser-proxy)、[Web Bot Auth（Preview）：用私钥给每个 HTTP 请求签名以减少验证码](../reference/feature.md#agentcore-e-layer-best-practices.s9.claim.web-bot-auth)

| 能力 | 怎么用 | 企业场景 |
|---|---|---|
| Chromium 企业策略：**managed** | `CreateBrowser` 时指定 S3 上的 JSON 策略文件，这个 Browser 的所有会话都生效，不能被覆盖 | 禁用密码管理器和自动填充、限制可访问的 URL、禁止下载 |
| Chromium 企业策略：**recommended** | `StartBrowserSession` 时指定，只对这个会话生效，优先级低于 managed | 按任务调整的用户级偏好 |
| 代理 | 会话级配置，可以用 `domainPatterns` 按域名路由；代理凭证放在 Secrets Manager | 经过企业出口代理访问；内网域名走专门的代理 |
| 根 CA | 配置自定义根证书 | 企业 TLS 拦截代理、内网私有 CA |
| Web Bot Auth 〔Preview〕 | 创建 Browser 时开启，用私钥给每个 HTTP 请求签名（IETF 草案协议） | 减少验证码。效果取决于网站和 bot 防护厂商是否支持，网站仍然可以拦截 |
| 浏览器扩展 | 会话启动时加载 | 企业 SSO 插件、内部工具插件 |
