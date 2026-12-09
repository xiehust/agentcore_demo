import './style.css';
import { ASK_PRESETS, CHAT_PRESETS, USERS, conversations, durations, llmCalls, relZh, result, resultNames } from './data.js';
import { expansion } from './expansion.js';
import { dateRange, drawGraph, drawTimeline, today, validAt } from './graphview.js';
import { renderIntro } from './intro.js';

// ---------- small DOM helpers (all text goes through textContent) ----------
export function h(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'class') e.className = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat()) if (c !== null && c !== undefined && c !== false) e.append(c instanceof Node ? c : String(c));
  return e;
}
function newSvg(cls) { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('class', cls); return s; }

// Minimal markdown for answers: escape first, then bold and line breaks.
function md(text) {
  const box = h('div', { class: 'answer' });
  for (const line of String(text || '').split('\n')) {
    const p = h(/^\s*[-*]\s/.test(line) ? 'li' : 'p');
    line.replace(/^\s*[-*]\s/, '').split(/(\*\*[^*]+\*\*)/).forEach((part) => {
      if (/^\*\*[^*]+\*\*$/.test(part)) p.append(h('strong', {}, part.slice(2, -2)));
      else if (part) p.append(part);
    });
    if (line.trim()) box.append(p);
  }
  return box;
}
const table = (head, rows) => h('table', {}, h('thead', {}, h('tr', {}, head.map((x) => h('th', {}, x)))),
  h('tbody', {}, rows.map((r) => h('tr', {}, r.map((c) => h('td', {}, c))))));
const badge = (t, cls = '') => h('span', { class: `badge ${cls}` }, t);
const card = (title, ...kids) => h('section', { class: 'card' }, title ? h('h3', {}, title) : null, ...kids);
const col = () => document.querySelector('#view .col') || h('div');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ---------- API ----------
async function api(method, path, body) {
  const r = await fetch(path, {
    method, headers: { 'Content-Type': 'application/json', 'x-portal': '1' },
    body: body ? JSON.stringify(body) : undefined,
  });
  const j = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
  if (!r.ok || j.error) throw new Error(j.error || `HTTP ${r.status}`);
  return j;
}

// ---------- app state ----------
const S = { live: false, replay: false, tab: 'intro' };
const TABS = [
  ['intro', '介绍'], ['write', '① 写入对话'], ['ask', '② 提问'], ['graph', '③ 关系图'], ['delete', '④ 级联删除'],
];
const view = document.getElementById('view');

function renderTabs() {
  const nav = document.getElementById('tabs');
  nav.replaceChildren(...TABS.map(([k, label]) => h('button', {
    class: S.tab === k ? 'tab on' : 'tab', onclick: () => { S.tab = k; render(); },
  }, label)));
}

function render() {
  renderTabs();
  const fn = { intro: () => renderIntro(h, { live: S.live }), write: writeView, ask: askView, graph: graphView, delete: deleteView }[S.tab];
  view.replaceChildren(fn());
}

function modeNote() {
  return S.replay
    ? h('div', { class: 'note replay' }, '示例回放：展示 2026-12-09 实跑保存在 results/ 里的结果，不调用 AWS。')
    : h('div', { class: 'note live' }, '实时模式：请求经本地 Node 中间件调用已部署的 us-west-2 资源，会产生少量 Bedrock / Lambda 费用。');
}
const userSelect = (value, onchange) => h('select', { onchange: (e) => onchange(e.target.value) },
  USERS.map((u) => h('option', { value: u.user, selected: u.user === value }, `${u.user}（租户 ${u.tenant}）`)));

// ======================= ① 写入 =======================
const W = { user: 'alice', text: '', at: '', log: [], busy: false };

