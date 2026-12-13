/**
 * Chase Studio licence worker — ek key = ek PC, library sirf valid key ko.
 *
 * Deploy: license-server/README.md (wrangler). Ye file likhi hui hai, deploy/test nahi hui —
 * deploy ke baad neeche "SMOKE TESTS" wale 4 calls zaroor chalao.
 *
 * KV  LIC : k:<KEY>   = {device, host, activated, disabled, note, last_seen, last_stat}
 *           e:<email> = {key, added}
 *           cfg:stats = {checks, activates, redeems}
 * R2  LIB : library files (index.csv, sources.csv, ...)
 *
 * Routes:
 *   POST /activate {key, device, host}
 *   POST /check    {key, device}
 *   POST /library  {key, device}          -> {files:[{path, sha256, url}]}
 *   GET  /file?path=&key=&device=         -> file bytes
 *   POST /redeem   {email}                -> {key} | {error}
 *   GET  /get                             -> HTML form (email -> key)
 *   GET  /admin?token=                    -> HTML dashboard
 *   POST /admin/api/<op>  (Authorization: Bearer <ADMIN_TOKEN>)
 */

const CORS = {
  'access-control-allow-origin': '*',
  'access-control-allow-headers': 'content-type, authorization',
  'access-control-allow-methods': 'GET, POST, OPTIONS',
};

const json = (o, status = 200) =>
  new Response(JSON.stringify(o), { status, headers: { 'content-type': 'application/json', ...CORS } });

const html = (s, status = 200) =>
  new Response(s, { status, headers: { 'content-type': 'text/html; charset=utf-8', ...CORS } });

const bad = (msg, status = 400) => json({ ok: false, error: msg }, status);

const KEY_RE = /^CS-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$/;

function newKey() {
  const abc = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  const part = () => Array.from({ length: 4 }, () => abc[Math.floor(Math.random() * abc.length)]).join('');
  return `CS-${part()}-${part()}-${part()}`;
}

async function kvGet(env, k) {
  const raw = await env.LIC.get(k);
  if (!raw) return null;
  try { return JSON.parse(raw); } catch { return null; }
}

async function kvPut(env, k, v) {
  await env.LIC.put(k, JSON.stringify(v));
}

/** KV free tier = 1000 writes/din; stats 12h mein ek dafa. */
async function bump(env, field) {
  const s = (await kvGet(env, 'cfg:stats')) || { checks: 0, activates: 0, redeems: 0, at: 0 };
  s[field] = (s[field] || 0) + 1;
  if (Date.now() - (s.at || 0) > 12 * 3600 * 1000) {
    s.at = Date.now();
    await kvPut(env, 'cfg:stats', s);
  }
  return s;
}

async function verify(env, key, device) {
  if (!key || !KEY_RE.test(key)) return { ok: false, error: 'key ka format ghalat hai (CS-XXXX-XXXX-XXXX)', status: 403 };
  const rec = await kvGet(env, 'k:' + key);
  if (!rec) return { ok: false, error: 'ye key maujood nahi', status: 403 };
  if (rec.disabled) return { ok: false, error: 'ye key band kar di gayi hai', status: 403 };
  if (rec.device && rec.device !== device) {
    return { ok: false, error: 'ye key kisi doosre PC par registered hai (teacher se reset karwao)', status: 403 };
  }
  return { ok: true, rec };
}

async function manifest(env, key, device) {
  const list = await env.LIB.list({ limit: 1000 });
  const files = [];
  for (const o of list.objects) {
    if (o.key === '.files.json') continue;
    files.push({
      path: o.key,
      size: o.size,
      url: `/file?path=${encodeURIComponent(o.key)}&key=${encodeURIComponent(key)}&device=${encodeURIComponent(device)}`,
    });
  }
  return files;
}

