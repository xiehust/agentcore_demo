# Bedrock Smart Router 实测报告（OpenAI 模型）

测试日期：2026-12-09（UTC）。Region：us-west-2。

被测对象：`arn:aws:bedrock:us-west-2:<account-id>:smart-router/3c60a017oy1y`（名称 `openai_router_z4ac`）。对照报告是同账号的 Anthropic 模型 router（`ijsl5i8vcnuu`），见 [bedrock-smart-router-findings.md](bedrock-smart-router-findings.md)。

全部结论来自黑盒调用和 router 的只读配置。公开文档和 botocore 1.44.21 里都还没有 smart router，“sticky 的判定依据”“0.5 分的含义”这类结论属于推断，文中逐条标注。

## 1. 结论速览

1. **OpenAI SDK 能用，但要走 bedrock-runtime 的 `/openai/v1`**：`https://bedrock-runtime.us-west-2.amazonaws.com/openai/v1` 上的 `chat.completions` 和 `responses` 都能直接把 router ARN 当 `model` 传入，Bedrock API key（bearer）和 SigV4 两种认证都通过。boto3 的 `invoke_model`（OpenAI chat body）和 `converse` 也可用。
2. **不支持 Mantle 端点**：`bedrock-mantle.us-west-2.api.aws/v1` 的 `chat/completions` 和 `responses` 用 API key 或 SigV4 都返回 404 `The model '...smart-router/...' does not exist`，和 Anthropic router 一样。
3. **候选池三个，实测几乎只用 sol**：配置里是 `gpt-6-luna`、`gpt-6.2-sol`（baseline）、`gpt-6.2-astra`。本次约 230 次调用中，`astra` 一次都没被选中；`luna` 只在极少数无 system 的超短问题上出现；其余全部是 `sol`，`routerScore` 都是 0.5。
4. **多轮会话只在第一轮路由一次**：之后每一轮都是 `STICKY_SESSION`，3 个 Codex 会话回放共 45 步，中途没有换模型。
5. **sticky 的判定依据和 Anthropic router 不同**：
   - 带 `prompt_cache_key` 时，sticky 绑定按 `prompt_cache_key` 走：同一个 key 换了首轮内容也 sticky，换 key 就重新路由。
   - 不带 `prompt_cache_key` 时，推断依据是“system/instructions 的前约 145–150 个字符 + 第一条 user 消息全文”。tools、后续轮次、instructions 后面的部分都不影响判定。
   - 绑定跨 API 形态共享：responses、chat.completions、converse 发同样的内容会命中同一个绑定。
6. **prompt cache 经过 router 正常，但 Responses API 的 `instructions` 字段完全不进缓存**：同样的文本放在 `instructions` 里，两次调用 `cached_tokens` 都是 0；放进 developer/system 消息或 input 就能命中。直接调 `gpt-6.2-sol` 也是一样，所以这是 Bedrock 的 Responses 实现的行为，不是 router 造成的。Codex 0.172 不受影响：它不发 `instructions` 字段，基础指令放在 developer 消息里（§8）。用 `instructions` 承载长 system prompt 的其他客户端会受影响。
7. **`prompt_cache_key` 不影响缓存命中**：缓存只看前缀；同一前缀换 key、去掉 key，照样命中。它只影响 sticky 绑定（见第 5 条）。
8. **sticky 比缓存活得久，但不是永久**：prompt cache 在闲置 20–32 分钟之间过期，sticky 绑定在 32–62 分钟之间失效，失效后重新路由。带不带 `prompt_cache_key` 结果相同。见 §5.4。
9. **Codex CLI 可以直接接入**：Codex 0.172 用内置的 `amazon-bedrock-runtime` provider（SigV4，读 AWS profile），`model` 设为 router ARN，再配一条 model catalog 就能正常工作。实测多轮 tool 调用全程 sticky 在 sol 上，从第 2 个请求起缓存命中 98–99%。见 §8。

## 2. 调用方式