function writeView() {
  if (S.replay) return writeReplay();
  const out = h('div', { class: 'col' });
  const ta = h('textarea', { rows: 4, placeholder: '用户对 App 说的一段话，例如：今天新同事王磊入职了……' }, W.text);
  ta.addEventListener('input', () => { W.text = ta.value; });
  const at = h('input', { type: 'text', placeholder: '可选，模拟消息时间，如 2026-12-09T08:00:00Z', value: W.at });
  at.addEventListener('input', () => { W.at = at.value.trim(); });
  const btn = h('button', { class: 'primary', disabled: W.busy, onclick: () => doWrite(out, btn) }, W.busy ? '处理中…' : '写入');
  return h('div', {},
    modeNote(),
    h('div', { class: 'grid2' },
      card('写入一段对话',
        h('p', { class: 'muted' }, '身份来自 Cognito ID token 里的 custom:tenant 和 cognito:username，payload 里不带租户。'),
        h('label', {}, '用户 ', userSelect(W.user, (v) => { W.user = v; })),
        ta, at,
        h('div', { class: 'presets' }, '示例：', CHAT_PRESETS.map((p) => h('button', {
          class: 'chip', onclick: () => { W.user = p.user; W.text = p.text; render(); },
        }, `${p.user}：${p.text.slice(0, 14)}…`))),
        btn),
      card('写入链路（异步）', pipelineSteps(W.stage))),
    out);
}

const STAGES = ['Runtime：CreateEvent 写 AgentCore Memory', 'SQS FIFO（按用户分组）', 'EventBridge Pipes',
  'Express：Load → Extract → Resolve → WriteGraph → Index', '图、索引、记录已更新'];
function pipelineSteps(stage = -1) {
  return h('ol', { class: 'steps' }, STAGES.map((s, i) => h('li', { class: i < stage ? 'done' : i === stage ? 'doing' : '' }, s)),
    h('p', { class: 'muted small' }, '进度按 SQS 队列深度判断：消息被 Pipe 取走后不可见，workflow 结束后删除。'));
}

async function doWrite(out, btn) {
  if (!W.text.trim()) return;
  W.busy = true; btn.disabled = true; btn.textContent = '处理中…';
  out.replaceChildren(card('进度', h('p', {}, '读取写入前的图快照…')));
  const t0 = Date.now();
  try {
    const before = await api('GET', `/api/graph?user=${W.user}`);
    W.stage = 0; render();
    const res = await api('POST', '/api/chat', { user: W.user, text: W.text, occurred_at: W.at || undefined });
    W.stage = 1; render();
    const o = col();
    const prog = h('p', {}, '已入队，等待 workflow…');
    o.replaceChildren(card('Runtime 返回', h('pre', {}, JSON.stringify(res, null, 1))), card('进度', prog));
    let idle = 0, polls = 0;
    while (idle < 2 && polls < 60) {
      await sleep(4000); polls++;
      const q = await api('GET', '/api/pipeline');
      prog.textContent = `第 ${polls} 次轮询：排队 ${q.queued}，处理中 ${q.in_flight}，DLQ ${q.dlq}（已 ${Math.round((Date.now() - t0) / 1000)} s）`;
      if (q.in_flight > 0) { W.stage = 3; idle = 0; } else if (q.queued === 0) idle++;
      document.querySelectorAll('#view .steps li').forEach((li, i) => { li.className = i < W.stage ? 'done' : i === W.stage ? 'doing' : ''; });
    }
    const after = await api('GET', `/api/graph?user=${W.user}`);
    W.stage = 4; W.text = '';
    render();
    col().replaceChildren(
      card('Runtime 返回', h('pre', {}, JSON.stringify(res, null, 1))),
      card(`图的变化（${W.user}，用时 ${Math.round((Date.now() - t0) / 1000)} s）`, graphDiff(before, after)));
  } catch (e) {
    W.stage = -1;
    col().replaceChildren(card('出错', h('p', { class: 'err' }, e.message)));
  } finally {
    W.busy = false;
    const b = document.querySelector('#view button.primary');
    if (b) { b.disabled = false; b.textContent = '写入'; }
  }
}

