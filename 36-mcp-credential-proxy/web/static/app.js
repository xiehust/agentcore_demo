// 只用 textContent / createElement 渲染，不拼 HTML。
const $ = (s, root = document) => root.querySelector(s);
const el = (tag, props = {}, ...kids) => {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k === 'class' ? node.className = v : k.startsWith('on') ? node.addEventListener(k.slice(2), v) : node.setAttribute(k, v);
  node.append(...kids.filter(k => k != null));
  return node;
};

const PROVIDERS = {
  feishu: { title: '飞书云文档', about: '搜索和阅读你有权限的飞书文档，只读。' },
  acme: { title: 'Acme 订单服务', about: '示例第三方服务，用静态 API key 查订单，只读。' },
};
const STATUS = { unbound: '未绑定', app_saved: '待授权', active: '可用', rebind_required: '需重新绑定' };
const ROUTE = [['本机网页', '登录令牌'], ['Runtime Agent', '登录令牌'], ['Gateway', '登录令牌'], ['拦截器', '取出凭证'], ['第三方 MCP', '收到凭证']];
const SUGGEST = ['列出我的 Acme 订单', '搜索我飞书里关于周报的文档'];

class ApiError extends Error { constructor(status, message) { super(message); this.status = status; } }
async function api(path, options = {}) {
  const r = await fetch('/api' + path, { ...options, headers: { 'X-Requested-With': 'mcp-cred', ...(options.body ? { 'Content-Type': 'application/json' } : {}) } });
  if (r.ok) return r;
  const body = await r.json().catch(() => ({}));
  if (r.status === 401 && path !== '/login') { showLogin(); throw new ApiError(401, '登录已过期，请重新登录'); }
  throw new ApiError(r.status, body.message || '请求失败，请稍后重试');
}
const send = (method, path, body) => api(path, { method, body: body && JSON.stringify(body) }).then(r => r.json());

let toastTimer;
function toast(text) { const t = $('#toast'); t.textContent = text; t.hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(() => t.hidden = true, 5000); }

function drawRoute(root) {
  root.replaceChildren(...ROUTE.map(([name, holds], i) => {
    const s = el('div', { class: 'stop' + (i > 2 ? ' has-key' : '') + (i === 3 ? ' from-key' : '') }, el('b', {}, name), el('span', {}, holds));
    s.style.setProperty('--i', i);
    return s;
  }));
}

// ---------- 登录 ----------
function showLogin() { $('#app').hidden = true; $('#login').hidden = false; $('#login-form').password.value = ''; }
async function showApp(user) { $('#login').hidden = true; $('#app').hidden = false; $('#who').textContent = user; drawEmpty(); await Promise.all([loadCards(), send('POST', '/chat/reset').catch(() => {})]); }
$('#login-form').addEventListener('submit', async e => {
  e.preventDefault();
  const f = e.target, btn = $('button', f), err = $('.form-error', f);
  btn.disabled = true; err.textContent = '';
  try { const s = await send('POST', '/login', { username: f.username.value, password: f.password.value }); f.password.value = ''; await showApp(s.user); }
  catch (x) { err.textContent = x.message; }
  finally { btn.disabled = false; }
});
$('#logout').addEventListener('click', async () => { await send('POST', '/logout').catch(() => {}); showLogin(); });