// ---------------------------------------------------------------- routes
async function handle(request, env) {
  const url = new URL(request.url);
  const p = url.pathname;
  if (request.method === 'OPTIONS') return new Response(null, { headers: CORS });

  if (p === '/activate' && request.method === 'POST') {
    const { key, device, host } = await request.json().catch(() => ({}));
    if (!key || !device) return bad('key aur device chahiye');
    let rec = await kvGet(env, 'k:' + key);
    if (!rec) return bad('ye key maujood nahi', 403);
    if (rec.disabled) return bad('ye key band kar di gayi hai', 403);
    if (rec.device && rec.device !== device) return bad('ye key kisi doosre PC par registered hai (reset karwao)', 403);
    rec.device = device;
    rec.host = host || rec.host || '';
    rec.activated = rec.activated || new Date().toISOString();
    rec.last_seen = new Date().toISOString();
    await kvPut(env, 'k:' + key, rec);
    await bump(env, 'activates');
    return json({ ok: true, key, host: rec.host });
  }

  if (p === '/check' && request.method === 'POST') {
    const { key, device } = await request.json().catch(() => ({}));
    const v = await verify(env, key, device);
    if (!v.ok) return bad(v.error, v.status);
    await bump(env, 'checks');
    return json({ ok: true });
  }

  if (p === '/library' && request.method === 'POST') {
    const { key, device } = await request.json().catch(() => ({}));
    const v = await verify(env, key, device);
    if (!v.ok) return bad(v.error, v.status);
    const files = await manifest(env, key, device);
    const man = await env.LIB.get('.files.json');
    return json({ ok: true, files, files_json: man ? await man.text() : '{}' });
  }

  if (p === '/file' && request.method === 'GET') {
    const key = url.searchParams.get('key');
    const device = url.searchParams.get('device');
    const path = url.searchParams.get('path');
    const v = await verify(env, key, device);
    if (!v.ok) return bad(v.error, v.status);
    if (!path || path.includes('..')) return bad('path ghalat');
    const obj = await env.LIB.get(path);
    if (!obj) return bad('file nahi mili', 404);
    return new Response(obj.body, {
      headers: { ...CORS, 'content-type': 'application/octet-stream', 'cache-control': 'private, max-age=3600' },
    });
  }

  if (p === '/redeem' && request.method === 'POST') {
    const { email } = await request.json().catch(() => ({}));
    const e = (email || '').trim().toLowerCase();
    if (!e || !e.includes('@') || e.includes(' ') || e.includes('..')) return bad('email theek nahi');
    const enrolled = await kvGet(env, 'e:' + e);
    if (!enrolled) return bad('Ye email list mein nahi hai. Teacher se rabta karo.', 403);
    let key = enrolled.key;
    if (!key) {
      key = newKey();
      enrolled.key = key;
      await kvPut(env, 'e:' + e, enrolled);
      await kvPut(env, 'k:' + key, { device: null, host: '', activated: null, disabled: false, note: 'from email ' + e });
    }
    await bump(env, 'redeems');
    return json({ ok: true, key });
  }

  if (p === '/get') {
    return html(`<!doctype html><meta charset="utf-8"><title>Chase Studio — meri key</title>
<style>body{background:#171A1F;color:#F5F5F2;font:15px Inter,Arial;display:grid;place-items:center;height:100vh;margin:0}
.box{width:420px}input,button{width:100%;padding:11px;margin:6px 0;border-radius:6px;border:1px solid #333a44;background:#1e232b;color:#F5F5F2}
button{background:#FFB000;color:#171A1F;font-weight:700;border:0;cursor:pointer}pre{background:#1e232b;padding:12px;border-radius:6px;white-space:pre-wrap}</style>
<div class="box"><h3>Chase Studio — meri key</h3>
<p style="color:#8b8f96">Wohi email daalo jo teacher ko diya tha.</p>
<input id="e" placeholder="email"><button onclick="go()">Meri key do</button><pre id="o"></pre>
<script>async function go(){const o=document.getElementById('o');o.textContent='…';
const r=await fetch('/redeem',{method:'POST',headers:{'content-type':'application/json'},
body:JSON.stringify({email:document.getElementById('e').value})});const j=await r.json();
o.textContent=j.ok?('Meri key: '+j.key+'\n\nClaude ko likho:\nmeri license key ye hai: '+j.key):(j.error||'error');}</script></div>`);
  }

  if (p === '/admin') {
    const t = url.searchParams.get('token');
    if (t !== env.ADMIN_TOKEN) return bad('admin token ghalat', 403);
    const s = (await kvGet(env, 'cfg:stats')) || {};
    const list = await env.LIC.list({ prefix: 'k:' });
    return html(`<!doctype html><meta charset="utf-8"><title>admin</title>
<style>body{background:#171A1F;color:#F5F5F2;font:14px Inter,Arial;padding:24px}table{border-collapse:collapse}td,th{padding:6px 10px;border-bottom:1px solid #2a2f37;text-align:left}</style>
<h3>Chase Studio admin</h3><p>keys: ${list.keys.length} · checks ${s.checks || 0} · activates ${s.activates || 0} · redeems ${s.redeems || 0}</p>
<p>Ops: <code>POST /admin/api/create</code> · <code>/reset</code> · <code>/disable</code> · <code>/enable</code> · <code>/emails_add</code> · <code>/emails_list</code> · <code>/email_block</code></p>
<table><tr><th>key</th><th>device</th><th>host</th><th>disabled</th><th>note</th></tr>
${list.keys.filter(k => k.name.startsWith('k:')).map(k => `<tr><td>${k.name.slice(2)}</td><td></td><td></td><td></td><td></td></tr>`).join('')}
</table>`);
  }

  if (p.startsWith('/admin/api/') && request.method === 'POST') {
    const auth = request.headers.get('authorization') || '';
    if (auth !== `Bearer ${env.ADMIN_TOKEN}`) return bad('admin token ghalat', 403);
    const op = p.slice('/admin/api/'.length);
    const body = await request.json().catch(() => ({}));

    if (op === 'create') {
      const key = body.key || newKey();
      await kvPut(env, 'k:' + key, { device: null, host: '', activated: null, disabled: false, note: body.note || '' });
      return json({ ok: true, key });
    }
    if (['reset', 'disable', 'enable', 'delete', 'note'].includes(op)) {
      const k = 'k:' + body.key;
      const rec = await kvGet(env, k);
      if (!rec) return bad('key nahi mili', 404);
      if (op === 'reset') { rec.device = null; rec.host = ''; rec.activated = null; }
      if (op === 'disable') rec.disabled = true;
      if (op === 'enable') rec.disabled = false;
      if (op === 'note') rec.note = body.note || '';
      if (op === 'delete') { await env.LIC.delete(k); return json({ ok: true }); }
      await kvPut(env, k, rec);
      return json({ ok: true, key: body.key, rec });
    }
    if (op === 'emails_add') {
      const emails = (body.emails || []).map(e => String(e).trim().toLowerCase()).filter(e => e.includes('@'));
      const out = { added: [], exists: [], bad: [] };
      for (const e of emails) {
        if (!e.includes('@') || e.includes('..')) { out.bad.push(e); continue; }
        const have = await kvGet(env, 'e:' + e);
        if (have) { out.exists.push(e); continue; }
        await kvPut(env, 'e:' + e, { key: null, added: new Date().toISOString() });
        out.added.push(e);
      }
      return json({ ok: true, ...out });
    }
    if (op === 'emails_list') {
      const list = await env.LIC.list({ prefix: 'e:' });
      const rows = [];
      for (const k of list.keys) {
        const rec = await kvGet(env, k.name);
        rows.push({ email: k.name.slice(2), key: rec?.key || null, added: rec?.added || '' });
      }
      return json({ ok: true, emails: rows });
    }
    if (op === 'email_block') {
      const e = 'e:' + String(body.email || '').toLowerCase();
      const rec = await kvGet(env, e);
      if (!rec) return bad('email nahi mili', 404);
      if (rec.key) {
        const k = await kvGet(env, 'k:' + rec.key);
        if (k) { k.disabled = true; await kvPut(env, 'k:' + rec.key, k); }
      }
      await env.LIC.delete(e);
      return json({ ok: true });
    }
    return bad('unknown op', 404);
  }

  return bad('not found', 404);
}

export default {
  async fetch(request, env) {
    try {
      return await handle(request, env);
    } catch (e) {
      return json({ ok: false, error: 'server error: ' + (e && e.message ? e.message : 'unknown') }, 500);
    }
  },
};
