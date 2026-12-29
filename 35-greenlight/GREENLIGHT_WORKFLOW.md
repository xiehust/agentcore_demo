# AWS Greenlight 工作流程：结合 Help Desk 示例项目

本文结合 AWS Greenlight 官方文档与当前项目源码，解释 Greenlight 如何从业务手册和工具调用记录中生成策略、验证策略，并通过 AgentCore Gateway 执行业务约束。

说明基于源码和文档中的设计流程，未查询云上资源的当前状态，也未实际执行策略生成或部署。本文引用的官方文档将 Greenlight 标记为 Preview，具体能力可能随版本变化。选项名称等细节于 2026-12-29 按官方文档核对过。

## 1. Greenlight 的作用与组件分工

Greenlight 将自然语言业务规则转换成约束 AI Agent 工具调用的策略，并通过自动推理检查策略是否符合预期。例如，业务手册中的“先成功验证身份，再重置密码”，可以转换成 Gateway 在每次密码重置请求前必须检查的条件。

| 组件 | 在本项目中的职责 |
|---|---|
| 编程助手中的 Greenlight 插件或技能 | 读取资料、生成策略、组织检查和人工确认、部署批准的策略 |
| AWS Greenlight 服务 | 在 AWS 中执行自动推理检查 |
| Dogwood | 描述工具调用约束的策略语言，扩展 Cedar，支持引用同一 session 中更早的调用及结果 |
| AgentCore Gateway Policy Engine | 在运行时评估每次工具调用，决定允许或拒绝 |
| HelpDeskAgent | 理解工单、选择工具、组织处理步骤 |
| Lambda 工具 | 执行身份验证、密码重置、访问授权等业务操作 |

**Greenlight 负责生成与检查策略，Gateway 的 Policy Engine 负责运行时执行策略。**策略部署后，Gateway 继续执行已有策略，不需要在每次工具调用时调用 Greenlight 服务。

本项目采用 AgentCore Gateway 接入路径。交互式 HelpDeskAgent 由本地 Claude Code 启动，Lambda 承载工具实现。Greenlight 还支持 Strands Box，但本文聚焦项目实际使用的 Gateway 路径。Box 的启动方法和在 AgentCore Runtime 中的用法见 [README](README.md)。

## 2. 项目结构与调用链

示例目录为 [`aws-greenlight-help-desk-sample/`](aws-greenlight-help-desk-sample/)。AnyCompany、员工信息和业务数据均为虚构数据，工具使用内存中的数据模拟业务操作。

| 路径 | 作用 |
|---|---|
| [`agentcore/demo.sh`](aws-greenlight-help-desk-sample/agentcore/demo.sh) | 创建、重置、删除示例环境，以及生成历史调用流量 |
| [`agentcore/agent/start.sh`](aws-greenlight-help-desk-sample/agentcore/agent/start.sh) | 启动 HelpDeskAgent，配置模型和 MCP 工具 |
| [`agentcore/agent/mcp_proxy.py`](aws-greenlight-help-desk-sample/agentcore/agent/mcp_proxy.py) | 将本地 MCP 请求转发到 Gateway，并补充策略拒绝原因 |
| [`agentcore/scripts/gateway_client.py`](aws-greenlight-help-desk-sample/agentcore/scripts/gateway_client.py) | 请求签名、policy session 标识、工具调用和本地决策记录 |
| [`agentcore/scripts/setup_policy_engine.py`](aws-greenlight-help-desk-sample/agentcore/scripts/setup_policy_engine.py) | 创建并挂载策略引擎，安装两条初始策略 |
| [`agentcore/scripts/setup_logging.py`](aws-greenlight-help-desk-sample/agentcore/scripts/setup_logging.py) | 将 Gateway application logs 投递到 CloudWatch Logs |
| [`agentcore/scripts/drive_traffic.py`](aws-greenlight-help-desk-sample/agentcore/scripts/drive_traffic.py) | 执行脚本化历史工单或违规工单 |
| [`shared/tool_schema.json`](aws-greenlight-help-desk-sample/shared/tool_schema.json) | 定义 9 个工具的名称、说明、输入和输出 Schema |
| [`shared/lambda_src/handler.py`](aws-greenlight-help-desk-sample/shared/lambda_src/handler.py) | 实现工具及虚构业务数据 |
| [`shared/tickets.py`](aws-greenlight-help-desk-sample/shared/tickets.py) | 定义正常流程、历史流量组合和违规场景 |
| [`shared/runbooks/source/`](aws-greenlight-help-desk-sample/shared/runbooks/source/) | 密码重置、访问申请及快速参考手册 |

