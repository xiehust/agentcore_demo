// Hand-drawn SVG views of one user's relationship graph: a radial node-link
// diagram (edges valid at the chosen date are solid, others dashed) and a
// bi-temporal timeline with one bar per RELATION edge.
import { relZh } from './data.js';

const NS = 'http://www.w3.org/2000/svg';
const COLORS = ['#2563eb', '#16a34a', '#db2777', '#ea580c', '#7c3aed', '#0891b2', '#ca8a04', '#64748b'];

function el(tag, attrs = {}, text) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}

export const today = () => new Date().toISOString().slice(0, 10);
export const validAt = (r, d) => r.valid_from <= d && (!r.valid_to || r.valid_to > d);

export function drawGraph(svg, g, asOf, onPick) {
  svg.replaceChildren();
  const W = 640, H = 460, cx = W / 2, cy = H / 2;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const direct = g.persons.filter((p) => g.relations.some((r) => r.from_name === '我' && r.to_name === p.name));
  const others = g.persons.filter((p) => !direct.includes(p));
  const pos = new Map([['我', { x: cx, y: cy }]]);
  direct.forEach((p, i) => {
    const a = (2 * Math.PI * i) / Math.max(direct.length, 1) - Math.PI / 2;
    pos.set(p.name, { x: cx + 150 * Math.cos(a), y: cy + 150 * Math.sin(a), a });
  });
  others.forEach((p, i) => {
    const r = g.relations.find((x) => x.from_name === p.name || x.to_name === p.name);
    const nb = r && pos.get(r.from_name === p.name ? r.to_name : r.from_name);
    const a = nb?.a ?? (2 * Math.PI * i) / Math.max(others.length, 1);
    pos.set(p.name, { x: cx + 205 * Math.cos(a + 0.35), y: cy + 205 * Math.sin(a + 0.35), a });
  });

  // group edges by unordered pair
  const pairs = new Map();
  for (const r of g.relations) {
    if (!pos.has(r.from_name) || !pos.has(r.to_name)) continue;
    const k = [r.from_name, r.to_name].sort().join('|');
    if (!pairs.has(k)) pairs.set(k, []);
    pairs.get(k).push(r);
  }
  const edges = el('g');
  const labels = el('g');
  for (const rs of pairs.values()) {
    const a = pos.get(rs[0].from_name), b = pos.get(rs[0].to_name);
    const live = rs.some((r) => validAt(r, asOf));
    edges.append(el('line', { x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: live ? 'edge live' : 'edge dead' }));
    const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
    const t = el('text', { x: mx, y: my - 7 * (rs.length - 1), class: 'edge-label' });
    rs.forEach((r, i) => {
      const live = validAt(r, asOf);
      const s = el('tspan', { x: mx, dy: i ? 15 : 0, class: live ? 'rel-live' : 'rel-dead' }, live ? relZh(r.type) : `（${relZh(r.type)}）`);
      t.append(s);
    });
    labels.append(t);
  }
  for (const m of g.possibly_same || []) {
    const a = pos.get(m.new_person), b = pos.get(m.candidate);
    if (a && b) edges.append(el('line', { x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: 'edge maybe' }));
  }
  svg.append(edges, labels);

  const nodes = el('g');
  const self = el('g', { class: 'node self' });
  self.append(el('circle', { cx, cy, r: 22 }), el('text', { x: cx, y: cy + 5 }, '我'));
  nodes.append(self);
  for (const p of g.persons) {
    const { x, y } = pos.get(p.name);
    const r = 12 + 18 * (p.closeness || 0);
    const n = el('g', { class: 'node', tabindex: 0, role: 'button' });
    n.append(el('circle', { cx: x, cy: y, r, fill: COLORS[(p.community ?? 7) % COLORS.length] }));
    n.append(el('text', { x, y: y + r + 14, class: 'name' }, p.name));
    const al = (p.aliases || []).filter((a) => a !== p.name);
    if (al.length) n.append(el('text', { x, y: y + r + 27, class: 'alias' }, `别名：${al.join('、')}`));
    n.addEventListener('click', () => onPick?.(p));
    n.addEventListener('keydown', (e) => { if (e.key === 'Enter') onPick?.(p); });
    nodes.append(n);
  }
  svg.append(nodes);
}

export function drawTimeline(svg, g, asOf) {
  svg.replaceChildren();
  const rels = [...g.relations].sort((a, b) => (a.to_name + a.valid_from).localeCompare(b.to_name + b.valid_from));
  const W = 900, rowH = 26, top = 30, left = 170, right = 20;
  const H = top + rowH * rels.length + 20;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const end = [today(), asOf, ...rels.map((r) => r.valid_to || '')].sort().pop();
  const start = rels.map((r) => r.valid_from).sort()[0] || today();
  const t0 = Date.parse(start) - 30 * 864e5, t1 = Date.parse(end) + 30 * 864e5;
  const x = (d) => left + ((Date.parse(d) - t0) / (t1 - t0)) * (W - left - right);
  // month ticks every quarter
  const d = new Date(t0); d.setUTCDate(1);
  while (d.getTime() < t1) {
    if (d.getUTCMonth() % 3 === 0) {
      const iso = d.toISOString().slice(0, 10), xx = x(iso);
      svg.append(el('line', { x1: xx, y1: top - 8, x2: xx, y2: H - 10, class: 'tick' }));
      svg.append(el('text', { x: xx + 2, y: top - 12, class: 'tick-label' }, iso.slice(0, 7)));
    }
    d.setUTCMonth(d.getUTCMonth() + 1);
  }
  rels.forEach((r, i) => {
    const y = top + i * rowH;
    const live = validAt(r, asOf);
    const closed = !!r.valid_to;
    svg.append(el('text', { x: left - 8, y: y + 15, class: 'row-label' }, `${r.from_name} → ${r.to_name} · ${relZh(r.type)}`));
    const x1 = x(r.valid_from), x2 = x(r.valid_to || end);
    const bar = el('rect', { x: x1, y: y + 4, width: Math.max(x2 - x1, 3), height: 14, rx: 3, class: `bar ${live ? 'live' : closed ? 'closed' : 'future'}` });
    const tip = `${relZh(r.type)}：${r.valid_from} ~ ${r.valid_to || '至今'}\n记录于 ${r.recorded_at}` +
      (r.invalidated_at ? `\n失效于 ${r.invalidated_at}，被 ${r.invalidated_by} 取代` : '') +
      `\n来源 episode：${r.source_episode}，提及 ${r.mentions} 次\n“${r.fact}”`;
    bar.append(el('title', {}, tip));
    svg.append(bar);
    if (closed) svg.append(el('text', { x: x2 + 4, y: y + 15, class: 'end-label' }, `${r.valid_to} 失效`));
  });
  const xa = x(asOf);
  svg.append(el('line', { x1: xa, y1: top - 8, x2: xa, y2: H - 10, class: 'asof' }));
  svg.append(el('text', { x: xa - 3, y: H - 2, class: 'asof-label', 'text-anchor': 'end' }, `查看时点 ${asOf}`));
}

export function dateRange(g) {
  const ds = g.relations.flatMap((r) => [r.valid_from, r.valid_to]).filter(Boolean).sort();
  return { min: ds[0] || today(), max: [today(), ds.at(-1) || today()].sort().pop() };
}
