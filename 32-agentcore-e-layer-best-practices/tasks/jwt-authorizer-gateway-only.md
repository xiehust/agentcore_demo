---
title: "配置 JWT 授权器，只允许指定的 Gateway 调用"
type: task
id: agentcore-e-layer-best-practices.s3.recipe.jwt-authorizer-gateway-only
chapter: s3
basis: official
tags: [task]
source: ["§3.2"]
---

# <a id="agentcore-e-layer-best-practices.s3.recipe.jwt-authorizer-gateway-only"></a>配置 JWT 授权器，只允许指定的 Gateway 调用
`官方` · 来源：§3.2（从 Demo 到 10 万用户：AgentC…）
代码：[sec-3.2.code1.json](../code/sec-3.2.code1.json) · 章节：[3 企业特征一：单点登录、多渠道接入与用户身份](../topics/s3.md)
<!-- unit: agentcore-e-layer-best-practices.s3.recipe.jwt-authorizer-gateway-only render: paraphrase -->
**目标**：在 authorizerConfiguration.customJWTAuthorizer 里配好 discovery、client 和允许的 Gateway，让直接调用 Runtime 的请求被拒绝。

**步骤**：
1. discoveryUrl 指向 IdP 的 /.well-known/openid-configuration，平台据此找到 issuer 和公钥。
2. allowedClients 填允许的 client-id（生产环境再加上 allowedAudience、allowedScopes 和必需的自定义 claim）。
3. allowedWorkloadConfiguration.hostingEnvironments 填 Gateway 的 ARN。

**怎么验证**：直接调用 Runtime（工作负载链里不包含这个 Gateway）的请求被拒绝。

## 代码与验证

### 步骤 1 · [sec-3.2.code1.json](../code/sec-3.2.code1.json) 第 4–4 行

```json
      "discoveryUrl": "https://<idp>/.well-known/openid-configuration",   // ①
```

### 步骤 2 · [sec-3.2.code1.json](../code/sec-3.2.code1.json) 第 5–5 行

```json
      "allowedClients": ["<client-id>"],                                  // ②
```

### 步骤 3 · [sec-3.2.code1.json](../code/sec-3.2.code1.json) 第 6–10 行

```json
      "allowedWorkloadConfiguration": {                                   // ③
        "hostingEnvironments": [
          { "arn": "arn:aws:bedrock-agentcore:<region>:<acct>:gateway/<gw-id>" }
        ]
      }
```
