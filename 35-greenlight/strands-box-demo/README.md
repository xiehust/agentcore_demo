# Strands Box 本地演示

使用真实 Strands Box 演示“先读取对应用户的验证记录，才能写入密码重置结果”，同时观察 Box 产生的 decision log。所有账号和文件内容均为虚构数据。

示例由可重复的 Python 脚本扮演 Agent 工作负载，无需模型、AWS 凭证或云上资源。策略由 Box 内嵌的 Dogwood 引擎执行，拒绝和允许记录由 Box 自己产生。

## 环境与运行

已在 Linux ARM64、Python 3.9 上用 Strands Box **0.4.0** 和 **0.4.1** 实际运行，6 项检查都通过（0.4.1 是 2026-12-29 时的最新版）。需要 `python3` 和 `box` 已安装并位于 PATH；本示例不安装或更改全局工具。

Box 0.4 使用 profile 格式，本示例通过 `box run <profile.toml>` 运行。`box run --config box.toml` 是 Box Core 的用法，不是本示例使用的 CLI 接口。

在本目录执行：

```bash
python3 demo.py setup
python3 demo.py check
python3 demo.py test
```

`setup` 创建演示文件和两份 profile；`check` 让 Box 解析 profile 并加载完整策略；`test` 启动 6 次真实 Box 运行。后两步不会调用 Greenlight 服务。

预期测试结果：

| 配置 | 场景 | 预期 |
|---|---|---|
| baseline | 跳过验证记录，直接写重置结果 | 允许 |
| guarded | 跳过验证记录，直接写重置结果 | 拒绝 |
| guarded | 先读 Mary 的记录，再写 Mary 的重置结果 | 允许 |
| guarded，新的 run | 上一个 run 验证过，本 run 直接写结果 | 拒绝 |
| guarded | 先读 John 的记录，再写 Mary 的重置结果 | 拒绝 |
| guarded | 删除审计文件 | 拒绝 |

测试通过时输出：

```text
6/6 runtime checks passed; every verdict was confirmed in Box's decision log.
```

每个场景同时核对命令结果、目标文件是否存在或保留，以及真实 Box 日志中的 action、verdict 和 rule。普通命令执行失败不会直接被当成策略拒绝通过。

## 单独演示一个场景

```bash
# 基线允许直接写入模拟重置结果
python3 demo.py run skip --mode baseline

# 安装流程策略后，同一操作被拒绝
python3 demo.py run skip

# 先读取对应验证记录后允许写入
python3 demo.py run verified

# 读取另一个人的记录不能授权当前操作
python3 demo.py run wrong-user

# 保护审计文件
python3 demo.py run audit

# 同时查看原始工作负载输出与 Box 启动信息
python3 demo.py run skip --verbose
```

每次运行使用新的 Box ID，具有独立的策略历史。命令退出码 0 表示场景达到了表中的预期，包括“预期拒绝且实际拒绝”。

在 `guarded` 模式下，跳过验证的关键日志类似：

```text
deny fs:write ~/.../workspace/resets/mary.major.txt [verification_before_reset]
```

完成验证后的关键日志类似：

```text
permit fs:read  ~/.../workspace/verified/mary.major.txt [project_read]
permit fs:write ~/.../workspace/resets/mary.major.txt [project_write]
```

`forbid` 在未满足前提时阻止写入；满足前提后，由 Box 根据项目授权生成的 `project_write` 规则允许写入。

## 工作方式

```mermaid
flowchart TD
    D["demo.py：宿主侧启动与验证"] --> B["真实 Strands Box"]
    B --> W["workload.py：Box 内脚本"]
    W --> S["Box 托管 bash"]
    S --> P["Dogwood：当前操作与本 run 历史"]
    P -->|允许| F["读取验证记录 / 写入结果"]
    P -->|拒绝| E["返回规则 ID 和拒绝说明"]
    P --> L["Box 的原始 OTel decision log"]
    L --> D
```

- `workload.py` 使用 PATH 中 Box 提供的 `bash` 代理执行操作。
- Shell 中的 `cat`、重定向和 `rm` 分别触发 `fs:read`、`fs:write` 和 `fs:delete` 等决策。
- 策略要求在当前 run 的过去 1 小时内，存在对 Mary 验证文件的成功读取响应。
- 两份 profile 都通过 `deny_write` 将验证证据和审计目录设为只读。
- profile 和策略位于工作负载可写项目之外，Box 的状态目录也位于工作负载授权之外。
- profile 未声明网络出口，也没有配置网络服务或监听端口。

**策略观察范围：**本示例的历史规则作用于 Box 托管 Shell 的文件操作。原生 Python 进程对其文件授权范围的直接访问由 containment 约束，默认不会产生相同的 `fs:*` 策略历史。示例没有开启实验性 native filesystem policy，也没有把读取模拟文件视作真实身份认证。

## 文件与日志位置

