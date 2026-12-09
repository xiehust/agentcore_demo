// 介绍页：架构、三条链路、设计选择、成本与清理。内容与 ../README.md 一致。

const flow = (h, items) => h('div', { class: 'flow' }, items.flatMap((x, i) => [
  i ? h('span', { class: 'arrow' }, '→') : null,
  h('div', { class: `box ${x[2] || ''}` }, h('strong', {}, x[0]), x[1] ? h('div', { class: 'small' }, x[1]) : null),
]));
const tbl = (h, head, rows) => h('table', {}, h('thead', {}, h('tr', {}, head.map((x) => h('th', {}, x)))),
  h('tbody', {}, rows.map((r) => h('tr', {}, r.map((c) => h('td', {}, c))))));

export function renderIntro(h) {
  const card = (title, ...kids) => h('section', { class: 'card' }, h('h3', {}, title), ...kids);
  return h('div', { class: 'intro' },
    h('section', { class: 'hero' },
      h('h2', {}, '让 Agent 记住“谁是谁、什么时候是什么关系”'),
      h('p', {}, '本 demo 实现《以人物关系为核心的 Agent Memory 方案调研》第六节的 AWS 参考架构：用户在 App 里聊起身边的人，系统异步抽取人物、关系和事件，写进带双时间轴的关系图；提问时按时间有效性、亲密度和相关度给出答案；用户要求“忘掉某人”时，级联删除图、索引和 AgentCore Memory 里的相关数据，并留下审计记录。'),
      h('p', { class: 'muted' }, '上方 ①~④ 四个页签可以对已部署的资源实际操作；资源清理后，打开右上角“示例回放”查看 2026-12-09 的实跑结果。')),

    card('写入链路（异步）',
      flow(h, [['App / Portal', 'Cognito ID token'], ['AgentCore Runtime', 'CreateEvent 写短期记忆', 'ac'], ['SQS FIFO', '按用户分组，只放指针'],
        ['EventBridge Pipes', 'REQUEST_RESPONSE'], ['Step Functions Express', 'Load → Extract → Resolve → WriteGraph → Index', 'sf']]),
      tbl(h, ['步骤', '做什么'], [
        ['Load', '按指针从 AgentCore Memory 读回原文，建 Episode 节点；已处理过的 episode 直接透传（幂等）'],
        ['Extract', 'Claude Sonnet 5.5 tool use 输出 persons / relations / events'],
        ['Resolve', '别名表精确匹配 + Neptune 向量 topK（库内按 tenant/user 预过滤），候选交给 LLM 判 same / new / uncertain；后续证实同一人时合并并写 MergeLog'],
        ['WriteGraph', 'RELATION 边带 valid_from/valid_to（事实时间）和 recorded_at/invalidated_at（系统时间）；同一互斥组内出现变化，旧边置失效而不删除'],
        ['Index', '写向量、OpenSearch 文档、按人物重写 AgentCore Memory 记录，重算亲密度，清 Valkey 缓存'],
      ]),
      h('p', { class: 'small muted' }, 'EventBridge Scheduler 每 6 小时跑 PageRank mutate（按亲密度加权）和 Louvain 社区发现，结果写回节点属性。')),

    card('读取链路（在 Runtime 内同步完成）',
      flow(h, [['理解问题', 'Haiku 5.5：称呼、as_of、意图'], ['人物解析', '别名表 → 向量（距离阈值 1.1）'], ['混合召回', 'Neptune 向量 + OpenSearch BM25，RRF'],
        ['图扩展', '1-2 跳 openCypher'], ['重排', '时间有效性 × 亲密度 × 相关度'], ['生成答案', 'Sonnet 5.5 + Valkey 画像缓存', 'ac']]),
      h('p', {}, '重排公式：score = (0.35·相关度 + 0.45·亲密度 + 0.2·PageRank) × 有效系数 × 负面系数。as_of 时刻没有有效关系的乘 0.3，有效关系是前任/绝交的乘 0.2。所以“这周末聚会该叫谁”里前任李娜排在最后。')),

    card('删除链路（Step Functions Standard，可审计）',
      flow(h, [['AuditStart'], ['Verify', '核对人物归属', 'warn'], ['DeleteGraph', 'Neptune'], ['DeleteSearch', 'OpenSearch'], ['DeleteMemory', 'AgentCore Memory'],
        ['InvalidateCache', 'Valkey'], ['Recompute', '亲密度/PageRank/社区'], ['AuditFinish', 'DynamoDB', 'sf']]),
      h('p', {}, '只提到被删人物的 episode 和事件整条删除；同时提到别人的保留，但把名字替换成“某人（已删除）”并重算向量。状态之间只传 ID 和计数，审计表不存姓名。')),

    card('为什么直接写 openCypher，而不用 Graphiti',
      h('p', {}, '报告推荐 Graphiti + Neptune + OpenSearch。读了 graphiti-core 0.32.1 的 Neptune 驱动源码后，发现以下几点和本场景冲突：'),
      tbl(h, ['要求', 'Graphiti 0.32.1 Neptune 驱动', '影响'], [
        ['用 Neptune Analytics 向量索引召回', 'embedding 存成字符串属性，取回全部 embedding 在 Python 里算余弦', '每次检索 O(N) 全量拉取'],
        ['全文检索按租户隔离', 'OpenSearch 查询不带 group_id 过滤，取全局 top 10 后再过滤', '租户多时召回塌缩'],
        ['用 Bedrock 模型', '没有 Bedrock LLM / embedder 客户端', '要自己写适配'],
        ['PageRank、社区发现写回', '没有', '要自己补'],
        ['按人物跨图、索引、Memory 级联删除', '只能按 episode 删图数据', '要自己补'],
      ]),
      h('p', {}, '补齐这些接近重写驱动的检索和删除路径，所以本 demo 直接用 openCypher，沿用 Graphiti 的数据模型思路（episode 作为来源、双时间轴、冲突置失效）。代价是没有 Graphiti 的社区摘要等现成功能，冲突判定换成了按 ontology 互斥组的规则。')),

    card('多租户与安全',
      h('ul', {},
        h('li', {}, '身份来自 Runtime 的 Cognito customJWTAuthorizer 校验过的 token claim，payload 里写 tenant/user 会被忽略。'),
        h('li', {}, '每层都按 tenant/user 过滤：openCypher 每个 MATCH、向量库内预过滤、BM25 bool filter、AgentCore actorId + namespace、Valkey key 前缀。'),
        h('li', {}, 'Neptune、OpenSearch、ElastiCache 都没有公网入口，只能从 VPC 内经 IAM / SigV4 访问。'),
        h('li', {}, '本 portal 只监听 127.0.0.1；AWS 凭证和 Cognito 密码/token 只在本地 Node 中间件里使用（调用 ../invoke.sh 和 aws CLI），浏览器只拿到结果 JSON。'))),

    card('成本（us-west-2 按需价）',
      tbl(h, ['项目', '每小时'], [
        ['OpenSearch Serverless（0.5 + 0.5 OCU，关闭 standby）', '$0.240'], ['NAT Gateway + 公网 IPv4', '$0.050'],
        ['Interface endpoint（Neptune、OpenSearch 各 2 AZ）', '$0.040'], ['ElastiCache Serverless Valkey（按最低 100 MB）', '$0.008'],
        [h('strong', {}, '空闲合计'), h('strong', {}, '≈ $0.34')], ['Neptune Graph Session 4 s-NCU（15 分钟无查询自动停止）', '运行时 +$0.248'],
        [h('strong', {}, '图会话运行时合计'), h('strong', {}, '≈ $0.59')],
      ]),
      h('p', { class: 'small muted' }, '按量计费的部分（AgentCore Runtime / Memory、Lambda、Step Functions、SQS、DynamoDB、Bedrock token）空闲时接近 0。12 条消息写入共 34,634 输入 + 6,486 输出 token。')),

    card('清理',
      h('pre', {}, 'cd 34-relationship-agent-memory\n./cleanup.sh               # 删除全部资源，包括审计表\nKEEP_AUDIT=1 ./cleanup.sh  # 保留 DynamoDB 审计表'),
      h('p', {}, '清理后 portal 仍可运行：状态检查失败时自动切到“示例回放”，数据来自 results/。')));
}