| 方式 | 结果 | trace 位置 |
|---|---|---|
| OpenAI SDK，`base_url=https://bedrock-runtime.us-west-2.amazonaws.com/openai/v1`，`chat.completions.create(model=ROUTER_ARN)` | 可用（API key 或 SigV4，服务名 `bedrock`） | 响应顶层 `amazon-bedrock-trace.smartRouterTrace`，即 `resp.model_extra[...]` |
| 同上，`stream=True` | 可用 | 带 `usage` 的最后一个 chunk 的 `model_extra["amazon-bedrock-trace"]` |
| 同上，`responses.create(model=ROUTER_ARN)` | 可用 | 响应顶层 `amazon-bedrock-trace.smartRouterTrace` |
| 同上，`responses` 流式 | 可用 | `response.completed` 事件的顶层，跟 `response` 并列，不在 `response` 里面；OpenAI SDK 里是该事件的 `model_extra` |
| `invoke_model`，OpenAI chat body（`max_completion_tokens`） | 可用 | 响应 body 的 `amazon-bedrock-trace.smartRouterTrace` |
| `invoke_model`，OpenAI chat body 用 `max_tokens` | 400 | `ValidationException: The provided request is not valid` |
| `invoke_model_with_response_stream`，OpenAI chat body | 可用 | 最后一个带 `usage` 的 chunk |
| `converse` / `converse_stream` | 可用 | `trace.smartRouter`；ConverseStream 在 `metadata` 事件里。boto3 会丢掉这个字段（见下方注意事项） |
| Mantle `/v1/chat/completions`、`/v1/responses`（API key 或 SigV4，服务名 `bedrock-mantle`） | 404 | `The model '...smart-router/...' does not exist` |

**注意**：和 Anthropic router 一样，botocore 1.44.21 没有 `smartRouter` shape，`converse` 和 `converse_stream` 的 trace 要从原始 HTTP 响应或原始 event stream 读。OpenAI SDK 会把 trace 留在 `model_extra` 里，不会丢。

API key 可以用 `aws-bedrock-token-generator` 生成短期 key。SigV4 可以给 OpenAI SDK 传一个自定义 `httpx.Auth`，签名服务名用 `bedrock`。

```python
from openai import OpenAI
c = OpenAI(base_url="https://bedrock-runtime.us-west-2.amazonaws.com/openai/v1", api_key=bedrock_api_key)
r = c.responses.create(model=ROUTER_ARN, input="...", max_output_tokens=256)
trace = r.model_extra["amazon-bedrock-trace"]["smartRouterTrace"]
```

## 3. trace 字段与 router 配置

### 3.1 trace

```json
{
  "invokedModelId": "arn:aws:bedrock:us-west-2:<account-id>:inference-profile/global.openai.gpt-6.2-sol",
  "routerScore": 0.5,
  "estimatedCostSavings": 0.0,
  "modelResponseCodes": { "<invokedModelId>": 200 },
  "modelSelectionReasons": ["SMART_ROUTER"]
}
```

字段和 Anthropic router 完全一致。

- `estimatedCostSavings`：以 baseline（sol）为基准的百分比。分到 luna 时是 95.0，分到 sol 时是 0.0。
- **新观测**：`hi`、`thanks!` 这类寒暄，不带 system，分到 luna 时 trace 里**没有** `routerScore` 和 `estimatedCostSavings`，`modelSelectionReasons` 是 `SMART_ROUTER`。同样的内容再发一次，仍然是 `SMART_ROUTER`，没有建立 sticky 绑定。看起来是寒暄的快速通道，绕过了评分和会话绑定（推断）。
- 没有观测到 fallback，`modelResponseCodes` 每次都只有一个模型。

### 3.2 router 配置

用 SigV4（服务名 `bedrock`）签名的 `GET https://bedrock.us-west-2.amazonaws.com/smart-routers/{id}` 可以读回配置，`GET /smart-routers` 可以列出所有 router。botocore 里还没有对应的 operation。

| 字段 | 值 |
|---|---|
| `smartRouterName` | `openai_router_z4ac` |
| `models` | `global.openai.gpt-6-luna`、`global.openai.gpt-6.2-sol`、`global.openai.gpt-6.2-astra`（都是 inference profile） |
| `baselineModel` | `global.openai.gpt-6.2-sol` |
| `calibrations` | 一次，`fittedOn: BEDROCK_BENCHMARKS`，`startedBy: CUSTOMER`，`SUCCEEDED`，耗时约 27 秒 |
| `shadowModeConfig` | `null` |
| `status` | `AVAILABLE` |

## 4. 多轮 agent 回放（Codex 会话）

### 方法

