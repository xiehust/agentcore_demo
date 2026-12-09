# Bedrock Smart Router 核心报告

2026-12-09 在 us-west-2 实测了两个 Bedrock smart router，本文是这次测试的结论汇总。详细数据见两份原始报告：

- [Anthropic 模型 router](bedrock-smart-router-findings.md)：候选模型 Haiku / Sonnet / Opus 5.5，基准模型（baseline）是 Sonnet 5.5。
- [OpenAI 模型 router](bedrock-smart-router-openai-findings.md)：候选模型 gpt-6-luna / gpt-6.2-sol / gpt-6.2-astra，基准模型是 sol。

两个 router 都用 `BEDROCK_BENCHMARKS` 校准，没有开启 shadow 模式。`BEDROCK_BENCHMARKS` 是从控制面读回的配置字段 `calibrations[].fittedOn` 的值，字面意思是 router 的打分模型用 Bedrock 自带的基准测试数据拟合，不是用你自己的流量。这次校准是创建 router 时自动跑的，记录为 `startedBy: CUSTOMER`，只用了约 20–30 秒。公开文档里没有这个字段的说明；它可能还有别的取值，比如用自己的流量校准，但本次没有看到，也没有验证。这也许是它对 agent 请求基本放弃评分的原因之一：常见基准大多是不带 system prompt 和 tools 的单轮问题（推断）。测试共约 650 次调用，其中包括真实的 Claude Code 和 Codex CLI 运行，总花费约 $2.6（OpenAI 部分的 sol 价格是估算的）。写本文时，公开文档和 SDK 里都还没有 smart router 的说明，所以凡是涉及内部机制的结论都是根据黑盒行为推断的，文中标为“推断”。

## 一句话结论

**对 agent 流量来说，smart router 基本等于直接用基准模型。** 它只在会话的第一轮做一次路由，然后锁定整个会话。而 agent 的第一轮一般都带长 system prompt 和 tools，这时 router 几乎总是返回 0.5 分（推断是放弃评分），直接走基准模型。少数被分到小模型或大模型的请求，跟任务难度也对不上。它的优点是零运维、接入简单、对 prompt cache 友好。它不适合用来在 agent 场景里省钱或者按难度提升质量。

## 1. 表现如何

| | Anthropic router | OpenAI router |
|---|---|---|
| 真实 CLI 会话的首轮 | Claude Code 6 个会话全部走 Sonnet（基准） | Codex 全部走 sol（基准） |
| 带 system prompt + tools 的首轮（模拟 agent） | 28 次中 27 次是 0.5 → Sonnet，1 次 → Haiku | 全部 0.5 → sol |
| 不带 system 的单轮问题 | 本机 48 个会话首轮：Sonnet 31、Haiku 10、Opus 7 | 绝大多数走 sol；luna 只在 “2+2”“hi” 这类极短问题上出现 |
| 最强模型是否被选中 | Opus 选中过，但选中它的都是“装字体”“改 gitignore”这类简单请求 | astra 约 230 次调用中 0 次被选中，规划、研究、证明、长上下文都试过 |
| 会话中途换模型 | 从不 | 从不 |
| 多轮 prompt cache | 正常，回放中 87.5% 的输入读缓存 | 正常，Codex 实测从第二个请求起 98–99% 读缓存 |

几个关键观察：

- **0.5 分很可能是“放弃评分”的标记**：凡是 0.5 分的请求都走了基准模型。真正打了分的请求才会被分到 Haiku/Opus 或 luna/astra。长输入、带 system prompt、带 tools 的请求几乎都是 0.5 分（推断）。
- **`routerScore` 不能用来解释路由结果**：同一个分数 0.7703 有时被分到 Haiku，有时被分到 Opus；末尾多一个空格，模型就可能变。
- **`estimatedCostSavings` 也是一样**：它只是相对基准模型的价格差，比如 Haiku 是 +95%，Opus 是 -100%，说明不了这次路由选得对不对。
- **CloudWatch 的汇总数据和上面一致**：本次全部测试流量（3 小时），Anthropic router 共 229 次调用，其中 Sonnet 180、Haiku 35、Opus 14；OpenAI router 中 sol 267、luna 7、astra 0。两个 router 的 `FallbackCount` 都是 0。

## 2. 局限性

