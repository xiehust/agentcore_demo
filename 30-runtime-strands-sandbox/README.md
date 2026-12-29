# 30 · Runtime 上运行 Strands Box

[![讲解视频：把 Agent 关进盒子，在 AgentCore Runtime 上运行 Strands Box](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/runtime-strands-box/20261229/poster.png)](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/runtime-strands-box/20261229/runtime-strands-box.zh-CN.mp4)

**[讲解视频](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/runtime-strands-box/20261229/runtime-strands-box.zh-CN.mp4)（5 分 58 秒，中文配音和字幕，含真实录屏）**（[字幕文件](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/runtime-strands-box/20261229/runtime-strands-box.zh-CN.srt)）：本地和云上各跑一遍，看 Box 怎么拦、怎么放行、怎么查日志，再讲原理和代码。演示从 0:53 开始，原理从 2:55 开始，代码从 4:08 开始，启动命令从 4:44 开始，限制从 5:15 开始。

本 demo 按 AWS 文档 [Get started with Strands Box on AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-box.html) 搭建：一个 Strands agent 跑在 AgentCore Runtime 会话里的 Strands Box 沙箱中，agent 发出的每个网络请求都先由 Box 按策略检查，没有放行的主机一律拒绝。

> Strands Box 目前是 preview，命令和行为在 GA 前可能变化。

## 结论

2026-12-05 在 us-west-2 实测跑通（AgentCore CLI 1.6.0，本机 box 0.4.0，镜像内 box 0.3.3）：