export function graphDiff(a, b) {
  const ids = new Set(a.persons.map((p) => p.id));
  const newP = b.persons.filter((p) => !ids.has(p.id));
  const goneP = a.persons.filter((p) => !b.persons.some((x) => x.id === p.id));
  const aliasAdds = b.persons.flatMap((p) => {
    const old = a.persons.find((x) => x.id === p.id);
    return old ? p.aliases.filter((x) => !old.aliases.includes(x)).map((x) => `${p.name} ← ${x}`) : [];
  });
  const relA = new Map(a.relations.map((r) => [r.id, r]));
  const newR = b.relations.filter((r) => !relA.has(r.id));
  const closed = b.relations.filter((r) => relA.has(r.id) && !relA.get(r.id).valid_to && r.valid_to);
  const mentions = b.relations.filter((r) => relA.has(r.id) && relA.get(r.id).mentions !== r.mentions);
  const merges = (b.merge_logs || []).filter((m) => !(a.merge_logs || []).some((x) => x.id === m.id));
  const rows = [
    ['新人物', newP.map((p) => `${p.name}（${p.id}）`).join('、') || '无'],
    ['被合并/删除的人物', goneP.map((p) => p.name).join('、') || '无'],
    ['新别名', aliasAdds.join('、') || '无'],
    ['新关系边', newR.map((r) => `${r.from_name}→${r.to_name}：${relZh(r.type)}（${r.valid_from}${r.valid_to ? ' ~ ' + r.valid_to : ' 起'}）`).join('；') || '无'],
    ['被置失效的边', closed.map((r) => `${r.from_name}→${r.to_name}：${relZh(r.type)}，valid_to=${r.valid_to}`).join('；') || '无'],
    ['提及次数变化', mentions.map((r) => `${r.to_name}·${relZh(r.type)} ${relA.get(r.id).mentions}→${r.mentions}`).join('；') || '无'],
    ['合并日志', merges.map((m) => `${m.dropped_name} 并入 ${m.kept}（${m.confidence}）`).join('；') || '无'],
  ];
  return h('div', {}, table(['项目', '变化'], rows),
    h('p', { class: 'muted small' }, '去「③ 关系图」可以看完整的图和时间轴。'));
}

function writeReplay() {
  const msgs = conversations.messages;
  const rows = msgs.map((m, i) => {
    const r = result(`01_write_${String(i + 1).padStart(2, '0')}_${m.user}.json`) || {};
    return [String(i + 1), m.user, m.occurred_at, m.text, r.stored?.memory_event_id || '', `${r.secs ?? ''} s`];
  });
  const merge = [1, 2, 3].map((i) => result(`06_merge_write_${i}.json`));
  return h('div', {}, modeNote(),
    h('div', { class: 'grid2' },
      card('写入链路（异步）', pipelineSteps(5)),
      card('实测', h('pre', {}, `Express workflow ${durations.trim()}\n\n${llmCalls.trim()}`))),
    card('12 条合成对话的写入结果（results/01_write_*.json）',
      h('p', { class: 'muted' }, 'Runtime 只负责写 AgentCore Memory 和投 SQS，所以 chat 调用 0.3 ~ 2 s 就返回；抽取、实体解析、写图在后台 workflow 里完成。'),
      table(['#', '用户', 'occurred_at', '内容', 'memory_event_id', 'Runtime 耗时'], rows)),
    card('合并测试（results/06_merge_*）',
      h('p', {}, 'carol 先说「小陈帮我修电脑」，再说「陈晨是新来的实习生」，两人被分开建；第 3 条「帮我修电脑的小陈就是陈晨」触发合并。'),
      graphDiff(result('06_merge_graph_before.json'), result('06_merge_graph_after.json')),
      h('details', {}, h('summary', {}, '3 条写入的 Runtime 返回'), h('pre', {}, JSON.stringify(merge, null, 1)))));
}

// ======================= ② 提问 =======================
const A = { user: 'alice', q: '', res: null, busy: false, replayFile: '03_ask_01_alice.json' };

