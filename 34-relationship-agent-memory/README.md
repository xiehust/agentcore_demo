# 34 · 人物关系型 Agent Memory：AgentCore + Neptune Analytics + OpenSearch

[![讲解视频封面：Agent 怎么记住一个人](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/relationship-agent-memory/20261229-v2/poster.png)](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/relationship-agent-memory/20261229-v2/relationship-agent-memory.zh-CN.mp4)

**[观看讲解视频](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/relationship-agent-memory/20261229-v2/relationship-agent-memory.zh-CN.mp4)（4 分 26 秒，中文配音和字幕，含真实录屏）**（[字幕文件](https://d3fbtvyrf8heia.cloudfront.net/media/agentcore_demo/relationship-agent-memory/20261229-v2/relationship-agent-memory.zh-CN.srt)）：怎么认人、关系变了怎么记、怎么提问、怎么忘掉一个人。启动步骤从 3:52 开始。费用和限制见下文"成本""已知限制"。

本 demo 实现《以人物关系为核心的 Agent Memory 方案调研》（2026-12）第六节"AWS 参考架构"：用户在 App 里聊起身边的人，系统异步抽取人物、关系和事件，写进带双时间轴的关系图；提问时按时间有效性、亲密度和相关度给出答案；用户要求"忘掉某人"时，级联删除图、索引和 AgentCore Memory 里的相关数据，并留下审计记录。

讲解用 deck：[deck/index.html](deck/index.html)（离线 HTML，← → 翻页，N 看备注，F 全屏）。
架构设计文档：[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)（整体架构图、数据模型、写入/读取/删除流程）。

对应报告第七节 PoC 步骤的第 2 步（搭原型）和第 4 步（实体解析、级联删除）。第 1 步的 ontology 用的是本 demo 自定的一版（`src/relmem/ontology.py`），第 3 步的方案对比不在本 demo 范围内。

## 结论

2026-12-09 在 us-west-2 部署并跑通（默认 AWS profile，AWS CLI 2.43.2）。对话全部是合成数据，结果原样存在 `results/`。

| 完成标准 | 实测结果 | 证据 |
| --- | --- | --- |
| 1. 同一人多种称呼合并，关系随时间变化，旧边置失效 | "公司的小王"被合并进王磊；"王建国（老王）"是另一个人，"小王"这个别名同时指向两人。王磊的"同事"边 `2025-03-10 ~ 2026-03-13`，由"前同事"边（`2026-03-13 ~`）置失效；李娜的"恋人"边 `2025-07-20 ~ 2026-05-01` 由"前任"边置失效 | `results/02_graph_alice.json` |
| 2. 读取返回按时间有效的答案和亲密度排序 | "我现在和王磊是什么关系"答"前同事"，并说明 2026-03-13 的变化；"2025 年底我和李娜是什么关系"答"恋人"；"这周末聚会该叫谁"排序为张伟 0.80 > 王磊 0.68 > 王建国 0.38 > 我妈 0.32 > 李娜 0.03（前任被降权） | `results/03_ask_*.json` |
| 3. 按 personId 级联删除后各处查不到，审计记录存在 | 删除李娜前：Neptune 6 个节点、2 条关系边，OpenSearch 7 篇文档，AgentCore 4 条记录、2 个原始 event，Valkey 5 个 key。删除后这些计数全部为 0；再问"我和李娜是什么关系"回答"没有相关记忆"。DynamoDB 审计记录 `SUCCEEDED`，只存 ID 和计数，不存姓名 | `results/04_before_delete_lina.json`、`04_after_delete_lina.json`、`04_audit_lina.json` |
| 4. 中文 README | 本文 | |

写入链路 12 条消息全部成功，Express workflow 每条耗时 3.7 ~ 11.7 s（平均 6.3 s），共 19 次 LLM 调用（每条 1 次抽取，有候选时再加 1 次实体解析），输入 34,634 token、输出 6,486 token（`results/01_write_*`）。读取一次 5 ~ 9 s，其中召回、图扩展和重排约 1 ~ 4 s，其余是生成答案的时间。

2026-12-29 录完视频后，这次部署已用 `./cleanup.sh` 删除（见"清理"），现在没有可以直接调用的环境，要用需重新部署。部署后空闲时约 **$0.34/小时**，图会话运行时约 **$0.59/小时**（见"成本"）。不部署也能看：portal 的"示例回放"直接读 `results/`。

## 架构

```mermaid
flowchart LR
  subgraph Client["App / invoke.sh"]
    U["Cognito 用户<br/>ID token: custom:tenant"]
  end
  subgraph VPC["VPC 10.34.0.0/16（私有子网，NAT 出网）"]
    RT["AgentCore Runtime<br/>VPC 模式 + JWT 入站鉴权"]
    L["Lambda relmem-demo-worker"]
    NA[("Neptune Analytics<br/>Graph Session 4 s-NCU<br/>图 + 1024 维向量")]
    OS[("OpenSearch Serverless<br/>SEARCH 集合, BM25")]
    VK[("ElastiCache Serverless<br/>Valkey, IAM 鉴权")]
  end
  MEM[("AgentCore Memory<br/>短期 event +<br/>/tenant/t/actor/u/person/p/ 记录")]
  Q[["SQS FIFO<br/>按用户分组"]]
  P{{"EventBridge Pipes"}}
  W["Step Functions Express<br/>Load→Extract→Resolve→WriteGraph→Index"]
  D["Step Functions Standard<br/>级联删除"]
  S{{"EventBridge Scheduler<br/>每 6 小时"}}
  BR["Bedrock<br/>Claude Sonnet/Haiku 5.5<br/>Titan Embeddings v2"]
  A[("DynamoDB 审计表")]

  U -- "chat / ask / forget" --> RT
  RT -- "CreateEvent" --> MEM
  RT -- "事件指针" --> Q --> P --> W --> L
  RT -- "ask: 召回/遍历/缓存" --> NA & OS & VK
  RT -- "forget" --> D --> L
  S -- "PageRank / Louvain mutate" --> L
  L --> NA & OS & VK & MEM & BR
  RT --> BR
  L --> A
```

### 写入链路（异步）

| 步骤（报告原文） | 实现 |
| --- | --- |
| 1 会话写入：App → AgentCore Runtime，写短期记忆，同时投 SQS | `agent.py` 的 `chat`：`CreateEvent` 写 AgentCore Memory（actorId = `<tenant>_<user>`），再把 event 指针（不含正文）发到 SQS FIFO，`MessageGroupId` 为用户，保证同一用户的消息按顺序处理 |
| 2 抽取：Bedrock LLM 输出结构化 JSON | EventBridge Pipes 以 `REQUEST_RESPONSE` 同步启动 Express workflow。`Load` 按指针从 AgentCore Memory 读回原文并建 Episode 节点；`Extract` 用 Claude Sonnet 5.5 的 tool use 输出 persons / relations / events（`pipeline_write.py`） |
| 3 实体解析：别名 + 向量召回候选，LLM 判同一人 | `Resolve`：别名表精确匹配 + Neptune 向量 topK（库内按 label、tenant、user 预过滤），候选画像交给 LLM 判 same / new / uncertain；uncertain 建新人物并加 `POSSIBLY_SAME` 边。后续消息证实两个候选是同一人时，LLM 给出 `merges`，`merge_persons` 搬迁别名、边、提及后删除重复节点，并写 MergeLog |
| 4 时序图更新：边带有效区间和来源 episode，冲突旧边置失效 | `WriteGraph`：RELATION 边带 `valid_from/valid_to`（事实时间）、`recorded_at/invalidated_at`（系统时间）、`source_episode`、`asserted_by`、`confidence`。同一互斥组（工作/恋爱/友谊）内出现变化，旧边 `valid_to` 置为新边的 `valid_from`，`invalidated_by` 指向新边；更早的事实晚到时，新边直接以关闭状态写入 |
| 5 索引与算法：向量/全文索引；定期 PageRank、社区发现写回 | `Index`：Person/Event/Episode 节点写向量，OpenSearch 写 person/fact/event/episode 文档，按人物重写 AgentCore Memory 记录，重算亲密度，清 Valkey 缓存。Scheduler 每 6 小时调 `pageRank.mutate`（按亲密度加权）和 `louvain.mutate` |

### 读取链路

| 步骤（报告原文） | 实现（`pipeline_read.py`，运行在 Runtime 内） |
| --- | --- |
| 1 识别人物和时间 | Claude Haiku 5.5 抽出提到的称呼、问的时间点 `as_of`、意图；称呼先查别名表，查不到再做向量匹配（距离阈值 1.1，见下） |
| 2 向量 + BM25 混合召回 | Neptune 向量 topK（Event、Episode）与 OpenSearch BM25（fact、event、episode，强制 tenant/user filter）用 RRF 融合 |
| 3 1-2 跳 openCypher 遍历 | 1 跳：用户到所有联系人的 RELATION；2 跳：命中人物与其他人的关系（例如张伟—配偶—陈静） |
| 4 按时间有效性、亲密度、相关度重排 | `score = (0.35·相关度 + 0.45·亲密度 + 0.2·PageRank) × 有效系数 × 负面系数`；在 `as_of` 时刻没有有效关系的乘 0.3，有效关系是前任/绝交的乘 0.2 |
| 5 组装上下文，热点画像走 ElastiCache | 人物画像 cache-aside 存 Valkey（TTL 600 s），写入和删除时失效；再加上该人物 namespace 下的 AgentCore Memory 记录（带 `person_id` 元数据过滤），交给 Claude Sonnet 5.5 回答 |

## 设计点与报告的对应

| 设计点 | 报告出处 | 实现位置 |
| --- | --- | --- |
| 人物节点 + 事件节点 + 带双时间轴的关系边 | 五、节点与边 | `graph.py` 头部注释，`create_relation` / `close_relation` |
| 关系强度由事件聚合、随时间衰减，不直接存 | 五、事件是一等公民 | `pipeline_write.recompute_closeness`：关系基础分 + Σ(1+情感)·0.5^(天数/90) |
| 每条断言记录谁说的 | 五、多视角断言 | 边上的 `asserted_by`、`source_episode`；第三方关系（张伟—陈静）单独成边 |
| 称谓按说话人解析、昵称进别名表、同名靠上下文、合并留日志 | 五、实体解析 | Alias 节点可指向多人；`resolve` + `merge_persons` + MergeLog |
| Neptune Analytics 做图、向量、PageRank mutate、社区发现 | 六、服务分工 | `graph.vector_topk`、`algorithms.py` |
| OpenSearch 做全文检索 | 一、AWS 架构；六 | `search.py`（`cjk` analyzer） |
| AgentCore Memory namespace `/tenant/{t}/actor/{userId}/person/{personId}/`，`person_id`、`relation_type` 写元数据 | 六、服务分工 | `memory.replace_person_records`；Memory 建时声明 `tenant_id/person_id/relation_type/record_kind` 为 indexed keys |
| 写入链路 SQS + Step Functions 异步 | 六、写入链路 | `deploy_app.sh` 第 12、13 步 |
| 节点和边带 tenant/user 标签，查询层强制过滤 | 六、多租户与删除 | `graph.py` 所有查询都带 `tenant/user`；向量检索用库内 `vertexFilter` |
| 按 userId 或 personId 级联删除，Step Functions 编排，保留审计 | 六、多租户与删除 | `pipeline_delete.py`、Standard workflow、DynamoDB 审计表 |
| 删除事件时重算派生的关系强度 | 六、多租户与删除 | 删除流程的 `Recompute` 步骤 |
| 群体查询"这周末聚会该叫谁" | 五、典型查询模式 | Louvain 社区 + 亲密度重排（张伟、王磊、陈静落在同一社区） |

## 为什么没用 Graphiti

报告推荐 Graphiti + Neptune + OpenSearch，PoC 步骤 2 也要求优先验证它。本 demo 读了 `graphiti-core` 0.32.1（当前最新）的 Neptune 驱动源码（`graphiti_core/driver/neptune_driver.py`、`driver/neptune/operations/search_ops.py`），发现以下几点和本场景的要求冲突：

| 要求 | Graphiti 0.32.1 Neptune 驱动的实现 | 影响 |
| --- | --- | --- |
| 向量召回用 Neptune Analytics 的向量索引 | 把 embedding 存成逗号拼接的字符串属性，查询时取回全部 embedding 在 Python 里算余弦（`search_ops.py` 注释 "fetch all embeddings, compute cosine in Python"） | 每次检索 O(N) 全量拉取，用户和人物一多就不可用 |
| 全文检索按租户隔离 | OpenSearch 查询只有 `multi_match`，不带 `group_id` 过滤，取全局 top 10 后再在图里按 `group_id` 过滤；查询模板是模块级字典，每次调用改写其中的 query 字段 | 租户多时自己的命中会被别人挤出 top 10（召回塌缩）；多线程下有竞态 |
| 用 Bedrock 模型 | LLM 客户端只有 OpenAI / Anthropic / Gemini / Groq 等，embedder 只有 OpenAI / Azure / Gemini / Voyage | 要自己写 Bedrock 适配 |
| PageRank mutate、社区发现写回 | 没有 | 要自己补 |
| 按人物跨图、索引、AgentCore Memory 级联删除 | 只有按 episode 删除图数据 | 要自己补 |

另外报告提到社区 Issue #1529（Neptune + OpenSearch Serverless 下 `add_episode` 失败）。补齐上表需要改动驱动的检索和删除核心路径，接近重写，所以本 demo 改用直接 openCypher 实现，沿用 Graphiti 的数据模型思路：episode 作为来源、实体边双时间轴、冲突时置失效而不删除。代价是失去 Graphiti 的社区摘要、自定义 Pydantic 类型等现成功能，冲突判定也从 LLM 判断换成了按 ontology 互斥组的规则（见"已知限制"）。

## 数据模型

| 类型 | 标签 / 属性 |
| --- | --- |
| 节点 | `Person:Self`（用户本人）、`Person:Contact`（第三方，含 `closeness`、`pagerank`、`community`、`needs_confirmation`）、`Alias`、`Episode`（一条消息，`event_id` 指回 AgentCore Memory）、`Event`、`MergeLog` |
| 边 | `RELATION`（双时间轴，见上）、`ALIAS_OF`、`MENTIONS`、`PARTICIPATED_IN`、`FROM_EPISODE`、`CO_OCCUR`（共同出现次数，用于社区发现）、`POSSIBLY_SAME` |
| 共有属性 | 每个节点和边都有 `tenant`、`user` |

关系类型（`ontology.py`）用 ASCII 代码，因为 AgentCore Memory 的元数据值只接受 `[a-zA-Z0-9 ._:/=+@-]`：colleague / former_colleague / boss / subordinate（工作，互斥），partner / ex_partner / spouse / ex_spouse（恋爱，互斥），friend / close_friend / former_friend（友谊，互斥），parent / child / sibling / relative（家庭），classmate / teammate / neighbor / acquaintance / other。

Alice 的图在写入 10 条消息、跑完算法后的状态（摘自 `results/02_graph_alice.json`）：

| 关系 | valid_from | valid_to | 说明 |
| --- | --- | --- | --- |
| 我 → 王磊：colleague | 2025-03-10 | 2026-03-13 | `invalidated_by` 指向下一行；mentions=2（第 2 条消息"公司的小王"被合并进来，作为佐证） |
| 我 → 王磊：former_colleague | 2026-03-13 | | 别名：王磊、小王 |
| 我 → 李娜：partner | 2025-07-20 | 2026-05-01 | "在一起三个月了"（2025-10-20）倒推的起始日 |
| 我 → 李娜：ex_partner | 2026-05-01 | | |
| 我 → 张伟：classmate、close_friend | 2025-05-17 | | 第 6 条"张伟陪我喝酒"只记成事件，没有把好友降成朋友 |
| 我 → 王建国：colleague | 2026-09-12 | | 别名：王建国、老王、小王 |
| 张伟 → 陈静：spouse | 2026-12-05 | | 第三方关系，2 跳查询用 |
| 我 → 我妈：parent | 2025-08-02 | | |

社区发现把张伟、王磊、陈静放在同一社区（羽毛球圈 + 配偶），其余人各自一个社区。

## 多租户与安全

- **身份来自 token，不来自 payload**。Runtime 配置 Cognito `customJWTAuthorizer`，AgentCore 在请求进入容器前校验签名、issuer、audience 和过期时间；agent 从 `custom:tenant` 和 `cognito:username` 两个 claim 取租户和用户。`custom:tenant` 只有管理员能写（app client 无写权限，用户池只允许管理员建用户）。payload 里塞 `tenant/user` 会被忽略（边界测试 4）。
- **每层都按 tenant/user 过滤**：openCypher 每个 MATCH 都带 `tenant/user` 条件；向量检索在库内预过滤；BM25 的 bool filter 强制 tenant/user；AgentCore Memory 用 actorId 和 namespace 隔离；Valkey key 是 `relmem:{tenant:user}:...`，IAM 用户的 ACL 只允许 `relmem:*`。
- **删除流程先核对归属**：`Verify` 步骤从图里读出人物真实的 tenant/user，与请求不一致就失败并记审计（边界测试"管理员传错 owner"）。Runtime 的 `forget` 在调用前也先确认人物属于调用者。
- **没有公网入口**：Neptune Analytics 关闭 public connectivity，只建 private graph endpoint；OpenSearch Serverless 网络策略 `AllowFromPublic=false`，只允许本 VPC endpoint，没有 Dashboards 规则；ElastiCache 在私有子网。这三者的安全组只放行来自 app 安全组的 443 和 6379-6380；app 安全组没有入站规则。Lambda 没有 function URL。Runtime 容器内监听 `0.0.0.0:8080` 是 AgentCore Runtime 的服务协议要求，没有对外发布端口，调用只能经过 AgentCore 的 JWT 网关。
- **全部用 IAM / SigV4**，没有密码：Neptune（`ReadDataViaQuery` 等）、OpenSearch（数据访问策略：worker 读写、runtime 只读）、ElastiCache（IAM auth token）、AgentCore Memory。Runtime 角色对图只有读权限。每个组件一个角色，资源都限定到本 demo 的 ARN。Cognito 测试用户的密码由 `deploy.sh` 随机生成，存在本地 `.tokens/`（权限 700，已在 `.gitignore`）。
- **执行历史不留被删数据**：删除流程的状态之间只传 ID 和计数，姓名只在 Lambda 内存里用于脱敏；审计表只存 personId、请求方、计数和时间。写入 workflow 的 CloudWatch 日志关闭了 `includeExecutionData`，SQS 消息只放指针不放正文。

## 级联删除

`./invoke.sh alice forget <personId>`（Runtime 启动）或直接 `aws stepfunctions start-execution`（管理员）。Standard workflow 的状态：

`AuditStart → Verify → DeleteGraph → DeleteSearch → DeleteMemory → InvalidateCache → Recompute → AuditFinish`，任一步失败进入 `AuditFail`。

| 位置 | personId 删除做什么 | 删除李娜的实测计数 |
| --- | --- | --- |
| Neptune | 删 Person 节点及所有边、只属于此人的别名、只有用户和此人参与的事件、只提到此人的 episode；同时提到别人的 episode/事件保留但把所有别名替换成"某人（已删除）"，并重算向量；删相关 MergeLog | 人物 1、别名 1、事件 2、episode 删 1、脱敏 1 |
| OpenSearch | 删 person/fact 文档；保留的 event/episode 文档脱敏并去掉此 personId | 删 6、改写 1 |
| AgentCore Memory | 删 `/tenant/acme/actor/alice/person/<id>/` 下全部记录，删提到此人的原始短期 event | 记录 4、event 2 |
| Valkey | 删该用户所有画像缓存（其他人的画像可能提到此人） | 5 个 key |
| 派生数据 | 重算该用户的亲密度、PageRank、社区 | |

userId 删除（`scope=user`）删掉该用户的全部节点、文档、namespace 记录、所有 session 的 event 和缓存。实测删除 bob 后，bob 在各处的计数全部为 0（`results/04_after_delete_bob.json`），alice 的数据不受影响。

## 项目结构

| 路径 | 说明 |
| --- | --- |
| `deploy.sh` | `infra` 阶段：VPC、NAT、安全组、Neptune Analytics 图会话 + private endpoint、OpenSearch Serverless（VPC endpoint、加密/网络策略、集合）、ElastiCache Serverless + IAM 用户、AgentCore Memory、DynamoDB、SQS、Cognito。所有 ID 写入 `.state.env`，重跑会跳过已建资源 |
| `deploy_app.sh` | `app` 阶段（由 `deploy.sh` 调用）：IAM 角色、OpenSearch 数据访问策略、Lambda、两个 state machine、Pipe、Scheduler、ECR 镜像、AgentCore Runtime |
| `invoke.sh` | `./invoke.sh <user> chat\|ask\|forget <参数>`，用 Cognito ID token 调 Runtime |
| `run_demo.sh` | `write / algo / graph / ask / boundary / delete / all`，结果写入 `results/` |
| `cleanup.sh` | 按依赖顺序删除全部资源并逐项核对，有残留时返回非 0；`KEEP_AUDIT=1` 保留审计表 |
| `tests/` | `cleanup.sh` 的模拟测试，用假的 `aws` 命令，不调用 AWS |
| `data/conversations.json` | 12 条合成对话（alice 10 条，同租户的 carol 1 条，另一租户的 bob 1 条） |
| `src/agent.py` | Runtime 入口：JWT 取身份，`chat` / `ask` / `forget` |
| `src/handler.py` | Lambda 入口：各 state 的步骤、算法任务、只读 `inspect` 视图 |
| `src/relmem/` | `graph.py`（openCypher）、`search.py`（OpenSearch）、`memory.py`（AgentCore Memory）、`clients.py`（Bedrock、Valkey IAM token 等）、`pipeline_write.py`、`pipeline_read.py`、`pipeline_delete.py`、`algorithms.py`、`ontology.py` |
| `portal/` | 本地交互界面（Vite + 原生 JS），见"Portal"一节 |
| `results/` | 本次实测的全部输出：`07_portal_smoke.json` 是 portal 冒烟测试，`00_resources.txt` 资源清单，`01_*` 写入，`02_*` 图与算法，`03_*` 问答，`04_*` 删除，`05_*` 边界测试，`06_*` 合并测试 |

## 部署

前置条件：AWS CLI 2.43+（需要 `create-agent-runtime` 的 JWT 参数、`neptune-graph` 的 `--compute-configuration`）、Docker（本机 aarch64 直接构建 arm64 镜像）、`python3.13`、`openssl`、`curl`，以及账号里 Claude Sonnet 5.5、Haiku 5.5、Titan Text Embeddings v2 的模型访问权限。

```bash
cd 34-relationship-agent-memory
./deploy.sh          # infra 约 10 分钟（OpenSearch 集合最慢），app 约 3 分钟
```

可用环境变量：`REGION`（默认 us-west-2）、`LLM_MODEL`、`FAST_MODEL`、`EMBED_MODEL`。

部署过程中遇到并已写进脚本的问题：

- Graph Session 停止后，要有查询到来才会开始恢复，调用方需要 `neptune-graph:StartGraph` 权限，否则 `ExecuteQuery` 返回 AccessDenied。恢复期间的查询会报 502，本 demo 没有处理，见"已知限制"。
- Neptune Analytics 不支持在 `CALL` 里用查询参数，向量和 `vertexFilter` 只能内联到语句里（`graph._vec_literal`，tenant/user 已校验字符集）。
- Claude 5.x 在 Bedrock Converse 里不接受强制 `toolChoice`，改用 `auto` 加提示，并重试一次。
- ElastiCache Serverless 是集群模式，多 key `DEL` 要求同 slot，所以 key 用 `{tenant:user}` hash tag。
- Runtime 更新后只对新会话生效，`invoke.sh` 默认的 session id 带上 Runtime 版本号。

## 调用

```bash
./invoke.sh alice chat "王磊上周五离职了，去了字节。" 2026-03-15T02:00:00Z   # 第 4 个参数可模拟消息时间
./invoke.sh alice ask  "我现在和王磊是什么关系？"
./invoke.sh alice forget p-xxxxxxxxxxxx                                    # ask 的返回里 matched 有 person_id
./run_demo.sh all                                                         # 复现全部结果
```

`ask` 的返回除了 `answer`，还有 `ranked_people`（分数、亲密度、PageRank、社区、有效/失效关系）、`evidence`（召回来源 vector/bm25）、`agentcore_memory`、`cache`（命中数）和 `timings`。

"这周末想组个聚会，该叫谁？"的实测排序（`results/03_ask_03_alice.json`）：

| 人物 | score | 亲密度 | 社区 | 有效关系 | 失效关系 |
| --- | --- | --- | --- | --- | --- |
| 张伟 | 0.8007 | 0.6619 | 1 | 同学、好友 | |
| 王磊 | 0.6794 | 0.3835 | 1 | 前同事 | 同事 |
| 王建国 | 0.3799 | 0.4854 | 6 | 同事 | |
| 我妈 | 0.3232 | 0.3712 | 2 | 父母 | |
| 李娜 | 0.0283 | 0.0077 | 3 | 前任 | 恋人 |

答案推荐张伟和王磊，说明王磊变成前同事不是负面关系、仍常一起打球，并提到张伟的配偶陈静可一起邀请。

## Portal（本地交互界面）

`portal/` 是一个本地网页，可以对已部署的资源实际操作，也带架构介绍和示例回放。

```bash
cd 34-relationship-agent-memory/portal
npm install
npm run dev          # http://127.0.0.1:5734/ ，只监听本机
```

前置条件：Node 20+、默认 AWS profile 能访问本 demo 的资源、`.state.env` 和 `.tokens/` 由 `deploy.sh` 生成。写入、提问和删除都通过 `invoke.sh` 完成，它固定调用名为 `python3.13` 的命令；PATH 里没有这个命令时，这三项会报 `python3.13: command not found`，只读的关系图不受影响。只看示例回放不需要 AWS 和 Python。

| 页签 | 做什么 | 调用 |
| --- | --- | --- |
| 介绍 | 写入、读取、删除三条链路，为什么不用 Graphiti，多租户与安全，成本，清理 | 无 |
| ① 写入对话 | 选 alice / carol / bob，输入一段话（可模拟消息时间），轮询 SQS 队列直到 workflow 处理完，再对比写入前后的图：新人物、新别名、新边、被置失效的边、合并日志 | Runtime `chat`；`sqs get-queue-attributes`；Lambda `inspect graph` |
| ② 提问 | 展示问题理解和人物解析、混合召回（每条证据标出来自向量还是 BM25）、1-2 跳图扩展（按 as_of 标出有效或已失效）、重排表和各阶段耗时 | Runtime `ask`；图扩展由本地中间件从 `inspect graph` 按同样的有效性规则重建 |
| ③ 关系图 | 自绘 SVG：以"我"为中心的关系图（圆大小 = 亲密度，颜色 = 社区，别名写在节点下），拖动时间滑块看某天哪些关系有效；双时间轴每条边一行，悬停看 recorded_at、invalidated_by、来源 episode；MergeLog 和 POSSIBLY_SAME 列表 | Lambda `inspect graph` |
| ④ 级联删除 | 先"写入测试人物"（一条只提到一个新邻居的消息），再按 personId 删除；展示删除前后 Neptune、OpenSearch、AgentCore Memory、Valkey 的计数，Step Functions 各状态的计数和 DynamoDB 审计记录 | Runtime `forget`；Lambda `inspect find_person`；`stepfunctions describe-execution / get-execution-history`；`dynamodb get-item` |

右上角"示例回放"改用 `results/` 里 2026-12-09 的实跑结果，不调用 AWS。回放的写入页写着"chat 调用 0.3 ~ 2 s 就返回"，`results/01_write_*.json` 里 12 次的实际耗时是 0.07 ~ 2.23 s，以后者为准。`./cleanup.sh` 之后 portal 检测到资源不可用会自动切到回放。

实现说明：

- 用 Vite + 原生 JS，唯一依赖是 `vite`。页面只有几个视图和两张 SVG 图，用框架或图可视化库带来的依赖比代码本身还多；图是自绘 SVG，不引用外部 CDN。
- AWS 凭证、Cognito 密码和 ID token 只在 Vite dev server 的本地中间件（`portal/server/api.js`）里使用：Runtime 调用直接执行 `../invoke.sh`，其他调用用 `aws` CLI，和 `run_demo.sh` 一样。浏览器只拿到结果 JSON，构建产物里没有 token 或密码。
- 中间件只接受 Host 为 `127.0.0.1:5734` / `localhost:5734` 的请求，校验 Origin，POST 要求自定义头 `x-portal: 1`，防止别的网页借浏览器调用本机接口。用户只能是 alice / carol / bob，personId 必须匹配 `p-` 加 12 位十六进制，执行 ARN 必须属于本 demo 的删除 workflow。
- 冒烟测试：dev server 运行时执行 `npm run smoke`，四类交互各跑一次，结果写到 `results/07_portal_smoke.json`。它会给 carol 写入一条消息和一个测试人物，然后只删除这个测试人物。

2026-12-09 的冒烟结果（`results/07_portal_smoke.json`，全部通过）：

| 交互 | 输入 | 结果 |
| --- | --- | --- |
| 写入 | carol："陈晨这周转正了，我们几个请他吃了顿火锅。"（2026-12-09T06:00:00Z） | Runtime 0.6 s 返回 event id；workflow 约 23 s 处理完，carol 的 Episode 4 → 5、Event 4 → 5 |
| 提问 | alice："这周末想组个聚会，该叫谁？"、"张伟的老婆最近怎么样了？" | 两次都有召回证据和重排结果；第二个问题的 2 跳扩展经张伟—配偶—陈静 |
| 关系图 | alice | "小王"同时指向王磊和王建国；王磊的同事边 2025-03-10 ~ 2026-03-13 被置失效，`invalidated_by` 指向前同事边；carol 的图里有"小陈 → 陈晨"的 MergeLog |
| 删除 | carol 新写入的测试人物"钱一鸣" | workflow 8 个状态全部 SUCCEEDED，审计记录 SUCCEEDED；删除前 Neptune 4 个含名字节点、OpenSearch 4 篇文档、AgentCore 2 条记录和 1 个原始 event，删除后全部为 0 |

## 测试过的边界输入

| 输入 | 结果 | 文件 |
| --- | --- | --- |
| 昵称与全名："公司的小王"在已有"王磊（同事）"时出现 | 判为同一人，"小王"成为王磊的别名，同事边 mentions=2 | `02_graph_alice.json` |
| 别名冲突：新同事"也叫小王，全名王建国" | 新建王建国，"小王"同时指向王磊和王建国 | 同上 |
| 用上下文消歧："小王说他现在在字节挺忙的" | 事件归到王磊（已去字节），不是王建国 | `03_ask_01_alice.json` |
| 有歧义的提问："小王最近在忙什么？" | 回答列出两个"小王"，分别说明并反问 | `03_ask_06_alice.json` |
| 先分开建、后证实是同一人：carol 先说"小陈帮我修电脑"，再说"陈晨是新来的实习生"（两人分开建），最后说"帮我修电脑的小陈就是陈晨" | 解析步骤输出 merge（confidence 0.9），小陈节点并入陈晨，别名变为陈晨、小陈，写入 MergeLog；按被删 ID 查 Neptune、OpenSearch、AgentCore namespace 均为空 | `06_merge_graph_before.json`、`06_merge_graph_after.json`、`06_merge_dropped_id_lookup.json` |
| 互动不等于关系变化："张伟陪我喝了一晚上酒" | 只记事件，没有把"好友"改成"朋友" | `02_graph_alice.json` |
| 按历史时间点提问："2025 年底我和李娜是什么关系" | `as_of=2025-12-31`，答"恋人" | `03_ask_04_alice.json` |
| 2 跳："张伟的老婆最近怎么样了" | 经张伟—配偶—陈静答出怀孕、预产期 | `03_ask_05_alice.json` |
| 同租户另一用户：carol 也有个同事叫王磊 | carol 的王磊是独立节点，答"同事"，看不到 alice 的数据 | `02_graph_carol.json`、`03_ask_08_carol.json` |
| 跨租户：bob 问"王磊是谁""张伟的老婆怎么样了" | 只答 bob 自己的表哥王磊；张伟"没有相关记忆" | `03_ask_09_bob.json`、`03_ask_10_bob.json` |
| 不带 token 调 Runtime | HTTP 401 `Missing Authentication Token` | `05_boundary_auth.txt` |
| 改了 token 里的 tenant 和 user（签名不变） | HTTP 401 `Invalid Signature for bearerToken` | 同上 |
| 用 SigV4（IAM）调 JWT 保护的 Runtime | `AccessDeniedException: Authorization method mismatch` | 同上 |
| bob 在 payload 里写 `"tenant":"acme","user":"alice"` 问李娜 | 返回 `tenant=globex, user=bob`，"没有相关记忆" | `05_boundary_payload_spoof.json` |
| forget 传注入串 `x" OR 1=1 //` | `bad request: invalid person`，没有执行任何查询 | `05_boundary_bad_person_id.json` |
| bob 让 Runtime 删除 alice 的人物 ID | "no such person in your memory"，未启动删除 | `04_forget_cross_tenant_by_bob.json` |
| 管理员启动删除但 owner 写成 globex/bob | `Verify` 抛 `PersonNotOwnedByUser`，workflow FAILED，审计记录 FAILED 并写明原因 | `04_delete_mismatch_execution.json`、`04_audit_table.json` |
| 删除后再召回："我和李娜是什么关系"（两次，第二次走缓存）、"我前女友送过我什么" | 都答"没有相关记忆"；`matched` 为空（向量匹配被距离阈值挡住，不会错配到别人）；脱敏后的 episode 只剩"和某人（已删除）分手" | `04_ask_after_delete_*.json` |
| 再次删除同一个人 | "no such person in your memory" | `04_forget_lina_again.json` |
| 同一 SQS 消息重复投递 | `Load` 发现 episode 已处理，后续步骤直接透传，图的节点数、边和 mentions 不变（`unchanged: true`） | `05_boundary_redelivery.json` |

开发过程中第一轮实测暴露了 4 个问题，修复后重新全量跑了一遍，`results/` 是修复后的结果：①实体解析过于保守，"公司的小王"和第二个"张伟"都被建成新人物，改了判定规则并加入 `merges`；②"张伟陪我喝酒"被抽成"朋友"关系，把"好友"置失效，增加 `is_change` 字段，只有明确变化才关闭旧边；③"她"被当成李娜的别名，过滤代词；④删除后问"李娜"，向量匹配把它错配到"我妈"（距离 1.79），加了距离阈值。

## 部署会创建的资源

以 2026-12-09 的部署为例，全部在 us-west-2，名称前缀 `relmem-demo`（AgentCore 资源是 `relmem_demo`），大多带标签 `Project=relmem-demo`。这次部署已于 2026-12-29 删除，`results/00_resources.txt` 是当时的快照，里面的 ID 都已失效。

| 类别 | 资源 |
| --- | --- |
| 网络 | VPC `relmem-demo`；子网 public（NAT 用）和 private-a/private-b（usw2-az1/az2）；IGW；NAT Gateway + EIP；2 个路由表；S3 gateway endpoint；安全组 `relmem-demo-app`、`relmem-demo-data` |
| 图 | Neptune Analytics graph session `relmem-demo`（4 s-NCU，向量维度 1024，无公网）+ private graph endpoint（interface endpoint `com.amazonaws.us-west-2.neptune-graph-data`） |
| 全文检索 | OpenSearch Serverless 集合 `relmem-demo`（SEARCH，standby replicas 关闭）、VPC endpoint、加密/网络/数据访问策略，索引 `relmem-docs` |
| 缓存 | ElastiCache Serverless Valkey `relmem-demo`（上限 1 GB、1000 ECPU/s），用户 `relmem-demo-app`（IAM 鉴权）和用户组 `relmem-demo-users`；服务自动创建了 3 个托管 interface endpoint |
| AgentCore | Runtime `relmem_demo_agent`（VPC 模式，JWT 鉴权）；Memory `relmem_demo`（event 保留 30 天，4 个 indexed keys）；ECR 仓库 `relmem-demo-agent` |
| 编排 | SQS FIFO `relmem-demo-episodes.fifo` + DLQ；EventBridge Pipe `relmem-demo-episodes`；Step Functions `relmem-demo-write`（Express）、`relmem-demo-delete`（Standard）；EventBridge Scheduler `relmem-demo-algorithms`（rate 6 hours）；Lambda `relmem-demo-worker`（arm64，Python 3.13） |
| 其他 | DynamoDB `relmem-demo-audit`；Cognito 用户池 `relmem-demo`（用户 alice/carol 属 acme，bob 属 globex）；IAM 角色 `relmem-demo-{worker,runtime,sfn,pipe,scheduler}`；CloudWatch 日志组（Lambda、Runtime、写入 workflow） |

`results/04_audit_table.json` 是审计表在 2026-12-09 的快照，里面还有开发阶段 `dev-reset*`、`wipe-alice-dev-1` 三轮重置数据的记录，以及一条修复前的 `del-mismatch-1796800086` 停在 STARTED 的记录（当时 `AuditFail` 步骤读错了入参，已修复，见 `04_delete_mismatch_execution.json` 的新记录）。

## 成本

us-west-2 按需价，单价来自 AWS Price List API（2026-12-09 查询）。

| 项目 | 单价 | 本 demo 用量 | 每小时 |
| --- | --- | --- | --- |
| OpenSearch Serverless | $0.24 / OCU-小时 | 关闭 standby 后最少 0.5 索引 + 0.5 搜索 OCU | $0.240 |
| NAT Gateway | $0.045 / 小时 + $0.045 / GB | 1 个 | $0.045 |
| NAT 的公网 IPv4 | $0.005 / 小时 | 1 个 | $0.005 |
| Interface endpoint | $0.01 / AZ-小时 | Neptune private endpoint 2 AZ + OpenSearch VPC endpoint 2 AZ | $0.040 |
| ElastiCache Serverless Valkey | $0.084 / GB-小时，$0.0023 / 百万 ECPU | 按最低 100 MB 计 | $0.008 |
| **空闲合计** | | | **≈ $0.34** |
| Neptune Graph Sessions | $0.062 / s-NCU-小时（按秒，运行时计费），存储 $0.225 / GB-月（最低 1 GB） | 4 s-NCU；15 分钟无查询自动停止 | 运行时 +$0.248 |
| **图会话运行时合计** | | | **≈ $0.59** |

按量计费、空闲时接近 0 的部分：AgentCore Runtime（按活跃 vCPU/内存秒）、AgentCore Memory（按 event 和记录数）、Lambda、Step Functions（Express 按请求和时长，Standard 按状态转换）、SQS、EventBridge Pipes / Scheduler、DynamoDB 按需、CloudWatch Logs。Bedrock 按 token：本次写入 12 条消息共 34,634 输入 + 6,486 输出 token，每次提问约 1 次 Haiku（约 600 输入 token）+ 1 次 Sonnet（上下文几千 token）。

ElastiCache Serverless 自动建的 3 个托管 interface endpoint 是否单独计费，本次没有核实；如果按 PrivateLink 价计，最多再加 $0.03/小时。Scheduler 每 6 小时唤醒一次图会话，每次约运行 15 分钟，平均每小时约 +$0.01。

如果改用最小的 provisioned graph（16 m-NCU，$0.48/小时，始终计费），空闲成本会升到约 $0.82/小时，所以本 demo 选了 Graph Sessions。

## 清理

```bash
./cleanup.sh               # 删除全部资源，包括审计表
KEEP_AUDIT=1 ./cleanup.sh  # 保留 DynamoDB 审计表
```

只按 `.state.env` 里的 ID 和完整名称删，删前核对 `Project` 标签或名称，对不上的不动；查询失败记为"无法确认"，不会当成已经删掉。开始前核对账号，和 `.state.env` 不一致就停止。macOS 自带的 bash 3.2 也能运行。

顺序：Scheduler、Pipe → Runtime、state machine、Lambda 函数 → NAT，确认删除后再释放 EIP（失败会重试）→ Memory、ECR、SQS、DynamoDB → OpenSearch → ElastiCache → Neptune private endpoint、图（`--skip-snapshot`）→ Cognito → 等 Lambda 网卡释放后删 IAM 角色 → 日志组 → VPC。

最后把每一项再查一遍，没删掉或查不到结果的逐条列出原因：

| 退出码 | 含义 |
| --- | --- |
| 0 | 每一项都确认不存在（`KEEP_AUDIT=1` 时审计表除外） |
| 1 | 有残留或无法确认，按列出的原因处理后重跑 |
| 2 | 没有开始删除：缺 `.state.env`，或账号、`PREFIX` 对不上 |

- **可以重复运行**，已经删掉的会显示 `already gone`。`.state.env` 不会被删，确认退出码为 0 之前不要手动删它。
- **等待有上限**：单个资源默认 20 分钟（`WAIT`，秒），等网卡默认 30 分钟（`ENI_WAIT`，秒）。
- **Lambda 网卡**由 Lambda 用 worker 角色回收，所以角色留到网卡消失后才删。超时后，只有描述、子网、安全组都属于本 demo 且状态为 `available` 的网卡才由脚本删除。
- **Runtime 的网卡**由 AgentCore 回收，用户删不掉，时间不固定（`22-runtime-mtls-verify` 遇到过等 1 小时以上仍未释放）。超时后安全组、子网和 VPC 会列为残留，过后重跑即可。
- **标签索引有延迟**，刚删掉的资源可能还在里面；脚本已逐项确认不存在的会忽略，其余带 `Project=relmem-demo` 标签的会列出来。

2026-12-29 用旧版脚本删除了 12-09 的部署，前后约 50 分钟，已逐项确认没有残留。旧版漏删了 EIP，以及两张 Lambda 网卡和被它们占用的安全组、子网、路由表、VPC，退出码却是 0；现在的脚本修了这几处。**修改后的脚本只用模拟的 `aws` 命令测试过，没有在真实部署上完整跑过**。模拟测试不调用 AWS，一分钟内跑完，在 bash 3.2 和 5.2 上都通过（3.2 用 Linux 容器跑，没有在 Mac 上实测），需要 `jmespath`（随 boto3 安装）：

```bash
python3 -m unittest discover -s tests -v
```

## 已知限制

- **冲突判定是规则，不是 LLM**。只在同一互斥组内、且抽取结果标了 `is_change` 或新类型本身表示变化（前同事、前任、配偶等）时关闭旧边。"我们好像没以前那么熟了"这类模糊变化不会触发失效。Graphiti 用 LLM 判定矛盾，覆盖面更广，成本是每条关系多一次调用。
- **起始日期依赖消息时间**。原文没给日期时，`valid_from` 取消息日期，例如"张伟的老婆陈静"记成 2026-12-05 起的配偶关系，实际结婚时间未知。
- **相对日期的换算不稳定**。"上周五"这类说法由 LLM 按消息日期换算，没有规则校验。消息日期同样是 2026-03-15（周日），两次都说王磊"上周五离职"，2026-12-09 记成 2026-03-13，2026-12-29 记成 2026-03-06，差了一周；两次的原文略有不同。日期重要时，在话里直接写明日期。
- **实体解析的阈值是在这份数据上定的**。读取时人物向量匹配的距离阈值 1.1（Neptune 返回的是归一化向量的平方 L2 距离，正确人物 ≤ 1.04，无关人物 ≥ 1.25），写入时候选阈值 1.5。换 embedding 模型或数据分布要重新测。只有称呼的短文本 embedding 区分度有限，"王磊的老婆"和王磊的距离是 1.14。
- **合并没有自动回滚**。MergeLog 记录了被合并节点的 ID、名字和搬迁的边 ID，足够人工回滚，但没有写回滚流程。被合并节点的 OpenSearch 文档和 AgentCore 记录会被删除后按保留节点重建。
- **多视角只做了一半**。边上有 `asserted_by`，第三方之间的关系单独成边，但没有实现"A 认为 B 怎样"的信念节点和 `visible_to`；目前每个用户的图互相独立，不跨用户合并第三方画像，这也是报告"不跨用户聚合第三方画像"的要求。
- **"我妈"这类称谓直接作为人物名**，挂在说话人自己的图里，靠 `parent` 关系表达；没有做跨用户的称谓解析。
- **PageRank 和社区发现在整张图上跑**。不同用户之间没有边，所以结果互不影响，但计算量随总用户数增长。用户量大时可以按报告建议改成每租户一个图会话（Graph Sessions 适合这种模式）。
- **新写入的人 PageRank 为 0，也没有社区编号**。这两项不在写入时计算，要等每 6 小时一次的定时任务；在这之前，重排里 PageRank 占的 0.2 对这个人不起作用。按 personId 删除任何一个人时也会顺带重算。2026-12-29 实测：刚写入的 4 个人 PageRank 都是 0，删除其中 1 人后，其余 3 人有了值。
- **图会话停止后，第一次查询会报 502，程序不重试**。图会话 15 分钟无查询会停止，之后的第一次查询只是触发恢复。2026-12-29 用只读的 `inspect` 实测：连续 3 次查询都报 502，从第一次查询算起约 30 秒后恢复正常；[官方文档](https://docs.aws.amazon.com/neptune-analytics/latest/userguide/gettingStarted-graph-types.html)写的是 20 秒内。`clients.py` 的 `cypher()` 只对限流和写冲突做额外重试，AWS SDK 自带的重试在恢复之前就用完了。每 6 小时的定时任务也是第一次报 502，约 1 分钟后由 Lambda 的异步重试跑通。绕过办法：隔了一段时间再用时，先在 portal 打开"③ 关系图"触发恢复，报错后等 30 秒点"刷新"，正常后再写入或提问。写入和提问在恢复期间的表现没有单独测，从代码看走的是同一个 `cypher()`。
- **portal 快速切换用户时，可能显示上一个用户的数据**。选了新用户，下拉框立刻变，旧数据要等新数据读回来才换掉（实测约 2 秒）；如果上一个用户还没加载完就切换，"③ 关系图"可能一直停在上一个用户的图上，"④ 级联删除"会列出上一个用户的人物。绕过办法：等当前用户加载完再切换；关系图不对时点"刷新"；删除前核对列表里的人是不是这个用户的，不对就重新加载网页。从代码看，后端会核对人物归属，用错的用户去删会被拒绝，但没有在 portal 里实测这种误点；直接用 `invoke.sh` 让 bob 删除 alice 的人物测过，会被拒绝（见"测试过的边界输入"）。
- **AOSS 的写入有几秒可见延迟**。删除流程按确定的文档 ID 删除，再用 personId 搜索兜底；刚写入几秒内就删除的文档可能漏掉搜索兜底这一步。
- **写入失败的重试不是严格幂等**。整条 episode 处理成功后才打 `processed_at`，重复投递会被跳过；但如果 `WriteGraph` 中途失败再重试，可能产生重复的边。生产环境需要按 episode 做事务性写入或写前去重。
- **JWT 由 AgentCore 校验，容器内只解码 claim**。容器只能经 AgentCore 网关访问，所以没有在容器里再校验签名；如果把同一镜像部署到别处，必须补上签名校验。
- **成本以 us-west-2 按需价估算**，没有计入 Bedrock 模型单价和数据传输。
- 本次没有测：更早的事实晚到（代码里有"以关闭状态写入"的分支，但样例数据里没有触发）、高并发写入、超过几十个人物的规模。

## 参考

- 调研报告：《以人物关系为核心的 Agent Memory 方案调研》（2026-12），第五、六、七节
- [Choosing a graph type: provisioned graphs and Neptune Graph Sessions](https://docs.aws.amazon.com/neptune-analytics/latest/userguide/gettingStarted-graph-types.html)
- [PageRank mutate](https://docs.aws.amazon.com/neptune-analytics/latest/userguide/page-rank-mutate.html)、[Louvain mutate](https://docs.aws.amazon.com/neptune-analytics/latest/userguide/louvain-mutate.html)、[.vectors.topK.byEmbedding](https://docs.aws.amazon.com/neptune-analytics/latest/userguide/vectors.topK.byEmbedding.html)
- [Organizing agents' memory at scale: namespace design patterns in AgentCore Memory](https://aws.amazon.com/blogs/machine-learning/organizing-agents-memory-at-scale-namespace-design-patterns-in-agentcore-memory/)
- [Structured memory filtering with metadata in AgentCore Memory](https://aws.amazon.com/blogs/machine-learning/structured-memory-filtering-with-metadata-in-agentcore-memory/)
- [Graphiti](https://github.com/getzep/graphiti)（本 demo 阅读的是 PyPI 上的 `graphiti-core` 0.32.1）
