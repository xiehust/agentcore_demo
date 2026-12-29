# 36 · MCP 凭证代理：Agent 能用你的密钥，但拿不到

用户在 AgentCore Runtime 上的 personal agent 里，用**自己的**凭证调用第三方 MCP 服务。凭证只在 AgentCore Gateway 的拦截器（REQUEST interceptor）里取出并注入，Runtime 的代码、环境变量、日志、内存、模型上下文和 IAM 权限里都没有。

[![讲解视频封面：Agent 能用你的密钥，但拿不到](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/mcp-credential-proxy/20261229/poster.png)](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/mcp-credential-proxy/20261229/mcp-credential-proxy.zh-CN.mp4)

[观看讲解视频（5 分 09 秒，中文配音和字幕）](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/mcp-credential-proxy/20261229/mcp-credential-proxy.zh-CN.mp4)

两个例子：

| 例子 | 凭证类型 | 后端 |
|---|---|---|
| 飞书云文档 | 每人自带飞书应用的 ID 和密钥，再授权一次得到用户 token，之后自动刷新 | 飞书官方远程 MCP `https://mcp.feishu.cn/mcp`，只开放 `search-doc`、`fetch-doc` |
| Acme 订单 | 静态 API key | 本 demo 自建的示例“第三方服务”，不依赖外部账号就能跑通 |

![主界面](docs/workspace.png)

## 架构

```mermaid
flowchart LR
  subgraph L[本机]
    W[网页<br/>127.0.0.1]
  end
  subgraph A[AWS]
    R[AgentCore Runtime<br/>Strands Agent]
    G[AgentCore Gateway<br/>CUSTOM_JWT]
    I[拦截器 Lambda]
    P[凭证 API<br/>API Gateway + Lambda]
    V[(DynamoDB + KMS<br/>凭证库)]
    M[Acme MCP<br/>Function URL + AWS_IAM]
  end
  F[飞书 MCP]
  W -- 聊天 token --> R -- 聊天 token --> G
  G <--> I
  I -- 按 sub 取凭证 --> V
  G -- X-Lark-MCP-UAT --> F
  G -- SigV4 + X-Api-Key --> M
  W -- 凭证管理 token --> P -- 只写 --> V
```

1. 用户在网页登录 Cognito，得到两个 15 分钟有效的 token：一个用来聊天，一个用来管理凭证，互不通用。
2. 用户填的凭证经凭证 API 加密后存入 DynamoDB。接口只写不读，查询只返回状态和末尾 4 位。
3. 聊天时，Agent 把用户的聊天 token 转给 Gateway。
4. 拦截器自己再验证一次 token（签名、签发者、有效期、客户端、用途），取出 `sub`，按工具名前缀（`feishu___`、`acme___`）选择服务，取出**这个用户**的凭证，写进发往后端的请求头。

## 为什么 Runtime 拿不到凭证

| 环节 | 做法 |
|---|---|
| 传输 | 凭证从网页直接到凭证 API，不经过 Runtime；注入发生在 Gateway，之后只有第三方服务能看到它 |
| 身份 | 拦截器不假设调用方一定是 Gateway：没有用户本人有效的聊天 token，直接调用这个 Lambda 也取不到凭证。取不到 Cognito 公钥时拒绝 |
| 权限 | Runtime 角色只有调用模型和写日志的权限，没有表、密钥或拦截器的任何权限 |
| 加密 | 每条凭证用独立的数据密钥做 AES-256-GCM，KMS 加密上下文为 `{sub, provider}`，把 A 的密文换到 B 名下也解不开 |
| 密钥策略 | 只有拦截器和飞书授权两个函数的角色能解密。解密权限不委托给 IAM，别的角色光有 `kms:Decrypt` 解不开；但能改密钥策略的人可以给自己加权限，见“防不住什么” |
| 覆盖请求头 | 拦截器每次都写该服务的全部请求头，客户端自带的同名请求头无效。`X-Lark-MCP-TAT` 不在白名单里 |
| 默认拒绝 | 未绑定、未知前缀、白名单外的工具、其他 MCP 方法、内部出错，一律不转发 |
| 不回显登录 token | 拦截器从不返回 `Authorization`，否则 Gateway 会把用户的 JWT 转发给第三方 |
| 日志 | 只记方法、服务名、工具名、结果、拒绝原因的类别和 `sub` 的哈希。Gateway 不开 `exceptionLevel=DEBUG` |