function askView() {
  if (S.replay) {
    const names = resultNames().filter((n) => n.startsWith('03_ask_') || n.startsWith('04_ask_after_delete'));
    const r = result(A.replayFile);
    const g = result(A.replayFile.startsWith('04_') ? '04_graph_alice_after_delete.json' : `02_graph_${r.user}.json`);
    const res = { ...r, expansion: g && g.persons ? expansion(g, r) : null };
    return h('div', {}, modeNote(),
      card('选择一次已保存的提问',
        h('select', { onchange: (e) => { A.replayFile = e.target.value; render(); } },
          names.map((n) => { const x = result(n); return h('option', { value: n, selected: n === A.replayFile }, `${n} · ${x.user}：${x.question || questionOf(n)}`); })),
        h('p', { class: 'muted small' }, '04_ask_after_delete_* 是删除李娜之后的提问。图扩展用同一轮保存的图快照重算。')),
      askResult(res));
  }
  const inp = h('input', { type: 'text', value: A.q, placeholder: '例如：我现在和王磊是什么关系？' });
  inp.addEventListener('input', () => { A.q = inp.value; });
  inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') doAsk(); });
  return h('div', {}, modeNote(),
    card('提问',
      h('div', { class: 'row' }, userSelect(A.user, (v) => { A.user = v; A.res = null; render(); }), inp,
        h('button', { class: 'primary', disabled: A.busy, onclick: doAsk }, A.busy ? '查询中…' : '提问')),
      h('div', { class: 'presets' }, '示例：', (ASK_PRESETS[A.user] || []).map((q) => h('button', { class: 'chip', onclick: () => { A.q = q; render(); } }, q)))),
    A.err ? card('出错', h('p', { class: 'err' }, A.err)) : null,
    A.res ? askResult(A.res) : h('p', { class: 'muted' }, '一次提问约 5 ~ 10 s：Haiku 理解问题 → 召回 → 图扩展 → 重排 → Sonnet 生成答案。'));
}
const QUESTIONS = { '04_ask_after_delete_1.json': '我和李娜是什么关系？', '04_ask_after_delete_2.json': '我前女友送过我什么？', '04_ask_after_delete_3.json': '我和李娜是什么关系？（缓存路径）' };
const questionOf = (n) => QUESTIONS[n] || '';

async function doAsk() {
  if (!A.q.trim() || A.busy) return;
  A.busy = true; A.err = null; render();
  try { A.res = await api('POST', '/api/ask', { user: A.user, question: A.q }); A.res.question = A.q; } catch (e) { A.err = e.message; }
  A.busy = false; render();
}

function timingBar(t) {
  if (!t) return null;
  const keys = Object.keys(t); let prev = 0;
  const total = t[keys.at(-1)] || 1;
  const segs = keys.map((k) => { const d = Math.max(t[k] - prev, 0); prev = t[k]; return [k, d]; });
  const ZH = { understand: '理解问题', resolve: '人物解析', recall: '召回', expand: '图扩展', rerank: '重排', answer: '生成答案' };
  return h('div', {}, h('div', { class: 'tbar' }, segs.map(([k, d], i) => h('span', {
    class: `seg s${i}`, style: `width:${(100 * d) / total}%`, title: `${ZH[k] || k} ${d.toFixed(2)} s`,
  }))), h('p', { class: 'small muted' }, segs.map(([k, d]) => `${ZH[k] || k} ${d.toFixed(2)} s`).join(' · '), ` · 合计 ${total} s`));
}

function askResult(r) {
  if (r.error) return card('Runtime 返回错误', h('p', { class: 'err' }, r.error));
  const u = r.understanding || {};
  const ex = r.expansion;
  const relRow = (x) => [`${x.from_name} → ${x.to_name}`, relZh(x.type), `${x.valid_from} ~ ${x.valid_to || '至今'}`,
    x.valid_at_as_of ? badge('有效', 'ok') : badge('已失效', 'dead'), x.fact || ''];
  const maxScore = Math.max(...(r.ranked_people || []).map((p) => p.score), 0.0001);
  return h('div', {},
    card(`回答（${r.user} · 租户 ${r.tenant} · ${r.secs} s）`, md(r.answer), timingBar(r.timings)),
    card('1. 理解问题与人物解析',
      table(['字段', '值'], [
        ['提到的称呼', (u.mentions || []).join('、') || '（无）'], ['as_of', r.as_of], ['意图', u.intent || ''],
        ['检索改写', u.search_query || ''],
        ['解析到的人物', (r.matched || []).map((m) => `${m.mention} → ${m.person_id}`).join('、') || '（无，按全部联系人排序）'],
        ['画像缓存（Valkey）', r.cache ? `命中 ${r.cache.hit}，未命中 ${r.cache.miss}` : ''],
      ])),
    h('div', { class: 'grid2' },
      card('2. 混合召回（向量 + BM25，RRF 融合）',
        (r.evidence || []).length ? h('ol', { class: 'evidence' }, r.evidence.map((e) => h('li', {},
          e.via.map((v) => badge(v === 'vector' ? '向量' : 'BM25', v)), ' ', h('span', { class: 'muted small' }, e.when), h('div', {}, e.text))))
          : h('p', { class: 'muted' }, '没有召回结果'),
        Object.keys(r.agentcore_memory || {}).length ? h('div', {}, h('h4', {}, 'AgentCore Memory 人物 namespace 记录'),
          Object.entries(r.agentcore_memory).map(([k, v]) => h('div', {}, h('strong', {}, k), h('ul', {}, v.map((x) => h('li', {}, x)))))) : null),
      card('3. 1-2 跳 openCypher 图扩展',
        ex ? h('div', {},
          h('p', { class: 'small muted' }, `种子人物：${ex.seeds.join('、') || '无'}；按 as_of=${ex.as_of} 判断有效性。`),
          h('h4', {}, `1 跳：我 → 种子人物（${ex.hop1.length}）`), ex.hop1.length ? table(['边', '关系', '有效区间', '', '事实'], ex.hop1.map(relRow)) : h('p', { class: 'muted' }, '无'),
          h('h4', {}, `2 跳：种子人物 ↔ 其他人（${ex.hop2.length}）`), ex.hop2.length ? table(['边', '关系', '有效区间', '', '事实'], ex.hop2.map(relRow)) : h('p', { class: 'muted' }, '无'))
          : h('p', { class: 'muted' }, '无图扩展数据'))),
    card('4. 重排：score = (0.35·相关度 + 0.45·亲密度 + 0.2·PageRank) × 有效系数 × 负面系数',
      h('p', { class: 'small muted' }, '在 as_of 时刻没有有效关系的 ×0.3；有效关系是前任/绝交的 ×0.2。'),
      table(['人物', 'score', '亲密度', 'PageRank', '社区', '有效关系', '失效关系'], (r.ranked_people || []).map((p) => [
        h('span', {}, p.name, p.matched ? badge('命中', 'ok') : ''),
        h('div', { class: 'scorebar' }, h('span', { style: `width:${(100 * p.score) / maxScore}%` }), String(p.score)),
        String(p.closeness), String(p.pagerank), String(p.community ?? ''), p.valid.join('、'), p.past.join('、')]))));
}