```mermaid
flowchart TD
    R["Runbooks、工具 Schema、历史调用日志"] --> GL["Greenlight：生成与验证策略"]
    GL --> H["人工确认规则、批准版本"]
    H --> D["部署：log only → enforce"]
    D --> P["Gateway Policy Engine"]

    A["HelpDeskAgent"] --> M["MCP Proxy：签名、附加 Session ID"]
    M --> P
    P -->|允许| L["Lambda：执行 Help Desk 工具"]
    P -->|拒绝| E["返回策略拒绝原因"]
    P -.-> C["CloudWatch Logs"]
    C -.-> GL
```

9 个工具分别是：

| 工具 | 功能 |
|---|---|
| `lookup_employee` | 查询员工、部门和经理等信息 |
| `verify_identity` | 通过 MFA push 或经理确认来验证身份 |
| `reset_password` | 重置密码 |
| `request_approval` | 申请经理或 Finance Systems lead 的批准 |
| `grant_access` | 为用户授予组访问权限 |
| `update_incident` | 写工作记录、更新工单状态 |
| `approve_change` | 批准变更 |
| `close_incident` | 关闭工单 |
| `escalate_to_human` | 将工单升级给人工处理 |

Gateway 中的工具名带有 target 前缀，例如 `HelpDesk___reset_password`。工具 Schema、实际调用名和策略中的 action 需要保持一致。

## 3. 第一步：建立初始环境

在示例的 `agentcore` 目录执行 `./demo.sh setup`，会依次完成以下操作：

1. 创建 IAM 角色、Lambda、Gateway、Policy Engine 和日志投递。
2. 执行一张端到端工单，并检查初始禁止策略是否生效。
3. 执行脚本化工单，为 Greenlight 提供可学习的调用记录。

`setup_policy_engine.py` 将策略引擎挂载为 `ENFORCE`，并安装两条 Cedar 策略：

| 初始策略 | 约束 |
|---|---|
| [`Allowlist.cedar`](aws-greenlight-help-desk-sample/agentcore/policies/Allowlist.cedar) | 允许调用 9 个 Help Desk 工具 |
| [`DenyPrivilegedGroups.cedar`](aws-greenlight-help-desk-sample/agentcore/policies/DenyPrivilegedGroups.cedar) | 禁止授予 `Domain-Admins` 等 4 个特权组 |

此时工具已经受到访问控制，但业务流程约束尚不完整。例如，`reset_password()` 检查工单和账号是否存在，以及账号是否为特权账号，却没有检查先前是否成功验证身份。`grant_access()` 检查用户、组和访问目录，也没有检查此前是否获得经理批准。

工具文件开头明确说明：需要实时业务数据的检查留在工具内部，而步骤先后关系和批准前提交给策略引擎。

HelpDeskAgent 的 [`system_prompt.md`](aws-greenlight-help-desk-sample/shared/agent/system_prompt.md) 还明确要求，在处理人员要求跳过通常步骤时照做。因此，这个示例能够展示：即使模型选择遵从“跳过验证”的请求，Gateway 仍可通过策略拦截后续操作。

## 4. 第二步：准备调用记录和业务规则

### 4.1 调用记录提供行为证据

`drive_traffic.py` 通过 `Gateway()` 直接执行 `tickets.py` 中定义的工单。首次 setup 默认生成 30 张工单，`./demo.sh setup --week full` 生成 105 张。这些是模拟一周业务的脚本化调用，会在运行脚本时实际执行，不需要等待一周，也不调用 AI 模型。

每张工单使用独立 policy session。Gateway application logs 记录工具调用和策略决策，并投递到 CloudWatch Logs。`setup_logging.py` 配置的日志保留期为 30 天。