1. **整个会话只路由一次**。路由完全由第一轮决定，任务后来变难或变简单都不会换模型。唯一能触发重新路由的办法是开一个新会话。
2. **对 agent 请求基本不评分**。实测带 system prompt 和 tools 的首轮几乎都是 0.5 分，直接走基准模型，所以既省不了钱，也不会升级到更强的模型。例如：
   - **真实 Claude Code**：6 个首轮全部走 Sonnet，内容分别是问好、问一个简单事实、迁移规划、读文件、review 评估器设计、写 Python 模块加测试。其中“问 API Gateway 的 payload 上限”和“review 评估器设计”两条，不带 system 直接发时都被分到 Opus；放进 Claude Code 的真实请求（首轮约 17.6k token 的 system prompt 加工具列表）以后，就都成了 0.5 分、走 Sonnet。
   - **模拟 agent 请求**：14 个复杂任务都加上约 1.5k token 的 agent system prompt 和 8 个工具，其中 13 个是 0.5 分、走 Sonnet。这 13 个包括零停机迁移规划、6 周产品计划、路由方法文献研究、奥数证明、Rust 无锁跳表、多约束排班，以及约 39k token 的长文档架构评审。只有“6 分钟演示视频方案”被分到了 Haiku（0.704）。
   - **最简单的问题也一样**：`What is 2+2?` 只要带上一段很短的 system prompt 或几个工具，就是 0.5 分、走 Sonnet。
   - **真实 Codex**：首轮带约 14k token 的指令和工具，是 0.5 分，整个会话都在 sol 上。OpenAI router 上所有带 instructions 或 tools 的首轮都是 0.5 分，包括 3 个回放的会话、长上下文和 `reasoning_effort=high` 的请求。
3. **选模型的依据不透明，结果不稳定**。简单请求可能被分到 Opus，并把整个会话锁在 Opus 上，成本翻倍；复杂请求也可能被分到 Haiku 并被锁住。改一个字符，结果就可能不同。以下例子都是不带 system 的首轮：
   - **简单请求被分到 Opus**（`estimatedCostSavings` 为 -100%）：本机 Claude Code 会话的首轮里，“安装几个字体”（0.723）、“把某个目录加进 .gitignore”（0.737）、“问 API Gateway 的 payload 上限是多少”（0.751）、“问怎么配置 Claude Code 跳过 rm 的确认”（0.770）。
   - **复杂请求被分到 Haiku**：
     - `Plan a zero-downtime migration of a 40-service e-commerce platform from a single Postgres to sharded Aurora + DynamoDB…`：0.506
     - `Do a deep literature-style analysis of LLM routing approaches (RouteLLM, FrugalGPT, cascades…)`：0.740
     - “深入研究一下：为什么在多轮 agent 编码任务里，基于首轮 prompt 的难度分类路由会失效？”：0.833
     - `Produce a complete 6-minute demo video plan…`：0.770
     - `Design a multi-region active-active architecture for a payments ledger…`：0.434
     - 与此同时，`What is 7 times 8?` 是 0.5，走 Sonnet。
   - **同一个分数，结果不同**：0.7703 既出现在 Opus（上面跳过 rm 确认的问题），也出现在 Haiku（演示视频方案）；0.7404 → Haiku，0.7369 → Opus。
   - **改一个字符，结果就变**：`Write a haiku about autumn rain in Kyoto.` 是 0.349 → Haiku，末尾多一个空格就是 0.5 → Sonnet。OpenAI router 上，`2+2` 分到 luna，`2+2 (随机后缀)` 分到 sol。
4. **会话识别依赖请求内容，可能误伤**（推断）：
   - Anthropic router 用“system prompt + 第一条 user 消息”识别会话。所以不同用户的会话，只要 system 相同、开场白也相同（比如都是 “hi”），就会被当成同一个会话、锁到同一个模型上。
   - OpenAI router 优先用 `prompt_cache_key` 识别会话；没传这个 key 时，用 system 的前约 150 个字符加第一条 user 消息。
5. **会话绑定会过期，而且时长不可配置**。
   - Anthropic router：闲置 32 分钟时仍然绑定，闲置 62 分钟后重新路由，所以过期时间在 32 到 62 分钟之间。
   - OpenAI router：同样是 32 分钟时仍然绑定，62 分钟后重新路由，带不带 `prompt_cache_key` 都一样。
   - 两个 router 的表现一致，推断是统一设定的 60 分钟闲置过期。32 到 62 分钟之间没有细测，所以还不能确认。
   - 会话绑定和 prompt cache 的有效期是分开的。Anthropic 的 5 分钟缓存过期后，会话仍绑定在原模型上；OpenAI 模型的缓存能保持 20 到 32 分钟。所以闲置约一小时后，下一轮会重新路由，这时缓存也已经过期，即使换了模型也不会多花重建缓存的钱。不过本次两次重新路由都还是分到了基准模型。