// ======================= ③ 关系图 =======================
const G = { user: 'alice', g: null, asOf: today(), pick: null, snap: '02_graph_alice.json', err: null, loading: false };
const SNAPS = {
  '02_graph_alice.json': 'alice：写入 10 条消息、跑完算法后', '02_graph_carol.json': 'carol（同租户，独立的王磊）',
  '02_graph_bob.json': 'bob（另一租户）', '06_merge_graph_before.json': 'carol：合并前（小陈、陈晨分开）',
  '06_merge_graph_after.json': 'carol：合并后', '04_graph_alice_after_delete.json': 'alice：删除李娜之后',
};

function graphView() {
  let g = G.g;
  const head = [];
  if (S.replay) {
    g = result(G.snap);
    head.push(h('select', { onchange: (e) => { G.snap = e.target.value; G.pick = null; render(); } },
      Object.entries(SNAPS).map(([k, v]) => h('option', { value: k, selected: k === G.snap }, `${k} · ${v}`))));
  } else {
    head.push(userSelect(G.user, (v) => { G.user = v; G.g = null; G.pick = null; loadGraph(); }),
      h('button', { onclick: loadGraph, disabled: G.loading }, G.loading ? '读取中…' : '刷新'));
    if (!g && !G.loading && !G.err) { loadGraph(); }
  }
  if (!g || !g.persons) {
    return h('div', {}, modeNote(), card('关系图', h('div', { class: 'row' }, head),
      G.err ? h('p', { class: 'err' }, G.err) : h('p', { class: 'muted' }, g && !g.persons ? '该快照没有人物（用户已被删除）。' : '读取中…（Lambda inspect，只读）')));
  }
  const { min, max } = dateRange(g);
  const days = Math.round((Date.parse(max) - Date.parse(min)) / 864e5);
  const slider = h('input', { type: 'range', min: 0, max: days, value: Math.min(Math.round((Date.parse(G.asOf) - Date.parse(min)) / 864e5), days) });
  const dateLabel = h('strong', {}, G.asOf);
  const gsvg = newSvg('graph'), tsvg = newSvg('timeline');
  const side = h('div', { class: 'side' });
  const redraw = () => {
    drawGraph(gsvg, g, G.asOf, (p) => { G.pick = p; personPanel(side, g, p); });
    drawTimeline(tsvg, g, G.asOf);
  };
  slider.addEventListener('input', () => {
    G.asOf = new Date(Date.parse(min) + slider.value * 864e5).toISOString().slice(0, 10);
    dateLabel.textContent = G.asOf; redraw();
  });
  redraw();
  if (G.pick) personPanel(side, g, g.persons.find((p) => p.id === G.pick.id) || g.persons[0]);
  else side.append(h('p', { class: 'muted' }, '点一个人物看别名、关系历史和亲密度。'));
  const counts = (g.node_counts || []).map((c) => `${c.labels.join(':')} ${c.n}`).join(' · ');
  return h('div', {}, modeNote(),
    card('关系图', h('div', { class: 'row' }, head, h('span', {}, '查看时点 '), slider, dateLabel,
      h('button', { class: 'chip', onclick: () => { G.asOf = today(); render(); } }, '今天')),
    h('p', { class: 'small muted' }, `节点：${counts}`),
    h('div', { class: 'legend small' }, h('span', { class: 'lg live' }, '该时点有效的关系'), h('span', { class: 'lg dead' }, '已失效 / 尚未开始'),
      h('span', { class: 'lg maybe' }, 'POSSIBLY_SAME（待确认是否同一人）'), h('span', {}, '圆的大小 = 亲密度，颜色 = Louvain 社区')),
    h('div', { class: 'graphwrap' }, gsvg, side)),
    card('双时间轴：每条 RELATION 边的有效区间（鼠标悬停看 recorded_at、invalidated_by、来源 episode）', tsvg),
    h('div', { class: 'grid2' },
      card('合并日志 MergeLog', (g.merge_logs || []).length ? table(['保留', '被并入', '置信度', '原因', '时间'],
        g.merge_logs.map((m) => [m.kept, `${m.dropped_name}（${m.dropped}）`, String(m.confidence), m.reason, m.at])) : h('p', { class: 'muted' }, '无')),
      card('POSSIBLY_SAME', (g.possibly_same || []).length ? table(['新人物', '候选', '置信度'],
        g.possibly_same.map((m) => [m.new_person, m.candidate, String(m.confidence)])) : h('p', { class: 'muted' }, '无'))));
}