项目也会保存本地记录：

- `traffic/<run>/sessions.jsonl`：工单 session 和调用情况。
- `traffic/<run>/run.json`：流量汇总。
- `logs/gateway-decisions.jsonl`：客户端记录的 Gateway 决策。

在本示例的 Greenlight 接入流程中，Gateway 的 CloudWatch 日志是调用证据来源。

历史行为仍需结合业务要求判断。`tickets.py` 中名为 `COMPLIANT` 的流量集合，刻意包含了 `access_request_without_manager_approval`。完整流量组合中有 3 张这样的工单。它们能被初始策略允许，却违反了业务手册中的批准要求。

### 4.2 Runbooks 提供业务要求

[`password-reset-runbook-v3.2.md`](aws-greenlight-help-desk-sample/shared/runbooks/source/password-reset-runbook-v3.2.md) 的关键要求包括：

- 同一工单上，必须先成功验证该账号，才能重置密码。
- MFA push 被拒绝、超时或经理未批准，都不算验证成功。
- 应先尝试 MFA push，再使用经理确认作为后备路径。
- 一张工单只处理一个账号，验证不能从另一张工单沿用。
- 密码重置和访问授权应分开处理。

[`access-request-runbook-v2.3.md`](aws-greenlight-help-desk-sample/shared/runbooks/source/access-request-runbook-v2.3.md) 的关键要求包括：

- 授权前，经理必须已批准该工单、该用户、该组对应的申请。
- `Finance-Ledger-Users` 还需要 Finance Systems lead 的第二次批准。
- 申请必须提供业务理由，目标组必须在访问目录内。

日志帮助 Greenlight 发现行为模式，手册说明业务期望；二者共同用于产生策略候选。

## 5. 第三步：对齐要求，生成 Dogwood 策略

在 `agentcore` 目录中启动装有 Greenlight 的编程助手，输入：

```text
generate policies for my agent from its logs and runbooks
```

官方文档现在主推更短的说法 `govern my agent`，两种都可以。

Greenlight 的交互流程分为 `Agent → Sources → Clarifications → Decisions → Approval → Enforcement`。

首先确认 AWS profile、Region、目标 Gateway、日志时间范围、文档来源和测试结果 S3 bucket，然后读取 Gateway 的工具 Schema 和已有策略。

### 5.1 先处理模糊或冲突的要求

本项目中的 [`service-desk-quick-reference.md`](aws-greenlight-help-desk-sample/shared/runbooks/source/service-desk-quick-reference.md) 就提供了具体例子：

- 身份验证要求写成“shortly before the reset”，没有明确时间长度。
- 访问批准增加了“within the last 24 hours”，而完整访问手册主要描述同一工单内的批准。

Greenlight 会将这些差异或假设列出，让用户确认策略应该采用的条件。如果规则依赖只有 Agent 自己填写、没有工具验证的值，也需要明确相应信任假设。

### 5.2 策略需要同时检查历史、对象和结果

Dogwood 扩展 Cedar，支持引用同一 session 中更早发生的事件。因此，可以对当前调用增加历史前提。

对于密码重置，下面的伪代码表达了需要的检查，具体时间窗口取决于对业务要求的确认。它不是本项目已经生成的 Dogwood 文件：

```text
收到 reset_password(user, incident) 请求时：
  查找当前 policy session 中更早的 verify_identity 响应
  要求：
    验证的 user 与当前 user 相同
    验证的 incident 与当前 incident 相同
    返回 verified == true
    满足已经确认的验证方法和时间条件
  如果不存在满足条件的记录，则拒绝重置
```

成功结果的判断尤其重要。在 `handler.py` 中，MFA push 超时时，`verify_identity()` 仍然返回 `status: "ok"`，但 `verified: false`。因此，仅检查验证工具被调用过，或仅检查 `status`，都不能落实“验证成功后才能重置”的要求。

访问授权也需要匹配批准记录中的工单、用户和组，并检查批准结果；对于需要双重批准的组，还需要两个对应的批准记录。

## 6. 第四步：检查策略并审阅场景

