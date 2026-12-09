# Bedrock Smart Router 实测报告

测试日期：2026-12-09（UTC）。Region：us-west-2。

被测对象：`arn:aws:bedrock:us-west-2:<account-id>:smart-router/ijsl5i8vcnuu`（名称 `quick_create_router_xp60`）。

这个 router 的配置可以从控制面读回：向 `https://bedrock.us-west-2.amazonaws.com/smart-routers/<id>` 发 SigV4 签名的 GET 请求（service 名为 `bedrock`）；`GET /smart-routers` 可以列出全部 router。botocore 里还没有对应的操作，需要手动签名。读回的配置如下：

| 项 | 值 |
|---|---|
| 候选模型 `models` | `global.anthropic.claude-haiku-5-5`、`global.anthropic.claude-sonnet-5-5`、`global.anthropic.claude-opus-5-5` |
| 基准模型 `baselineModel` | `global.anthropic.claude-sonnet-5-5` |
| 校准 `calibrations` | `fittedOn: BEDROCK_BENCHMARKS`，状态 `SUCCEEDED` |
| 影子模式 `shadowModeConfig` | 未开启 |

除这份配置外，其余结论都来自黑盒调用。写报告时，公开的 AWS 文档和 botocore 1.44.21 的服务模型里都还没有 smart router 的说明，所以“sticky 的判定依据”“0.5 分的含义”这类结论属于推断，文中逐条标注。

## 1. 结论速览

1. **支持的调用方式**：bedrock-runtime 的四个接口都能调：Converse、ConverseStream、InvokeModel、InvokeModelWithResponseStream。InvokeModel 的 body 只接受 Anthropic Messages 格式，Nova 和 OpenAI 格式会报 ValidationException。Anthropic SDK 的 `AnthropicBedrock` 客户端可以直接把 router ARN 当作 `model` 传入。
2. **不支持 Mantle 端点**：`/anthropic/v1/messages` 和 `/v1/chat/completions` 都返回 404，提示 `model ... does not exist`。
3. **多轮会话只在第一轮路由一次**：之后每一轮都是 `STICKY_SESSION`，中途不会换模型。
4. **sticky 的判定依据推断为“system prompt + 第一条 user 消息”**：不包含 tools，也不包含后面的轮次。因此 system 相同、开场白也相同的不同会话会共用同一个绑定。
5. **prompt cache 经过 router 完全正常**：因为模型被固定住，缓存逐轮命中。agent 回放中，读缓存占全部输入的 87.5%。
6. **sticky 比 5 分钟缓存活得久，但不是永久的**：缓存过期后，闲置 6、11、20、32 分钟都仍然是 `STICKY_SESSION`；闲置 62 分钟后变回 `SMART_ROUTER`，重新路由。所以会话绑定的有效期在 32 到 62 分钟之间。
7. **Sonnet 只在分数正好是 0.5 时出现**：0.5 很可能表示 router 放弃评分、直接用基准模型 Sonnet。凡是真正评了分的请求，只会分到 Haiku 或 Opus。带 agent system prompt 或 tools 的首轮、以及较长的首轮消息，几乎都是 0.5。
8. **Opus 能被选中，但跟任务复杂度无关**：本机 Claude Code 会话的 48 个首轮里有 7 个分到 Opus，全是短消息，比如“装几个字体”“把目录加进 gitignore”“API Gateway 的 payload 上限是多少”。而真正复杂的规划、研究、做视频类任务大多是 0.5（Sonnet）或分到了 Haiku。
9. **`routerScore` 不是决定模型的变量**：同一个分数 0.7703 既出现在分到 Haiku 的请求上，也出现在分到 Opus 的请求上。最初看到的“低分 → Haiku”只是巧合。

## 2. 调用方式