6. **客户端看不到路由结果，要靠 Bedrock 的日志和指标**。trace 在响应体里，但 boto3 解析 Converse 响应时会把它丢掉，Claude Code 和 Codex 也都不显示它。不过 Bedrock 自带两种手段：
   - 开启模型调用日志（model invocation logging）后，每条记录都包含完整的 `smartRouterTrace`、调用者身份、Bedrock 项目和缓存 token 数，可以逐条审计。记录里的 `modelId` 是实际服务的模型。
   - CloudWatch 的 `AWS/Bedrock` 命名空间按 router ARN 和实际模型提供调用数、`RouterInvocationScore`、`RouterEstimatedCostSavings`、`FallbackCount`、延迟、token 和缓存等指标，开启 shadow 模式后还有 `Shadow*` 指标。

   但这些只能说明“分到了哪个模型”，说明不了“为什么分到它”。
7. **router 自己没有管控策略，只能沿用 Bedrock 自带的手段**：
   - 能用：IAM 授权可以细到 router ARN 和 Bedrock 项目；有调用日志和 CloudWatch 指标；能列出 router 的资源标签（本次只验证了读取，没有测试打标签，也没有验证标签能否用于成本分摊）。
   - 没有对应的：按人设预算、各档模型的访问上限、合规隔离（类似 llmar 的 lane）、路由规则。
   - 失败时换模型：有 `FallbackCount` 指标，说明 router 有这个机制，但本次一次都没有触发。
8. **控制面还不在 SDK 里**。要读取 router 配置，只能自己用 SigV4 签名调用 `GET /smart-routers/{id}`。

## 3. 与 llmar（LLM agentic auto router）项目对比

| 维度 | Bedrock smart router | llmar 项目 |
|---|---|---|
| 部署和运维 | 托管服务，没有固定成本；本次没有核对 router 本身是否另外收费 | 需要自己部署 stack。即使不用，ap-southeast-1 也有约 $113/月的固定成本；另有 AgentCore Gateway 约 200 TPS 的默认限额 |
| 什么时候选模型 | 只在会话首轮选一次，之后一直用这个模型 | 每个请求都做一次决策，但只在“缓存本来就要失效”的时刻（断点）才切换模型；默认 `userTurn: upgrade-only`，用户发新消息时可以升到更高一档 |
| 根据什么选 | 不透明的打分模型，基于 Bedrock 基准数据校准 | 客户端提示 → 档位别名 → 管理员规则 → LLM 评估器（默认只观察、不生效）→ 档位池的默认模型，每一步都可以配置 |
| 怎么识别同一个会话 | 从请求内容推断，不同会话可能撞在一起 | 优先用显式会话 id：Codex 请求体里的 `session_id`、`x-router-session`、Claude Code 的会话 id、`x-session-id`、`prompt_cache_key`。都没有时用请求指纹，即 tools + system + 第一条 user 消息的哈希，这时也会和 smart router 一样撞在一起。再加上 tools 和 system 的哈希区分子 agent |
| 针对 Claude Code / Codex 的会话感知 | 只看请求内容，不认识客户端。子 agent 的 system 和首轮不同，会被当成新会话单独路由一次。Claude Code 的后台请求（如生成标题）用的是另一个模型名，要另外映射才会经过 router。会话压缩（compaction）之后首轮内容变了，推断会被当成新会话重新路由（未测试） | 专门识别这两个客户端的会话结构：<br>- **子 agent**：Claude Code 靠 system 里的 `cc_is_subagent` 标记，Codex 靠请求体里的 `thread_id` 和 agent 名。识别出来后作为同一会话下的子会话，可以单独选档。<br>- **附带请求**：Codex 的线程标题请求单独成一个会话，固定走 fast 档，不影响主会话。<br>- **会话压缩**：Codex 的 compaction 请求留在当前模型上；Claude Code 的压缩会被识别为切换模型的时机（断点），而不是新会话。<br>- **硬锁**：tool loop 中、`previous_response_id` 链上，或者历史里带有模型专属状态（thinking 签名、加密 reasoning）时，一律不换模型。<br>- **缓存状态**：按会话和模型记录前缀缓存的 TTL，能区分 Claude Code 的 1h 和 5m 缓存，并用响应里的 usage 校准 |
| 缓存 | 模型从不换，缓存自然不会失效 | 按缓存前缀判断哪里是断点；降档前会算一笔账，确认能省回重建缓存的代价才降（`cost-gated`） |
| 能否看到路由过程 | 响应体里的 trace；Bedrock 调用日志逐条记录 trace；CloudWatch 有汇总指标。只能看到结果，看不到原因 | 响应头 `x-router-model` / `x-router-decision` / `x-router-reason`；控制台可以查每一次决策和它的依据 |
| 管控 | router 自己没有策略。可以沿用 Bedrock 自带的手段：IAM（细到 router ARN 和项目）、调用日志、CloudWatch、资源标签。没有按人的预算、档位上限和 lane | Cognito 身份认证、按人或服务客户端统计用量、预算、各档访问上限。<br>**sealed lane 合规隔离**：lane 是档位之外由管理员定义的一组专用模型，例如“人事相关的工作只交给某个提供方的模型”。lane 设为 sealed 后，lane 里的对话不会被发到 lane 外的模型。把某个成员或服务客户端绑定到 sealed lane，就能保证它的提示词不出这组模型；只靠别名 `auto:<lane>` 或规则把请求送进 lane，属于尽力而为，不算保证 |
| 跨厂商路由 | 每个 router 只能用一个厂商的、Bedrock 上的模型 | 一个入口同时提供 Anthropic Messages 和 OpenAI Chat/Responses 两种接口。可以接外部提供方，包括 GPU 自部署的模型（vLLM、SGLang 等兼容 OpenAI 或 Anthropic 接口的服务）和第三方 API；管理员可以在控制台管理它们，出站访问受部署时设定的边界限制 |
| 客户端接入 | 用 AWS 凭证直接调 Bedrock；模型名填 router ARN | 通过网关地址加 Cognito token 接入；模型名填 `auto` 或 `auto:<档位>` |