// ---------- 凭证 ----------
let editing = null;
const date = s => s ? new Date(s * 1000).toLocaleString('zh-CN', { year: 'numeric', month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '';

async function loadCards() {
  try {
    const { credentials, feishu } = await send('GET', '/credentials');
    $('#cards').replaceChildren(...Object.keys(PROVIDERS).map(p => card(p, credentials[p] || { status: 'unbound' }, feishu)));
  } catch (x) { if (x.status !== 401) $('#cards').replaceChildren(el('p', { class: 'note' }, x.message)); }
}

const action = (label, cls, fn) => el('button', {
  type: 'button', class: cls, onclick: async e => {
    e.target.disabled = true;
    try { await fn(); } catch (x) { toast(x.message); } finally { e.target.disabled = false; }
  },
}, label);

function card(provider, c, feishu) {
  const meta = PROVIDERS[provider], bound = c.status !== 'unbound', isFeishu = provider === 'feishu';
  const box = el('article', { class: 'card', 'data-provider': provider },
    el('div', { class: 'card-head' }, el('h3', {}, meta.title), el('span', { class: `pill ${c.status}` }, STATUS[c.status] || c.status)),
    el('p', { class: 'hint' }, meta.about));
  if (c.message) box.append(el('p', { class: 'note' + (c.status === 'app_saved' ? ' info' : '') }, c.message));
  if (bound) {
    const facts = el('dl', { class: 'facts' });
    const add = (k, v) => v && facts.append(el('dt', {}, k), el('dd', {}, v));
    if (isFeishu) { add('应用 ID', c.app_id_mask); add('应用密钥', c.mask); add('授权到期', c.status === 'active' && date(c.refresh_expires_at)); } else add('API key', c.mask);
    add('更新时间', date(c.updated_at));
    box.append(facts);
  }
  if (!bound || editing === provider) box.append(form(provider, bound));
  else box.append(el('div', { class: 'row' },
    isFeishu ? action(c.status === 'active' ? '重新授权' : '去飞书授权', c.status === 'active' ? '' : 'primary', authorize) : null,
    action(isFeishu ? '更换应用' : '更换 key', '', async () => { editing = provider; await loadCards(); }),
    action('解除绑定', 'danger', async () => {
      if (!confirm(`解除绑定“${meta.title}”？保存的凭证会立即删除。`)) return;
      await send('DELETE', `/credentials/${provider}`); toast('已解除绑定，凭证已删除'); await loadCards();
    })));
  if (isFeishu && c.status !== 'active') box.append(guide(feishu));
  return box;
}

function form(provider, replacing) {
  const field = (name, label, type, hint) => el('label', {}, label, el('input', { name, type, required: '', autocomplete: 'off', spellcheck: 'false', ...(hint ? { placeholder: hint } : {}) }));
  const err = el('p', { class: 'form-error', role: 'alert' });
  const f = el('form', { autocomplete: 'off' },
    ...(provider === 'feishu' ? [field('app_id', '应用 ID（App ID）', 'text', 'cli_…'), field('app_secret', '应用密钥（App Secret）', 'password')] : [field('api_key', 'API key', 'password')]),
    el('div', { class: 'row' }, el('button', { class: 'primary', type: 'submit' }, '保存'),
      replacing ? el('button', { type: 'button', onclick: () => { editing = null; loadCards(); } }, '取消') : null), err);
  f.addEventListener('submit', async e => {
    e.preventDefault();
    const btn = $('button', f); btn.disabled = true; err.textContent = '';
    try {
      await send('PUT', `/credentials/${provider}`, Object.fromEntries(new FormData(f)));
      f.reset(); editing = null;
      toast(provider === 'feishu' ? '已保存，再点“去飞书授权”完成绑定' : '已保存，可以开始使用'); await loadCards();
    } catch (x) { err.textContent = x.message; btn.disabled = false; }
  });
  return f;
}

function guide(feishu) {
  if (!feishu) return null;
  return el('details', {}, el('summary', {}, '飞书应用要怎么配置'), el('ol', {},
    el('li', {}, '在飞书开放平台创建企业自建应用。'),
    el('li', {}, '“安全设置”里添加重定向 URL：', el('code', {}, feishu.redirect_uri)),
    el('li', {}, '“权限管理”里开通用户权限：', el('code', {}, feishu.scopes.join(' '))),
    el('li', {}, '发布应用，再把应用 ID 和密钥填到上面。')));
}

async function authorize() {
  const { authorize_url } = await send('POST', '/oauth/feishu/start');
  if (new URL(authorize_url).origin !== 'https://accounts.feishu.cn') throw new Error('授权地址异常，已停止跳转');
  location.assign(authorize_url);
}

// ---------- 聊天 ----------
const log = $('#log');
function drawEmpty() {
  log.replaceChildren(el('div', { class: 'empty' }, el('p', {}, '绑定凭证后，让 Agent 用你的身份去查。'),
    el('div', { class: 'row' }, ...SUGGEST.map(s => el('button', { type: 'button', onclick: () => ask(s) }, s)))));
}
$('#reset').addEventListener('click', async () => { if (busy) return; try { await send('POST', '/chat/reset'); drawEmpty(); } catch (x) { toast(x.message); } });

let busy = false;
const box = $('#ask textarea');
box.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); $('#ask').requestSubmit(); } });
box.addEventListener('input', () => { box.style.height = 'auto'; box.style.height = box.scrollHeight + 2 + 'px'; });
$('#ask').addEventListener('submit', e => { e.preventDefault(); const t = box.value.trim(); if (t && !busy) { box.value = ''; box.style.height = 'auto'; ask(t); } });