| 方式 | 结果 | trace 位置 |
|---|---|---|
| `converse` | 可用 | 响应顶层 `trace.smartRouter` |
| `converse_stream` | 可用 | `metadata` 事件的 `trace.smartRouter`（见下方注意事项） |
| `invoke_model`，Anthropic Messages body | 可用 | 响应 body 的 `amazon-bedrock-trace.smartRouterTrace` |
| `invoke_model_with_response_stream`，Anthropic body | 可用 | `message_stop` chunk 的 `amazon-bedrock-trace.smartRouterTrace` |
| `anthropic.AnthropicBedrock().messages.create(model=ROUTER_ARN)` | 可用 | `msg.model_extra["amazon-bedrock-trace"]["smartRouterTrace"]` |
| `invoke_model`，Nova 或 OpenAI body | 400 | 报错 `anthropic_version: Field required` 或 `max_tokens: Field required` |
| Mantle `/anthropic/v1/messages`、`/v1/chat/completions`（SigV4 签名） | 404 | 报错 `The model '...smart-router/...' does not exist` |

**注意**：botocore 1.44.21 的模型里还没有 `smartRouter` 这个字段。服务端在 Converse 和 ConverseStream 的响应里确实返回了它，但 boto3 解析后会被丢掉，ConverseStream 的 `metadata.trace` 看起来就是 `{}`。要拿到它，需要读原始 HTTP 响应或原始 event stream，或者等 SDK 更新。InvokeModel 系列不受影响，因为 body 是原样返回的 JSON。

InvokeModel 示例：

```python
body = {
    "anthropic_version": "bedrock-2023-05-31",
    "max_tokens": 2048,
    "system": "You are a helpful assistant.",
    "messages": [{"role": "user", "content": "..."}],
}
out = json.loads(brt.invoke_model(modelId=ROUTER_ARN, body=json.dumps(body))["body"].read())
trace = out["amazon-bedrock-trace"]["smartRouterTrace"]
```

## 3. trace 字段

```json
{
  "invokedModelId": "arn:aws:bedrock:us-west-2:<account-id>:inference-profile/global.anthropic.claude-haiku-5-5",
  "routerScore": 0.3821,
  "estimatedCostSavings": 95.0,
  "modelResponseCodes": { "<invokedModelId>": 200 },
  "modelSelectionReasons": ["SMART_ROUTER"]
}
```

- `estimatedCostSavings`：百分比，相对基准模型 Sonnet。分到 Haiku 时是 95.0，Sonnet 时是 0.0，Opus 时是 -100.0（比基准贵一倍）。
- `modelSelectionReasons`：观测到两种值，`SMART_ROUTER`（本次重新评分路由）和 `STICKY_SESSION`（沿用会话已绑定的模型）。
- `modelResponseCodes`：记录每个被尝试过的模型返回的 HTTP 状态码。本次测试中每次都只有一个模型，没有观测到 fallback。
- `routerScore`：sticky 调用返回的是首轮的分数，不会重新评分。"hi"、"hello" 这类极短消息不返回分数，但仍然被分到了 Haiku。

## 4. 多轮 agent 回放

### 方法

从本机 Claude Code 的会话记录中选了 3 个主会话，任务分别是解释代码、修 UI bug、更新部署，各取前 12–15 个 agent 步骤。对每一步，都把截至该步的历史作为 messages 发出去，用的是录下来的历史，不是 router 自己的回复。

预处理：去掉 thinking 块和图片；tool 结果截断到 1,500 字符，文本截断到 3,000 字符；tool 定义使用通用的空 schema。system prompt 是一个约 1.5k token 的近似 agent prompt，不是真实的 Claude Code system prompt。

缓存断点和 Claude Code 一样设两个：system 一个，最后一条消息的最后一个块一个。`max_tokens=64`。

### 结果