### 飞书 token 刷新

飞书的 refresh token 只能用一次，所以：

- 到期前 10 分钟开始刷新，用 DynamoDB 条件写入加 60 秒租约，保证同时只有一个调用去刷新。
- 锁被占用时，旧 token 没过期就继续用，过期了最多等 5 秒，再不行就提示稍后重试。
- 新 token 先落库再使用。
- 只有飞书明确拒绝（例如 refresh token 已使用、已过期，应用被停用）才标记“需重新绑定”。
- 请求发出后结果不明（超时、断连、返回 502 网页）时保留绑定：旧 token 用到过期，20 秒后用同一个 refresh token 再试。如果上次其实已经成功，飞书会回答“已使用”，这时才要求重新绑定。Lambda 中途被终止、或新 token 没能写进数据库时，也在租约到期后这样处理。
- KMS 操作都在加锁和发请求之前完成，KMS 出错不会占着锁，也不会丢掉新 token。
- 解除绑定或更换应用会作废进行中的授权和刷新，不会把旧凭证写回来。

## 防不住什么

- **Agent 持有用户的聊天 token。** Agent 如果被攻破，在 token 有效的 15 分钟内可以冒充用户调用白名单里的只读工具，但读不到凭证，也不能增删绑定。
- **聊天 token 还能自助操作用户自己的 Cognito 账号。** 用密码登录得到的 access token 都带有 `aws.cognito.signin.user.admin` 权限，AWS 不提供关闭选项。本 demo 只允许管理员重设密码，并把可写属性收到只剩昵称，所以不能靠“改邮箱、找回密码”接管账号。但它仍能注销所有登录（`GlobalSignOut`）、删除账号（`DeleteUser`，留下的密文谁也用不了）、读取资料和改昵称。更彻底的做法是改用 Cognito 托管登录（授权码 + PKCE）和自定义 scope，签发不带这项权限的 token。
- **工具返回的内容会进入模型。** 飞书文档的内容对 Agent 可见；文档里的恶意指令可能诱导 Agent 去读用户的其他文档。
- **第三方服务会收到凭证。** 这是调用它的前提。如果它在响应里回显凭证，Agent 也会看到，因为这里没有过滤响应。接入会回显请求头的服务时，要另加 RESPONSE 拦截器。
- **同一个 AWS 账号里权限较大的身份。** 下面的权限都能绕过隔离，生产环境应收紧并用 CloudTrail 审计，最好把凭证库放进单独的账号：

  | 权限 | 能做什么 |
  |---|---|
  | `kms:PutKeyPolicy`（包括 `kms:*`） | 改密钥策略，给自己加解密权限 |
  | `lambda:UpdateFunctionCode`、`lambda:UpdateFunctionConfiguration` | 改拦截器或飞书授权函数的代码，或改掉它信任的签发者 |
  | `iam:PassRole` + `lambda:CreateFunction`、`iam:UpdateAssumeRolePolicy` | 借用能解密的角色（`e2e/probe.py` 就是这样写入测试数据的） |
  | `cognito-idp:AdminSetUserPassword` 等用户池管理权限 | 重设密码后以用户身份登录 |
  | 对凭证 API 两个 Lambda 的 `lambda:InvokeFunction` | 它们信任 API Gateway 验证过的身份，直接调用时可以伪造。能查看状态、覆盖或删除绑定，但读不到凭证原文 |

- **用户自己的电脑。** 密钥会经过浏览器和本机网页进程，但不落盘。
- **飞书权限会累积。** 用户以前授予同一个应用的权限也会包含在新 token 里，建议为本 demo 单独建一个应用。
- **登录用户可以在自己的会话里执行命令。** 这是 Runtime 的 `InvokeAgentRuntimeCommand` 能力。执行时的权限就是 Runtime 角色，所以这个角色要保持最小权限。

