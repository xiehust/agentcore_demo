// Local API for the portal, mounted as Vite middleware under /api.
//
// Everything that needs credentials stays in this Node process:
//   - Runtime calls go through ../invoke.sh, which signs in to Cognito with the
//     password in ../.tokens/<user>.pw and caches the ID token there.
//   - Read-only inspection (Lambda `inspect` step), queue depth, the delete
//     workflow's execution history and the audit table use the aws CLI with the
//     default profile, the same calls run_demo.sh makes.
// The browser only ever sees the JSON results; no token, password or AWS
// credential is sent to it or written to the bundle.

import { execFile } from 'node:child_process';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { existsSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { expansion } from '../src/expansion.js';

const DEMO_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const STATE_FILE = path.join(DEMO_DIR, '.state.env');
const FN = 'relmem-demo-worker';

// Cognito users created by deploy.sh; the tenant comes from the token claim,
// this map only tells the read-only inspect view which subgraph to show.
const USERS = { alice: 'acme', carol: 'acme', bob: 'globex' };

const RE_PERSON = /^p-[0-9a-f]{12}$/;
const RE_AUDIT = /^del-[0-9a-z-]{1,80}$/;
const RE_TIME = /^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?Z)?$/;
const RE_CTRL = /[\u0000-\u001f\u007f]/;

function loadState() {
  if (!existsSync(STATE_FILE)) return null;
  const s = {};
  for (const line of readFileSync(STATE_FILE, 'utf8').split('\n')) {
    const m = line.match(/^([A-Z0-9_]+)=(.*)$/);
    if (m) s[m[1]] = m[2].replace(/^['"]|['"]$/g, '');
  }
  return s;
}

function run(cmd, args, { cwd = DEMO_DIR, timeout = 320_000, region } = {}) {
  return new Promise((resolve, reject) => {
    const env = { ...process.env };
    if (region) env.AWS_DEFAULT_REGION = region;
    execFile(cmd, args, { cwd, timeout, env, maxBuffer: 32 * 1024 * 1024 }, (err, stdout, stderr) => {
      if (err) {
        const msg = (stderr || err.message || '').toString().trim().split('\n').slice(-3).join(' ');
        reject(new Error(`${path.basename(cmd)} failed: ${msg.slice(0, 500)}`));
      } else resolve(stdout.toString());
    });
  });
}

const parseJson = (text) => {
  try { return JSON.parse(text); } catch { throw new Error(`not JSON: ${text.slice(0, 200)}`); }
};

function api(state) {
  const region = state.REGION;
  const aws = async (args) => parseJson(await run('aws', [...args, '--output', 'json'], { region }));

  async function lambda(payload) {
    const dir = await mkdtemp(path.join(tmpdir(), 'relmem-portal-'));
    const out = path.join(dir, 'out.json');
    try {
      const err = await run('aws', ['lambda', 'invoke', '--function-name', FN,
        '--cli-binary-format', 'raw-in-base64-out', '--cli-read-timeout', '300',
        '--payload', JSON.stringify(payload), out, '--query', 'FunctionError', '--output', 'text'], { region });
      const body = parseJson(await readFile(out, 'utf8'));
      if (err.trim() && err.trim() !== 'None') throw new Error(`lambda error: ${JSON.stringify(body).slice(0, 300)}`);
      return body;
    } finally {
      await rm(dir, { recursive: true, force: true });
    }
  }

  async function invoke(user, action, arg, occurredAt) {
    const args = [user, action, arg];
    if (occurredAt) args.push(occurredAt);
    const out = parseJson(await run('./invoke.sh', args));
    return out;
  }

  const graph = (user) => lambda({ step: 'inspect', what: 'graph', tenant: USERS[user], user });

  async function auditItem(id) {
    const r = await aws(['dynamodb', 'get-item', '--table-name', state.AUDIT_TABLE,
      '--key', JSON.stringify({ audit_id: { S: id } })]);
    return r.Item ? flat(r.Item) : null;
  }
  const flat = (item) => Object.fromEntries(Object.entries(item).map(([k, v]) => [k, Object.values(v)[0]]));

  return {
    'GET /api/status': async () => {
      const [q, g] = await Promise.allSettled([
        aws(['sqs', 'get-queue-attributes', '--queue-url', state.QUEUE_URL, '--attribute-names', 'ApproximateNumberOfMessages']),
        aws(['neptune-graph', 'get-graph', '--graph-identifier', state.GRAPH_ID, '--query', '{status:status}']),
      ]);
      return {
        live: q.status === 'fulfilled',
        region,
        graph_status: g.status === 'fulfilled' ? g.value.status : null,
        error: q.status === 'rejected' ? q.reason.message : undefined,
        users: Object.entries(USERS).map(([user, tenant]) => ({ user, tenant })),
      };
    },

    'POST /api/chat': async (b) => {
      const user = needUser(b.user);
      const text = needText(b.text, 1000, 'text');
      const at = b.occurred_at ? String(b.occurred_at) : '';
      if (at && !RE_TIME.test(at)) throw bad('occurred_at must look like 2026-12-09 or 2026-12-09T08:00:00Z');
      return invoke(user, 'chat', text, at);
    },

    'GET /api/pipeline': async () => {
      const attrs = async (url) => (await aws(['sqs', 'get-queue-attributes', '--queue-url', url, '--attribute-names',
        'ApproximateNumberOfMessages', 'ApproximateNumberOfMessagesNotVisible'])).Attributes;
      const [q, d] = await Promise.all([attrs(state.QUEUE_URL), attrs(state.DLQ_URL)]);
      return {
        queued: Number(q.ApproximateNumberOfMessages),
        in_flight: Number(q.ApproximateNumberOfMessagesNotVisible),
        dlq: Number(d.ApproximateNumberOfMessages),
      };
    },

    'POST /api/ask': async (b) => {
      const user = needUser(b.user);
      const question = needText(b.question, 500, 'question');
      const [ask, g] = await Promise.all([invoke(user, 'ask', question), graph(user)]);
      return { ...ask, expansion: ask.error ? null : expansion(g, ask) };
    },

    'GET /api/graph': async (b) => graph(needUser(b.user)),

    'POST /api/find': async (b) => {
      const user = needUser(b.user);
      const name = needText(b.name, 40, 'name');
      const pid = b.person_id ? needPerson(b.person_id) : '';
      return lambda({ step: 'inspect', what: 'find_person', tenant: USERS[user], user, name, person_id: pid });
    },

    'POST /api/forget': async (b) => invoke(needUser(b.user), 'forget', needPerson(b.person_id)),

    'GET /api/execution': async (b) => {
      const arn = String(b.arn || '');
      const prefix = state.DELETE_SM.replace(':stateMachine:', ':execution:') + ':';
      if (!arn.startsWith(prefix) || !RE_AUDIT.test(arn.slice(prefix.length))) throw bad('not a delete-workflow execution');
      const [desc, hist] = await Promise.all([
        aws(['stepfunctions', 'describe-execution', '--execution-arn', arn,
          '--query', '{status:status,startDate:startDate,stopDate:stopDate,error:error,cause:cause}']),
        aws(['stepfunctions', 'get-execution-history', '--execution-arn', arn, '--query',
          'events[?type==`TaskStateExited`||type==`TaskStateEntered`].{type:type,ts:timestamp,entered:stateEnteredEventDetails.name,exited:stateExitedEventDetails.name,output:stateExitedEventDetails.output}']),
      ]);
      const steps = hist.filter((e) => e.exited).map((e) => {
        const entered = hist.find((x) => x.entered === e.exited);
        let out = null;
        try { out = JSON.parse(e.output); } catch { /* keep null */ }
        return { state: e.exited, entered_at: entered?.ts, exited_at: e.ts, counts: out?.counts ?? null };
      });
      return { ...desc, steps };
    },

    'GET /api/audit': async (b) => {
      if (b.id) {
        if (!RE_AUDIT.test(String(b.id))) throw bad('bad audit id');
        return { item: await auditItem(String(b.id)) };
      }
      const r = await aws(['dynamodb', 'scan', '--table-name', state.AUDIT_TABLE]);
      const items = r.Items.map(flat).sort((x, y) => String(y.started_at).localeCompare(String(x.started_at)));
      return { items: items.slice(0, 30) };
    },
  };
}

function bad(msg) { const e = new Error(msg); e.status = 400; return e; }
function needUser(u) { if (!Object.hasOwn(USERS, u)) throw bad('user must be alice, carol or bob'); return u; }
function needPerson(p) { if (!RE_PERSON.test(String(p))) throw bad('person_id must look like p-xxxxxxxxxxxx'); return String(p); }
function needText(t, max, field) {
  const s = String(t ?? '').trim();
  if (!s || s.length > max || RE_CTRL.test(s)) throw bad(`${field} must be 1-${max} characters`);
  return s;
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0; const chunks = [];
    req.on('data', (c) => {
      size += c.length;
      if (size > 16 * 1024) { reject(bad('body too large')); req.destroy(); } else chunks.push(c);
    });
    req.on('end', () => {
      try { resolve(chunks.length ? JSON.parse(Buffer.concat(chunks).toString('utf8')) : {}); } catch { reject(bad('body must be JSON')); }
    });
    req.on('error', reject);
  });
}

