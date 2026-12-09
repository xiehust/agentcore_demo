// Smoke test against a running dev server (npm run dev): exercises the four
// interactions through the same /api routes the page uses and writes
// ../results/07_portal_smoke.json.
//
//   node scripts/smoke.mjs            # all four
//   ONLY=3 node scripts/smoke.mjs     # rerun some checks, keep the others in the file
// Writes one message for carol and one throwaway test person for carol, then
// deletes only that test person.
import { readFile, writeFile } from 'node:fs/promises';

const BASE = process.env.PORTAL_URL || 'http://127.0.0.1:5734';
const OUT = new URL('../../results/07_portal_smoke.json', import.meta.url);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function api(method, path, body) {
  const t0 = Date.now();
  const r = await fetch(BASE + path, {
    method, headers: { 'Content-Type': 'application/json', 'x-portal': '1' },
    body: body ? JSON.stringify(body) : undefined,
  });
  const j = await r.json();
  if (!r.ok || j.error) throw new Error(`${method} ${path} -> ${r.status} ${j.error}`);
  j._ms = Date.now() - t0;
  return j;
}
async function drain() {
  let idle = 0, polls = 0;
  while (idle < 2 && polls < 60) {
    await sleep(4000); polls++;
    const q = await api('GET', '/api/pipeline');
    idle = q.queued === 0 && q.in_flight === 0 ? idle + 1 : 0;
  }
  return polls;
}
const relKey = (r) => `${r.from_name}->${r.to_name}:${r.type} ${r.valid_from}~${r.valid_to || ''}`;

const ONLY = (process.env.ONLY || '').split(',').filter(Boolean);
const want = (n) => !ONLY.length || ONLY.includes(String(n));
const report = ONLY.length ? JSON.parse(await readFile(OUT, 'utf8')) : { checks: {} };
report.started_at ??= new Date().toISOString(); report.base = BASE;
const ok = (name, pass, detail) => { report.checks[name] = { pass, ...detail }; console.log(pass ? 'PASS' : 'FAIL', name); };

// 0. page and status
const page = await fetch(BASE + '/');
const html = await page.text();
const status = await api('GET', '/api/status');
ok('0_page_and_status', page.ok && html.includes('/src/main.js') && status.live,
  { http: page.status, live: status.live, region: status.region, graph_status: status.graph_status });

// 1. write a message (carol) and see the graph change after the async pipeline
if (want(1)) {
  const input = { user: 'carol', text: '陈晨这周转正了，我们几个请他吃了顿火锅。', occurred_at: '2026-12-09T06:00:00Z' };
  const before = await api('GET', '/api/graph?user=carol');
  const t0 = Date.now();
  const res = await api('POST', '/api/chat', input);
  const polls = await drain();
  const after = await api('GET', '/api/graph?user=carol');
  const oldRel = new Set(before.relations.map((r) => r.id));
  const ep = (g) => (g.node_counts.find((c) => c.labels.includes('Episode')) || {}).n || 0;
  const ev = (g) => (g.node_counts.find((c) => c.labels.includes('Event')) || {}).n || 0;
  ok('1_write', !!res.stored?.memory_event_id && ep(after) === ep(before) + 1, {
    input, runtime: { secs: res.secs, memory_event_id: res.stored?.memory_event_id, queued: !!res.queued },
    pipeline_secs: Math.round((Date.now() - t0) / 1000), polls,
    episodes: [ep(before), ep(after)], events: [ev(before), ev(after)],
    new_relations: after.relations.filter((r) => !oldRel.has(r.id)).map(relKey),
  });
}

// 2. ask: recall, graph expansion, rerank
if (want(2)) {
  const input = { user: 'alice', question: '这周末想组个聚会，该叫谁？' };
  const r = await api('POST', '/api/ask', input);
  const input2 = { user: 'alice', question: '张伟的老婆最近怎么样了？' };
  const r2 = await api('POST', '/api/ask', input2);
  ok('2_ask', r.ranked_people?.length > 0 && r.evidence?.length > 0 && r2.expansion?.hop2.length > 0, {
    asks: [[input, r], [input2, r2]].map(([i, x]) => ({
      input: i, secs: x.secs, as_of: x.as_of, intent: x.understanding?.intent,
      matched: x.matched, recall: x.evidence.map((e) => ({ via: e.via, text: e.text.slice(0, 40) })),
      expansion: { seeds: x.expansion.seeds, hop1: x.expansion.hop1.map(relKey), hop2: x.expansion.hop2.map(relKey) },
      rerank: x.ranked_people.map((p) => `${p.name} ${p.score}`), cache: x.cache, timings: x.timings,
      answer_head: x.answer.slice(0, 160),
    })),
  });
}