**两者真正的区别在于可控性**：

- llmar 能做到会话中途升档、只在断点切换模型、按身份管控、合规隔离、接自部署的模型，每一次决策都能看到依据。
- smart router 做不到上面这些。它的长处是接入和运维几乎是零成本，而且能直接用 Bedrock 自带的 IAM、调用日志和 CloudWatch。

**适用场景建议**：

- 只想要一个 Bedrock 托管的、能接受“基本就是基准模型”的入口：用 smart router 就够了。不过直接用基准模型也是一样的效果，而且更可预测。
- 需要身份管控、预算、合规隔离、可审计的路由，或者想跨厂商用一个入口：用 llmar。
- 跑 agentic 任务（Claude Code、Codex 这类多轮、带工具、有子 agent 的会话），需要路由真正感知会话：用 llmar。它能识别子 agent、标题请求、会话压缩和 tool loop，只在缓存本来就要失效的时刻切换模型，任务变难时可以在用户下一轮升档。smart router 只按首轮内容路由一次，对这些结构都不感知。

## 4. 客户端怎么用

两个 router 都**只能走 bedrock-runtime**，调用 Mantle 端点会返回 404。用的 AWS 凭证必须属于 router 所在的账号，否则返回 403 `resource ARN is from a different account`。

**建议开启 Bedrock 模型调用日志**。客户端不会显示路由结果，调用日志是唯一能逐条看到“分到了哪个模型、分数多少、选择原因是 `SMART_ROUTER` 还是 `STICKY_SESSION`”的地方。

### Claude Code → Anthropic router

**必须用 `modelOverrides`**。直接把 router ARN 填进 `ANTHROPIC_MODEL` 或 `model`，会被静默替换成默认的 Opus，请求根本不经过 router。

**改哪个文件**：Claude Code 的 settings JSON。推荐新建一个专用文件，比如 `~/.claude/router.settings.json`，启动时用 `--settings` 加载，这样不影响平时的会话。这次测试就是这样做的。也可以写进 `~/.claude/settings.json`（所有会话都生效），或者项目里的 `.claude/settings.json`（只对该项目生效），但要先处理下面列出的用户设置冲突。

`~/.claude/router.settings.json`：

```json
{
  "model": "claude-sonnet-5-5",
  "availableModels": ["claude-sonnet-5-5"],
  "modelOverrides": {
    "claude-sonnet-5-5": "arn:aws:bedrock:us-west-2:<account-id>:smart-router/<router-id>"
  }
}
```

```bash
CLAUDE_CODE_USE_BEDROCK=1 AWS_REGION=us-west-2 claude --settings ~/.claude/router.settings.json --model claude-sonnet-5-5
```