| 会话 | 步数 | 第 1 步 | 第 2 步起 | 最后一步的缓存读/写 |
|---|---|---|---|---|
| S1 解释代码 | 12 | `SMART_ROUTER`，0.5，Sonnet | 全部 `STICKY_SESSION`，Sonnet | 读 11,177 / 写 823 |
| S2 修 UI bug | 15 | `SMART_ROUTER`，0.5，Sonnet | 全部 `STICKY_SESSION`，Sonnet | 读 8,287 / 写 291 |
| S3 更新部署 | 15 | `SMART_ROUTER`，0.5，Sonnet | 全部 `STICKY_SESSION`，Sonnet | 读 11,702 / 写 452 |

- **缓存**：每一步都只写新增的部分，之前的前缀全部读缓存。42 次调用共读缓存 228,836 token、写 32,732 token，未缓存的输入只有 96 token，读缓存占输入的 87.5%。
- **会话中途不会因难度变化而换模型**：首轮问简单问题，第二轮换成很难的重构任务，仍然是 `STICKY_SESSION`。同一个难任务单独开新会话发，反而被分到了 Haiku（0.399）。

## 5. sticky 与缓存过期

### 5.1 sticky 的判定依据

每次测试都用全新的首轮问题，排除之前 sticky 状态的干扰。

| 跟首轮问题 A 相比 | 结果 |
|---|---|
| 完全相同再发一次 | `STICKY_SESSION` |
| 加上 `tools` | `STICKY_SESSION`，说明 tools 不影响判定 |
| 加上一段很短的 system prompt | `SMART_ROUTER`，说明 system 影响判定 |
| 首轮问题改一个字符（`?` 换成 `？`） | `SMART_ROUTER` |
| 首轮换成别的话，A 放到第二轮 | `SMART_ROUTER` |
| 首轮是 A，后面接上完全不同的追问 | `STICKY_SESSION` |

推断：判定依据大约是 hash(system prompt + 第一条 user 消息)。请求里没有显式的 session id，也没有找到可传的 header。

### 5.2 缓存过期后是否还 sticky（cache_control `ttl: "5m"`）

**方法**：同时开 9 个会话，每个会话的 system prompt 都加了唯一前缀，避免会话之间共享前缀缓存。system prompt 约 6k token，高于 Haiku 和 Sonnet 的最小可缓存长度。缓存断点设在 system 和最后一条消息上。

除 chain 会话外，每个会话只在指定的间隔后发一次第二轮，这样第二轮不会提前刷新自己的缓存。chain 会话每隔 6 分钟发一轮，每次间隔都超过缓存 TTL。另有一个会话用 `ttl: "1h"` 作对照。

**附加观测**：§4 的 S1、S2 会话闲置约 8–10 分钟后各再发一步，缓存已全部过期（读 0；写 12,974 和 8,829），但两者仍然是 `STICKY_SESSION`。

| 会话 | 第二轮间隔 | 结果 | 缓存读/写 |
|---|---|---|---|
| ctl-1m | 1 分钟 | `STICKY_SESSION`，Sonnet | 读 5,987 / 写 34（命中） |
| ctl-4m | 4 分钟 | `STICKY_SESSION`，Sonnet | 读 5,988 / 写 48（命中） |
| gap-6m | 6 分钟 | `STICKY_SESSION`，Sonnet | 读 0 / 写 6,030（缓存已过期） |
| gap-11m | 11 分钟 | `STICKY_SESSION`，Sonnet | 读 0 / 写 6,033（缓存已过期） |
| gap-20m | 20 分钟 | `STICKY_SESSION`，Sonnet | 读 0 / 写 6,027（缓存已过期） |
| gap-32m | 32 分钟 | `STICKY_SESSION`，Sonnet | 读 0 / 写 6,008（缓存已过期） |
| gap-62m | 62 分钟 | **`SMART_ROUTER`**（绑定已失效，重新路由，这次仍分到 Sonnet） | 读 0 / 写 6,011（缓存已过期） |
| chain-6m-steps | 6、12、18、24 分钟各发一轮 | 4 次都是 `STICKY_SESSION`，Sonnet | 每次都是读 0 / 写约 6k（每次缓存都已过期） |
| ttl1h-gap-11m（`ttl: "1h"`） | 11 分钟 | `STICKY_SESSION`，Sonnet | 读 5,986 / 写 37（1h 缓存仍命中） |