async function loadGraph() {
  G.loading = true; G.err = null;
  try { G.g = await api('GET', `/api/graph?user=${G.user}`); } catch (e) { G.err = e.message; }
  G.loading = false;
  if (S.tab === 'graph') render();
}

function personPanel(side, g, p) {
  const rels = g.relations.filter((r) => r.to_name === p.name || r.from_name === p.name);
  side.replaceChildren(h('h4', {}, p.name, ' ', h('span', { class: 'muted small' }, p.id)),
    table(['', ''], [['别名', p.aliases.join('、')], ['亲密度', String(p.closeness)], ['PageRank', String(p.pagerank)],
      ['社区', String(p.community ?? '')], ['待确认', p.needs_confirmation ? '是' : '否']]),
    h('h4', {}, '关系历史'),
    h('ul', { class: 'hist' }, rels.map((r) => h('li', { class: validAt(r, G.asOf) ? '' : 'dead' },
      `${r.from_name}→${r.to_name} ${relZh(r.type)}：${r.valid_from} ~ ${r.valid_to || '至今'}`,
      r.invalidated_by ? h('div', { class: 'small muted' }, `被 ${r.invalidated_by} 置失效（${r.invalidated_at}）`) : null,
      h('div', { class: 'small' }, `“${r.fact}” · 提及 ${r.mentions} 次`)))));
}

// ======================= ④ 级联删除 =======================
const D = { user: 'carol', g: null, log: [], busy: false, err: null };
const TEST_NAMES = ['钱一鸣', '孙若溪', '周思远', '吴嘉怡', '郑浩然', '冯子涵'];