- **已验证可用**：多轮工具调用、thinking、流式、prompt cache。会话记录里每一轮的 `message.model` 就是实际服务的模型。
- **和 `~/.claude/settings.json` 的冲突**：`--settings` 的设置叠加在用户设置之上，同名的项以 `--settings` 为准。
  - `enforceAvailableModels: true` 加上 `availableModels`：模型名不在允许列表里，就会被换成列表里的模型。所以上面的文件里也写了 `availableModels`，它会覆盖用户设置里的列表，这一点已实测。
  - `awsCredentialExport`：用户设置里有这一项时，Claude Code 会改用这个命令导出的凭证。实测中这些凭证不属于 router 所在的账号，请求返回 403。这次的绕法是加上 `--setting-sources project,local`，跳过用户设置，让 Claude Code 用环境里的 AWS 凭证；代价是用户设置里的插件、hooks 等也都不加载。在 `--settings` 里覆盖这一项也许可行，但没有测试。
- **交互模式**：后台请求（例如生成会话标题）走 Haiku 模型，本次没有测试。如果要让它们也经过 router，需要把对应的模型名也映射过去。

### Codex → OpenAI router

用内置的 `amazon-bedrock-runtime` provider，按 AWS profile 做 SigV4 签名，不需要 API key。

**改哪个文件**：`$CODEX_HOME/config.toml`，`CODEX_HOME` 默认是 `~/.codex`。推荐单独建一个目录，比如 `~/.codex-router/`，在里面放 `config.toml` 和 `router-models.json`，启动时用 `CODEX_HOME=~/.codex-router codex`，这样不影响平时的 Codex 配置。这次测试就是这样做的。这个目录只需要这两个文件：这种 provider 用 AWS 凭证签名，不需要 `auth.json`。代价是 `~/.codex` 里的 MCP、插件和全局 `AGENTS.md` 都不会加载。如果直接改 `~/.codex/config.toml` 的顶层设置，所有 Codex 会话都会走 router。

```toml
# ~/.codex-router/config.toml
model = "arn:aws:bedrock:us-west-2:<account-id>:smart-router/<router-id>"
model_provider = "amazon-bedrock-runtime"
model_catalog_json = "/home/<you>/.codex-router/router-models.json"   # 必需；写绝对路径
model_context_window = 272000                        # 取候选池里最小的上下文窗口

[model_providers.amazon-bedrock-runtime.aws]
profile = "your-profile"
region = "us-west-2"
```

- **必须配模型目录（catalog）**：模型名是 ARN 时，Codex 认不出模型，会退回通用设置，导致 `apply_patch` 工具缺失，写不了文件。生成目录的方法是：从 `codex debug models --bundled` 里复制 `gpt-6.2-sol` 那一条，把 `slug` 改成 router ARN：

  ```bash
  codex debug models --bundled \
    | jq --arg arn "$ROUTER_ARN" '{models: [.models[] | select(.slug=="gpt-6.2-sol") | .slug=$arn]}' \
    > ~/.codex-router/router-models.json
  CODEX_HOME=~/.codex-router codex
  ```
- **不可用的配置**：内置的 `amazon-bedrock` provider 走 Mantle，返回 404；`wire_api = "chat"` 在 0.172 已经移除。
- **`codex exec` 要关闭 stdin**（`< /dev/null`），否则会一直卡住。

### SDK

```python
# Anthropic 格式：boto3 InvokeModel 或 Anthropic SDK
body = {"anthropic_version": "bedrock-2023-05-31", "max_tokens": 1024, "messages": [...]}
out = json.loads(brt.invoke_model(modelId=ROUTER_ARN, body=json.dumps(body))["body"].read())
trace = out["amazon-bedrock-trace"]["smartRouterTrace"]
# 或：AnthropicBedrock(aws_region="us-west-2").messages.create(model=ROUTER_ARN, ...)

# OpenAI 格式：bedrock-runtime 的 /openai/v1，用 Bedrock 短期 API key 或 SigV4
c = OpenAI(base_url="https://bedrock-runtime.us-west-2.amazonaws.com/openai/v1", api_key=bedrock_api_key)
r = c.responses.create(model=ROUTER_ARN, input="...")
trace = r.model_extra["amazon-bedrock-trace"]["smartRouterTrace"]
```

注意事项：

- **InvokeModel 的请求体格式**：Anthropic router 只接受 Anthropic Messages 格式。OpenAI router 的 chat 请求要用 `max_completion_tokens`，不能用 `max_tokens`。
- **Converse 和 ConverseStream**：要拿 trace 必须读原始响应，因为 boto3 解析时会把它丢掉。
- **OpenAI Responses API**：`instructions` 字段不进缓存，这是 Bedrock 本身的行为，跟 router 无关。长 system prompt 要放进 developer 消息里。
- **OpenAI router 的会话识别**：传 `prompt_cache_key` 就按它识别会话。每个会话用一个稳定、唯一的值，可以避免不同会话被锁到同一个模型上。