结论：会话绑定和 prompt cache 的有效期互不相关。5 分钟缓存过期后，绑定照样保持；闲置时间在 32 到 62 分钟之间的某一点，绑定失效，下一个请求重新路由。重新路由可能换模型，换了模型，之前写入的缓存就用不上了。本次重新路由的结果仍是 Sonnet，所以没有观察到换模型。每 6 分钟发一轮的会话在 24 分钟内一直保持绑定，但这组只有 4 次请求，不足以判断活动是否会刷新绑定的有效期。

## 6. routerScore 分布

20 次单轮调用：10 个不同难度的问题，每个发两次，第二次在末尾多加一个空格。不带 system 和 tools。

| 问题 | 分数（两次） | 模型 |
|---|---|---|
| What is 7 times 8? | 0.5 / 0.5 | Sonnet |
| Translate 'good morning' into French. | 0.258 / 0.258 | Haiku |
| What's the capital of Australia? | 0.272 / 0.287 | Haiku |
| Name three primary colors. | 0.272 / 0.272 | Haiku |
| Write a haiku about autumn rain in Kyoto. | 0.349 / **0.5** | Haiku / **Sonnet** |
| Explain TCP vs UDP for a junior developer. | 0.417 / 0.417 | Haiku |
| Python palindrome function | 0.434 / 0.417 | Haiku |
| Prove √2 is irrational. | 0.5 / 0.5 | Sonnet |
| Multi-region active-active payments ledger design | 0.434 / 0.399 | Haiku |
| Lock-free MPMC queue in Rust | 0.5 / 0.5 | Sonnet |

- 分数只取少数几个固定值，同一个值会在不同的问题上反复出现，比如 0.4166、0.7369、0.7703。
- 0.5 同时出现在最简单（7×8）和最难（无锁队列）的问题上。所有带长 system prompt 或 tools 的首轮也几乎都是 0.5，连带上 system 或 tools 的 "What is 2+2?" 也是。推断 0.5 是“放弃评分、走基准模型”的标记值，但无法确认。
- 不稳定：末尾多一个空格，Haiku 就可能变成 Sonnet。
- 难度判断不准：架构设计题被分到 Haiku，乘法题被分到 Sonnet。
- 本节这批问题恰好都是低分的分到 Haiku，一度看起来像“低于 0.5 → Haiku”的阈值规律。§7 的数据推翻了这一点：0.70–0.83 的请求也会分到 Haiku，而 Opus 的分数落在 0.72–0.77。

## 7. 复杂任务与 Opus

本节回应“测试中从未出现 Opus”的问题。控制面配置确认 Opus 5.5 在候选池里。

### 7.1 复杂任务首轮

共 14 个首轮请求，每个分别以两种形态发送：不带 system 和 tools；带约 1.5k token 的 agent system prompt（每次加唯一前缀）+ 8 个 tools。

- 5 个取自本机 Claude Code 会话的真实首轮：仔细推敲规则机制、研究论文、做介绍视频、grill 式调研、粘贴一大段内容后做规划。
- 8 个人工编写：迁移规划、6 周产品计划、路由方法文献研究、中文深入研究、6 分钟演示视频方案、奥数证明、Rust 无锁跳表、多约束排班 MILP。
- 1 个长上下文：仓库中约 39k token 的架构文档 + 深入架构评审。

| 形态 | Haiku | Sonnet（0.5） | Opus |
|---|---|---|---|
| 不带 system 和 tools（14 个） | 6，分数 0.30、0.49、0.51、0.74、0.77、0.83 | 7 | 1（粘贴内容后做规划，0.737） |
| agent system + tools（14 个） | 1（演示视频方案，0.704） | 13 | 0 |

