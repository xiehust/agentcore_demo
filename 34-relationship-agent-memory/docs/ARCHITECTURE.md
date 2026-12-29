# 34 · 人物关系型 Agent Memory 架构设计

本文讲这个 demo 的设计：要解决什么问题，每个问题怎么定的，代码怎么实现。技术细节以 `src/` 下的代码为准，文中用 `文件:行号` 标出位置；数字取自 `results/` 下 2026-12-09 在 us-west-2 的实测结果。

本文描述的是 **demo 参考架构**，所有资源取最小规格，用来验证思路，不是生产设计。

## 目录

1. [背景与需求](#1-背景与需求)
2. [整体架构](#2-整体架构)
3. [服务分工](#3-服务分工)
4. [数据模型](#4-数据模型)
5. [写入链路](#5-写入链路)
6. [读取链路](#6-读取链路)
7. [级联删除](#7-级联删除)
8. [Agent 如何用 Memory](#8-agent-如何用-memory)
9. [安全与多租户](#9-安全与多租户)
10. [部署、成本与清理](#10-部署成本与清理)
11. [局限与演进方向](#11-局限与演进方向)
12. [FAQ](#12-faq)

## 1. 背景与需求

来源是《以人物关系为核心的 Agent Memory 方案调研》第二节和第六节。

普通 agent 记忆记的是用户本人：偏好、事实、历史会话。社交类 App 记的是用户身边的人。报告第二节列了这类记忆多出来的难点，本 demo 据此定了 5 条需求：

| 编号 | 需求 | 对应难点（报告第二节） | 验收证据 |
| --- | --- | --- | --- |
| R1 | 关系会变。系统要同时知道"现在是什么"和"以前是什么"，能按任意时间点回答 | 关系随时间变化 | `results/02_graph_alice.json`、`03_ask_04_alice.json` |
| R2 | 同一个人有多种叫法，不同的人可能同名。要能合并、消歧，合并过程可追溯 | 称谓、昵称与同名消歧 | `02_graph_alice.json`、`06_merge_*.json` |
| R3 | 回答"该叫谁""最近和谁走得近"这类问题，要按时间有效性、亲密度和相关度排序 | 报告第五节"典型查询模式" | `03_ask_03_alice.json` |
| R4 | 用户说"忘掉某人"时，图、索引、AgentCore Memory、缓存里的相关数据都要删掉，并留审计 | 第三方隐私 | `04_before_delete_lina.json`、`04_after_delete_lina.json`、`04_audit_lina.json` |
| R5 | 多租户。一个用户只能读写删自己的数据，身份不能从请求体伪造 | 报告第六节"多租户与删除" | `05_boundary_*.json`、`05_boundary_auth.txt` |

报告第二节的"多方视角"（A 认为 B 怎样）本 demo 只做了一半，见第 11 节。

## 2. 整体架构

下图是 us-west-2 实际部署的资源。三条链路用颜色区分：绿色写入，蓝色读取，红色虚线删除。

![整体架构（Demo 参考架构）](architecture.svg)

几个要点：

- **入口只有一个**：客户端带 Cognito ID token 调 Amazon Bedrock AgentCore Runtime。Runtime 按 payload 里的 `action` 走 `chat`、`ask`、`forget` 三个分支（`src/agent.py:90-108`）。
- **写入是异步的**：`chat` 只写一条 AgentCore Memory event，再往 Amazon SQS FIFO 投一个指针就返回。抽取、实体解析、写图、建索引都在 AWS Step Functions Express 工作流里跑（`deploy_app.sh:158-166`）。
- **读取是同步的**：`ask` 在 Runtime 进程内跑完五步（`src/relmem/pipeline_read.py:75-180`）。
- **删除走 Standard 工作流**：每次执行都留完整执行历史，审计写 Amazon DynamoDB（`deploy_app.sh:167-183`）。
- **网络边界**：Runtime 和 AWS Lambda 都在私有子网。Amazon Neptune Analytics、Amazon OpenSearch Serverless、Amazon ElastiCache Serverless 只能经 VPC 内的 endpoint 访问，没有公网入口。访问 Amazon Bedrock、AgentCore Memory、SQS 等区域服务走 NAT Gateway（`deploy.sh:39-103`）。

规格都是最小档：Neptune Analytics Graph Session 4 s-NCU（`deploy.sh:108`），OpenSearch Serverless 关闭 standby replicas（`deploy.sh:130`），ElastiCache Serverless 上限 1 GB、1000 ECPU/s（`deploy.sh:152`）。

## 3. 服务分工

每个服务只做一件事。下表只列本 demo 选定的方案。

| 服务 | 在本 demo 里做什么 | 代码 / 配置 |
| --- | --- | --- |
| Amazon Bedrock AgentCore Runtime | 托管 agent 容器，校验 JWT，跑 `chat` / `ask` / `forget` | `src/agent.py`，`deploy_app.sh:221-249` |
| Amazon Cognito | 签发 ID token，`custom:tenant` 只有管理员能写 | `deploy.sh:188-216` |
| Amazon Bedrock AgentCore Memory | 保存原始对话（短期 event），保存按人物组织的记录（派生副本，可按元数据过滤） | `src/relmem/memory.py`，`deploy.sh:158-163` |
| Amazon SQS FIFO + DLQ | 写入缓冲，按用户分组保序，失败 3 次进 DLQ | `deploy.sh:172-185` |
| Amazon EventBridge Pipes | 从 SQS 取消息，同步启动写入工作流 | `deploy_app.sh:204-210` |
| AWS Step Functions | Express 跑写入五步，Standard 跑级联删除八步 | `deploy_app.sh:146-201` |
| AWS Lambda | 所有工作流步骤、定时算法、只读 `inspect` 视图的执行体 | `src/handler.py` |
| Amazon Bedrock | Claude Sonnet 5.5 做抽取、实体解析和回答；Claude Haiku 5.5 做问题理解；Titan Text Embeddings V2 出 1024 维向量 | `src/relmem/clients.py:40-87`，`config.py:20-23` |
| Amazon Neptune Analytics | 事实来源。存人物、事件和双时间轴关系边，在库内做向量检索和 PageRank / Louvain | `src/relmem/graph.py`，`algorithms.py` |
| Amazon OpenSearch Serverless | BM25 全文检索，补向量检索对专名、短词召回弱的问题 | `src/relmem/search.py` |
| Amazon ElastiCache Serverless (Valkey) | 人物画像缓存，cache-aside | `pipeline_read.py:55-72`，`clients.py:124-154` |
| Amazon EventBridge Scheduler | 每 6 小时触发一次图算法 | `deploy_app.sh:211-216` |
| Amazon DynamoDB | 删除审计表 | `pipeline_delete.py:36-43` |

## 4. 数据模型

数据分在四个存储里。Neptune Analytics 是事实来源，其余三处都能从图重建。

### 4.1 图：节点与边

定义见 `src/relmem/graph.py:1-20`。

```mermaid
flowchart LR
  S["Person:Self<br/>用户本人"]
  C1["Person:Contact<br/>closeness / pagerank / community"]
  C2["Person:Contact"]
  A["Alias<br/>称呼，可指向多人"]
  EP["Episode<br/>一条消息，event_id 指回 AgentCore Memory"]
  EV["Event<br/>一次互动"]
  ML["MergeLog<br/>合并日志"]

  S -- "RELATION（双时间轴）" --> C1
  C1 -- "RELATION（第三方关系）" --> C2
  A -- ALIAS_OF --> C1
  EP -- MENTIONS --> C1
  S -- PARTICIPATED_IN --> EV
  C1 -- PARTICIPATED_IN --> EV
  EV -- FROM_EPISODE --> EP
  C1 -- "CO_OCCUR（共同出现次数）" --> C2
  C2 -. "POSSIBLY_SAME（待确认）" .-> C1
  ML -. "kept / dropped 记录 ID" .- C1
```

- 每个节点和边都带 `tenant`、`user` 两个属性，查询时都要按它们过滤（`graph.py:17-19`）。
- 人物 ID 形如 `p-` 加 12 位十六进制（`graph.py:39-40`）。用户本人的 ID 是 `self-<tenant>-<user>`（`config.py:49-50`）。
- Alias 节点 ID 由 `tenant|user|name` 哈希得到（`graph.py:35-36`），所以同一用户下"小王"只有一个 Alias 节点，它可以 `ALIAS_OF` 到多个人。
- Episode ID 由 AgentCore Memory 的 eventId 哈希得到（`pipeline_write.py:29`），重复投递会落到同一个 Episode，用来去重。

### 4.2 RELATION 边的字段

一条 RELATION 边就是一条带时间的事实，创建见 `graph.py:137-145`，关闭见 `graph.py:125-128`。

| 字段 | 含义 | 时间轴 |
| --- | --- | --- |
| `valid_from` / `valid_to` | 关系在现实中成立的区间，`valid_to` 为空表示至今有效 | 事实时间 |
| `recorded_at` | 系统什么时候知道这条事实 | 系统时间 |
| `invalidated_at` / `invalidated_by` | 系统什么时候、因为哪条新边把它关闭 | 系统时间 |
| `type` | 关系类型代码，取自 `ontology.py:14-40` | |
| `source_episode` / `last_episode` | 来源消息，被再次佐证时更新 `last_episode` | |
| `asserted_by` | 谁说的，目前写入的是用户 ID | |
| `confidence` / `sentiment` / `fact` | LLM 抽取给的置信度、情感和一句中文事实 | |
| `mentions` | 被提到几次，佐证时加 1（`graph.py:131-134`） | |
| `weight` | 图算法用的边权：有效边等于亲密度，关闭的边置 0.001 | |

关系类型分组决定冲突处理（`ontology.py:42`、`55-58`）：

| 组 | 类型 | 是否互斥 |
| --- | --- | --- |
| work | colleague、former_colleague、boss、subordinate | 互斥 |
| romance | partner、ex_partner、spouse、ex_spouse | 互斥 |
| friendship | friend、close_friend、former_friend | 互斥 |
| family | parent、child、sibling、relative | 不互斥 |
| other | classmate、teammate、neighbor、acquaintance、other | 不互斥 |

类型用 ASCII 代码，是因为 AgentCore Memory 元数据值只接受 `[a-zA-Z0-9 ._:/=+@-]`（`ontology.py:3-4`）。

### 4.3 Memory 的 event 与 record

AgentCore Memory 里存两类东西（`memory.py:1-8`）：

| 类型 | 写入方 | 位置 | 内容 |
| --- | --- | --- | --- |
| 短期 event | Runtime `chat`（`memory.py:23-30`） | `actorId = <tenant>_<user>`，`sessionId` 取 Runtime 会话 | 用户原话，元数据 `tenant_id` |
| 长期 record | Lambda `Index` 步骤（`memory.py:91-121`） | namespace `/tenant/{t}/actor/{u}/person/{p}/`（`config.py:42-46`） | 每条关系或事件一句话 |

record 的元数据有 4 个键：`tenant_id`、`person_id`、`relation_type`、`record_kind`（`relation` 或 `event`）。这 4 个键在建 Memory 时声明为 indexed keys（`deploy.sh:161`），所以能在 `RetrieveMemoryRecords` 里按元数据过滤。event 保留 30 天（`deploy.sh:160`）。

### 4.4 OpenSearch 文档

一个索引 `relmem-docs`，按 `doc_type` 分四类（`search.py:16-31`）：

| doc_type | ref_id | 内容 |
| --- | --- | --- |
| person | 人物 ID | 名字、别名、当前和我的关系、描述 |
| fact | 关系边 ID | 一句话关系事实，带 `relation_type`、`valid_from`、`valid_to` |
| event | 事件 ID | 事件描述，带 `occurred_at` |
| episode | Episode ID | 消息原文（删除时会脱敏） |

每篇文档都有 `tenant`、`user`、`person_ids` 三个 keyword 字段。文档 ID 是 `<tenant>.<user>.<doc_type>.<ref_id>`（`search.py:42-43`），删除时可以直接按 ID 删。`title` 和 `text` 用 `cjk` 分词。

### 4.5 缓存 key

所有 key 以 `relmem:{<tenant>:<user>}:` 开头（`clients.py:147-150`）。花括号是 hash tag：ElastiCache Serverless 是集群模式，同一用户的 key 落在同一个 slot，多 key `DEL` 才能执行。

| key | 内容 | 写入 | 失效 |
| --- | --- | --- | --- |
| `relmem:{t:u}:person:<pid>` | 人物画像 JSON（别名、所有关系边、最近 8 个事件） | 读取时 miss 回填，TTL 600 s（`pipeline_read.py:55-72`） | 写入 `Index` 步骤删受影响人物的 key（`pipeline_write.py:392-395`）；删除时 SCAN 删该用户全部 key（`pipeline_delete.py:206-210`） |
| `relmem:{t:u}:ego` | 预留 | 当前代码没有写入方 | `Index` 步骤会顺带删除 |

## 5. 写入链路

报告第六节的写入五步，落到代码里是 Runtime 的 `chat` 加 Express 工作流的五个状态：`Load → Extract → Resolve → WriteGraph → Index`（`pipeline_write.py:1-3`，状态机定义 `deploy_app.sh:158-166`）。

### 5.1 时序

```mermaid
sequenceDiagram
  autonumber
  participant C as 客户端
  participant RT as AgentCore Runtime
  participant M as AgentCore Memory
  participant Q as SQS FIFO
  participant P as EventBridge Pipes
  participant W as Step Functions Express
  participant L as Lambda
  participant B as Bedrock
  participant G as Neptune Analytics
  participant OS as OpenSearch Serverless
  participant V as Valkey

  C->>RT: chat {text, occurred_at}
  RT->>M: CreateEvent（原文）
  RT->>Q: SendMessage（只有指针，MessageGroupId=用户）
  RT-->>C: event id，立即返回
  Q->>P: 取消息（BatchSize 1）
  P->>W: StartSyncExecution
  W->>L: Load
  L->>M: GetEvent 读回原文
  L->>G: Episode 已处理？是则后续步骤透传
  L->>G: 建 Episode 节点
  W->>L: Extract
  L->>B: Claude Sonnet 5.5 工具调用，输出 persons / relations / events
  W->>L: Resolve
  L->>G: 别名精确匹配 + 向量 topK 取候选
  L->>B: 有候选才调，判 same / new / uncertain 和 merges
  W->>L: WriteGraph
  L->>G: 合并人物、建人物和别名、建边或关闭旧边、建事件
  W->>L: Index
  L->>G: 重算亲密度，写向量
  L->>OS: upsert person / fact / event / episode 文档
  L->>M: 按人物重写 namespace 下的 record
  L->>V: 删受影响人物的缓存
  L->>G: Episode 打 processed_at
```

### 5.2 为什么异步、为什么 FIFO

一条消息要调 1 到 2 次 LLM、十几次图查询。实测 12 条消息每条工作流耗时 3.7 ~ 11.7 s，平均 6.3 s（`results/01_write_durations.txt`）。放在 `chat` 里同步做，用户要等这么久，所以 `chat` 只做两件事就返回：写 event、投 SQS（`agent.py:61-73`）。portal 冒烟测试里 `chat` 0.6 s 返回（`results/07_portal_smoke.json`）。

同一用户的消息必须按顺序处理。"王磊是我同事"和"王磊离职了"顺序反了，关系边就会错。所以 `MessageGroupId` 取 `<tenant>_<user>`（`agent.py:69`），Pipe 的 `BatchSize` 是 1，`InvocationType` 是 `REQUEST_RESPONSE`（`deploy_app.sh:206-207`）：上一条的工作流跑完，同组的下一条才会被取走。

SQS 消息只带 `tenant`、`user`、`session_id`、`event_id`、`occurred_at`（`agent.py:65-66`），原文由 `Load` 从 AgentCore Memory 读回（`pipeline_write.py:24-40`）。这样队列和 Step Functions 执行历史里不留原文，`Index` 结束前还会把 `content` 从状态里删掉（`pipeline_write.py:400`）。

### 5.3 抽取

`Extract` 用 Converse API 的工具调用拿结构化输出（`pipeline_write.py:88-94`，schema 在 `44-74`）。提示词规则见 `pipeline_write.py:76-85`，关键几条：

- 涉及用户的关系一律 `source="我"`，`type` 表示对方相对用户的身份。
- 关系变了就只输出变化后的新关系，`valid_from` 取变化日期。
- 一次互动（吃饭、喝酒）只记事件，不算关系。
- 代词不算称呼。
- `is_change` 标记原文是否明确说了关系变化。

Claude 5.x 在 Bedrock Converse 里不接受强制 `toolChoice`，代码用 `auto` 加系统提示"必须调用工具"，没拿到工具调用就重试一次（`clients.py:47-68`）。

### 5.4 实体解析

`Resolve` 为每个称呼找候选，再交给 LLM 判断（`pipeline_write.py:133-193`）：

1. 称呼、全名、同句别名逐个查 Alias 表（`graph.persons_by_alias`，`graph.py:246-250`）。
2. 用"称呼 + 全名 + 描述"做 embedding，在 Contact 节点上取向量 top 5，平方 L2 距离 ≤ 1.5 的算候选（`pipeline_write.py:142-144`）。这个阈值比读取侧宽，宁可多给 LLM 几个候选。
3. 有候选才调 LLM，没候选直接建新人物，所以 12 条消息只有 7 次解析调用（`results/01_write_llm_calls.txt`）。
4. 判定结果三种：`same` 且置信度 ≥ 0.7 合并到已有人物；`same` 置信度不够或 `uncertain` 建新人物，标 `needs_confirmation`，加一条 `POSSIBLY_SAME` 边；`new` 建新人物（`pipeline_write.py:179-191`）。
5. LLM 还可以输出 `merges`：新消息证实两个已有人物是同一个人。只接受置信度 ≥ 0.8、两个 ID 都在候选里的合并（`pipeline_write.py:171-173`）。模型编出来的 ID 一律按 `new` 处理（`pipeline_write.py:175-176`）。

合并由 `graph.merge_persons` 执行（`graph.py:184-225`）：把被合并节点的 RELATION、CO_OCCUR 边复制到保留节点，搬 ALIAS_OF、MENTIONS、PARTICIPATED_IN，写一个 MergeLog 节点记下被合并的 ID、名字、原因和搬走的边，再删掉重复节点，最后整理保留节点和用户之间的关系时间线（`graph.py:148-181`）。`Index` 步骤随后删掉被合并人物的 OpenSearch 文档、AgentCore record 和缓存（`pipeline_write.py:383-391`）。

实测：carol 先后提到"小陈"和"陈晨"，系统分开建了两个人；第三条消息说"帮我修电脑的小陈就是陈晨"，解析输出 merge（confidence 0.9），合并后按被删 ID 查 Neptune、OpenSearch、AgentCore namespace 都为空（`results/06_merge_*.json`）。

### 5.5 时序图更新

`WriteGraph` 对每条抽出的关系做如下判断（`pipeline_write.py:245-284`）：

```mermaid
flowchart TD
  A["抽出一条关系 src→dst, type, valid_from"] --> B["读 src、dst 之间所有有效边<br/>valid_to 为空"]
  B --> C{"有同类型的有效边？"}
  C -- 是 --> K["佐证：mentions+1<br/>记 last_episode"]
  C -- 否 --> D{"同组有效边存在<br/>且 is_change=false<br/>且不是转变类型？"}
  D -- 是 --> K
  D -- 否 --> E["新建边 rid"]
  E --> F{"同组旧边的 valid_from<br/>是否 ≤ 新边 valid_from？"}
  F -- 是 --> G["关闭旧边：valid_to = 新边 valid_from<br/>invalidated_by = rid"]
  F -- "否（旧事实晚到）" --> H["新边直接以关闭状态写入<br/>valid_to = 较新那条边的 valid_from"]
```

两个判定都来自 `ontology.py`：

- `conflicts(old, new)`：两种类型不同，同组，且组是互斥组（`ontology.py:55-58`）。
- `is_transition(code)`：前同事、前任、前配偶、绝交、配偶这几类本身就表示关系变了（`ontology.py:61-66`）。

中间那个分支防的是误判：用户说"张伟陪我喝了一晚上酒"，模型即使抽出 `friend`，只要没标 `is_change`，就不会把已有的 `close_friend` 关掉，而是当佐证（`pipeline_write.py:256-258`）。

实测结果（`results/02_graph_alice.json`）：王磊的 colleague 边是 `2025-03-10 ~ 2026-03-13`，被 former_colleague 边关闭；李娜的 partner 边是 `2025-07-20 ~ 2026-05-01`，被 ex_partner 边关闭。

### 5.6 索引与派生数据

`Index` 步骤（`pipeline_write.py:369-401`）：

1. **重算亲密度**（`pipeline_write.py:308-333`）。亲密度不存原始输入，每次从图里算：

   ```text
   interaction(p) = Σ (1 + sentiment) × 0.5^(距今天数 / 90)      # 用户和 p 共同参加的事件
   closeness(p)   = 0.4 × base(当前有效关系) + 0.6 × (1 − e^(−interaction / 2))
   当前有效关系是负面类型（前任、前配偶、绝交）时 closeness × 0.2
   ```

   `base` 取 `ontology.py` 里每种关系的基础分，比如好友 0.8、同事 0.4、前任 0。结果写回 Contact 节点，同时更新有效边的 `weight`（`graph.py:352-357`）。
2. Episode、Event 写向量，OpenSearch 写 episode、event 文档。
3. 对每个受影响的人物调 `index_person`（`pipeline_write.py:344-366`）：重写人物向量、person 和 fact 文档，再把这个人的所有关系和事件重写到 AgentCore Memory namespace。
4. 删受影响人物的缓存。
5. Episode 打 `processed_at`，表示整条消息处理完了。

PageRank 和社区发现不在写入时跑，由 Scheduler 每 6 小时调一次 `algorithms.run_all`（`algorithms.py:22-41`）：

- `pageRank.mutate`：Person 节点，RELATION 边，按 `weight` 加权，结果写 `pagerank`。
- `louvain.mutate`：只在 Contact 节点上跑，边用 CO_OCCUR 和 RELATION。排除 Self 节点，否则所有联系人都会经过用户本人连成一个社区。

实测张伟、王磊、陈静落在同一社区（羽毛球圈加配偶），其他人各自一个社区（`results/02_algorithms.json`）。

### 5.7 幂等与去重

- SQS FIFO 的 `MessageDeduplicationId` 由 eventId 派生（`agent.py:70`），5 分钟窗口内的重复发送会被 SQS 去掉。
- 消息被重复投递时，`Load` 发现同 ID 的 Episode 已有 `processed_at`，返回 `already_processed`（`pipeline_write.py:30-33`），后续步骤直接透传（`handler.py:105-106`）。实测重复投递后节点数、边数和 mentions 都没变（`results/05_boundary_redelivery.json`）。
- 工作流中途失败重试不是严格幂等，见第 11 节。

## 6. 读取链路

`ask` 在 Runtime 内同步执行五步（`pipeline_read.py:1-8`、`75-180`）。

### 6.1 流程

```mermaid
flowchart TD
  Q["问题"] --> U["① 问题理解（Claude Haiku 5.5）<br/>mentions、as_of、intent、search_query"]
  U --> R1{"称呼查 Alias 表<br/>命中？"}
  R1 -- 是 --> MT["matched 人物"]
  R1 -- 否 --> R2["称呼做向量，Contact topK=1"]
  R2 --> R3{"距离 ≤ 1.1？"}
  R3 -- 是 --> MT
  R3 -- 否 --> NM["不匹配，避免错配到别人"]
  U --> H1["② 向量召回<br/>Neptune：Event、Episode，k=8"]
  U --> H2["② BM25 召回<br/>OpenSearch：fact、event、episode，size=8"]
  H1 --> F["RRF 融合，取前 8 条证据<br/>按 person_ids 累加相关度"]
  H2 --> F
  MT --> X["③ 图扩展<br/>1 跳：用户到所有联系人的关系<br/>2 跳：matched 人物和其他人的关系"]
  F --> S["④ 重排<br/>按 as_of 分有效 / 失效关系，打分"]
  X --> S
  S --> CTX["⑤ 组装上下文<br/>人物画像走 Valkey cache-aside<br/>matched 前 2 人查 AgentCore Memory record"]
  CTX --> A["Claude Sonnet 5.5 生成回答"]
```

### 6.2 问题理解与 as_of

Haiku 用工具调用输出四个字段（`pipeline_read.py:23-33`）。`as_of` 是问题问的时间点，"2025 年底"会变成 `2025-12-31`；没指明时间就取今天（`pipeline_read.py:42-48`、`80`）。

关系是否有效只看事实时间（`pipeline_read.py:51-52`）：

```text
valid_at(r, T) = (valid_from ≤ T) 且 (valid_to 为空 或 valid_to > T)
```

实测"2025 年底我和李娜是什么关系"得到 `as_of=2025-12-31`，回答"恋人"；问"现在"则是"前任"（`results/03_ask_04_alice.json`）。

### 6.3 人物解析：别名优先，向量兜底

先查 Alias 表，查不到再做向量匹配，只取 top 1，距离超过 1.1 就不要（`pipeline_read.py:84-91`）。阈值注释在 `pipeline_read.py:36-39`：Neptune 返回的是归一化 Titan V2 向量的平方 L2 距离（0~4，余弦 = 1 − d/2），这份数据上正确人物 ≤ 1.04，无关人物 ≥ 1.25。

加这个阈值是因为第一轮测试删掉李娜后再问"李娜"，向量匹配把它错配到了"我妈"（距离 1.79）。加阈值后删除后再问，`matched` 为空，回答"没有相关记忆"（`results/04_ask_after_delete_*.json`）。

一个称呼可以命中多个人。"小王最近在忙什么"同时命中王磊和王建国，回答里分别说明并反问（`results/03_ask_06_alice.json`）。

### 6.4 混合召回与 RRF

向量召回和 BM25 各取 8 条，用 RRF（Reciprocal Rank Fusion，按排名融合）合并（`pipeline_read.py:95-111`）：

```text
score(d) = Σ 1 / (60 + rank_i(d))      # rank 从 0 开始，i 为命中 d 的每一路召回
```

两路都命中的证据分数更高。每条证据带 `via`，标明来自 vector 还是 bm25。前 8 条证据按 `person_ids` 把分数累加到人物上，作为人物的相关度（`pipeline_read.py:112-115`）。

两路召回都在库内按租户过滤：Neptune 用 `vertexFilter` 预过滤（`graph.py:259-280`），BM25 用 bool filter（`search.py:53-62`）。

### 6.5 图扩展

- 1 跳：用户到每个联系人的所有 RELATION 边，有效的和已关闭的都取（`graph.py:321-328`）。
- 2 跳：matched 人物和其他联系人之间的关系（`graph.py:331-341`）。

"张伟的老婆最近怎么样了"就是靠 2 跳：先解析到张伟，再经"张伟—配偶—陈静"拿到陈静的事件（`results/03_ask_05_alice.json`）。

### 6.6 重排

每个联系人的分数（`pipeline_read.py:132-141`）：

```text
rel   = 1.0（被问题点名）或 相关度 / 最大相关度
score = (0.35·rel + 0.45·closeness + 0.2·pagerank / 最大 pagerank)
        × (as_of 时有有效关系 ? 1.0 : 0.3)
        × (有效关系是负面类型 ? 0.2 : 1.0)
```

进上下文的人：所有被点名的人，加上未点名的前 5 名（`pipeline_read.py:142`）。

"这周末想组个聚会，该叫谁？"的实测排序（`results/03_ask_03_alice.json`）：张伟 0.8007 > 王磊 0.6794 > 王建国 0.3799 > 我妈 0.3232 > 李娜 0.0283。李娜当前是前任，乘了 0.2。

### 6.7 上下文组装

上下文包含（`pipeline_read.py:146-167`）：`today`、`as_of`、前 8 名人物（分数、有效和失效关系）、人物画像（别名、全部关系、最近 5 个事件）、2 跳关系、召回证据，以及 matched 前 2 人在 AgentCore Memory 里的 record。

人物画像先读 Valkey，miss 才查图并回填（`pipeline_read.py:55-72`）。缓存读写失败只记日志，退回查图，不影响回答。

系统提示要求只按上下文回答，以 `as_of` 时有效的关系为准，推荐时排除负面和已失效关系，上下文里没有的人直接说没有相关记忆（`pipeline_read.py:168-171`）。

### 6.8 耗时

11 次提问端到端 3.15 ~ 8.50 s。其中问题理解、召回、扩展、重排合计 1.06 ~ 4.07 s，剩下是 Sonnet 生成回答的时间（`results/03_ask_*.json` 的 `timings`）。第一次提问缓存全 miss，这一段是 4.07 s；之后缓存命中，多在 1.1 ~ 2.5 s。

## 7. 级联删除

用户说"忘掉某人"时走这条链路。报告第六节的要求是：按 userId 或 personId 级联删除图、索引和 AgentCore namespace 下的数据，Step Functions 编排，保留审计；删掉事件后重算派生的关系强度。

### 7.1 状态机

```mermaid
flowchart TD
  S0(["forget / 管理员 StartExecution"]) --> A1
  subgraph SM["Step Functions Standard：relmem-demo-delete"]
    A1["AuditStart：审计记录 STARTED"] --> A2["Verify：从图里读归属并核对"]
    A2 --> A3["DeleteGraph：删节点，脱敏共享内容"]
    A3 --> A4["DeleteSearch：删 person / fact 等文档"]
    A4 --> A5["DeleteMemory：删 namespace record 和原始 event"]
    A5 --> A6["InvalidateCache：删该用户全部缓存"]
    A6 --> A7["Recompute：亲密度、PageRank、社区"]
    A7 --> A8["AuditFinish：SUCCEEDED + 各处计数"]
  end
  SM -. "任一状态抛异常（Catch States.ALL）" .-> F["AuditFail：FAILED + 原因"]
  F --> X(["Fail: DeleteFailed"])
```

状态机定义在 `deploy_app.sh:167-183`，每个状态调同一个 Lambda，按 `step` 分发到 `pipeline_delete.py` 的同名函数（`handler.py:27-29`、`107-112`）。用 Standard 而不是 Express，是为了每次删除都留完整执行历史。

### 7.2 两个入口

- 用户入口：Runtime `forget` 先用调用者自己的 tenant/user 查这个人物（`agent.py:78-80`）。查不到就回"no such person in your memory"，不透露这个 ID 是否属于别人。查到才启动工作流，`requested_by` 记 `runtime-user:<tenant>/<user>`（`agent.py:81-86`）。
- 管理员入口：直接 `aws stepfunctions start-execution`，可选 `scope=user` 删整个用户。

无论哪个入口，`Verify` 都从图里读人物真实的 tenant/user，与请求不一致就抛 `PersonNotOwnedByUser`（`pipeline_delete.py:60-73`）。实测管理员把 owner 写成 globex/bob 去删 alice 的人物，工作流 FAILED，审计记录 FAILED 并写明原因（`results/04_delete_mismatch_execution.json`）。

### 7.3 每处删什么

按人物删除（`scope=person`）：

| 位置 | 做法 | 代码 |
| --- | --- | --- |
| Neptune Analytics | 只提到此人的 Episode 删除；同时提到别人的 Episode 保留，名字和别名全部替换成"某人（已删除）"并重算向量。只有用户和此人参与的事件删除，有别人参与的事件脱敏。只属于此人的别名删除，"小王"这种同时指向别人的别名保留。最后 `DETACH DELETE` 人物节点（所有边随之删除），删相关 MergeLog | `pipeline_delete.py:82-164` |
| OpenSearch Serverless | 按确定的文档 ID 删 person、fact 和已删事件 / Episode 的文档，再按 `person_ids` 搜一遍兜底；保留的 event / episode 文档脱敏并去掉此人 ID | `pipeline_delete.py:135-144`、`167-180` |
| AgentCore Memory | 删 `/tenant/t/actor/u/person/p/` 下全部 record；删提到此人的原始 event | `pipeline_delete.py:183-203` |
| Valkey | SCAN 该用户前缀，删全部 key（其他人的画像里可能提到此人） | `pipeline_delete.py:206-210` |
| 派生数据 | 对该用户重算亲密度，全图重跑 PageRank、Louvain | `pipeline_delete.py:213-217` |

按用户删除（`scope=user`）删掉该用户的全部节点、文档、namespace 记录、所有会话的 event 和缓存（`pipeline_delete.py:85-89`、`169-170`、`185-187`）。

### 7.4 实测

删除李娜（`results/04_before_delete_lina.json`、`04_after_delete_lina.json`、`04_audit_lina.json`）：

| 位置 | 删除前 | 删除后 | 审计计数 |
| --- | --- | --- | --- |
| Neptune | 6 个含名字节点、2 条关系边 | 0 | 人物 1、别名 1、事件 2、Episode 删 1、脱敏 1 |
| OpenSearch | 7 篇文档 | 0 | 删 6、改写 1 |
| AgentCore Memory | 4 条 record、2 个原始 event | 0 | record 4、event 2 |
| Valkey | 5 个 key | 0 | 5 |

整条工作流从 07:19:29 到 07:19:32（UTC），约 3 s。审计记录只有 personId、请求方、各处计数和时间，不存姓名。删除后再问"我和李娜是什么关系"，回答"没有相关记忆"。

### 7.5 执行历史里不留被删数据

状态之间只传 ID 和计数（`pipeline_delete.py:17-18`）。姓名只在 `delete_graph` 函数内存里用于脱敏，不写进返回值。`raw_events` 列表在 `delete_memory` 用完后从状态里删掉（`pipeline_delete.py:202`）。

## 8. Agent 如何用 Memory

### 8.1 三个 action 调哪些 API

```mermaid
sequenceDiagram
  participant RT as AgentCore Runtime
  participant L as Lambda（工作流）
  participant M as AgentCore Memory

  Note over RT,M: chat
  RT->>M: CreateEvent（actorId=tenant_user，原文）
  L->>M: GetEvent（Load 读回原文）
  L->>M: ListMemoryRecords + BatchDeleteMemoryRecords（清空人物 namespace）
  L->>M: BatchCreateMemoryRecords（按人物重写 record）

  Note over RT,M: ask
  RT->>M: RetrieveMemoryRecords（用户 namespace + person_id 过滤）

  Note over RT,M: forget
  L->>M: ListMemoryRecords + BatchDeleteMemoryRecords（人物 namespace）
  L->>M: DeleteEvent（提到此人的原始 event）
  L->>M: ListSessions + ListEvents（仅 scope=user）
```

| action | 调用方 | API | 代码 |
| --- | --- | --- | --- |
| chat | Runtime | `CreateEvent` | `memory.py:23-30` |
| chat（异步） | Lambda `Load` | `GetEvent` | `memory.py:33-37` |
| chat（异步） | Lambda `Index` | `ListMemoryRecords`、`BatchDeleteMemoryRecords`、`BatchCreateMemoryRecords` | `memory.py:91-121` |
| ask | Runtime | `RetrieveMemoryRecords`（`namespacePath` 为用户前缀，`metadataFilters` 为 `person_id EQUALS_TO`） | `memory.py:124-132` |
| forget | Lambda `DeleteMemory` | `ListMemoryRecords`、`BatchDeleteMemoryRecords`、`DeleteEvent`；按用户删时再加 `ListSessions`、`ListEvents` | `pipeline_delete.py:183-203`，`memory.py:45-64` |

IAM 按这个分工收紧：Runtime 角色只有 `CreateEvent` 和 `RetrieveMemoryRecords`（`deploy_app.sh:75-76`），其余操作只给 worker 角色（`deploy_app.sh:51-54`）。

record 的 `requestIdentifier` 由 namespace 和文本哈希得到（`memory.py:101`），同一事实重复写入会得到同一个标识。

### 8.2 为什么不用内置 strategy

AgentCore Memory 可以配置内置 memory strategy，由服务从 event 里自动抽取长期记忆。本 demo 建 Memory 时没配 strategy（`deploy.sh:159-162`），长期 record 全部由写入工作流自己写。原因：

- **关系要带时间、要能失效**。内置 strategy 按语义合并、更新记忆条目，不会按本 demo 的互斥组规则给关系记 `valid_from` / `valid_to` 区间，也不会留下"被哪条新事实关闭"。这些逻辑在 `WriteGraph` 里（第 5.5 节）。
- **record 要按人物组织**。报告第六节建议 namespace 用 `/tenant/{t}/actor/{userId}/person/{personId}/`，`personId` 是实体解析之后才有的，抽取时还不知道。
- **删除要能精确到人**。record 全部挂在人物 namespace 下，删人时删这个 namespace 就行，不用在一堆自动抽取的条目里找哪些提到了这个人。
- **只调一次 LLM**。每条消息的抽取已经由 `Extract` 做了一次，再开内置 strategy 等于同一段文本抽两遍。

### 8.3 图是事实来源，record 是派生副本

Neptune Analytics 是唯一的事实来源。AgentCore Memory 里的 record 是从图派生出来的，每次 `Index` 都先删光这个人物 namespace 下的 record，再按图里的当前状态重写（`memory.py:91-121`）。所以：

- record 和图不会长期不一致，最多差一次写入。
- 合并人物后，被合并节点的 record 被删掉，按保留节点重建（`pipeline_write.py:383-391`）。
- 读取时 record 只是补充证据，人物排序、关系有效性都以图为准。

短期 event 是原文的唯一存放处。图里的 Episode 也存了一份原文（`graph.py:81-86`），但删除时 event 和 Episode 一起删或一起脱敏。

## 9. 安全与多租户

### 9.1 身份只从 JWT 取

- Runtime 配置 `customJWTAuthorizer`，discovery URL 指向 Cognito 用户池，audience 是 app client（`deploy_app.sh:231-236`）。签名、issuer、audience、过期时间由 AgentCore 在请求进容器前校验。
- 容器内只解码 claims，取 `custom:tenant` 和 `cognito:username`，缺任何一个就拒绝（`agent.py:36-49`）。`Authorization` 头靠 `requestHeaderAllowlist` 透传进容器（`deploy_app.sh:237`）。
- `custom:tenant` 只有管理员能写：app client 的 write attributes 只有 email，用户池只允许管理员建用户（`deploy.sh:192`、`200`）。
- payload 里的 tenant/user 不读。实测 bob 在 payload 里写 `"tenant":"acme","user":"alice"`，返回仍是 `tenant=globex, user=bob`，"没有相关记忆"（`results/05_boundary_payload_spoof.json`）。
- 不带 token、改了 claims 的 token、用 SigV4 调 JWT 保护的 Runtime，都被 AgentCore 拒绝（`results/05_boundary_auth.txt`）。

### 9.2 ID 校验

tenant、user、person ID 都要过 `^[a-z0-9][a-z0-9-]{0,62}$`（`config.py:27-35`）。这些 ID 会进 namespace、缓存 key、actorId，还会被内联进 Neptune 的 `vertexFilter`（Neptune Analytics 不支持在 `CALL` 里用参数，`graph.py:253-272`）。字符集收紧后，这些拼接都不可能被注入。实测 forget 传 `x" OR 1=1 //` 得到 `bad request: invalid person`，没有执行任何查询（`results/05_boundary_bad_person_id.json`）。

### 9.3 库内预过滤

每一层都在库里按 tenant/user 过滤，不是取回来再过滤：

| 存储 | 隔离方式 | 代码 |
| --- | --- | --- |
| Neptune 查询 | 每个 MATCH 都带 `tenant`、`user` 条件 | `graph.py` 全文件 |
| Neptune 向量 | `vertexFilter` 按 label、tenant、user 预过滤，结果再校验一次 | `graph.py:259-280` |
| OpenSearch | bool `filter` 强制 term tenant、user，BM25 只在自己的文档里算分 | `search.py:53-62` |
| AgentCore Memory | actorId 和 namespace 都含 tenant/user | `config.py:38-46` |
| Valkey | key 前缀含 tenant/user，缓存用户 ACL 只允许 `relmem:*` | `clients.py:147-150`，`deploy.sh:137` |

实测同租户的 carol 也有个同事王磊，是独立节点，看不到 alice 的数据；跨租户的 bob 问张伟，回答"没有相关记忆"（`results/03_ask_08_carol.json`、`03_ask_10_bob.json`）。

### 9.4 IAM 鉴权，没有密码

所有存储都用调用方角色鉴权（`clients.py:1-5`）：Neptune Analytics 和 OpenSearch Serverless 用 SigV4，ElastiCache 用 IAM auth token（15 分钟有效，`clients.py:124-131`）。每个组件一个角色，资源都限定到本 demo（`deploy_app.sh:44-105`）：

| 角色 | 关键权限 |
| --- | --- |
| runtime | 图只读（`ReadDataViaQuery`）；OpenSearch 数据策略只读；Memory 只有 `CreateEvent`、`RetrieveMemoryRecords`；SQS 只能 `SendMessage`；只能启动删除状态机 |
| worker | 图读写删；OpenSearch 读写；Memory 读写删；DynamoDB 只有 `UpdateItem` |
| pipe | 读本队列，只能同步启动写入状态机 |
| sfn / scheduler | 只能调 worker Lambda |

OpenSearch 数据访问策略单独区分了读写（`deploy_app.sh:109-115`）。Graph Session 停止后，要有查询到来才开始恢复，所以两个角色都要 `neptune-graph:StartGraph`。恢复期间的查询会报 502，程序不重试，实测约 30 秒后恢复（见 README 的"已知限制"）。

### 9.5 网络

- Neptune Analytics 关闭 public connectivity，只建 private graph endpoint（`deploy.sh:109`、`226-233`）。
- OpenSearch Serverless 网络策略 `AllowFromPublic=false`，只允许本 VPC endpoint，没有 Dashboards 规则（`deploy.sh:124-125`）。
- ElastiCache Serverless 建在私有子网（`deploy.sh:149-153`）。
- 安全组 data 只放行来自安全组 app 的 443 和 6379-6380；安全组 app 没有入站规则（`deploy.sh:91-103`）。
- Lambda 没有 function URL，只能被 Step Functions、Scheduler 和有 `lambda:InvokeFunction` 权限的 IAM 主体调用（`handler.py:1-7`）。
- 容器监听 `0.0.0.0:8080` 是 AgentCore Runtime 的服务协议要求，没有对外发布端口，请求只能经 AgentCore 的 JWT 入口进来（`src/Dockerfile`）。

### 9.6 日志与执行历史

- 写入工作流的 CloudWatch 日志关闭了 `includeExecutionData`（`deploy_app.sh:187`）。
- SQS 消息只带指针。
- 删除工作流状态只传 ID 和计数（第 7.5 节）。

## 10. 部署、成本与清理

### 10.1 部署

全部用 AWS CLI，没有 IaC 框架（`deploy.sh`、`deploy_app.sh`）。每建一个资源就把 ID 追加到 `.state.env`，重跑时跳过已建的，失败后可以接着跑（`deploy.sh:4-5`、`32-33`）。

| 阶段 | 内容 | 实测耗时（README） |
| --- | --- | --- |
| infra（`deploy.sh` 第 1-8 步） | VPC、NAT、安全组、Neptune Analytics 和 private endpoint、OpenSearch Serverless、ElastiCache Serverless、AgentCore Memory、DynamoDB、SQS、Cognito | 约 10 分钟，OpenSearch 集合最慢 |
| app（`deploy_app.sh` 第 9-14 步） | IAM 角色、OpenSearch 数据策略、Lambda、两个状态机、Pipe、Scheduler、ECR 镜像、AgentCore Runtime | 约 3 分钟 |

Lambda 和 Runtime 镜像都是 arm64，Python 3.13（`deploy_app.sh:125-136`、`229`）。Runtime 更新后只对新会话生效，`invoke.sh` 默认的 session id 带上 Runtime 版本号。

### 10.2 成本

以下按 us-west-2 按需价，单价和用量都来自 README 的"成本"一节（2026-12-09 用 AWS Price List API 查询）。

| 项目 | 每小时 |
| --- | --- |
| OpenSearch Serverless（关闭 standby 后最少 0.5 索引 + 0.5 搜索 OCU） | $0.240 |
| NAT Gateway | $0.045 |
| NAT 的公网 IPv4 | $0.005 |
| Interface endpoint（Neptune private endpoint、OpenSearch VPC endpoint，各 2 AZ） | $0.040 |
| ElastiCache Serverless Valkey（按最低 100 MB） | $0.008 |
| **空闲合计** | **≈ $0.34** |
| Neptune Graph Session 4 s-NCU 运行时（15 分钟无查询自动停） | +$0.248 |
| **图会话运行时合计** | **≈ $0.59** |

AgentCore Runtime、AgentCore Memory、Lambda、Step Functions、SQS、EventBridge、DynamoDB 都按量计费，空闲时接近 0。Bedrock 按 token 计费：12 条消息写入共 19 次 LLM 调用，输入 34,634 token、输出 6,486 token（`results/01_write_llm_calls.txt`）。

选 Graph Sessions 而不是最小的 provisioned graph（16 m-NCU，$0.48/小时，一直计费），空闲成本从约 $0.82/小时降到约 $0.34/小时。

### 10.3 清理

```bash
./cleanup.sh               # 删除全部资源，包括审计表
KEEP_AUDIT=1 ./cleanup.sh  # 保留 DynamoDB 审计表
```

`cleanup.sh` 只按 `.state.env` 里的 ID 和完整名称删，删前核对标签或名称。顺序：先停入口（Scheduler、Pipe、Runtime），再删编排和计算、NAT 和 EIP、存储，等 Lambda 网卡释放后删 IAM 角色，最后删网络。结束前逐项核对，有残留或无法确认时列出来并返回非 0，可以重跑。Lambda 和 Runtime 的 VPC 网卡异步释放，2026-12-29 用旧版脚本清理前后约 50 分钟。修改后的脚本只做过模拟测试，细节见 README 的"清理"。

## 11. 局限与演进方向

只列代码和实测里能确认的事实。

| 局限 | 现状 | 演进方向 |
| --- | --- | --- |
| 没有多轮对话上下文 | `ask` 每次只看当前问题（`pipeline_read.py:75-79`），不读同一会话的历史 event | 读取前用 `ListEvents` 取本会话最近几轮，交给问题理解步骤 |
| 冲突判定靠规则 | 只在互斥组内、且 `is_change` 或转变类型时关闭旧边（`pipeline_write.py:256`）。"没以前那么熟了"这类模糊变化不会触发失效 | 对同组冲突再加一次 LLM 判定 |
| 起始日期依赖消息时间 | 原文没给日期时 `valid_from` 取消息日期。"张伟的老婆陈静"记成 2026-12-05 起的配偶关系 | 允许 `valid_from` 为未知，单独标记 |
| 阈值在这份数据上定 | 读取向量匹配 1.1，写入候选 1.5（`pipeline_read.py:39`、`pipeline_write.py:144`）。"王磊的老婆"和王磊的距离是 1.14 | 换 embedding 模型或数据后重新标定 |
| 读取 3 ~ 9 s | 实测 3.15 ~ 8.50 s，大部分是 Sonnet 生成回答（第 6.8 节） | 流式输出；简单问题改用 Haiku |
| 写入重试不是严格幂等 | 整条消息处理完才打 `processed_at`。`WriteGraph` 中途失败重试可能产生重复边 | 按 episode 写前去重，或在边上记来源 episode 后去重 |
| 合并没有自动回滚 | MergeLog 记录了足够人工回滚的信息，但没有回滚流程 | 加一个按 MergeLog 回滚的工作流 |
| 多视角只做一半 | 边上有 `asserted_by`，没有"A 认为 B 怎样"的信念节点和 `visible_to` | 按报告第五节加断言节点 |
| 图算法跑全图 | PageRank、Louvain 在整张图上跑（`algorithms.py:32-39`）。用户之间没有边，结果互不影响，但计算量随总用户数增长 | 每租户一个 Graph Session |
| AOSS 写入有几秒可见延迟 | 删除按确定的文档 ID 删，再按 personId 搜索兜底；刚写入几秒就删的文档，搜索兜底可能漏掉 | 删除前等索引刷新，或删除后延迟复查 |
| JWT 只在 AgentCore 校验 | 容器内只解码 claims（`agent.py:41-43`）。同一镜像部署到别处必须补签名校验 | |
| 没测过的情况 | 旧事实晚到（代码有分支，样例数据没触发）、高并发写入、几十个人物以上的规模 | |

## 12. FAQ

### 什么是 as_of？

`as_of` 是问题问的那个时间点，格式 `YYYY-MM-DD`。问"2025 年底我和李娜是什么关系"，`as_of` 就是 `2025-12-31`；问"现在"或没说时间，`as_of` 是今天（`pipeline_read.py:42-48`、`80`）。

它决定一条关系算有效还是已失效：`valid_from ≤ as_of` 且 `valid_to` 为空或晚于 `as_of`（`pipeline_read.py:51-52`）。所以同一张图，问"现在"李娜是前任，问"2025 年底"李娜是恋人。重排时 `as_of` 时没有有效关系的人分数乘 0.3（`pipeline_read.py:139`）。

`as_of` 只比较事实时间（`valid_from` / `valid_to`），不比较系统时间（`recorded_at` / `invalidated_at`）。也就是说它回答"那时候关系是什么"，不回答"那时候系统以为关系是什么"。

### Agent 怎么用这个 Memory？

分三步：

1. `chat` 时，Runtime 把原话写成 AgentCore Memory 的一条 event，再把指针投进 SQS，立即返回。
2. 写入工作流读回原话，抽人物和关系，写进 Neptune Analytics 图，然后把每个人的关系和事件写成 AgentCore Memory record，放在这个人自己的 namespace 下。
3. `ask` 时，Runtime 主要查图（人物、关系、亲密度、2 跳），再用 `RetrieveMemoryRecords` 按 `person_id` 取被点名人物的 record 作补充证据，一起交给模型回答。

详细的 API 调用见第 8 节。

### Valkey 是什么，为什么选它？

Valkey 是 Linux 基金会维护的开源键值存储，从 Redis 7.2.4 分叉而来，协议和命令兼容 Redis。本 demo 用的是 Amazon ElastiCache Serverless 的 Valkey 引擎，Python 端直接用 `redis` 客户端连（`clients.py:134-144`）。

在这里它只缓存人物画像。读一个人的画像要跑 3 条 openCypher（`graph.py:289-318`），一次提问最多要读几个人。第一次提问缓存全 miss 时，到重排为止耗时 4.07 s；后续命中缓存，多在 1.1 ~ 2.5 s（第 6.8 节）。

选 ElastiCache Serverless 的 Valkey，原因是：

- 报告第六节写的是"热点画像走 ElastiCache"。
- Serverless 不用选节点规格，按存储和 ECPU 计费；本 demo 按最低 100 MB 计，约 $0.008/小时（README"成本"一节）。
- 支持 IAM 鉴权，不用管密码（`deploy.sh:135-139`）。

### 为什么写入要两次 LLM 调用？

不是每条都两次。`Extract` 每条一次；`Resolve` 只在有候选人物时才调。12 条消息共 19 次（12 次抽取 + 7 次解析，`results/01_write_llm_calls.txt`）。

### 删除一个人以后，提到他的旧消息还在吗？

只提到他的消息整条删除。同时提到别人的消息保留，但他的名字和所有别名都换成"某人（已删除）"，向量重算，AgentCore Memory 里的原始 event 删除（第 7.3 节）。实测删除李娜后，剩下的那条 Episode 只剩"和某人（已删除）分手"（`results/04_ask_after_delete_*.json`）。

### 重排分数的系数出自哪里？

这些系数是 demo 手工定的经验值。不来自论文，也不来自调研报告，没有在评测集上调过参。调研报告只说"按时间有效性、亲密度、相关度 rerank"，没给权重。README 和演示材料里的公式都是照代码写的。

公式在 `pipeline_read.py:135-139`。三个因子都在 0 到 1 之间：

- rel（相关度）：被问题点名的人取 1.0。其他人把召回证据的 RRF 分（每条 `1/(60+名次)`，`pipeline_read.py:102`、`108`）按证据里出现的人累加，再除以最大值（`pipeline_read.py:132`、`135`）。
- closeness（亲密度）：写入时算好存在 Person 节点上（`pipeline_write.py:308-333`）。等于 0.4 × 当前有效关系的类型基础分（`ontology.py` 的 `base`，取最大值）加 0.6 × 互动分。互动分是 `1 - exp(-Σw/2)`，每个事件的 w 是 `(1 + 情感) × 0.5^(天数/90)`，也就是 90 天半衰期。有效关系是负面类型时再乘 0.2。
- pagerank：Neptune Analytics 的 `pageRank.mutate` 结果（`algorithms.py`），边权就是 closeness，已关闭的边是 0.001。重排时除以本次候选人里的最大值（`pipeline_read.py:133`）。

设计意图：

- 亲密度权重最高（0.45）。推荐类问题，比如聚会叫谁，主要看关系远近。
- 相关度次之（0.35）。保证被问到的人和证据里出现的人能排上来。
- PageRank 只做小幅加成（0.2）。它反映这个人在用户社交圈里的位置，信号较弱。
- 0.3 和 0.2 是乘法惩罚。as_of 时没有有效关系乘 0.3，有效关系是前任、前配偶、绝交乘 0.2。目的是让这些人沉底，但不完全消失，Agent 仍能看到并解释原因。负面关系在亲密度里已经乘过一次 0.2，重排时又乘一次，所以会压得很低。

实测例子（`results/03_ask_03_alice.json`，"这周末想组个聚会，该叫谁？"，没有点名任何人）：张伟 0.7978 > 王磊 0.6794 > 王建国 0.3799 > 我妈 0.3233 > 李娜 0.0286。王建国亲密度 0.4854，比王磊的 0.3835 高，但证据里提到的是王磊一起打球，王磊的相关度满分，所以排在前面。李娜是前任，亲密度 0.0077，再乘 0.2，排最后。

落地建议：生产上要用业务标注数据定权重，比如用户最后实际邀请了谁。可以做离线评测调参，也可以训练学习排序模型。demo 的值只作起点。