从本机 Codex 的会话记录（`~/.codex/sessions/**/rollout-*.jsonl`）中选了 3 个会话，任务分别是解释代码架构、排查一次路由决策、优化前端交互，各取前 15 个 agent 步骤。

对每一步，都把截至该步的历史作为 Responses API 的 `input` 发出去，用的是录下来的历史（teacher forcing），不是 router 自己的回复。

预处理：
- 去掉 reasoning 项、图片、developer 消息，以及 Codex 注入的环境和 AGENTS.md 上下文。
- tool 输出截断到 1,500 字符，文本截断到 3,000 字符。
- `custom_tool_call` 统一转成 `function_call`，tool 定义使用通用的空 schema。
- `instructions` 是一个约 640 token 的近似 Codex 指令，不是真实的 Codex 基础指令。

和 Codex 一样，每个会话带一个固定的 `prompt_cache_key`。参数为 `max_output_tokens=64`、`reasoning.effort=low`、`store=false`。

### 结果

| 会话 | 步数 | 第 1 步 | 第 2 步起 | 最后一步 input / cached / cache write |
|---|---|---|---|---|
| S1 解释代码架构 | 15 | `SMART_ROUTER`，0.5，sol | 全部 `STICKY_SESSION`，sol | 7,431 / 6,587 / 208 |
| S2 排查路由决策 | 15 | `SMART_ROUTER`，0.5，sol | 全部 `STICKY_SESSION`，sol | 6,474 / 5,525 / 313 |
| S3 优化前端交互 | 15 | `SMART_ROUTER`，0.5，sol | 全部 `STICKY_SESSION`，sol | 7,434 / 6,523 / 275 |

- **缓存逐步命中**：从第 4 步左右开始，每一步都命中上一步写下的前缀，只写新增的部分。45 次调用共输入 179,031 token，其中读缓存 128,062（71.5%），写缓存 19,431。
- **为什么前 3 步没有缓存**：OpenAI 模型的缓存有约 1,024 token 的最小长度，而且 `instructions` 不计入可缓存前缀（§5.3）。前 3 步扣掉 `instructions` 后，input 都不到 1,024 token。
- **未命中的部分里，`instructions` 每步都要全价重算**：本次约 640 token × 45 步。这是回放脚本把指令放进 `instructions` 造成的；真实的 Codex 0.172 不发这个字段，基础指令能正常进缓存（§8.3）。
- usage 里有 `cache_write_tokens`（`input_tokens_details` 或 `prompt_tokens_details`）。和 Anthropic 一样，写入是显式计数的。

## 5. sticky 与缓存

### 5.1 sticky 的判定依据

每组测试都用带随机 nonce 的全新首轮问题，排除之前 sticky 状态的干扰。

**不带 instructions，跟首轮问题 A 相比**（A 第一次带 `prompt_cache_key=K` 发出）：

| 变化 | 结果 |
|---|---|
| 完全相同，同一个 K | `STICKY_SESSION` |
| 完全相同，不带 key | `SMART_ROUTER` |
| 完全相同，换一个 key | `SMART_ROUTER` |
| 首轮换成别的问题，同一个 K | `STICKY_SESSION` |
| 加一段很短的 instructions（不带 key） | `SMART_ROUTER` |
| 加上 `tools`（不带 key） | `STICKY_SESSION`（命中上一行之前“不带 key”那次建立的绑定） |
| 首轮问题改一个字符（`?` 换成 `？`） | `SMART_ROUTER` |
| 首轮换成别的话，A 放到第二轮 | `SMART_ROUTER` |
| 首轮是 A，后面接上完全不同的难题追问 | `STICKY_SESSION` |
| A 改用 chat.completions 发（不带 key） | `STICKY_SESSION`，跨 API 共享绑定 |
| A 改用 chat.completions，`system` 与短 instructions 相同 | `STICKY_SESSION`，chat 的 system 等价于 responses 的 instructions |

**带长 instructions（约 3.2k 字符）**：

| 变化 | 结果 |
|---|---|
| instructions 第 10、20、…、145 个字符处改一个字符 | `SMART_ROUTER` |
| instructions 第 150、180、200、1000、1611、3202 个字符处改一个字符，或末尾追加一句 | `STICKY_SESSION` |
| instructions 不变，首轮问题换成别的 | `SMART_ROUTER` |
| instructions 改成 input 里的 developer 消息 | `STICKY_SESSION` |
| chat.completions 用 `system` 或 `developer` 角色放同样内容 | `STICKY_SESSION` |
| 加上 `tools` | `STICKY_SESSION` |
| 首轮是 5.4k 字符的长消息，在第 100、1000、3000 个字符处或结尾改一个字符 | 全部 `SMART_ROUTER` |