- 迁移规划、文献研究、中文深入研究、演示视频方案这几个最像“复杂任务”的请求，不带 system 时都被分到了 Haiku，分数在 0.49–0.83 之间。
- 长上下文的架构评审：两种形态都是 0.5，分到 Sonnet。
- 拿一个已有 15 步历史的 agent 请求，换一个 router 没见过的 system prompt 发出去（所以是新会话）：仍然是 0.5，分到 Sonnet。

### 7.2 全部本机会话的首轮

把本机所有 Claude Code 会话的首轮消息，去重后不带 system 发送。共 54 个，其中 6 个与上一步完全相同，命中了 sticky；其余 48 个是新的路由决策。

| 模型 | 数量 | 分数 | 典型首轮 |
|---|---|---|---|
| Sonnet | 31 | 全部 0.5 | 长度不一，**400 字符以上的首轮全部在这里** |
| Haiku | 10 | 0.30–0.66，两个没有分数 | "hi"、"hello"、装 LibreOffice、"帮我仔细考虑下规则机制"、排查模型调用失败 |
| Opus | 7 | 0.72–0.77 | 装字体、把目录加进 gitignore、问 API Gateway 的 payload 上限、调查某个请求为何走了 fast 模型、review 评估器设计 |

- Opus 的 7 次选择全落在 36–72 字符的短首轮上，内容多数是很简单的运维或事实问题，跟任务复杂度没有对应关系。
- 粘贴内容后做规划的那条首轮在不同空白变体下分数为 0.708 或 0.737，但 4 次都分到 Opus，说明对这条消息的选择是稳定的。
- 同一分数 0.7703 同时出现在 Opus（"如何修改 Claude Code 配置跳过 rm 确认"）和 Haiku（演示视频方案）上；0.7404 分到 Haiku、0.7369 分到 Opus。所以 `routerScore` 不是决定模型的那个变量，它的含义仍然不明。
- 长首轮（400 字符以上）全部是 0.5。推断 router 对较长的输入或带 system/tools 的输入基本放弃评分，直接走基准模型。

## 8. 对 agent 场景的影响

1. **对真实 agent 请求，router 基本等于直接用基准模型**：Claude Code 这类带长 system prompt 和 tools 的首轮，28 次里 27 次是 0.5，走 Sonnet，于是整个会话既不省钱，也不会升级到 Opus。
2. **选中 Opus 或 Haiku 的依据跟任务复杂度对不上**：简单的运维问题可能被分到 Opus 并锁定整个会话，成本翻倍；复杂的研究或规划任务可能被分到 Haiku 并锁定。
3. **缓存友好**：模型一旦绑定就不换，缓存一直有效；没有遇到因为换模型导致缓存失效的情况。
4. **想按难度在会话中途切换模型，这个 router 做不到**：只能开新会话，也就是改 system 或首轮内容。
5. **不同会话会意外共用绑定**：system 相同、开场白也相同（如 "hi"、"继续"、同一个斜杠命令）的不同会话，会被绑到同一个模型。

## 9. Claude Code 接入

测试版本：Claude Code 2.1.339（ASBX 构建），Bedrock 模式（`CLAUDE_CODE_USE_BEDROCK=1`）。每次都在一个空的临时目录里用 `claude -p` 跑一个需要多次工具调用的小任务，开 `--debug api` 查看真实的请求路径，再从会话记录里读出每一轮实际服务的模型。

### 9.1 可行的配置

用 `modelOverrides` 把一个 Claude Code 认识的模型名映射到 router ARN，再用这个模型名启动：

```json
{
  "model": "claude-sonnet-5-5",
  "modelOverrides": {
    "claude-sonnet-5-5": "arn:aws:bedrock:us-west-2:<account-id>:smart-router/ijsl5i8vcnuu"
  }
}
```

```bash
CLAUDE_CODE_USE_BEDROCK=1 AWS_REGION=us-west-2 \
  claude --settings router.settings.json --model claude-sonnet-5-5
```

