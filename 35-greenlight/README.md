# 35 · AWS Greenlight 与 Strands Box

[![讲解视频：Greenlight 出规则，Strands Box 守出口](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/greenlight-strands-box/20261229/poster.png)](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/greenlight-strands-box/20261229/greenlight-strands-box.zh-CN.mp4)

**[讲解视频](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/greenlight-strands-box/20261229/greenlight-strands-box.zh-CN.mp4)（6 分 43 秒，中文配音和字幕）**（[字幕文件](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/greenlight-strands-box/20261229/greenlight-strands-box.zh-CN.srt)）：两者各是什么、怎么配合、怎么启动、怎么放到 AgentCore Runtime、有什么限制。启动步骤从 3:40 开始，放到 Runtime 从 4:47 开始，限制从 5:47 开始。

一句话：**Greenlight 写规则、检查规则；Strands Box 把 Agent 关起来，在唯一的出口执行规则。** 两者也可以分开用。目前都是预览版。

| 目录或文件 | 内容 |
|---|---|
| [`strands-box-demo/`](strands-box-demo/README.md) | 不调用模型、不需要 AWS 凭证的本地 Box 演示 |
| [`aws-greenlight-help-desk-sample/`](aws-greenlight-help-desk-sample/README.md) | 官方 Help Desk 示例，走 AgentCore Gateway |
| [`GREENLIGHT_WORKFLOW.md`](GREENLIGHT_WORKFLOW.md) | Greenlight 工作流程详解 |

## 快速启动

命令核对日期：2026-12-29。预览版变化快，以文末官方链接为准。

### 1. 启动 Strands Box

**前提**

- Apple 芯片的 Mac（macOS 15 或更高），或 Linux ARM64 / x86-64（glibc 2.34 或更高）。
- 用官方安装器装好的 Claude Code。npm 装的版本不能用，要重装：`curl -fsSL https://claude.ai/install.sh | bash`
- AWS CLI，以及一个能在 Amazon Bedrock 上调用 Claude 模型的 AWS profile。

```bash
# 安装，然后打开一个新终端
curl -fsSL https://raw.githubusercontent.com/strands-agents/box/main/install.sh | sh
box --version

# 建一份 Claude Code 配置：回车用默认值，选 Save profile，然后选 Exit（先不要选 Run）
box profile create claude --with bedrock

# 配好模型的登录。每个新终端都要做一次
export AWS_PROFILE=your-profile
aws sts get-caller-identity
# 用 SSO 或 aws login 登录的，还要导出临时凭证：
# eval "$(aws configure export-credentials --format env)"

# 在项目目录里启动。不要在放着密钥的目录里启动
cd ~/src/my-app
box run claude

# 退出后，看这次放行和拦下了什么
box runs list
box runs history <box ID>
box runs history <box ID> --deny     # 只看拦下的
```

如果 Claude Code 启动后一直重试，多半是默认模型不可用。在 `~/.strands/box/profiles/claude/profile.toml` 末尾指定一个账号能调用的 Bedrock 模型 ID：

```toml
[agent.env]
ANTHROPIC_MODEL = "你的模型 ID"
```

安装器默认打开使用数据上报，关闭用 `box telemetry off`。

### 2. 启动 AWS Greenlight

**前提**