推断：
- 带 `prompt_cache_key` 时，sticky 的判定依据就是这个 key，内容不参与。
- 不带 key 时，判定依据大约是 hash(system/instructions/developer 文本的前约 145–150 个字符 + 第一条 user 消息全文)。边界落在第 145 到 150 个字符之间，不确定按字符还是按 token 截断。
- 推论：前 150 个字符相同的不同 system prompt（例如同一产品的不同版本）会被视为同一个 system；Codex 这样每个会话的 `prompt_cache_key` 都不同的客户端，每个会话都会单独路由一次。

### 5.2 `prompt_cache_key` 与缓存

每组用一个独立的长前缀（约 2.5k token，放在 user 消息里），连发两次：

| 第一次 / 第二次的 key | 第二次 `cached_tokens` |
|---|---|
| K1 / K1 | 命中 |
| K1 / K2 | 命中 |
| 不带 / 不带 | 命中 |
| K1 / 不带 | 命中 |
| 不带 / K1 | 命中 |

这一节的五组都用 user 消息承载前缀。另外用 `instructions` 承载前缀测了五组，第二次全部未命中（见 §5.3）。结论：缓存只按前缀匹配，跟 `prompt_cache_key` 无关；`prompt_cache_key` 只影响 sticky 绑定。

### 5.3 什么内容会被缓存

| 前缀放在哪里 | 第二次调用 |
|---|---|
| responses `instructions`（约 2.5k token） | 读 0 / 写 0，两次都没有缓存 |
| responses input 里的 developer 消息 | 第一次写约 2.5k，第二次全部命中 |
| responses input 里的 user 消息（首条或末条） | 第一次写，第二次全部命中 |
| chat.completions 的 `system` 消息 | 第一次写，第二次全部命中 |
| 直接调 `global.openai.gpt-6.2-sol`（不经 router），`instructions` | 读 0 / 写 0 |
| 直接调 sol，developer 消息 | 第一次写，第二次全部命中 |

结论：Bedrock 的 Responses API 不缓存 `instructions` 字段，和 router 无关。要让 system prompt 进缓存，就把它作为 developer 或 system 消息放进 input。

### 5.4 闲置之后是否还 sticky、缓存是否还在

**方法**：每个会话先发一轮，然后只在指定间隔后发一次第二轮。每个会话的前缀都带唯一的 workspace 标记，避免会话之间共享前缀缓存。

- **A 组**：约 2.5k token 前缀放在 `instructions` 里，带 key。因为 `instructions` 不进缓存（§5.3），A 组只能看 sticky。
- **B 组**：没有 system，首轮是短问题。
- **C 组**：约 2.5k token 前缀放在 developer 消息里，分为带 key（C-pck）和不带 key（C-nopck）两种，同时看 sticky 和缓存。

| 间隔 | A（instructions） | B（无 system） | C-pck 缓存读 | C-pck 原因 | C-nopck 缓存读 | C-nopck 原因 |
|---|---|---|---|---|---|---|
| 1 分钟 | `STICKY_SESSION` | `STICKY_SESSION` | 2,556（命中） | `STICKY_SESSION` | 2,553（命中） | `STICKY_SESSION` |
| 6 分钟 | `STICKY_SESSION` | `STICKY_SESSION` | 2,556（命中） | `STICKY_SESSION` | 2,555（命中） | `STICKY_SESSION` |
| 11 分钟 | `STICKY_SESSION` | `STICKY_SESSION` | 2,555（命中） | `STICKY_SESSION` | 2,555（命中） | `STICKY_SESSION` |
| 20 分钟 | `STICKY_SESSION` | `STICKY_SESSION` | 2,557（命中） | `STICKY_SESSION` | 2,557（命中） | `STICKY_SESSION` |
| 32 分钟 | `STICKY_SESSION` | `STICKY_SESSION` | 0（写 2,626，已过期） | `STICKY_SESSION` | 0（写 2,621，已过期） | `STICKY_SESSION` |
| 62 分钟 | — | — | 0（写 2,626，已过期） | `SMART_ROUTER`（绑定已失效，重新路由，仍为 sol） | 0（写 2,624，已过期） | `SMART_ROUTER`（绑定已失效，重新路由，仍为 sol） |