function deleteView() {
  if (S.replay) return deleteReplay();
  if (!D.g && !D.loading && !D.err) loadDel();
  const persons = D.g?.persons || [];
  return h('div', {}, modeNote(),
    h('div', { class: 'grid2' },
      card('第 1 步：写入一个测试人物（建议）',
        h('p', {}, '级联删除不可撤销。为了不破坏示例数据，先写入一条只提到新人物的消息，再删除这个人。'),
        h('div', { class: 'row' }, userSelect(D.user, (v) => { D.user = v; D.g = null; render(); }),
          h('button', { class: 'primary', disabled: D.busy, onclick: writeTestPerson }, D.busy ? '处理中…' : '写入测试人物'))),
      card('删除链路（Step Functions Standard）', h('ol', { class: 'steps' },
        ['AuditStart', 'Verify（核对人物归属）', 'DeleteGraph', 'DeleteSearch', 'DeleteMemory', 'InvalidateCache', 'Recompute', 'AuditFinish'].map((s) => h('li', {}, s))))),
    card(`第 2 步：选择 ${D.user} 的人物删除`,
      D.err ? h('p', { class: 'err' }, D.err) : null,
      persons.length ? table(['人物', 'personId', '别名', '亲密度', ''], persons.map((p) => [p.name, p.id, p.aliases.join('、'), String(p.closeness),
        h('button', { class: 'danger', disabled: D.busy, onclick: () => doDelete(p) }, '删除')])) : h('p', { class: 'muted' }, D.loading ? '读取中…' : '没有人物')),
    h('div', { id: 'del-out' }, D.log));
}

async function loadDel() {
  D.loading = true; D.err = null;
  try { D.g = await api('GET', `/api/graph?user=${D.user}`); } catch (e) { D.err = e.message; }
  D.loading = false;
  if (S.tab === 'delete') render();
}

function logCard(...kids) { const c = card(...kids); D.log.unshift(c); document.getElementById('del-out')?.prepend(c); return c; }

async function writeTestPerson() {
  const name = TEST_NAMES[Math.floor(Math.random() * TEST_NAMES.length)];
  const text = `今天在楼下遇到新搬来的邻居${name}，聊了几句，他是做室内设计的。`;
  D.busy = true; render();
  const p = h('p', {}, `写入：「${text}」`);
  logCard('写入测试人物', p);
  try {
    await api('POST', '/api/chat', { user: D.user, text });
    for (let i = 0, idle = 0; i < 60 && idle < 2; i++) {
      await sleep(4000);
      const q = await api('GET', '/api/pipeline');
      p.textContent = `写入：「${text}」 · 队列 ${q.queued}/${q.in_flight}`;
      idle = q.queued === 0 && q.in_flight === 0 ? idle + 1 : 0;
    }
    D.g = await api('GET', `/api/graph?user=${D.user}`);
    const hit = D.g.persons.find((x) => x.name === name);
    p.textContent = hit ? `已写入「${text}」，新人物 ${name} = ${hit.id}` : `已写入，但图里还没有 ${name}（抽取可能没认出人物），可稍后刷新。`;
  } catch (e) { p.textContent = `出错：${e.message}`; p.className = 'err'; }
  D.busy = false; render();
}

const countRows = (f) => [
  ['Neptune：含名字的节点', f.neptune.nodes_with_text.length], ['Neptune：关系边', f.neptune.relation_facts.length],
  ['Neptune：Person 节点', f.neptune.person_node.length], ['Neptune：别名查找', f.neptune.alias_lookup.length],
  ['OpenSearch：含名字的文档', f.opensearch.bm25_hits_containing_name.length], ['OpenSearch：带 personId 的文档', f.opensearch.docs_tagged_person_id.length],
  ['AgentCore：人物 namespace 记录', f.agentcore.records_in_person_namespace], ['AgentCore：原始 event 含名字', f.agentcore.raw_events_containing_name],
  ['Valkey：画像缓存 key', f.cache_keys.length],
];
function compareTable(before, after) {
  const a = countRows(before), b = after ? countRows(after) : null;
  return table(['位置', '删除前', '删除后'], a.map(([k, v], i) => [k, String(v), b ? h('span', { class: b[i][1] ? 'err' : 'ok' }, String(b[i][1])) : '…']));
}
function stepsTable(steps) {
  let prev = {};
  return table(['状态', '本步新增计数'], steps.map((s) => {
    const c = s.counts || {};
    const delta = Object.entries(c).filter(([k, v]) => prev[k] !== v).map(([k, v]) => `${k}=${v}`).join(', ');
    prev = c;
    return [s.state, delta || '—'];
  }));
}
const auditTable = (it) => table(['字段', '值'], Object.entries(it).sort().map(([k, v]) => [k, String(v)]));