// Only this machine's browser tab may call the API: check Host (blocks DNS
// rebinding) and Origin, and require a custom header on POST so a page on
// another origin cannot send a "simple" cross-site request.
function allowed(req, ports) {
  const hosts = new Set(ports.flatMap((p) => [`127.0.0.1:${p}`, `localhost:${p}`]));
  if (!hosts.has(req.headers.host)) return false;
  const origin = req.headers.origin;
  if (origin && !hosts.has(origin.replace(/^http:\/\//, ''))) return false;
  if (req.method === 'POST' && req.headers['x-portal'] !== '1') return false;
  return true;
}

export function relmemApi({ port }) {
  const ports = [port, port + 1];
  const mount = (server) => {
    server.middlewares.use('/api', async (req, res) => {
      const send = (code, obj) => {
        res.statusCode = code;
        res.setHeader('Content-Type', 'application/json; charset=utf-8');
        res.setHeader('Cache-Control', 'no-store');
        res.end(JSON.stringify(obj));
      };
      if (!allowed(req, ports)) return send(403, { error: 'forbidden' });
      const state = loadState();
      if (!state) return send(503, { error: 'no .state.env: the demo is not deployed or was cleaned up; use 示例回放' });
      const url = new URL(req.originalUrl || req.url, 'http://127.0.0.1');
      const route = api(state)[`${req.method} ${url.pathname}`];
      if (!route) return send(404, { error: 'not found' });
      const t0 = Date.now();
      try {
        const input = req.method === 'POST' ? await readBody(req) : Object.fromEntries(url.searchParams);
        const out = await route(input);
        send(200, { ...out, _portal_ms: Date.now() - t0 });
      } catch (e) {
        send(e.status || 502, { error: e.message });
      }
    });
  };
  return { name: 'relmem-api', configureServer: mount, configurePreviewServer: mount };
}