- **prompt cache 的寿命**：闲置 20 分钟仍然命中，32 分钟已经过期，所以大约在 20–32 分钟之间失效。它比 Anthropic 的 5 分钟默认 TTL 长得多。
- **sticky 绑定的寿命**：闲置 32 分钟仍然 sticky，62 分钟时变成 `SMART_ROUTER`，所以大约在 32–62 分钟之间失效。带不带 `prompt_cache_key` 结果一样。
- **失效后会重新路由**：重新路由的结果仍然是 sol，所以这次测试中看不到换模型。如果首轮被分到 luna，闲置一小时后的下一轮理论上可能换到别的模型；那时缓存也已经过期，换模型不会额外损失缓存。
- 每个间隔只测了一个会话，边界是粗略的。

## 6. routerScore 分布

### 6.1 对照报告 §6 的 10 个问题

20 次单轮 chat.completions 调用：10 个不同难度的问题，每个发两次，第二次在末尾多加一个空格。不带 system 和 tools。

| 问题 | 分数（两次） | 模型 |
|---|---|---|
| What is 7 times 8? | 0.5 / 0.5 | sol |
| Translate 'good morning' into French. | 0.5 / 0.5 | sol |
| What's the capital of Australia? | 0.5 / 0.5 | sol |
| Name three primary colors. | 0.5 / 0.5 | sol |
| Write a haiku about autumn rain in Kyoto. | 0.5 / 0.5 | sol |
| Explain TCP vs UDP for a junior developer. | 0.5 / 0.5 | sol |
| Python palindrome function | 0.5 / 0.5 | sol |
| Prove √2 is irrational. | 0.5 / 0.5 | sol |
| Multi-region active-active payments ledger design | 0.5 / 0.5 | sol |
| Lock-free MPMC queue in Rust | 0.5 / 0.5 | sol |

同样的问题，Anthropic router 有 7 个分到了 Haiku（0.258–0.434）；这个 router 全部是 0.5，全部分到 baseline。

### 6.2 补充：更简单和更复杂的问题

| 输入 | 结果 |
|---|---|
| `2+2`（chat，无 nonce） | luna，0.339，节省 95% |
| `2+2 (随机 nonce)`（responses） | sol，0.5 |
| `What is 2+2? (ref nonce)` 先跟一轮 `hello (ref nonce)`，再作为第二轮 | luna，0.321 |
| `hi`、`thanks!`（chat，无 nonce） | luna，trace 无分数，不建立 sticky（§3.1） |
| `hi (ref nonce)`、`ok`、`What color is the sky?`、反转单词、中文翻译、情感分类、两数之和、黎曼猜想等 12 个问题，chat 和 responses 各一次 | 全部 sol，0.5 |
| 复杂问题：6 个月迁移规划、LLM 路由深度文献综述、3 分钟产品 demo 视频制作（分镜、配音稿、渲染流水线）、平面图五色定理证明、C++ 无锁跳表、agentic 多文件重构 | 全部 sol，0.5 |
| 约 36k token 的长上下文 + 难题 | sol，0.5 |
| 难题 + chat `reasoning_effort=high` | sol，0.5 |
| 所有带 instructions 或 tools 的首轮（含 3 个回放会话） | 全部 sol，0.5 |

- **astra 从未被选中**：最难的规划、研究、视频制作、证明、长上下文问题都留在 baseline。本次测试中，0.5 以上的分数一次都没出现。
- **luna 只出现在极短、无 system 的问题上**，而且对后缀很敏感：`2+2` 分到 luna，`2+2 (nonce)` 分到 sol。
- 观测到的分数只有 0.321、0.339 和 0.5。0.5 依然像“未评分 / 默认走 baseline”的标记值，但无法确认。
- 推断：这个 router 用 `BEDROCK_BENCHMARKS` 校准后，基本退化成“总是用 baseline”。

## 7. 对 agent 场景的影响