async function doDelete(p) {
  if (!confirm(`确认级联删除 ${D.user} 的「${p.name}」（${p.id}）？图、索引、AgentCore Memory、缓存里的相关数据都会删除，不可撤销。`)) return;
  D.busy = true;
  const status = h('p', {}, '读取删除前各处的计数…');
  const box = h('div', {});
  logCard(`删除 ${p.name}（${p.id}）`, status, box);
  try {
    const before = await api('POST', '/api/find', { user: D.user, name: p.name, person_id: p.id });
    box.replaceChildren(compareTable(before));
    status.textContent = '调用 Runtime forget…';
    const f = await api('POST', '/api/forget', { user: D.user, person_id: p.id });
    if (f.error) throw new Error(f.error);
    let ex;
    for (let i = 0; i < 60; i++) {
      ex = await api('GET', `/api/execution?arn=${encodeURIComponent(f.execution_arn)}`);
      status.textContent = `workflow ${f.audit_id}：${ex.status}`;
      if (ex.status !== 'RUNNING') break;
      await sleep(3000);
    }
    const audit = await api('GET', `/api/audit?id=${encodeURIComponent(f.audit_id)}`);
    status.textContent = `workflow ${ex.status}，等 15 s 让 OpenSearch Serverless 刷新后复查…`;
    await sleep(15000);
    const after = await api('POST', '/api/find', { user: D.user, name: p.name, person_id: p.id });
    status.textContent = `完成：workflow ${ex.status}，审计 ${audit.item?.status}`;
    box.replaceChildren(compareTable(before, after), h('div', { class: 'grid2' },
      h('div', {}, h('h4', {}, 'Step Functions 各状态'), stepsTable(ex.steps)),
      h('div', {}, h('h4', {}, `DynamoDB 审计记录 ${f.audit_id}`), audit.item ? auditTable(audit.item) : h('p', { class: 'err' }, '没有审计记录'))));
  } catch (e) { status.textContent = `出错：${e.message}`; status.className = 'err'; }
  D.busy = false; D.g = null; loadDel();
}

function deleteReplay() {
  const hist = result('04_delete_lina_history.json').map((e) => ({ state: e.state, counts: JSON.parse(e.output).counts }));
  const audit = Object.fromEntries(Object.entries(result('04_audit_lina.json').Item).map(([k, v]) => [k, Object.values(v)[0]]));
  const mismatch = result('04_delete_mismatch_execution.json');
  return h('div', {}, modeNote(),
    card('alice 删除「李娜」（p-f0f08e1883b6）', h('pre', {}, JSON.stringify(result('04_forget_lina.json'), null, 1)),
      compareTable(result('04_before_delete_lina.json'), result('04_after_delete_lina.json')),
      h('div', { class: 'grid2' }, h('div', {}, h('h4', {}, 'Step Functions 各状态'), stepsTable(hist)),
        h('div', {}, h('h4', {}, 'DynamoDB 审计记录'), auditTable(audit)))),
    h('div', { class: 'grid2' },
      card('删除后再问', ['04_ask_after_delete_1.json', '04_ask_after_delete_2.json'].map((n) => h('div', {}, h('strong', {}, questionOf(n)), md(result(n).answer)))),
      card('越权与重复删除', table(['场景', '结果'], [
        ['bob 让 Runtime 删除 alice 的人物', JSON.stringify(result('04_forget_cross_tenant_by_bob.json').error)],
        ['管理员传错 owner（globex/bob）', `${mismatch.status} · ${mismatch.error}`],
        ['再次删除李娜', JSON.stringify(result('04_forget_lina_again.json').error)],
      ]))));
}

// ---------- boot ----------
const toggle = document.getElementById('replay-toggle');
toggle.addEventListener('change', () => { S.replay = toggle.checked; render(); });

async function boot() {
  const dot = document.getElementById('status-dot'), txt = document.getElementById('status-text');
  render();
  try {
    const s = await api('GET', '/api/status');
    S.live = s.live;
    dot.className = s.live ? 'dot ok' : 'dot bad';
    txt.textContent = s.live ? `已连接 ${s.region} · 图 ${s.graph_status}` : `资源不可用：${s.error || ''}`;
  } catch (e) {
    S.live = false; dot.className = 'dot bad'; txt.textContent = `资源不可用（${e.message.slice(0, 60)}）`;
  }
  if (!S.live) { S.replay = true; toggle.checked = true; toggle.disabled = true; }
  render();
}
boot();