- 请求路径变成 `/model/arn:aws:bedrock:us-west-2:<account-id>:smart-router%2Fijsl5i8vcnuu/invoke-with-response-stream`，router 能正常接受。
- 多轮工具调用、流式、thinking 块和 prompt cache 都正常：从第二轮起读缓存，每轮只写新增部分。
- 响应 body 的 `model` 字段就是实际服务的模型，跟 trace 的 `invokedModelId` 一致；Haiku、Opus 两种情况都已用 InvokeModel 核对过。Claude Code 会把它记进会话记录（`message.model`），所以可以从会话记录里看出每一轮是哪个模型。但 Claude Code 不会展示 `amazon-bedrock-trace`，也就看不到 `routerScore` 和选择原因。
- `-p` 模式下所有请求都经过 router，没有发往其他模型的旁路请求。交互模式下的后台请求（如生成会话标题）会走 `ANTHROPIC_DEFAULT_HAIKU_MODEL`，没有测试；如果要让它们也经过 router，需要把对应的 Haiku 模型名也映射过去。

### 9.2 不可行或有坑的配置

| 方式 | 结果 |
|---|---|
| `ANTHROPIC_MODEL=<router ARN>` | 被静默忽略，退回默认模型，直接调用了 `us.anthropic.claude-opus-5-5`，完全没经过 router |
| `--settings '{"model":"<router ARN>"}'` | 同上，也退回默认 Opus |
| 用户级 settings 里有 `enforceAvailableModels: true` 且 `availableModels` 不含所用模型名 | 模型被换成允许列表里的模型；本机用户设置就是这种情况 |
| 用户级 settings 里有 `awsCredentialExport`，指向 router 所在账号以外的凭证 | 请求确实发到了 router ARN，但返回 403 `The provided resource ARN is from a different account.`，重试 11 次后失败 |

所以：**直接把 router ARN 当作模型名行不通，必须走 `modelOverrides`**。另外要确保 Claude Code 实际使用的 AWS 凭证属于 router 所在的账号。

### 9.3 真实 Claude Code 首轮的路由结果

用 §9.1 的配置跑了 6 个不同的首轮：hi、一个简单的事实问题、迁移规划、读一个文件、review 评估器设计、写 Python 模块加测试。**全部被分到 Sonnet**，会话内每一轮也都是 Sonnet。

其中“简单的事实问题”和“review 评估器设计”这两条，在 §7.2 里不带 system 直接发送时都被分到 Opus。换成真实的 Claude Code 请求（首轮写入的缓存约 17.6k token，包括 system prompt 和完整的工具列表），就落进了 0.5 / 基准模型的情况，与 §8 第 1 点一致。

## 10. 局限

- 回放用的是录下来的 assistant 历史，而不是 router 当场生成的回复。
- §4–§7 的 system prompt 和 tool schema 都是近似的，不是真实的 Claude Code 请求体；thinking 块被去掉了。§9 用的是真实的 Claude Code，但样本只有 6 个首轮。
- 每个问题只发了一到两次，分数分布的样本量很小。
- 没有观测到 fallback，也没有观测到会话中途换模型，所以这两种情况下的缓存行为未知。
- sticky 判定依据和 0.5 分的含义都是推断，没有文档确认。

## 11. 花费

§2–§7 共约 230 次调用。输入大多是读缓存或很短的首轮；长上下文请求有 2 次，每次约 40k token。输出合计约 6k token。按 Sonnet 级别价格估算，不到 $1。

§9 的 Claude Code 测试共 11 次运行。按 Claude Code 自己的计价，有记录的 6 次合计约 $0.72；F1–F5 这 5 次没有单独统计，按同等规模估算，总计约 $1。其中有 2 次运行（共约 $0.31）因为读取了用户级 settings 里的 `awsCredentialExport`，费用记在了 ASBX 默认账号，而不是 router 所在的账号。