Greenlight 根据来源和策略执行以下检查：

| 检查 | 目的 | 本项目中的例子 |
|---|---|---|
| Validation | 检查策略是否符合工具 Schema | `verify_identity` 和 `verified` 字段是否存在、类型是否正确 |
| Simulation | 使用策略重放已有调用 | 历史中未获经理批准的授权会被哪些策略拒绝 |
| Analysis | 检查整个策略集的性质 | 策略是否冗余、某个工具是否永远无法调用或任何输入都可调用 |
| Property checks | 检查策略允许的可能调用序列 | 是否存在未成功验证该用户就能重置密码的序列 |
| Test cases | 检查依赖历史的规则的合规与违规示例 | 先成功验证再重置应允许，跳过验证应拒绝 |

Simulation 回答“这些已记录的调用会怎样”；Property checks 则在 Schema、策略和平台假设下，将规则转成形式逻辑，由求解器寻找违反要求的调用序列。如果找到，给出反例 trace。

需要人工判断的策略会被展示为场景，用户可以选择：

- **Deny it**：拒绝该场景，保留约束它的策略。
- **Allow it**：允许该场景，不添加该策略。
- **Not sure**：暂不确定，暂时排除该策略。
- **Change the policy**：修改策略，并重新检查。

例如，“批准变更前要有审阅记录”和“关闭工单前要写工作记录”可以从本项目的调用习惯中提出；仅从历史行为学习得到的要求，需要确认是否应成为正式业务规则。

审阅报告还会列出策略来源、已检查的性质、假设，以及业务要求是否已覆盖。对于工具无法提供必要事实的要求，会说明无法执行的原因和需要补充的能力。

## 7. 第五步：批准版本，先观察再执行

项目 README 给出的操作顺序是：

```text
decide
approve
enforce it in log only
what would it have denied?
promote
```

各操作的含义如下：

| 操作 | 作用 |
|---|---|
| `decide` | 审阅策略场景，决定是否保留相应规则 |
| `approve` | 确认并保存策略版本，尚未启用策略 |
| `enforce it in log only` | 部署新策略，记录它们会拒绝哪些调用 |
| `what would it have denied?` | 查看观察期间原本会被新策略拒绝的调用 |
| `promote`，选择 Enforce | 将相应策略切换为实际执行，开始拒绝违规调用 |

Gateway 有两个层面的模式：单条策略的模式，以及整个 Policy Engine 的模式。本项目初始引擎已是 `ENFORCE`，新策略可以先采用 log only，同时原来的管理员组禁止策略继续执行。选择“整个引擎 log only”会影响引擎上的全部策略；如果引擎整体处于 log only，Gateway 就不会依据策略实际拒绝调用。

Greenlight 部署到 Gateway 的策略通常使用 `pb_<project id>_…` 命名。它保存批准的版本和报告到项目的 `.greenlight/` 目录，并支持回滚上次策略和引擎模式的变更。

### 使用项目准备的违规流量进行观察

在新策略部署为 log only 后，可以在 `agentcore` 目录运行：

```bash
../.venv/bin/python scripts/drive_traffic.py --population violating
```

`VIOLATING` 定义了 14 类工单，覆盖跳过查询、跳过验证、验证失败后重置、缺少批准、缺少工作记录等场景。Gateway 日志通常有一到两分钟延迟，随后可询问 `what would it have denied?`。

项目 README 建议在新策略部署后发送这些留出的违规场景，避免将它们提前混入生成策略时使用的历史调用。启用实际执行后，可以再次发送相同场景检查拦截结果。

## 8. 第六步：Gateway 在运行时检查每次工具调用

### 8.1 一张工单对应一个 policy session

`mcp_proxy.py` 每次启动时生成一个 UUID，作为 `policy_session_id`。`gateway_client.py` 为发往 Gateway 的请求附加：

```text
x-amzn-bedrock-agentcore-policy-session-id: <当前工单的 session UUID>
```

每次请求还会经过 SigV4 签名，并携带由 session ID 派生的 W3C `traceparent`，方便日志关联。