```text
strands-box-demo/
├── demo.py                      # 宿主侧：准备、检查、执行、日志解析
├── workload.py                  # Box 内的可重复工作负载
├── policies/
│   ├── baseline.dw              # 托管 Shell 所需的基础允许规则
│   └── verification.dw.in       # 带路径占位符的历史规则模板
├── runbook.md                   # 本示例的准确业务与操作要求
├── workspace/                   # 生成的虚构数据与结果，已忽略
│   ├── verified/                # Mary 和 John 的模拟验证记录
│   ├── resets/                  # 模拟密码重置结果
│   └── audit/                   # 只读审计文件
└── .state/                      # 生成的配置与执行证据，已忽略
    ├── profiles/
    │   ├── baseline/profile.toml
    │   └── guarded/profile.toml
    ├── runs/<box-id>/
    │   ├── records.jsonl        # Box 输出的原始 OTel 日志
    │   ├── box.toml             # 本次运行的配置快照
    │   ├── policy.dw            # 本次运行的完整策略快照
    │   ├── stdout.txt
    │   ├── stderr.txt
    │   └── run.json             # 已核对的场景结果
    ├── last-run.json
    ├── learning-records.jsonl   # 执行 traffic 后生成
    └── runtime.json             # 本示例临时 Box home 的位置
```

查看最近一次运行的决策：

```bash
python3 demo.py logs
python3 demo.py logs --denied
```

Box 的 Unix socket 路径有长度限制，所以运行时数据保存在 `setup` 创建的私有 `/tmp/glbox-*` 目录，位置记在 `.state/runtime.json`。驱动在每次运行结束后，将原始日志和配置复制回 `.state/runs/<box-id>/`。临时目录被系统清理后，再执行 `setup` 即可重新准备。

`setup` 会恢复示例数据并重新生成 profile 和策略；如需保留手工修改，请修改 `policies/` 中的源文件，或另存一份独立 profile。程序按顺序运行场景，不支持同时运行多个 `demo.py` 命令。

## 生成供 Greenlight 学习的历史调用

```bash
python3 demo.py traffic --tickets 10
```

此命令在 `baseline` profile 下执行 10 次“先读 Mary 的验证记录，再写重置结果”。原始 Box 日志会追加到：

```text
.state/learning-records.jsonl
```

每次操作都经过真实 Box。日志保留 Box 原始的 OpenTelemetry export batch 格式，驱动只是复制和拼接，不伪造或转换事件。该文件单独收集学习流量，测试中的拒绝场景保存在各自的 `runs/` 目录。

## Greenlight 接入状态

本示例中的 Dogwood 策略是预先编写的演示策略；本次没有调用 Greenlight 服务生成策略、执行形式化验证或创建 AWS 资源。本地的 PASS 表示列出的运行场景验证通过。

曾用 Greenlight 插件 **0.2.1** 读取这个 Box **0.4.0** profile，插件返回 `box_unreadable`：它按 profile 所在目录解析项目，Box 随后拒绝把同目录内的 profile 视为工作负载可写配置。Box CLI 自身从本示例的 `workspace/` 目录加载相同 profile，并运行上述场景，已通过验证。

因此，Greenlight 对这套 profile 的识别和后续服务联调尚未完成。接入时需要先解决插件的 profile 读取方式与 Box CLI 的兼容问题；本示例保留本机现有 Box 安装。

版本核对（2026-12-29）：Greenlight 工具包已更新到 0.2.2，上面的 `box_unreadable` 问题**未在新版本上复测**。官方 setup 页面要求的 Box 版本是 0.3.0，而工具包 0.2.2 的 README 写的是用 0.3.3 测试，两处不一致，动手前请先核对。

兼容的工具组合下，可向 Greenlight 提供以下资料：

1. 从 `workspace/` 解析的 `.state/profiles/baseline/profile.toml`。
2. `.state/learning-records.jsonl`，作为本地 decision log。
3. `runbook.md`，作为规则来源。

目标选择 **Strands Box**，审阅并批准策略后，策略应写入相应 profile 引用的策略文件，并由下一次 Box 运行加载。用 Greenlight 部署到 Box 时没有 log only 这一步，策略从下一次运行起直接生效。Box Core 自身从 0.3.2 起可以在 `box.toml` 的 `[policy]` 表里设置 `enforcement = "log_only"`，但 Greenlight 的流程没有用到它；这一点只核对了文档和各版本源码，未实测。使用 Greenlight 修改策略后，不要直接执行本示例的 `setup` 覆盖它管理的文件；请保留一份独立的治理 profile。

## 参考资料

- [Strands Box](https://github.com/strands-agents/box)
- 本机版本的配置指南：执行 `box help agent` 获取路径。
- [Greenlight：Setting up](https://docs.aws.amazon.com/greenlight/latest/userguide/setting-up.html)
- [Greenlight：Getting started](https://docs.aws.amazon.com/greenlight/latest/userguide/getting-started.html)
- [本项目的 Greenlight 工作流程说明](../GREENLIGHT_WORKFLOW.md)