// 3. graph: aliases (merge) and invalidated edges with timeline fields
// (李娜 and her two edges were removed by run_demo.sh delete, so alice keeps one closed edge)
if (want(3)) {
  const g = await api('GET', '/api/graph?user=alice');
  const shared = g.persons.filter((p) => p.aliases.includes('小王')).map((p) => p.name);
  const closed = g.relations.filter((r) => r.valid_to).map((r) => ({
    edge: relKey(r), invalidated_by: r.invalidated_by, invalidated_at: r.invalidated_at }));
  const carol = await api('GET', '/api/graph?user=carol');
  ok('3_graph', shared.length === 2 && closed.length >= 1 && closed.every((c) => c.invalidated_by), {
    input: { user: 'alice' }, persons: g.persons.map((p) => ({ name: p.name, aliases: p.aliases, closeness: p.closeness, community: p.community })),
    alias_xiaowang_points_to: shared, invalidated_edges: closed, relations: g.relations.length,
    carol_merge_logs: carol.merge_logs.map((m) => `${m.dropped_name} -> ${m.kept}`),
  });
}

// 4. cascade delete a freshly written test person
if (want(4)) {
  const name = '钱一鸣';
  const input = { user: 'carol', text: `今天在楼下遇到新搬来的邻居${name}，聊了几句，他是做室内设计的。` };
  await api('POST', '/api/chat', input);
  await drain();
  const g = await api('GET', '/api/graph?user=carol');
  const p = g.persons.find((x) => x.name === name);
  if (!p) throw new Error(`test person ${name} not in carol's graph`);
  const before = await api('POST', '/api/find', { user: 'carol', name, person_id: p.id });
  const f = await api('POST', '/api/forget', { user: 'carol', person_id: p.id });
  let ex;
  for (let i = 0; i < 60; i++) {
    ex = await api('GET', `/api/execution?arn=${encodeURIComponent(f.execution_arn)}`);
    if (ex.status !== 'RUNNING') break;
    await sleep(3000);
  }
  const audit = await api('GET', `/api/audit?id=${encodeURIComponent(f.audit_id)}`);
  await sleep(15000);
  const after = await api('POST', '/api/find', { user: 'carol', name, person_id: p.id });
  const n = (x) => ({
    neptune_nodes_with_text: x.neptune.nodes_with_text.length, neptune_person_node: x.neptune.person_node.length,
    neptune_alias_lookup: x.neptune.alias_lookup.length, opensearch_docs_tagged: x.opensearch.docs_tagged_person_id.length,
    opensearch_bm25_hits: x.opensearch.bm25_hits_containing_name.length,
    agentcore_person_records: x.agentcore.records_in_person_namespace, agentcore_raw_events_with_name: x.agentcore.raw_events_containing_name,
    cache_keys: x.cache_keys.length,
  });
  const a = n(after);
  const g2 = await api('GET', '/api/graph?user=carol');
  ok('4_delete', ex.status === 'SUCCEEDED' && audit.item?.status === 'SUCCEEDED' && Object.values(a).every((v) => v === 0)
    && !g2.persons.some((x) => x.id === p.id), {
    input: { ...input, person: name, person_id: p.id }, audit_id: f.audit_id, execution_status: ex.status,
    steps: ex.steps.map((s) => s.state), before: n(before), after: a, audit: audit.item,
    carol_persons_after: g2.persons.map((x) => x.name),
  });
}

report.finished_at = new Date().toISOString();
report.all_pass = Object.values(report.checks).every((c) => c.pass);
await writeFile(OUT, JSON.stringify(report, null, 1) + '\n');
console.log('->', OUT.pathname, 'all_pass =', report.all_pass);