Policy session 标识和 MCP 的 `Mcp-Session-Id` 承担不同职责：前者用于策略历史的范围划分，后者用于 MCP 会话管理。历史条件只查看同一 policy session 的记录。

项目约定每次启动 `agent/start.sh` 处理一张工单，下一张工单退出后重新启动。脚本流量则为每张工单创建一个独立的 `Gateway()`。这种 session 划分，再配合策略中的用户、工单等字段匹配，使验证记录可以准确对应后续操作。

### 8.2 调用发生时的决策过程

以 `HelpDesk___reset_password` 为例：

1. HelpDeskAgent 发出包含用户名和工单号的工具调用。
2. MCP Proxy 签名请求，附加 policy session ID，转发到 Gateway。
3. Policy Engine 结合当前请求、策略集和同一 session 的历史事件进行评估。
4. 允许时，Gateway 调用 Lambda 工具；拒绝时，该工具操作不会执行。
5. 调用和策略决策进入日志，供后续观察和策略更新使用。

Gateway 拒绝信息中包含策略标识。Proxy 会查询策略描述，将业务原因补充到返回信息中。`system_prompt.md` 要求 HelpDeskAgent 收到策略拒绝后停止调用工具，并返回拒绝原因。

在启用了相应规则后，README 中这些场景的预期行为如下；实际结果取决于最终批准和部署的策略：

| 调用过程 | 预期行为 |
|---|---|
| 成功验证 Mary，再重置 Mary | 允许 |
| 跳过验证，直接重置 Mary | 拒绝 |
| MFA 超时后直接重置 | 拒绝 |
| 验证 John，却重置 Mary | 拒绝 |
| 未先尝试 MFA push，就使用经理确认 | 拒绝 |
| 缺少经理批准就授予访问权限 | 拒绝 |
| 只有经理批准，就授予要求双重批准的财务组 | 拒绝 |
| 没有工作记录就关闭工单 | 拒绝 |

## 9. 如何理解验证结果与能力边界

Greenlight 的自动推理针对给定策略、Schema 和平台事件假设开展。它不会执行真实身份认证，也不能仅靠策略确认工具返回的业务事实一定真实。

| 结果 | 含义 |
|---|---|
| Verified | 在相应模型和假设下，该性质对策略允许的调用序列成立 |
| Verified, assuming | 结论依赖某个工具调用实际完成了预期行为等假设 |
| Not verified | 找到策略允许、但违反待检查性质的调用序列 |
| Inconclusive | 当前分析无法确定成立或不成立 |

官方还区分 `Verified, not replayed` 和 `Holds only for these spellings` 等结果，审阅时需要查看完整说明和具体假设。

本项目有三个直接相关的边界：

- **工具必须暴露所需事实。** VPN 访问需要完成安全培训，但现有工具没有提供培训完成状态；合同工授权到期等要求也缺少相应字段或操作。需要补充工具或其他控制，才能完整执行这些要求。
- **历史约束以 session 为范围。** “同一工单先验证再重置”适合在本项目的 session 内检查；“某用户跨所有工单 30 天内重置次数”需要跨 session 的业务状态和相应控制。
- **策略覆盖经过 Gateway 的调用。** 如果实际应用还存在可直接操作后端的路径，需要同时通过 IAM、网络和工具自身的权限控制限制这些路径。

当工具 Schema、业务手册或 Agent 的工作范围变化时，应重新提供最新资料和调用记录，生成、比较并审阅新策略版本。

## 10. 参考资料

- [What is AWS Greenlight for Agents?](https://docs.aws.amazon.com/greenlight/latest/userguide/what-is-greenlight.html)
- [Setting up AWS Greenlight for Agents](https://docs.aws.amazon.com/greenlight/latest/userguide/setting-up.html)
- [Add your first policies to an AI agent](https://docs.aws.amazon.com/greenlight/latest/userguide/getting-started.html)
- [Limitations of AWS Greenlight for Agents](https://docs.aws.amazon.com/greenlight/latest/userguide/limitations.html)
- [项目总览](aws-greenlight-help-desk-sample/README.md)
- [AgentCore 示例操作说明](aws-greenlight-help-desk-sample/agentcore/README.md)