async function ask(prompt) {
  if (busy) return;
  busy = true; $('#ask button').disabled = true; $('#route').classList.add('live');
  $('.empty', log)?.remove();
  const out = el('div', { class: 'msg agent typing' });
  log.append(el('div', { class: 'msg user' }, prompt), out);
  const scroll = () => { log.scrollTop = log.scrollHeight; };
  scroll();
  let text = '', part = null; const tools = {};
  const on = {
    text(e) { if (!part) { part = el('div'); out.append(part); text = ''; } text += e.text; part.replaceChildren(...markdown(text)); },
    tool(e) {
      part = null;
      const [target, name] = e.name.split('___');
      const row = tools[e.id] || (tools[e.id] = el('div', {}, el('b', {}, PROVIDERS[target]?.title || target), el('code', {}, name || e.name), el('span', { class: 'state' })));
      if (!row.isConnected) out.append(row);
      row.className = 'tool ' + (e.status === 'running' ? '' : e.status);
      $('.state', row).textContent = { running: '调用中…', ok: '已完成，凭证由拦截器注入', error: '未成功' }[e.status];
      if (e.status === 'error') loadCards();
    },
    error(e) { out.append(el('p', { class: 'note' }, e.message)); },
  };
  try {
    const r = await api('/chat', { method: 'POST', body: JSON.stringify({ prompt }) });
    const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
    for (let buf = '', chunk; !(chunk = await reader.read()).done;) {
      buf += chunk.value;
      const parts = buf.split('\n\n'); buf = parts.pop();
      for (const p of parts) if (p.startsWith('data: ')) { const ev = JSON.parse(p.slice(6)); out.classList.remove('typing'); on[ev.type]?.(ev); scroll(); }
    }
    if (!out.childNodes.length) on.error({ message: '没有收到回复，请重试。' });
  } catch (x) { on.error({ message: x.message }); }
  out.classList.remove('typing'); $('#route').classList.remove('live');
  busy = false; $('#ask button').disabled = false; scroll(); box.focus();
}

// 极简 Markdown：标题、列表、表格、代码块、加粗、行内代码、https 链接。
function inline(s) {
  const out = []; let last = 0;
  for (const m of s.matchAll(/\*\*(.+?)\*\*|`([^`]+)`|\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/g)) {
    out.push(s.slice(last, m.index)); last = m.index + m[0].length;
    out.push(m[1] ? el('strong', {}, m[1]) : m[2] ? el('code', {}, m[2]) : el('a', { href: m[4], target: '_blank', rel: 'noopener noreferrer' }, m[3]));
  }
  return [...out, s.slice(last)];
}
function markdown(src) {
  const lines = src.split('\n'), out = [];
  for (let i = 0; i < lines.length;) {
    const l = lines[i];
    if (!l.trim()) { i++; continue; }
    if (l.startsWith('```')) { const code = []; for (i++; i < lines.length && !lines[i].startsWith('```'); i++) code.push(lines[i]); i++; out.push(el('pre', {}, el('code', {}, code.join('\n')))); continue; }
    if (/^#{1,6} /.test(l)) { out.push(el('h3', {}, ...inline(l.replace(/^#+ /, '')))); i++; continue; }
    if (/^\s*\|/.test(l)) {
      const rows = []; for (; i < lines.length && /^\s*\|/.test(lines[i]); i++) if (!/^[\s|:-]+$/.test(lines[i])) rows.push(lines[i].trim().replace(/^\||\|$/g, '').split('|'));
      out.push(el('table', {}, ...rows.map((r, n) => el('tr', {}, ...r.map(c => el(n ? 'td' : 'th', {}, ...inline(c.trim()))))))); continue;
    }
    const li = /^\s*(?:[-*]|(\d+)\.) /;
    if (li.test(l)) { const tag = l.match(li)[1] ? 'ol' : 'ul', items = []; for (; i < lines.length && li.test(lines[i]); i++) items.push(el('li', {}, ...inline(lines[i].replace(li, '')))); out.push(el(tag, {}, ...items)); continue; }
    const p = []; for (; i < lines.length && lines[i].trim() && !/^(```|#{1,6} |\s*\||\s*(?:[-*]|\d+\.) )/.test(lines[i]); i++) p.push(lines[i]);
    if (!p.length) p.push(lines[i++]);
    out.push(el('p', {}, ...inline(p.join(' '))));
  }
  return out;
}

// ---------- 启动 ----------
document.querySelectorAll('[data-tab]').forEach(b => b.tagName === 'BUTTON' && b.addEventListener('click', () => {
  $('.work').dataset.tab = b.dataset.tab;
  document.querySelectorAll('.tabs button').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
}));
document.querySelectorAll('.route').forEach(drawRoute);
const result = new URLSearchParams(location.search).get('feishu');
if (result) {
  history.replaceState(null, '', '/');
  toast({ ok: '飞书授权完成，可以开始使用', denied: '你在飞书取消了授权', login: '登录已过期，请登录后重新点授权', state: '授权请求无效或已过期，请重新点授权', failed: '飞书没有接受这次授权，请检查应用 ID、密钥和权限' }[result] || '授权没有完成，请重试');
}
api('/session').then(r => r.json()).then(s => showApp(s.user)).catch(showLogin);