1. **省钱效果接近于零**：Codex 这类带 instructions 和 tools 的会话，首轮都是 0.5，分到 baseline sol，于是整个会话都按 sol 计费。另一方面，本次测试也没看到会话被升级到更贵的 astra。
2. **Codex 的 `prompt_cache_key` 让每个会话独立路由**：Codex 每个会话的 key 都不同，所以不会出现 Anthropic router 那种“同一个 system + 同一个开场白”的不同会话共用绑定的问题。不带 key 的客户端仍然会共用。
3. **缓存友好，但 `instructions` 不进缓存**：模型绑定后不会换，input 前缀逐轮命中。Codex 0.172 把基础指令放在 developer 消息里，不受影响，实测命中 98–99%。自己写的客户端如果用 `instructions` 承载长 system prompt，这部分每一步都要全价重算，而且这跟 router 无关，直接调模型也一样。解决办法是把指令作为 developer 消息放进 input。
4. **想按难度在会话中途切换模型，这个 router 做不到**：与 Anthropic router 相同。

## 8. Codex 接入

测试版本：codex-cli 0.172.0。所有测试都在一个临时的 `CODEX_HOME` 和一个空的临时工作目录里进行，用 `codex exec --sandbox workspace-write`，没有改用户自己的 `~/.codex/config.toml`。请求体是通过一个只监听 `127.0.0.1` 的转发代理抓取的。

### 8.1 可用的配置

推荐用 Codex 内置的 `amazon-bedrock-runtime` provider。它直接用 AWS profile 做 SigV4 签名，不需要 API key：

```toml
# $CODEX_HOME/config.toml
model = "arn:aws:bedrock:us-west-2:<account-id>:smart-router/3c60a017oy1y"
model_provider = "amazon-bedrock-runtime"
model_catalog_json = "/path/to/router-models.json"   # 必需，见 8.2
model_context_window = 272000                        # 取候选池里最小的窗口，见 8.4
model_reasoning_effort = "low"
web_search = "disabled"

[model_providers.amazon-bedrock-runtime.aws]
profile = "your-profile"
region = "us-west-2"
```

也可以用自定义 provider 加 Bedrock 短期 API key（bearer）。本次抓包就是用的这种方式，把 `base_url` 指向本地代理：

```toml
model_provider = "bedrock-router"

[model_providers.bedrock-router]
name = "Bedrock smart router"
base_url = "https://bedrock-runtime.us-west-2.amazonaws.com/openai/v1"
wire_api = "responses"
env_key = "BEDROCK_API_KEY"      # 用 aws-bedrock-token-generator 生成短期 key，最长 12 小时，不超过所用凭证的有效期
requires_openai_auth = false
supports_websockets = false
```

| 尝试 | 结果 |
|---|---|
| 内置 `amazon-bedrock-runtime`，`aws.profile` + `aws.region`，SigV4 | 可用 |
| 自定义 provider，`base_url=https://bedrock-runtime.<region>.amazonaws.com/openai/v1`，`wire_api="responses"`，`env_key` 传短期 API key | 可用 |
| 内置 `amazon-bedrock`（Mantle，`bedrock-mantle.<region>.api.aws/openai/v1`） | 404 `The model '...smart-router/...' does not exist`，Codex 重连 5 次后放弃 |
| `wire_api = "chat"` | 这个版本已经移除，配置加载时直接报错 `wire_api = "chat" is no longer supported` |

### 8.2 model catalog 是必需的

`model` 是 router ARN，Codex 的内置目录里没有这个名字，所以会提示 `Model metadata for ... not found. Defaulting to fallback metadata`，然后退回到通用元数据。实测退回之后：

- 请求里没有 `apply_patch` 工具。模型照着指令去 shell 里执行 `apply_patch`，结果 `command not found`。有一次它自己绕过去调用了 `codex --codex-run-as-apply-patch`，另一次没写成文件就结束了。
- 工具变成 `exec_command` 等一组通用工具，tools JSON 约 18.6k 字符，reasoning summary 被设成 `auto`。

解决办法是从内置目录里复制 `gpt-6.2-sol`（router 的 baseline）的条目，只把 `slug` 改成 router ARN：

```bash
codex debug models --bundled \
  | jq --arg arn "$ROUTER_ARN" '{models: [.models[] | select(.slug=="gpt-6.2-sol") | .slug=$arn]}' \
  > router-models.json
```

配上这个 catalog 之后，警告消失，`apply_patch`（freeform）、`unified_exec` 都正常工作。

### 8.3 实测请求与结果