- Mac 或 Linux，不支持 Windows。Linux 要先装 gcc、unzip、tar、curl。
- 编程助手：Claude Code、Codex 或 Kiro。
- AWS 账号，区域在 us-east-1、us-east-2、us-west-2、eu-central-1、eu-west-1、eu-north-1、ap-southeast-2 之一。
- 给 AWS profile 加上 Greenlight 需要的 read 和 enforce 权限，步骤见官方 [Setting up 第 6 步](https://docs.aws.amazon.com/greenlight/latest/userguide/setting-up.html#setting-up-permissions)。
- 一个已经在 Box 里运行的 Agent：本机有它的 `box.toml`，并且有决策日志。
- Box 版本：官方文档要求 0.3.0，而 Greenlight 工具包 0.2.2 的说明写的是用 0.3.3 测试。上一节装的是最新版（目前 0.4.1），两边没有联调过，动手前先核对。

```bash
# 先装 Rust（https://rustup.rs）和 Dogwood CLI，编译要几分钟
rustup toolchain install 1.97.1
cargo +1.97.1 install --locked --root ~/policy-builder-deps dogwood-cli@1.1.0

# 安装 Greenlight。它会先列出计划，按回车才继续
curl -fsSL https://downloads.aws.com/aws-greenlight/plugins/LTS/latest/install.sh | bash

# 在 Agent 的项目目录里打开编程助手
cd ~/src/my-agent
claude
```

Greenlight 不是一条常驻命令，在编程助手里用对话完成：

1. 输入 `govern my agent`。
2. 选 AWS profile，目标类型选 **Strands Box**。
3. 选学习来源：过去的调用记录、文档，或两者都用。文档要放在这个目录里。
4. 回答它列出的疑问，看完报告后输入 `approve`。这一步只保存版本，还没有启用。
5. 输入 `enforce`，选 **Enforce now**。规则这时才写进 `policy.dw`，盒子下次启动时生效。用 Greenlight 部署到 Box 没有试运行这一步。
6. 运行一段时间后，可以问 `what did it deny?`；要撤销，输入 `roll back`。

不要用跳过权限确认的模式运行它。调用记录、策略和工具清单会发给 Greenlight 服务，编程助手读到的内容会发给它的模型提供商，敏感数据要先处理。

### 3. 一条规则长什么样

“退款超过 500，必须先有经理批准”，用 Dogwood 写出来是这样：

```text
@id("approve_before_refund")
forbid (principal, action == shop::Action::"refund", resource)
when { context.input.amount > 500 }
unless temporal {                                  // 从这里开始：之前必须发生过
  formerly within 24h (
    shop::Action::"request_approval"::response{
      input.order_id: context.input.order_id,      // 同一个订单
      output.reply: "result",
      output.structured.approved: true }           // 真的批准了，不只是申请过
  )
};
```

这是自拟示例，不是 Greenlight 的输出。`shop` 是一个 MCP 服务的名字，`request_approval` 要在 `outputSchema` 里声明 `approved` 字段。它只负责拦截，要正常使用，还需要另外写允许启动和调用 `shop` 的 `permit` 规则。规则已通过 Dogwood CLI 1.1.0 校验，并在 Box 0.4.1 里用虚构的退款服务实测：没申请、申请被拒、换一个订单都会被拦下，批准之后才放行。

### 4. 在 AgentCore Runtime 中使用 Strands Box

Runtime 让每个会话在各自的隔离环境里运行，Box 再管住会话里的 Agent 能连到哪里。下面沿用官方的例子：只放行一个网站。这个功能是预览版。

```mermaid
flowchart LR
  subgraph S[Runtime 会话]
    subgraph B[Strands Box]
      A[Agent]
    end
    P{Box 按配置和策略检查}
  end
  A --> P
  P -->|写进配置的网站| G[出口网关<br/>agent-box-egress]
  P -->|没写的，拦下| X[example.com]
  G --> H[api.github.com]
  G --> M[Amazon Bedrock]
```

规则由 Box 执行，出口网关只负责转发放行的请求。它和“用 Greenlight 给 AgentCore Gateway 写策略”里的网关用途不同，默认不带 Dogwood 规则。

**前提**

- Node.js 20.12 或更高、Python 3.10 或更高、[uv](https://docs.astral.sh/uv/)。
- 已安装 `box`（见第 1 节），机器是 Apple 芯片的 Mac 或 Linux ARM64。
- 本地调试需要 Docker、Podman 或 Finch。部署时镜像在 AWS CodeBuild 里构建，不需要本机容器引擎。
- AWS 凭证，以及支持 Runtime 平台 V2 的[区域](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-regions.html)。

**建项目**

```bash
npm install -g @aws/agentcore
agentcore --version

agentcore create \
  --name MyBoxProject \
  --template agent-python-strands-box-container
cd MyBoxProject
```

它会生成：

| 文件或资源 | 作用 |
|---|---|
| `.box/agent/local/profile.toml` | Box 配置：怎么启动 Agent、能读哪些目录、能连哪些网站 |
| `.box/agent/local/aws-metadata-block.dw` | 策略：禁止访问实例元数据服务 |
| `agentcore/agentcore.json` | 项目定义，其中有 Runtime、Memory 和出口网关 `agent-box-egress` |

**加一个会访问网站的工具**

在 `app/agent/main.py` 的 `tools.append(add_numbers)` 之后加上：

```python
SITES = {
    "github": "https://api.github.com/zen",
    "example": "https://example.com",
}

@tool
def fetch_site(site: str) -> str:
    """Fetch the first 500 characters from a known site. The site is "github" or "example"."""
    import urllib.request
    url = SITES.get(site)
    if url is None:
        return f"UNKNOWN SITE: {site}"
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.read(500).decode("utf-8", "replace")
    except Exception as e:
        return f"FETCH FAILED: {type(e).__name__}: {e}"

tools.append(fetch_site)
```

**先在本地看它被拦**

```bash
# 终端一。看到 Application startup complete 就可以调用了
agentcore dev --no-traces

# 终端二，在项目目录里
agentcore invoke --local --runtime agent \
  --payload '{"prompt":"Use the fetch_site tool with the site github and tell me exactly what it returned."}'
```

返回里有 `Tunnel connection failed: 403 Forbidden`：配置里没有 `api.github.com`，Box 拦下了。

`--no-traces` 是本仓库的建议，官方教程没有写。实测 CLI 1.8.0 不加它时，会在所有网卡上（`0.0.0.0`）打开一个本地追踪收集端口。

**放行一个网站**

停掉 `agentcore dev`，在 `.box/agent/local/profile.toml` 末尾加两行：

```toml
[egress.github]
destinations = ["api.github.com"]
```

重新启动再试，请求就能到达 GitHub。如果看到 `HTTP Error 403`，而不是 `Tunnel connection failed`，那是 GitHub 对匿名请求的限流（每个 IP 每小时 60 次），不是 Box 拦的。

**部署并验证**

```bash
# 可选：不让 CLI 改动账号级的 CloudWatch Transaction Search 设置
agentcore config transactionSearch false

agentcore build
agentcore deploy
agentcore status

agentcore invoke --runtime agent \
  --payload '{"prompt":"Use fetch_site with the site github and tell me what it returned. Then use fetch_site with the site example and tell me what happened."}'

# 查被拦下的请求。日志入库可能要等一会儿
agentcore logs runtime --since 15m --query '"deny"'
```

预期结果：`github` 返回一句话，`example` 返回 `Tunnel connection failed: 403 Forbidden`。日志里能看到这几个字段：

| 字段 | 值 |
|---|---|
| `strands.box.policy.action` | `net:connect` |
| `strands.box.policy.resource` | `example.com:443` |
| `strands.box.policy.verdict` | `deny` |
| `strands.box.policy.rule` | `<default-deny>` |
| `strands.box.policy.cause` | `no_match` |

**会创建哪些云资源**

都在名为 `AgentCore-<项目名>-<目标名>` 的 CloudFormation 栈里：

- AgentCore Runtime、Memory、出口网关（一个 Bedrock 目标，加上每个放行网站各一个目标）。
- ECR 镜像仓库和加密它的 KMS 密钥、CodeBuild 项目、触发构建的 Lambda 函数。
- IAM 角色和策略、出口网关的日志组和日志投递。

栈外还有 Runtime 和 CodeBuild 各自的日志组。账号和区域第一次使用时，CLI 还会初始化 CDK（bootstrap），并打开 CloudWatch Transaction Search。

**费用**：这些资源都可能收费，包括 Runtime、Memory、网关、CodeBuild、CloudWatch Logs 和模型调用，见 [AgentCore 价格](https://aws.amazon.com/bedrock/agentcore/pricing/)。默认的 `contained` 模式不建 VPC。加 `--containment private-vpc` 会多一个没有外网出口的 VPC，官方给的估算大约是每月 88 美元。

**注意**：出口网关默认保留 90 天日志，里面可能有请求和回复的正文。不需要就在部署前把 `agentcore/agentcore.json` 里该网关的 `enableApplicationLogs` 改成 `false`。

**清理**

先记下 Runtime ID、栈 ID 和 CodeBuild 项目名，栈删掉后就查不到了：

```bash
export AWS_REGION=your-region
STACK=AgentCore-MyBoxProject-default      # 以 agentcore deploy 打印的名字为准
aws cloudformation describe-stacks --stack-name $STACK --query 'Stacks[0].StackId' --output text
aws cloudformation describe-stack-resources --stack-name $STACK \
  --query "StackResources[?ResourceType=='AWS::BedrockAgentCore::Runtime' || ResourceType=='AWS::CodeBuild::Project'].[ResourceType,PhysicalResourceId]" --output text

agentcore remove all --yes
agentcore deploy --yes

# 列出栈保留下来的资源，默认是触发构建的 Lambda 函数的日志组
aws cloudformation list-stack-resources --stack-name <栈 ID> \
  --query "StackResourceSummaries[?ResourceStatus=='DELETE_SKIPPED'].[ResourceType,PhysicalResourceId]" --output text

# 按完整名称删除日志组，不要按前缀批量删
aws logs delete-log-group --log-group-name <上一步列出的日志组>
aws logs delete-log-group --log-group-name /aws/bedrock-agentcore/runtimes/<Runtime ID>-DEFAULT
aws logs delete-log-group --log-group-name /aws/codebuild/<CodeBuild 项目名>
```

- ECR 用的 KMS 密钥会进入“等待删除”状态，30 天后自动删除。
- 实测 CDK 的引导桶里还会留下这次上传的构建文件，官方清理步骤没有提到。
- 用了 `private-vpc` 的话，VPC 等网络资源要另外删，步骤见官方文档。

**核对情况（2026-12-29）**：用 AgentCore CLI 1.8.0 在 us-west-2 实际部署过一遍，`contained` 模式，上面的拦截、放行、日志和清理都走通了。模板把 Box 固定在 0.3.3（`agentcore/agentcore.json` 里的 `box.version`），本机的 `box` 是 0.4.1，没有遇到兼容问题。没有测试 `private-vpc` 模式，也没有测试用 Greenlight 给这个项目写策略。

### 官方文档

- Strands Box：[快速开始](https://github.com/strands-agents/box/blob/main/docs/cli/getting-started.md)、[命令参考](https://github.com/strands-agents/box/blob/main/docs/cli/cli.md)、[限制](https://github.com/strands-agents/box/blob/main/docs/cli/limitations.md)、[MCP 规则写法](https://github.com/strands-agents/box/blob/main/docs/user/mcp-policy.md)
- AWS Greenlight：[安装和准备](https://docs.aws.amazon.com/greenlight/latest/userguide/setting-up.html)、[第一份策略](https://docs.aws.amazon.com/greenlight/latest/userguide/getting-started.html)、[限制](https://docs.aws.amazon.com/greenlight/latest/userguide/limitations.html)、[数据处理](https://docs.aws.amazon.com/greenlight/latest/userguide/data-handling.html)
- AgentCore Runtime：[在 Runtime 上使用 Strands Box](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-box.html)、[AgentCore CLI 入门](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-get-started-cli.html)、[Box 官方的 Runtime 示例](https://github.com/strands-agents/box/blob/main/docs/user/tutorials/agentcore-runtime.md)