## 部署

需要 Python 3.11+、[uv](https://docs.astral.sh/uv/)，以及有权创建下列资源的 AWS 凭证。账号要能使用 Bedrock 模型 `global.anthropic.claude-sonnet-5-6`，可在 `deploy.py` 顶部换成别的。不需要 Docker。

```bash
cd 36-mcp-credential-proxy
uv venv && source .venv/bin/activate
uv pip install -r requirements.txt

python deploy.py                    # 约 5 分钟，大部分时间在等 Runtime 创建
python admin.py add-user alice      # 建登录用户，密码只显示一次
python admin.py issue-key alice     # 给 alice 发一个 Acme 的 API key，只显示一次
python web/server.py                # 打开 http://localhost:8765
```

常用参数：`--prefix` 在同一账号部署多套，`--region`、`--profile`；`deploy.py --port` 改网页端口。`deploy.py` 可以重复运行，用来更新代码和配置，端口不带参数时沿用上次的。

部署中途失败或被中断，直接重跑即可，也可以用 `cleanup.py` 删掉已建的部分。每个资源在创建前就记进状态文件，并带有本次部署的唯一标签，重跑时只接管带这个标签的资源。

从旧版本升级也是重跑 `deploy.py`：用户、密码和绑定都保留，已有的用户池会补上安全设置。之后要重启 `web/server.py` 并重新登录。

会创建：Cognito 用户池、API Gateway HTTP API、4 个 Lambda、3 张 DynamoDB 表、1 个 KMS 密钥、1 个 AgentCore Gateway 和 2 个 target、1 个 AgentCore Runtime、1 个 S3 桶、6 个 IAM 角色、日志组。资源清单写在 `.deployment-<前缀>.json`，已被 git 忽略。

## 使用

### Acme（静态 API key）

登录网页，在“Acme 订单服务”里填 `issue-key` 给出的 key，保存后问“列出我的 Acme 订单”。

### 飞书

1. 在[飞书开放平台](https://open.feishu.cn/app)创建一个**企业自建应用**。
2. **安全设置 → 重定向 URL**，添加 `http://localhost:8765/callback`。如果页面上有“刷新 user_access_token”开关，请打开。
3. **权限管理**，开通以下**用户身份**权限：

   | 权限 | 用途 |
   |---|---|
   | `search:docs:read`、`wiki:wiki:readonly` | `search-doc` |
   | `docx:document:readonly`、`task:task:read`、`im:chat:read` | `fetch-doc`（飞书文档要求全部申请） |
   | `offline_access` | 取得 refresh token，用于自动刷新 |

4. **发布应用**，并确认自己在应用的可用范围内。
5. 在网页的“飞书云文档”里填应用 ID 和密钥，保存，再点**去飞书授权**。
6. 授权后**核对一次工具参数**：

   ```bash
   python admin.py feishu-schema alice            # 用 alice 的授权取真实 schema 并比较
   python admin.py feishu-schema alice --apply    # 有差异时更新 feishu_tools.json 和 Gateway
   ```

![飞书绑定](docs/feishu.png)

> 飞书没有公开 `search-doc` 的参数，也声明工具参数可能调整。仓库里的 `feishu_tools.json` 中，`fetch-doc` 的 `docID` 来自官方文档示例，`search-doc` 的 `query` 是推测值，所以第 6 步不能省。

超过 `refresh_token` 有效期（文档示例为 7 天）没有使用，或授权满 365 天，都需要重新授权。

### 换成真实的第三方服务

以“用 `X-Api-Key` 认证的只读 MCP 服务”为例：

1. `lambdas/shared/providers.py` 里改 `acme` 一项，或新增一项：请求头名和允许的工具。
2. `deploy.py` 的 `target_spec` 里换成真实地址和工具 schema，并去掉 `credentialProviderConfigurations`（那是给 Function URL 用的 IAM 签名）。
3. `web/static/app.js` 的 `PROVIDERS` 里改名称和说明。
4. 重新运行 `python deploy.py`。

请求头值的文档上限是 4 KB。每个 Gateway 只能有一个 REQUEST 拦截器，所以所有服务共用这一个，由前缀区分。

## 测试

```bash
uv pip install -r requirements-dev.txt
pytest -q tests                                  # 单元测试，不访问 AWS 和飞书
python e2e/run.py                                # 对已部署的环境做端到端验收，约 1 分钟
python e2e/run.py --gateway-logs                 # 同时临时打开 Gateway 日志并扫描
python e2e/run.py --expired                      # 多等约 5 分钟，测试真实签发、自然过期的 token
```

`e2e/run.py` 会自建临时用户和带唯一标记的假凭证，测完删除。

2026-12-28 在 us-west-2 的结果：单元测试 143 项通过；端到端 59/59 项通过，含 Gateway 日志和过期 token 的另一套部署 62/62 项通过；从上一版本原地升级后，原有用户和绑定仍可用。原始记录见 [`results/`](results/)。

| 验收项 | 结果 |
|---|---|
| 两个用户各用自己的 key，经真实 Runtime 对话 | 各自得到自己的订单 |
| 未绑定、解除绑定 | 得到绑定提示；解除后的下一次调用即被拒 |
| 在 Runtime 会话里用它自己的角色读表、解密、调用拦截器 | 全部 `AccessDenied` |
| 扫描 Agent 进程内存、环境变量、返回内容、各处日志 | 假凭证 0 处 |
| 直接调用拦截器：伪造、过期、别的用户池签发、别的客户端的 token | 全部被拒 |
| 用聊天 token 改邮箱、找回密码 | 全部被拒 |
| 自带凭证请求头、伪造 JWT、串用和重放 state、白名单外工具 | 全部被拒或无效 |
| 20 个线程同时刷新（真实 DynamoDB 和 KMS，模拟飞书端点） | 只刷新 1 次 |
| 假凭证送到飞书 | MCP 返回 `-32011`，token 端点返回错误码，状态变为“需重新绑定” |

真实飞书凭证的绑定和使用只做过人工验收，不在自动测试里。**没有验证**：真实 token 的自动刷新，以及 `feishu_tools.json` 与真实参数是否完全一致。

## 清理

```bash
python cleanup.py                   # 列出资源，输入前缀确认后删除
```

只删 `.deployment-<前缀>.json` 里记录的资源，用户保存的凭证会一并删除。KMS 密钥有 7 天等待期，期间不可用、不收费。飞书侧的应用和授权需要在飞书里自行删除。

## 费用

空闲时几乎只有 KMS 密钥（约 1 美元/月）。Runtime、Gateway、Lambda、API Gateway、DynamoDB 按用量计费，会话空闲 10 分钟后停止。主要花费是模型调用。

## 目录

| 路径 | 内容 |
|---|---|
| `deploy.py`、`cleanup.py`、`admin.py`、`common.py` | 部署、清理、管理命令 |
| `lambdas/interceptor/` | Gateway 拦截器 |
| `lambdas/credential_api/`、`lambdas/feishu_oauth/` | 凭证 API（没有解密权限）、飞书授权 |
| `lambdas/shared/` | 服务注册表、token 验证、凭证库、飞书 token 刷新 |
| `lambdas/acme_mcp/` | 示例第三方 MCP 服务 |
| `agent/main.py` | Runtime 上的 Agent（Strands） |
| `web/` | 本机网页 |
| `feishu_tools.json` | 飞书工具的静态 schema |
| `tests/`、`e2e/`、`results/` | 单元测试、端到端验收、结果 |

参考：[飞书：调用远程 MCP 服务](https://open.feishu.cn/document/mcp_open_tools/developers-call-remote-mcp-server) · [飞书：获取 user_access_token（v3）](https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/authentication-management/access-token/get-user-access-token-v3) · [Gateway interceptors](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway-interceptors.html) · [Header propagation](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway-headers.html)