一个两轮任务：第一轮写一个 Python 文件并运行；第二轮用 `codex exec resume --last` 修改它并再次运行。两轮共 5 个请求。

| 请求 | 轮次 | 模型 | 原因 | input | cached | cache write |
|---|---|---|---|---|---|---|
| 1 | 1 | sol | `SMART_ROUTER` | 14,344 | 0 | 14,342 |
| 2 | 1 | sol | `STICKY_SESSION` | 14,495 | 14,493 | 0 |
| 3 | 1 | sol | `STICKY_SESSION` | 14,723 | 14,493 | 228 |
| 4 | 2（resume） | sol | `STICKY_SESSION` | 14,784 | 14,721 | 61 |
| 5 | 2 | sol | `STICKY_SESSION` | 14,993 | 14,782 | 209 |

Codex 0.172 实际发出的请求：
- **没有 `instructions` 字段**，即使用通用元数据也一样。基础指令放在 input 开头的几条 developer 消息里，共约 40k 字符；用 catalog 时，工具定义也作为 `additional_tools` 放在 input 里。所以 §5.3 发现的“`instructions` 不进缓存”对 Codex 没有影响：第 2 个请求起 98–99% 的输入都读缓存。
- `prompt_cache_key` 等于 Codex 的 session id，`resume` 后保持不变。所以同一个 Codex 会话始终 sticky，不同会话各自路由一次（§5.1）。
- `stream: true`，`store: false`，不发 `previous_response_id`，也不发 `max_output_tokens`，因此不涉及 `max_tokens` 和 `max_completion_tokens` 的问题。`include: ["reasoning.encrypted_content"]` 和回传的 reasoning 项都能正常工作。
- 流式正常。trace 在 `response.completed` 事件顶层，Codex 不读也不显示它，要看路由结果只能抓包（或在 provider 前面加一层代理记录）。

### 8.4 注意事项

1. **省不了钱**：Codex 的首轮带约 14k token 的指令和工具，跟 §6 一样是 0.5 分，整个会话都在 sol 上。这个 router 对 Codex 来说等价于直接用 sol。
2. **context window 取最小值**：catalog 复制的是 sol 的条目（500k），但 luna 和 astra 只有 272k。会话首轮理论上可能被分到它们，所以建议设 `model_context_window = 272000`，避免自动压缩的阈值超过实际模型的窗口。
3. **会话中途不会换模型**：sticky 绑定按 `prompt_cache_key`（即 session id）走，难度变化不会触发换模型。唯一的例外是闲置太久：绑定在 32–62 分钟之间失效（§5.4），之后的下一轮会重新路由。如果将来出现中途换模型，回传另一个模型的 `reasoning.encrypted_content` 是否可用，本次未能验证。
4. **ARN 里有账号 ID**：`model` 和 catalog 的 `slug` 都是完整 ARN。分享配置时要替换成占位符。
5. **API key 方式**：短期 key 依赖生成它的凭证，凭证过期 key 就失效，长时间运行的会话要定期刷新。可以改用 provider 的 `auth.command` 动态取 token，或者直接用 SigV4 方式。
6. **`codex exec` 需要关闭 stdin**（`< /dev/null`），否则会一直停在 `Reading additional input from stdin...`。

## 9. 局限

- 回放用的是录下来的历史，而不是 router 当场生成的回复。
- `instructions` 和 tool schema 都是近似的，不是真实的 Codex 请求体；reasoning 项被去掉了。
- 每个问题只发了一到两次，分数分布的样本量很小。
- 没有观测到 fallback，也没有观测到会话中途换模型，所以这两种情况下的缓存行为未知。
- sticky 判定依据、约 150 字符的截断边界和 0.5 分的含义都是推断，没有文档确认。
- 价格：仓库的价格表里没有 sol。§10 按 `estimatedCostSavings=95%` 和 luna 的价格（$0.1 / $0.5 每百万 token）反推，假设 sol 约为 $2 / $10，缓存读 $0.2。

## 10. 花费

- §2–§6：约 230 次调用，输入约 33 万 token（其中约 14 万读缓存），输出约 5k token，估算约 $0.45。
- §8 Codex 接入：约 25 个请求，输入约 22 万 token，大部分读缓存，估算约 $0.17。
- 合计约 $0.65（含闲置测试的后续调用），按 §9 假设的 sol 价格估算。即使全部按 astra 价格（$10 / $50）算，也不超过 $3。