- 本地 `agentcore dev`：未放行时访问 `api.github.com` 返回 `Tunnel connection failed: 403 Forbidden`；在 profile 加一条 `[egress.github]` 后可以访问，`example.com` 仍被拒。
- 部署到 AgentCore Runtime 后行为相同，Runtime 日志里能查到 Box 的 `deny` 决策记录。
- 2026-12-29 用 AgentCore CLI 1.8.0、本机 box 0.4.1（镜像内仍是 0.3.3）复测：本地拦截、放行、`agentcore build` 和调用已部署的 Runtime，结果都一致。
- 两次测试的 AWS 资源都已删除，见[清理](#清理)。

## 目录结构

| 路径 | 说明 |
| --- | --- |
| `BoxSandboxDemo/` | `agentcore create --template agent-python-strands-box-container` 生成的项目，改动见下面两行 |
| `BoxSandboxDemo/app/agent/main.py` | agent 代码。在模板基础上加了文档里的 `fetch_site` 工具 |
| `BoxSandboxDemo/.box/agent/local/profile.toml` | Box profile：packs、策略文件、启动命令、文件权限、允许的出站主机。`bedrock.region` 改成了 `us-west-2`；放行 GitHub 的那两行没有写进去，留到第 3 步加 |
| `BoxSandboxDemo/.box/agent/local/aws-metadata-block.dw` | 模板自带的 Dogwood 策略，禁止访问实例元数据服务 |
| `BoxSandboxDemo/agentcore/agentcore.json` | 项目声明：Runtime（V2、容器）、Memory、Box gateway `agent-box-egress` |
| `BoxSandboxDemo/agentcore/cdk/` | CLI 生成的 CDK 应用，不需要手改 |
| `show_stream.py` | 把 `agentcore invoke` 的 SSE 流拼成可读文本（非文档内容，仅为方便阅读输出） |

仓库里放的是 build 之前的状态。下面这些由 CLI 在运行时生成，已写进 `.gitignore`：`agentcore/.cli/`（部署状态，含账号 ID 和堆栈 ARN）、`agentcore/.env.local`、`.box/agent/aws/`（build 派生的 Runtime 侧 profile）、`agentcore/box-bedrock-policy.json`、`agentcore/box-telemetry-policy-agent.json`、`node_modules/`、`.venv/`。

`agentcore/aws-targets.json` 在仓库里是 `[]`，第一次 deploy 时 CLI 会把当前账号和 region 写成 `default` 目标。build 还会改写 `agentcore.json`、`box-gateway-targets.json` 和 `agentcore/cdk/package*.json`。这几个文件受 git 跟踪，**提交前先看一眼 diff，不要把账号 ID 提交上去**；部署状态只在你部署用的那份目录里，清理也要在那里做。

## 前置条件

| 条件 | 说明 |
| --- | --- |
| AgentCore CLI | `npm install -g @aws/agentcore`，需要 Node.js 20.12+；`agentcore --version` 检查 |
| Strands Box | 见 [Install Box](https://strandsagents.com/docs/user-guide/box/install/)。CLI 构建和部署时用 `box` 读取 profile。Apple silicon Mac 或 Linux ARM64 |
| 容器引擎 | Docker、Podman 或 Finch，只有本地 `agentcore dev` 需要；云端镜像在 AWS CodeBuild 里构建 |
| uv、Python 3.10+ | 模板用 `uv` 管理依赖 |
| AWS 凭证与权限 | 能调用 AgentCore API，并能 assume CDK bootstrap 角色 |
| Region | 必须支持 Runtime 平台 V2，本 demo 用 us-west-2 |

安装 Box（Linux）。安装器默认开启使用遥测，装完用 `box telemetry off` 关闭：

```bash
curl -fsSL https://raw.githubusercontent.com/strands-agents/box/76af03dab327a022700d0b649ce7d935ba8acc12/install.sh | sh
box telemetry off
box --version
```

## 运行步骤

以下命令都在 `BoxSandboxDemo/` 目录里执行。

### 1. 准备项目

本仓库已经提交了生成好的项目，进入目录安装依赖即可：

```bash
cd 30-runtime-strands-sandbox/BoxSandboxDemo
(cd agentcore/cdk && npm install)
(cd app/agent && uv sync)
```

如果想从零生成，等价命令是文档里的：

```bash
agentcore create --name BoxSandboxDemo --template agent-python-strands-box-container
```

模板会创建：一个名为 `agent` 的 Python 容器 Runtime（平台 V2）、一个 AgentCore Memory、一个名为 `agent-box-egress` 的 Box gateway，以及 `.box/agent/local/` 下的 profile 和策略文件。之后在 `app/agent/main.py` 的 `tools.append(add_numbers)` 后面加上 `fetch_site` 工具（代码见本仓库 `main.py`）。

`fetch_site` 只能访问两个固定地址：`github` 对应 `https://api.github.com/zen`，`example` 对应 `https://example.com`。哪一个能通，完全由 Box profile 决定，这样可以直接看到策略的效果。

**region 说明（文档未写明）**：`agentcore create` 从默认 AWS 配置解析出 region 写进 profile 的 `bedrock.region`。本机默认是 us-east-1，所以手动改成了 `us-west-2`，这个值只影响 `agentcore dev` 时调用哪个 region 的 Bedrock；build 和 deploy 会用部署目标的 region。部署 region 用全局参数 `--region` 指定。

### 2. 本地运行，看 Box 拦截请求

终端 1：

```bash
agentcore dev --no-traces
```

`--no-traces` 关掉本地追踪收集。CLI 1.8.0 对容器项目默认会把收集端口开在 `0.0.0.0` 上，同一网络里的其他机器也能连到；本 demo 用不到它。加上之后，对外没有新增监听，Agent 的端口只在 `127.0.0.1:8080`。

CLI 会构建镜像，并在容器里用 `box run` 启动 agent。看到 `Application startup complete` 后，在终端 2 调用：

```bash
agentcore invoke --local --runtime agent \
  --payload '{"prompt":"Use the fetch_site tool with the site github and tell me exactly what it returned."}' \
  | python3 ../show_stream.py
```

实测输出：

```
[tool call] fetch_site
{"site": "github"}The `fetch_site` tool returned this for the `github` site:

FETCH FAILED: URLError: <urlopen error Tunnel connection failed: 403 Forbidden>
```

profile 里没有任何规则放行 `api.github.com`，Box 的出站代理拒绝了 CONNECT 请求，所以 Python 看到的是代理返回的 403。

想看 Box 自己的记录，在 `agentcore dev` 还在运行时查容器里的历史：

```bash
C=$(docker ps -q --filter name=agentcore-dev-agent)
docker exec $C sh -c '/opt/box/box runs history "$(ls ~/.strands/box/r)"'
```

每个请求一行，包括去问模型的请求。被拦的是 `deny  net:connect  api.github.com:443  <default-deny>`。

`agentcore dev` 启动日志里有几行值得看，它们说明了 Box 做了什么：

```
strands-box: warning[B0602]: aws:// for bedrock-runtime.us-west-2.amazonaws.com signs with this machine's AWS identity
strands-box: note[B0201]: [agent] runs /app/.venv/bin/opentelemetry-instrument with no policy decision over these paths:
  read        /app  (read-only)
  exec        /app/.venv
  ...
strands-box: note[B0701]: [ingress] 0.0.0.0:8080 is relayed to the agent's port 8081, at most 8192 callers at once
```

- 模型调用由沙箱外的 Box 用本机 AWS 身份签名，agent 进程本身拿不到凭证。启动前先用 `aws sts get-caller-identity` 确认身份：CLI 解析不到凭证时只提示一句，Box 随后会改用机器自己的角色（例如 EC2 实例角色）去签名。
- agent 只能读 `/app`，只能执行列出的路径，`.venv` 不可写。
- Box 监听 8080（Runtime 的 HTTP 协议端口），转发给沙箱里监听 8081 的 agent。

### 3. 放行一个主机

按 Ctrl+C 停掉 `agentcore dev`，在 `.box/agent/local/profile.toml` 末尾追加：

```toml
[egress.github]
destinations = ["api.github.com"]
```

允许访问哪些主机只在 profile 里声明，其他地方都不用改。重新 `agentcore dev --no-traces`，再调用一次，同时试两个站点：

```bash
agentcore invoke --local --runtime agent \
  --payload '{"prompt":"Use fetch_site with the site github and tell me what it returned. Then use fetch_site with the site example and tell me what happened."}' \
  | python3 ../show_stream.py
```

实测输出（`api.github.com/zen` 每次随机返回一句话）：

```
1. **github**: The call returned the text "Design for failure." ...
2. **example**: The call failed with this error: `FETCH FAILED: URLError: <urlopen error Tunnel connection failed: 403 Forbidden>`.
```

**两种 403 要分清**：`api.github.com` 对未登录的访问按来源 IP 限流，共用出口 IP 的机器可能会拿到 `HTTPError: HTTP Error 403: Forbidden`。这是 GitHub 回的，请求已经放行；Box 拦的那种带 `Tunnel connection failed`。拿不准就用上一步的 `box runs history` 看是 `permit` 还是 `deny`。

需要凭证的主机可以给这条规则加 `secret.ref`：`aws://` 表示用 SigV4 签名的 AWS 服务，`env://` 表示从环境变量取 API key。详见 [Profiles](https://strandsagents.com/docs/user-guide/box/profiles/)。

### 4. 构建并部署

```bash
agentcore build --region us-west-2
agentcore deploy --region us-west-2
```

`agentcore build` 把 profile 里每个放行的主机变成 Box gateway 的一个 target，实测输出：

```
adding gateway target 'egress-github' to 'agent-box-egress' for api.github.com
adding target 'bedrock' to gateway 'agent-box-egress' in agentcore.json, for the boxed agent's model calls
adding 'agentcore/box-bedrock-policy.json' to gateway 'agent-box-egress' additionalPolicies in agentcore.json, so its role can call the Bedrock model
adding agentcore/box-telemetry-policy-agent.json to additionalPolicies of 'agent', so its box can send telemetry to CloudWatch
writing agentcore/box-bedrock-policy.json
writing agentcore/box-telemetry-policy-agent.json
updating CDK dependencies: @aws/agentcore-cdk 1.6.0 -> 1.8.0
synthesizing CloudFormation templates
built project 'BoxSandboxDemo'
```

build 会改写 `agentcore.json`（加 target 和 `additionalPolicies`），并生成上面两个策略文件。仓库里提交的是 build 之前的版本，target 为空，你自己 build 时会重新生成。CLI 比生成项目时的 1.6.0 新时，还会顺带升级 CDK 依赖。要增删主机，改 profile 再 build，不要直接改 gateway。

第一次部署约 6 分钟（CloudFormation 堆栈 13:24 开始，13:30 `CREATE_COMPLETE`），主要时间花在 CodeBuild 构建镜像。

```
created default deployment target: account <ACCOUNT_ID>, region us-west-2 (agentcore/aws-targets.json)
enabling CloudWatch Transaction Search
deploying AgentCore-BoxSandboxDemo-default (usually takes a few minutes)
deployed project 'BoxSandboxDemo' to target 'default'
```

注意：

- 账号和 region 第一次部署时，CLI 会在堆栈之外做两件事：需要时 bootstrap CDK，并开启 CloudWatch Transaction Search。不想开启 Transaction Search，先执行 `agentcore config transactionSearch false`。本次测试账号两者都已开启，没有新增账号级改动。
- `agentcore deploy` 要一直等到堆栈完成。在会被超时打断的后台环境里跑，进程被杀后堆栈仍会继续创建，但 CLI 的部署状态没写完；重跑一次 `agentcore deploy` 即可补齐。

查看部署结果：

```bash
agentcore status --region us-west-2
```

实测输出（节选）：Runtime `agent`、Memory `agentMemory`、gateway `agent-box-egress` 及其两个 target `egress-github` 和 `bedrock`，状态都是 `deployed`。

### 5. 调用云端 agent

```bash
agentcore invoke --region us-west-2 --runtime agent \
  --payload '{"prompt":"Use fetch_site with the site github and tell me what it returned. Then use fetch_site with the site example and tell me what happened."}' \
  | python3 ../show_stream.py
```

实测输出：

```
[tool call] fetch_site
{"site": "github"}
[tool call] fetch_site
{"site": "example"}Here's what each call returned:

1. **github**: The call returned only the text "Speak like a human." ...
2. **example**: The call failed with `FETCH FAILED: URLError: <urlopen error Tunnel connection failed: 403 Forbidden>`. ...
```

这次 GitHub 返回的随机句子恰好像一条指令，模型把它当作可能的提示注入，没有执行。这和 Box 无关，但正好说明：Box 管的是 agent **能访问什么**，不管返回内容是否可信。

### 6. 查看 Box 拦截记录

在 AgentCore Runtime 上，Box 把每个策略决策写进 Runtime 的日志组（log stream `otel-rt-logs`）：

```bash
agentcore logs runtime --region us-west-2 --since 15m --query '"deny"'
```

实测记录（节选并整理格式）：

```json
{
  "scope": {"name": "strands-box.policy"},
  "severityText": "deny",
  "eventName": "strands.box.policy.decision",
  "attributes": {
    "strands.box.policy.principal": "agent:self",
    "strands.box.policy.action": "net:connect",
    "strands.box.policy.resource": "example.com:443",
    "strands.box.policy.verdict": "deny",
    "strands.box.policy.rule": "<default-deny>",
    "strands.box.policy.cause": "no_match",
    "strands.box.policy.reason": "no permit matched"
  }
}
```

`<default-deny>` 加 `no_match` 表示没有任何规则放行这个请求。

## Strands Box 原理

本节依据 [How Box works](https://strandsagents.com/docs/user-guide/box/how-box-works/)、博客 [Strands Box: The Big Picture](https://strandsagents.com/blog/strands-box-the-big-picture/)，以及本次部署中 build 生成的 Runtime 侧 profile。

### 两层控制

Box 用两种方式限制 agent：

1. **操作系统沙箱**：内核级隔离限制 agent 自己的文件访问（例如它读写文件的工具），只能碰 profile 授权的文件和目录。沙箱拒绝时返回 `operation not permitted` 这类错误，这不算策略决策，不会出现在决策记录里。
2. **策略层**：其他所有动作都先按策略检查，包括每条 shell 命令和它碰到的文件、每个网络请求、每次 MCP 工具调用。

博客解释了这样设计的原因。多数沙箱直接在 OS 层做策略，Box 不这样做：它用 OS 沙箱机制保证**策略层是离开沙箱的唯一出口**，再把策略层放在用户态实现。这样策略能理解协议和语言：知道这是一次 `git push`、一次 MCP `tools/call`、一次到 `example.com:443` 的连接，而不只是一个系统调用或一段 TLS 密文。

博客对比了几种隔离层次：

| 隔离层次 | 能看到什么 | 适合的策略 |
| --- | --- | --- |
| MicroVM（Firecracker）设备模拟 | 网卡上的 TLS 密文、磁盘的块读写 | 粗粒度但最可信，例如"所有流量只能去这个网关" |
| 系统调用（容器、seccomp、gVisor） | 打开文件、连接主机 | 文件读写权限；网络上仍多是密文 |
| Box 策略层（用户态） | shell 命令、Python 脚本、MCP 调用、主机名 | 语义策略，例如"测试通过后才允许 git push"、"每小时最多调用某 MCP 服务 60 次" |

### 策略

- 规则用 Dogwood 语言写，每条规则针对 agent 的一个动作：运行命令、命令读写的文件、访问主机、调用 MCP 工具。规则还能看历史，例如统计一小时内的调用次数。
- 默认拒绝：没有规则放行的请求都会被拒绝，本 demo 日志里的 `<default-deny>` 就是这个。
- 策略检查在模型之外执行，agent 读到或决定的任何内容都改变不了结果，agent 也不能修改自己的策略。
- 规则拒绝时，Box 把规则给出的原因返回给 agent，让它停下或询问用户，而不是反复重试。
- 本 demo 里的 `aws-metadata-block.dw` 就是一条 Dogwood 规则，用 `forbid ... action == Box::Action::"net:connect"` 禁止连接 `169.254.169.254` 等元数据地址。

### profile、pack、starter

- **profile**：一个 agent 的完整配置，包括 agent、模型提供方、工具链、可以访问什么、用哪些策略。本 demo 的 profile 是 `.box/agent/local/profile.toml`。
- **pack**：一个程序在沙箱里需要的东西：怎么启动、配置在哪、访问哪些主机。profile 只列 pack 名，例如本 demo 的 `@box/base`、`@box/bedrock`；部署时 build 再加上生成的 `@box/agentcore`。
- **starter**：`box profile create` 生成 profile 时问的那组问题。本 demo 由 AgentCore CLI 直接写 profile，用不到 starter。

### 凭证不进沙箱

需要凭证的主机通过 route 访问，也就是 profile 或 pack 里的 `[egress.<name>]` 表。表里只写主机和凭证来源，不写凭证本身。沙箱内的 agent 只看到占位凭证，请求离开沙箱去往该主机时，Box 才填入真实凭证。

build 生成的 Runtime 侧 profile（`.box/agent/aws/profile.toml`，未入库）里可以直接看到这一点：

```toml
[agent.env]
AWS_ACCESS_KEY_ID = "box-stand-in"
AWS_SECRET_ACCESS_KEY = "box-stand-in"

[egress.bedrock-api-key]
destinations = [ "bedrock-runtime.us-west-2.amazonaws.com" ]
[[egress.bedrock-api-key.backends]]
url = "${{ inputs.gateway.url }}/bedrock"
[egress.bedrock-api-key.backends.auth]
ref = "aws://"

[egress.github]
destinations = [ "api.github.com" ]
[[egress.github.backends]]
url = "${{ inputs.gateway.url }}/egress-github"
```

文件里的注释说明：这两个 AWS key 只是让沙箱里的 boto3 能构造请求，本身不能认证任何东西；Box 用 Runtime 执行角色给每个请求签名。所以即使 agent 被诱导打印环境变量，也拿不到真实凭证。

本地 `agentcore dev` 时占位值不一样：沙箱里的 `AWS_ACCESS_KEY_ID` 是 AWS 文档公开的示例密钥 `AKIAIOSFODNN7EXAMPLE`，同样不能认证任何东西。

### 在 AgentCore Runtime 上的结构

```mermaid
flowchart LR
    caller["调用方<br/>agentcore invoke"] -->|"HTTPS :8080"| box

    subgraph mvm["AgentCore Runtime 会话 (独立 microVM, 平台 V2)"]
        box["box run<br/>Box 策略层 (Dogwood)"]
        subgraph sb["OS 沙箱"]
            agent["Strands agent<br/>uvicorn :8081<br/>只有占位凭证"]
        end
        box -->|"转发 :8081"| agent
        agent -->|"所有出站请求"| box
    end

    box -->|"permit: bedrock / egress-github<br/>用执行角色 SigV4 签名"| gw["AgentCore Gateway<br/>agent-box-egress<br/>(AWS_IAM, 只允许本 Runtime 执行角色)"]
    gw -->|"target: bedrock<br/>用网关自己的角色签名"| bedrock["Amazon Bedrock"]
    gw -->|"target: egress-github"| gh["api.github.com"]
    box -->|"[egress.agentcore] 直连"| mem["AgentCore Memory"]
    box -.->|"deny: example.com<br/>403 Forbidden"| x["被拒绝"]
    box -->|"决策记录"| logs["CloudWatch Logs<br/>otel-rt-logs"]
```

- 外层：AgentCore Runtime 给每个会话一个独立的 microVM，会话之间有硬件虚拟化边界。
- 内层：Box 在 microVM 里再套一层 OS 沙箱和策略层，管 agent 在会话内能做什么。
- 出口：允许的 Bedrock 和第三方主机都经 Box gateway 出去。签名分两段：Box 用 Runtime 执行角色签给 gateway，gateway 再用自己的 IAM 角色去调 Bedrock。gateway 用 `AWS_IAM` 入站认证，资源策略只允许该 Runtime 的执行角色调用。Memory 调用直连 AgentCore 数据面，同样先经过 Box 的策略检查。
- 默认的 `contained` 模式不需要 VPC。创建时加 `--containment private-vpc`，Runtime 还会放进一个没有互联网出口的私有 VPC（文档估计约 USD 88/月，本 demo 未测）。

博客的建议：Box 的可信代码（解释器、协议拦截器）比 microVM 多，bug 可能导致策略被绕过。云上多租户场景建议把 Box 和每会话独立的 microVM 组合使用，最简单的做法就是本 demo 的方式：在 AgentCore Runtime 里跑 Box。细粒度策略交给 Box，工具调用策略交给 AgentCore Policy，会话隔离交给 microVM。

### Box 不做什么

- 不检查 agent 写进项目里的内容。你允许它访问的东西，它都能使用。
- 不判断返回内容是否可信，提示注入要靠 agent 自己的防护（见第 5 步的例子）。
- 挂载的存储（例如 session storage）里，Box 的策略规则不限制 agent 自己的文件访问；要限制得用存储本身的访问控制。详见文档的 [Give the agent access to attached storage](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-box.html#runtime-get-started-box-storage)，本 demo 未测。

## 适用与不适用场景

适用：

- agent 会执行模型生成的代码、shell 命令或调用外部 HTTP/MCP，需要把出站访问限制在明确的主机列表内。
- 不希望 agent 进程接触到 AWS 凭证或第三方 API key。
- 需要审计 agent 被拒绝了什么：每个决策都进 CloudWatch Logs。
- 想要"最多调用 N 次"、"满足条件才允许"这类语义级策略，而不只是 IP/端口级防火墙。

不适用或需谨慎：

- 生产负载：Box 仍是 preview。
- 需要访问大量或动态变化的主机：每个主机都要在 profile 里声明，并对应 gateway 的一个 target。
- 只需要网络隔离、不需要语义策略：Runtime 的 VPC 模式加安全组可能更简单。
- 本机是 x86_64 Mac 或非 ARM64 Linux：AWS 文档要求 Apple silicon Mac 或 Linux ARM64（Box 本身支持 Linux x86_64，但本 demo 镜像是 ARM64）。
- 依赖挂载存储的场景：Box 不限制 agent 在挂载存储里的文件访问。

## 清理

以下步骤会永久删除本项目的资源。`<region>` 换成部署的 region。

1. 删除前先记下三个 ID，堆栈删除后输出就没了：

```bash
aws cloudformation describe-stacks --region <region> --stack-name AgentCore-BoxSandboxDemo-default \
  --query 'Stacks[0].StackId' --output text
aws cloudformation describe-stacks --region <region> --stack-name AgentCore-BoxSandboxDemo-default \
  --query "Stacks[0].Outputs[?ExportName=='AgentCore-BoxSandboxDemo-default-agent-RuntimeId'].OutputValue" --output text
aws cloudformation describe-stack-resources --region <region> --stack-name AgentCore-BoxSandboxDemo-default \
  --query "StackResources[?ResourceType=='AWS::CodeBuild::Project'].PhysicalResourceId" --output text
```

2. 从项目声明里移除所有资源，再部署一次删除堆栈：

```bash
agentcore remove all --yes
agentcore deploy --yes --region <region>
```

注意 `agentcore remove all` 会清空 `agentcore/agentcore.json` 里的资源声明。如果之后还要再部署，用 `git checkout -- agentcore/` 恢复。

3. 删除 CloudFormation 保留的资源（用堆栈 ID，不要用堆栈名）：

```bash
aws cloudformation list-stack-resources --region <region> --stack-name <stack-id> \
  --query "StackResourceSummaries[?ResourceStatus=='DELETE_SKIPPED'].[ResourceType,PhysicalResourceId]" --output text
aws logs delete-log-group --region <region> --log-group-name <上一步列出的 Lambda 日志组>
```

4. 删除堆栈之外的两个日志组（用完整名称，不要按前缀删）：

```bash
aws logs delete-log-group --region <region> --log-group-name /aws/bedrock-agentcore/runtimes/<runtime-id>-DEFAULT
aws logs delete-log-group --region <region> --log-group-name /aws/codebuild/<codebuild-project-name>
```

5. 可选：删除 CDK 引导桶里的构建文件（官方清理步骤没有提到）。CLI 把源码压缩包和堆栈模板传到引导桶的 `strands-box/` 前缀下，删堆栈不会删它们。这个桶是整个账号共用的，先确认文件属于本项目、没有别的堆栈在引用，再按完整的 key 删除：

```bash
aws s3api list-objects-v2 --bucket cdk-hnb659fds-assets-<account-id>-<region> --prefix strands-box/ \
  --query 'Contents[].[LastModified,Key]' --output text
```

桶默认开了版本控制，只删对象会留下旧版本，30 天后由生命周期规则清掉；想立即删除，用 `aws s3api delete-object` 带上 `--version-id`。

Amazon ECR 仓库的 AWS KMS key 会进入 Pending deletion 状态，30 天后自动删除。

实测的清理结果（2026-12-29，删堆栈约 6 分钟）：堆栈 `DELETE_COMPLETE`；`DELETE_SKIPPED` 只有一个 Lambda 日志组，已和 Runtime、CodeBuild 两个日志组以及引导桶里的 3 个构建文件一起删除；复查 Runtime、Gateway、Memory、ECR 仓库、CodeBuild 项目、IAM 角色和日志组均无残留，只剩等待自动删除的 KMS key。账号级的 CDK bootstrap 和 Transaction Search 不属于本项目，没有动。

## 文档没写清的地方

- **部署 region**：文档没说怎么选。实测 CLI 第一次 deploy 按当前凭证和 region 创建 `default` 目标，用全局参数 `--region` 可以指定；profile 里的 `bedrock.region` 只影响本地 dev。
- **box 版本**：本机安装的是 box 0.4.0（复测时 0.4.1），`agentcore.json` 里固定的镜像内版本是 0.3.3，两者不一致也能正常 build 和运行。文档没说明版本兼容范围。
- **`agentcore dev` 的凭证**：本地运行时 Box 用本机 AWS 身份给 Bedrock 调用签名（启动日志 `B0602` 警告），所以本机要有能调用 Bedrock 的凭证。
- **默认模型**：模板默认 `global.anthropic.claude-sonnet-5-5`，账号需要有该推理配置文件的访问权限。

## 未实测

- `--containment private-vpc` 模式。
- 挂载存储（`filesystemConfigurations`、`receive_mounts`）。
- 带 `secret.ref` 的需要凭证的主机。
- Podman、Finch 容器引擎，以及 macOS。
