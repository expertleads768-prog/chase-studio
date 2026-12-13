// Local test for the licence worker: mocked KV + R2, real Request/Response.
// Run: node test/local-test.mjs   (ya `npm test`)
import worker from '../src/index.js';

const TOKEN = 'test-admin-token';

function mockEnv() {
  const kv = new Map();
  const r2 = new Map([
    ['index.csv', 'video_id,title\nabc,hello\n'],
    ['sources.csv', 'name,type\nPolice Pursuits,foia\n'],
    ['.files.json', '{"library/index.csv":"sha1"}'],
  ]);
  return {
    ADMIN_TOKEN: TOKEN,
    LIC: {
      async get(k) { return kv.has(k) ? kv.get(k) : null; },
      async put(k, v) { kv.set(k, v); },
      async delete(k) { kv.delete(k); },
      async list({ prefix = '' } = {}) {
        return { keys: [...kv.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })) };
      },
    },
    LIB: {
      async list({ limit = 1000 } = {}) {
        return { objects: [...r2.entries()].map(([key, v]) => ({ key, size: v.length })).slice(0, limit) };
      },
      async get(k) {
        if (!r2.has(k)) return null;
        const body = r2.get(k);
        return { body, text: async () => body, size: body.length };
      },
    },
  };
}

const env = mockEnv();
let pass = 0, fail = 0;
const ok = (cond, name, extra = '') => {
  if (cond) { pass++; console.log('  PASS', name); }
  else { fail++; console.log('  FAIL', name, extra); }
};

async function call(method, path, { body, token } = {}) {
  const headers = { 'content-type': 'application/json' };
  if (token) headers.authorization = `Bearer ${token}`;
  const req = new Request('https://x.test' + path, {
    method, headers, body: body ? JSON.stringify(body) : undefined,
  });
  const res = await worker.fetch(req, env);
  const text = await res.text();
  let json = null;
  try { json = JSON.parse(text); } catch {}
  return { status: res.status, json, text };
}

console.log('\n1) admin create key');
const c = await call('POST', '/admin/api/create', { token: TOKEN, body: { note: 'test' } });
ok(c.status === 200 && /^CS-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$/.test(c.json?.key || ''), 'key bani', JSON.stringify(c.json));
const KEY = c.json.key;

console.log('2) admin bina token = 403');
const badAuth = await call('POST', '/admin/api/create', { body: {} });
ok(badAuth.status === 403, 'token ke baghair block');

console.log('3) email redeem');
await call('POST', '/admin/api/emails_add', { token: TOKEN, body: { emails: ['student@example.com'] } });
const r1 = await call('POST', '/redeem', { body: { email: 'student@example.com' } });
const r2 = await call('POST', '/redeem', { body: { email: 'student@example.com' } });
ok(r1.status === 200 && r1.json?.key, 'pehli dafa key mili', r1.text);
ok(r2.json?.key === r1.json?.key, 'dobara wohi key (nayi nahi)');
const anon = await call('POST', '/redeem', { body: { email: 'nobody@example.com' } });
ok(anon.status === 403, 'list se bahar wala email block');

console.log('4) activate: pehla PC, phir doosra PC');
const k = r1.json.key;
const a1 = await call('POST', '/activate', { body: { key: k, device: 'PC-AAAA', host: 'ahmad-pc' } });
ok(a1.status === 200 && a1.json?.ok, 'pehla PC bind', a1.text);
const a2 = await call('POST', '/activate', { body: { key: k, device: 'PC-BBBB' } });
ok(a2.status === 403, 'doosra PC block', a2.text);
const a3 = await call('POST', '/activate', { body: { key: k, device: 'PC-AAAA' } });
ok(a3.status === 200, 'wohi PC dobara OK');

console.log('5) check + bad key');
const chk = await call('POST', '/check', { body: { key: k, device: 'PC-AAAA' } });
ok(chk.status === 200 && chk.json?.ok, 'check ok');
const chkBad = await call('POST', '/check', { body: { key: 'CS-1111-2222-3333', device: 'PC-AAAA' } });
ok(chkBad.status === 403, 'ghalat key block');

console.log('6) library + file');
const lib = await call('POST', '/library', { body: { key: k, device: 'PC-AAAA' } });
ok(lib.status === 200 && (lib.json?.files || []).length >= 2, 'library list mili', lib.text.slice(0, 120));
ok(lib.json?.files_json?.includes('sha1'), '.files.json manifest aaya');
const f = await call('GET', `/file?path=index.csv&key=${encodeURIComponent(k)}&device=PC-AAAA`);
ok(f.status === 200 && f.text.includes('video_id'), 'file download');
const fBad = await call('GET', `/file?path=index.csv&key=${encodeURIComponent(k)}&device=PC-BBBB`);
ok(fBad.status === 403, 'doosre device se file block');

console.log('7) admin reset -> naya PC chal jaye');
await call('POST', '/admin/api/reset', { token: TOKEN, body: { key: k } });
const a4 = await call('POST', '/activate', { body: { key: k, device: 'PC-CCCC' } });
ok(a4.status === 200, 'reset ke baad naya PC bind');

console.log('8) disable -> check block');
await call('POST', '/admin/api/disable', { token: TOKEN, body: { key: k } });
const d1 = await call('POST', '/check', { body: { key: k, device: 'PC-CCCC' } });
ok(d1.status === 403, 'disabled key block');

console.log('9) email block -> key disabled');
const k2r = await call('POST', '/admin/api/emails_add', { token: TOKEN, body: { emails: ['blk@example.com'] } });
const red = await call('POST', '/redeem', { body: { email: 'blk@example.com' } });
await call('POST', '/admin/api/email_block', { token: TOKEN, body: { email: 'blk@example.com' } });
const after = await call('POST', '/check', { body: { key: red.json.key, device: 'x' } });
ok(after.status === 403, 'email block se key band');

console.log('\n10) pages');
const get = await call('GET', '/get');
ok(get.status === 200 && get.text.includes('Meri key do'), '/get page');
const adm = await call('GET', `/admin?token=${TOKEN}`);
ok(adm.status === 200 && adm.text.includes('Chase Studio admin'), '/admin page');

console.log(`\n${fail === 0 ? 'ALL PASS' : 'FAIL'} — ${pass} pass, ${fail} fail`);
process.exit(fail === 0 ? 0 : 1);
