/* relay/worker.js — Reality Engine relay (reference implementation, 2026-11-07)
 *
 * One Cloudflare Worker on the free plan does two jobs:
 *   1. WhatsApp Cloud API webhook
 *        GET  /webhook                      Meta's verify handshake (hub.verify_token must equal WA_VERIFY_TOKEN)
 *        POST /webhook                      inbound messages: HMAC checked, owner-only, encrypted, forwarded to GitHub as repository_dispatch "wa_inbound"
 *   2. Mission Control (the phone dashboard)
 *        GET  /app/<APP_PATH>/              the page (served from KV key "app_html", which the pipeline publishes)
 *        POST /app/<APP_PATH>/api/login     {pin}  first login enrols the PIN; later logins verify it; 5 misses = 15-minute lockout
 *                                            (any signed-out API call answers 401 {setup:true} while no PIN exists, so the page asks for it twice)
 *                                            20 misses from all addresses together lock every address for 15 minutes; the login cookie
 *                                            is bound to the PIN hash: deleting KV key "pin_hash" ends every session, the next login sets a new PIN
 *        GET  /app/<APP_PATH>/api/snapshot  the latest snapshot JSON (KV key "snapshot")
 *        GET  /app/<APP_PATH>/api/thumb/<episode>/<A|B|C>   a thumbnail preview (KV key "thumb:<episode>:<key>"; a long video's EP id, a draft, a Short's SH or BRK id)
 *        POST /app/<APP_PATH>/api/action    {verb}  encrypted and forwarded to GitHub as repository_dispatch "dash_action"
 *        POST /app/<APP_PATH>/api/input     {text, card}  v12 B-OWNER: his typed words (1 to 2,000 characters after trim; card empty or a card's id),
 *                                            encrypted and forwarded as "dash_action" {id, verb: "INPUT", text, card, ts, src: "dash"}; never logged
 *
 * Secrets (Worker → Settings → Variables and Secrets, type Secret):
 *   WA_VERIFY_TOKEN   random string, also typed into Meta's webhook form
 *   WA_APP_SECRET     Meta app secret (App settings → Basic)
 *   WA_RELAY_KEY      base64 of 32 random bytes; the SAME value is the GitHub secret WA_RELAY_KEY
 *   OWNER_WA          the owner's number, digits only, with country code
 *   GH_DISPATCH_TOKEN fine-grained GitHub token, this repo only, Contents: read and write
 *   GH_REPO           "githubuser/reality-engine"
 *   APP_PATH          random 24+ characters; the dashboard lives at /app/<APP_PATH>/
 *   SESSION_KEY       random 32+ characters (signs the login cookie)
 *   WA_TOKEN          the same Meta token as the GitHub secret WA_TOKEN: the alarm outside GitHub writes to him with it (OUTSIDE 1). Without it the
 *                     alarm stands on the dashboard only. The bot number's own id is learned from Meta's signed webhooks (KV key "wa_phone_id")
 * Binding: KV namespace bound as RE_KV.
 *
 * Nothing here logs message text, verbs, PINs or secrets. Everything sent to GitHub is AES-GCM encrypted.
 * Fixes 2026-11-07 (build chat): (1) 401 {setup:true} before the first PIN exists; (2) PIN hashing at
 * PIN_ITERATIONS = 30,000 (PBKDF2 at 100,000 measured ~13 ms CPU elsewhere vs the free plan's 10 ms limit -> Error 1102 risk; the
 * runtime also refuses >100,000). Iterations are stored in each hash, so they can be raised later without breaking old PINs.
 * The build chat must run the tests in MISSION_CONTROL_BUILD_AND_DEPLOY.md before the owner deploys this.
 */

const te = new TextEncoder();
const td = new TextDecoder();

function toB64(buf) {
  const bytes = new Uint8Array(buf); let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(s);
}
const toB64u = buf => toB64(buf).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
function fromB64(s) {
  s = s.replace(/-/g, "+").replace(/_/g, "/"); while (s.length % 4) s += "=";
  return Uint8Array.from(atob(s), c => c.charCodeAt(0));
}
const toHex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
function safeEq(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let r = 0; for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}
const json = (obj, status = 200, extra = {}) =>
  new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...extra } });

/* ---------------------------------------------------------------- crypto helpers (exported for tests) */
export async function hmacHex(secret, data) {
  const key = await crypto.subtle.importKey("raw", te.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return toHex(await crypto.subtle.sign("HMAC", key, te.encode(data)));
}
export async function encrypt(keyB64, obj) {
  const key = await crypto.subtle.importKey("raw", fromB64(keyB64), { name: "AES-GCM" }, false, ["encrypt"]);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, te.encode(JSON.stringify(obj)));
  return { c: toB64(ct), n: toB64(iv) };                     // Python: AESGCM(key).decrypt(nonce, ct, None)
}
export async function decrypt(keyB64, payload) {               // used only by tests (the pipeline decrypts in Python)
  const key = await crypto.subtle.importKey("raw", fromB64(keyB64), { name: "AES-GCM" }, false, ["decrypt"]);
  const pt = await crypto.subtle.decrypt({ name: "AES-GCM", iv: fromB64(payload.n) }, key, fromB64(payload.c));
  return JSON.parse(td.decode(pt));
}
const PIN_ITERATIONS = 30000;                                   // fits the Workers Free 10 ms CPU budget; secret path + lockout carry the rest
export async function pinHash(pin, iterations = PIN_ITERATIONS) {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const base = await crypto.subtle.importKey("raw", te.encode(pin), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt, iterations }, base, 256);
  return `pbkdf2$${iterations}$${toB64(salt)}$${toB64(bits)}`;
}
export async function pinVerify(pin, stored) {
  const [alg, iter, saltB64, hashB64] = String(stored || "").split("$");
  if (alg !== "pbkdf2") return false;
  const base = await crypto.subtle.importKey("raw", te.encode(pin), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: fromB64(saltB64), iterations: Number(iter) }, base, 256);
  return safeEq(toB64(bits), hashB64);
}
export async function signSession(secret, days = 30, k = "") {     // PATCH1-M7a: k binds the session to the PIN hash in KV (sessionK)
  const payload = toB64u(te.encode(JSON.stringify({ exp: Date.now() + days * 86400e3, v: 1, k: String(k || "") })));
  const sig = await hmacHex(secret, payload);
  return payload + "." + sig;
}
export async function verifySession(secret, token, k = "") {     // PATCH1-M7a: when k is given, the payload's k must equal it
  const [payload, sig] = String(token || "").split(".");
  if (!payload || !sig) return false;
  if (!safeEq(await hmacHex(secret, payload), sig)) return false;
  try {
    const p = JSON.parse(td.decode(fromB64(payload)));
    if (k && !safeEq(String(p.k ?? ""), String(k))) return false;
    return p.exp > Date.now();
  } catch (e) { return false; }
}
export async function sessionK(secret, stored) {                 // PATCH1-M7a: deleting pin_hash (or a new PIN) ends every session signed before
  return (await hmacHex(secret, String(stored))).slice(0, 16);
}

/* ---------------------------------------------------------------- GitHub dispatch (encrypted payload) */
export async function dispatch(env, eventType, payload) { return (await ask(env, eventType, payload)) === 204; }
async function ask(env, eventType, payload) {                    // GitHub's own answer: 204 = taken (which is NOT yet a run that ran: see `refusal`)
  const client_payload = await encrypt(env.WA_RELAY_KEY, payload);
  const r = await fetch(`https://api.github.com/repos/${env.GH_REPO}/dispatches`, {
    method: "POST",
    headers: { "authorization": `Bearer ${env.GH_DISPATCH_TOKEN}`, "accept": "application/vnd.github+json",
               "content-type": "application/json", "user-agent": "reality-engine-relay", "x-github-api-version": "2022-11-28" },
    body: JSON.stringify({ event_type: eventType, client_payload }) });
  return r.status;
}
export async function keep(env, key, item) {     // CE-1b (R1-144 (b)): his input or message is in KV under its id BEFORE any dispatch; the pipeline's drain handles it once and deletes the key
  await env.RE_KV.put("inbox:" + key, JSON.stringify(await encrypt(env.WA_RELAY_KEY, item)), { expirationTtl: 2592000 });
}

/* ---------------------------------------------------------------- v11: watchdog clock (GitHub cron can run hours late or be dropped)
   Cloudflare Cron Trigger (every 10 min) -> look at the newest run of pipeline.yml; if it is older than WATCHDOG_STALE_MIN (default 45), dispatch a
   'tick' (repository_dispatch). The pipeline's tick job has its own concurrency group, so an extra tick only queues. If the token cannot read Actions
   runs (403), dispatch at most once per WATCHDOG_BLIND_MIN (default 60) using the KV timestamp, so the channel never stops. */
export async function watchdog(env, now = Date.now()) {
  const stale = Number(env.WATCHDOG_STALE_MIN || 45) * 60e3, blind = Number(env.WATCHDOG_BLIND_MIN || 60) * 60e3;
  const h = { "authorization": `Bearer ${env.GH_DISPATCH_TOKEN}`, "accept": "application/vnd.github+json", "user-agent": "reality-engine-relay",
              "x-github-api-version": "2022-11-28" };
  let last = null, seen = "unknown", runs = [], code;
  try {
    const r = await fetch(`https://api.github.com/repos/${env.GH_REPO}/actions/workflows/pipeline.yml/runs?per_page=7`, { headers: h });      // OUTSIDE 1: seven = six that ended beside one still going (88 KB, measured)
    if (r.ok) { const j = await r.json(); runs = j.workflow_runs || []; const run = runs[0]; if (run) { last = Date.parse(run.created_at); seen = "runs"; } else seen = "none"; }
    else seen = `http ${r.status}`;
  } catch (e) { seen = "error"; }
  let due;
  if (last !== null) due = now - last > stale;
  else {                                                     // blind mode: rate-limited by our own last dispatch
    const prev = Number(env.RE_KV ? (await env.RE_KV.get("wd_last_dispatch")) || 0 : 0);
    due = now - prev > blind;
  }
  let sent = false;
  if (due) {
    code = await ask(env, "tick", { source: "watchdog", at: new Date(now).toISOString() }).catch(() => 0);
    sent = code === 204;
    if (sent && env.RE_KV) await env.RE_KV.put("wd_last_dispatch", String(now));
  }
  let alarm = "error"; try { alarm = await outside(env, now, { runs, seen, code }); } catch (e) { /* the alarm never stops the clock */ }
  if (env.RE_KV) await env.RE_KV.put("wd_status", JSON.stringify({ at: new Date(now).toISOString(), seen, last_run: last ? new Date(last).toISOString() : null, dispatched: sent, alarm }));
  return { due, sent, seen, alarm };
}

/* ---------------------------------------------------------------- OUTSIDE 1 (22 Dec 2026): the alarm that lives outside GitHub
   On 12 Dec 2026 GitHub ended every run in 3 to 7 seconds, without a machine, for ten hours (its billing); every alarm of ours runs inside GitHub and died
   with it. Six refused starts in a row, or no good end for WATCHDOG_ALARM_H hours (default 12; 0 = off), and the Worker itself writes to him: once a day, at
   most three days, the true reason and the one thing to do; one line when it runs again. Never while he paused it for good (the snapshot's engine).
   KV: wd_alarm {no: refused asks in a row, since, told, last, tries}; wd_hello = the key that proved itself; wa_phone_id. */
const HOUR = 3600e3, IN_A_ROW = 6, DAYS = 3, TRIES = 3;
const CLAUDE = "Open Claude, paste this message and ask it to find out why and to mend it";
const his = t => { const d = new Date(t + 5.5 * HOUR), h = d.getUTCHours();                    // as notify.his_time: "Sat 12 Dec, 9:58 am"
  return `${"Sun Mon Tue Wed Thu Fri Sat".split(" ")[d.getUTCDay()]} ${d.getUTCDate()} ${"Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ")[d.getUTCMonth()]}, ${h % 12 || 12}:${String(d.getUTCMinutes()).padStart(2, "0")} ${h < 12 ? "am" : "pm"}`; };
async function github(env, path) {
  const r = await fetch(`https://api.github.com/repos/${env.GH_REPO}/${path}`, { headers: { "authorization": `Bearer ${env.GH_DISPATCH_TOKEN}`, "accept": "application/vnd.github+json",
    "user-agent": "reality-engine-relay", "x-github-api-version": "2022-11-28" } });
  if (!r.ok) throw new Error("http " + r.status);
  return r.json();
}
async function refusal(env, runs) {                              // GitHub took the last six starts and gave none a machine: {words: its own reason or ""}; else null
  const done = runs.filter(r => r.status === "completed").slice(0, IN_A_ROW);
  if (done.length < IN_A_ROW || !done.every(r => r.conclusion === "failure" && Date.parse(r.updated_at) - Date.parse(r.run_started_at || r.created_at) < 10e3)) return null;
  let words = "";
  try {
    const job = ((await github(env, `actions/runs/${done[0].id}/jobs?per_page=10`)).jobs || []).find(x => x.conclusion === "failure");
    if (job && (job.steps || []).length) return null;            // it had a machine and broke off in seconds: a fault of ours, not a refusal
    if (job) words = String(((await github(env, `check-runs/${job.id}/annotations`))[0] || {}).message || "");
  } catch (e) { /* unread: the reason is said without GitHub's words */ }
  return { words: words.replace(/\s+/g, " ").split(". ")[0].replace(/\.$/, "").slice(0, 200) };
}
const KEY_ENDED = c => [`GitHub refuses the key that starts the pipeline (answer ${c})`, "Make a new key on GitHub as before and type it at Cloudflare, in the Worker re-relay, Settings, under GH_DISPATCH_TOKEN"];
async function silent(env, { runs, seen, code }) {               // no good end for hours: what is true now -> [why, what he can do]
  if (code >= 400 && code < 500) return KEY_ENDED(code);
  if (seen === "http 401") return KEY_ENDED(401);
  if (seen === "error" || /^http 5/.test(seen)) return ["GitHub itself does not answer", "Nothing for you to do: it starts again by itself when GitHub is back"];
  try { if (/^disabled/.test((await github(env, "actions/workflows/pipeline.yml")).state)) return ["The pipeline's clock is switched off at GitHub", "On GitHub open the tab Actions, tap Pipeline and then Enable workflow"]; } catch (e) { /* unread */ }
  const done = runs.filter(r => r.status === "completed");
  if (done.length && done.every(r => r.conclusion !== "success")) return ["The pipeline starts at GitHub but breaks off every time", CLAUDE];
  return ["GitHub takes the start, but no run of the pipeline comes to an end", CLAUDE];
}
async function road(env) {                                       // the way out: WhatsApp, with the key he typed here; null = not there yet
  const phone = await env.RE_KV.get("wa_phone_id"); return env.WA_TOKEN && env.OWNER_WA && phone ? phone : null;
}
async function tell(env, phone, label, text) {                   // the ONE template (whatifs/wa.py OPEN_BODY): it goes inside and outside the 24-hour window. True = Meta took it
  try {
    const r = await fetch(`https://graph.facebook.com/v27.0/${phone}/messages`, { method: "POST", headers: { "authorization": `Bearer ${env.WA_TOKEN}`, "content-type": "application/json" },
      body: JSON.stringify({ messaging_product: "whatsapp", to: env.OWNER_WA, type: "template", template: { name: "re_open_v1", language: { code: "en" }, components: [
        { type: "body", parameters: [{ type: "text", text: label }, { type: "text", text }] },
        { type: "button", sub_type: "quick_reply", index: "0", parameters: [{ type: "payload", payload: "OPEN|needs" }] }] } }) });
    return r.ok;
  } catch (e) { return false; }
}
async function hello(env, phone) {                               // a new key proves itself once, before the day it is needed; a wrong one is tried three times
  const k = await sessionK(env.WA_RELAY_KEY, env.WA_TOKEN), [was, n] = String(await env.RE_KV.get("wd_hello") || "").split(":"), done = was === k ? n : "0";
  if (done === "ok" || Number(done) >= TRIES) return;
  await env.RE_KV.put("wd_hello", `${k}:${Number(done) + 1}`);
  if (await tell(env, phone, "Alarm", "The alarm outside GitHub is on: it writes to you when GitHub does not start the pipeline. Nothing to do now.")) await env.RE_KV.put("wd_hello", `${k}:ok`);
}
async function outside(env, now, seenNow) {
  const kv = env.RE_KV, hours = Number(env.WATCHDOG_ALARM_H || 12), { runs, code } = seenNow;
  if (!kv || !(hours > 0)) return "off";
  const phone = await road(env); if (phone) await hello(env, phone);
  let snap = null; try { snap = JSON.parse(await kv.get("snapshot")); } catch (e) { /* no copy, or an unreadable one */ }
  const kept = await kv.get("wd_alarm") || "{}", st = JSON.parse(kept), note = async x => { const v = JSON.stringify(x); if (v !== kept) await kv.put("wd_alarm", v); };
  if (snap?.engine?.status === "paused" && !snap.engine.paused_until) { await note({}); return "paused"; }      // for good; a pause with an end date is over by itself, so he is told
  const no = code === 204 ? 0 : code >= 400 && code < 500 ? (st.no || 0) + 1 : st.no || 0;      // refused asks in a row; a GitHub that is down (5xx, no answer) refuses nothing
  let ok = runs.find(r => r.conclusion === "success");
  if (!ok && runs.length) try { ok = ((await github(env, "actions/workflows/pipeline.yml/runs?status=success&per_page=1")).workflow_runs || [])[0]; } catch (e) { /* the snapshot's age decides */ }
  const good = Math.max(ok ? Date.parse(ok.updated_at) : 0, Date.parse(snap?.generated_at) || 0), no_start = await refusal(env, runs);
  let f = null;
  if (no_start) f = [`GitHub refuses to start the pipeline${no_start.words ? ` ("${no_start.words}")` : ""}`,
    !no_start.words || /payment|spending|billing/i.test(no_start.words) ? "Look at its billing page: on github.com tap your picture, Settings, Billing and plans, and pay what is open. It starts again by itself after that" : CLAUDE];
  else if (no >= IN_A_ROW) f = KEY_ENDED(code || "refused");
  else if (good && now - good > hours * HOUR) f = await silent(env, seenNow);
  if (!f) {
    if (!st.told) { await note(no ? { no } : {}); return ""; }
    if (!(good > st.since)) { await note({ ...st, no }); return ""; }
    const more = { ...st, no, tries: (st.tries || 0) + 1 }; await note(more.tries < TRIES ? more : {});      // noted before it is sent: never twice in a row
    if (!phone || !(await tell(env, phone, "It runs again", `The pipeline came to a good end at GitHub on ${his(good)}. Nothing to do.`))) return "failed";
    await kv.put("wd_alarm", "{}"); return "over";
  }
  const text = `${f[0]}${good ? `; the last good run was ${his(good)}` : ""}. ${f[1]}.`;
  if (snap && !(snap.alarms || []).some(a => a.id === "OUTSIDE" && a.text === text))      // the dashboard needs no key: on top of his alarms until the pipeline's next copy
    await kv.put("snapshot", JSON.stringify({ ...snap, alarms: [{ id: "OUTSIDE", kind: "pipeline_stop", title: text.slice(0, 90), text, count: 1, last_at: new Date(now).toISOString(), links: [], buttons: {} },
      ...(snap.alarms || []).filter(a => a.id !== "OUTSIDE")] }));
  if (!phone) { await note({ ...st, no }); return "no key"; }
  if ((st.told || 0) >= DAYS || (st.last && now - st.last < 24 * HOUR - 5 * 60e3)) { await note({ ...st, no }); return "told"; }
  const tries = (st.tries || 0) + 1;
  await kv.put("wd_alarm", JSON.stringify({ no, since: st.since || now, told: (st.told || 0) + 1, last: now }));      // noted BEFORE it is sent: a store that takes no note sends nothing
  if (await tell(env, phone, "ALARM", text)) return "sent";
  await kv.put("wd_alarm", JSON.stringify({ ...st, no, ...(tries < TRIES ? { tries } : { tries: 0, last: now }) })); return "failed";      // Meta refused it: again in ten minutes, three times a day
}

/* ---------------------------------------------------------------- WhatsApp webhook */
function waVerify(url, env) {
  const mode = url.searchParams.get("hub.mode"), token = url.searchParams.get("hub.verify_token"), ch = url.searchParams.get("hub.challenge");
  if (mode === "subscribe" && token && safeEq(token, env.WA_VERIFY_TOKEN || "")) return new Response(ch || "", { status: 200 });
  return new Response("Forbidden", { status: 403 });
}
export function normaliseMessage(m) {                          // only the fields the pipeline needs; never logged
  const out = { id: m.id, ts: m.timestamp, type: m.type };
  if (m.type === "text") out.text = m.text?.body || "";
  else if (m.type === "button") { out.payload = m.button?.payload || ""; out.text = m.button?.text || ""; }
  else if (m.type === "interactive") {
    const br = m.interactive?.button_reply || m.interactive?.list_reply || {};
    out.payload = br.id || ""; out.text = br.title || "";
  } else if (m.type === "image" || m.type === "video" || m.type === "document") { out.media_id = m[m.type]?.id || ""; out.text = m[m.type]?.caption || ""; }
  else if (m.type === "reaction") { out.payload = m.reaction?.emoji || ""; out.reply_to = m.reaction?.message_id || ""; }
  return out;
}
async function waInbound(req, env) {
  const raw = await req.text();
  const given = req.headers.get("x-hub-signature-256") || "";
  const expected = "sha256=" + await hmacHex(env.WA_APP_SECRET || "", raw);
  if (!safeEq(given, expected)) return new Response("Bad signature", { status: 401 });
  let body; try { body = JSON.parse(raw); } catch (e) { return new Response("", { status: 200 }); }
  const messages = [], statuses = [];
  for (const entry of body.entry || []) for (const ch of entry.changes || []) {
    const v = ch.value || {};
    const mine = (v.messages || []).some(m => String(m.from) === String(env.OWNER_WA)) || (v.statuses || []).some(s => String(s.recipient_id) === String(env.OWNER_WA)), id = String(v.metadata?.phone_number_id || "");
    if (mine && id) try { if ((await env.RE_KV.get("wa_phone_id")) !== id) await env.RE_KV.put("wa_phone_id", id); } catch (e) { /* learned from the next one */ }      // OUTSIDE 1: which number writes to him
    for (const m of v.messages || []) if (String(m.from) === String(env.OWNER_WA)) messages.push(normaliseMessage(m));
    for (const s of v.statuses || []) if (String(s.recipient_id) === String(env.OWNER_WA)) statuses.push({ id: s.id, status: s.status, ts: s.timestamp });
  }
  const failed = statuses.filter(s => String(s.status) === "failed");   // U1 fix 235 (J19-1; CA5-3): a status alone starts a run only when it is failed - kept first, as his messages are
  if (messages.length || failed.length) {                       // CE-1b (R1-144 (b)): a status-only webhook starts no run; each message of his is kept first
    let lost = false;                                           // a message that is not kept is answered 503: Meta delivers it again; the pipeline dedupes by its id
    for (const m of messages) { try { await keep(env, "wa:" + m.id, { messages: [m], statuses: [] }); } catch (e) { lost = true; } }
    for (const s of failed) { try { await keep(env, "wa:status:" + s.id, { messages: [], statuses: [s] }); } catch (e) { lost = true; } }
    try { await dispatch(env, "wa_inbound", { messages, statuses }); } catch (e) { /* the next run's drain handles the kept messages; the pipeline dedupes by message id */ }
    if (lost) return new Response("", { status: 503 });
  }
  return new Response("", { status: 200 });                     // always 200: anything else makes Meta retry and disable the webhook
}

/* ---------------------------------------------------------------- Mission Control */
const FALLBACK_HTML = `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Mission Control</title>
<body style="font-family:system-ui;background:#151A2E;color:#ECEEF6;display:grid;place-items:center;height:100vh;margin:0;text-align:center;padding:24px">
<div><h1 style="font-weight:600">Mission Control is not published yet</h1><p>The pipeline publishes the page on its next run (every 30 minutes). Nothing is wrong.</p></div>`;

function cookieToken(req, name) {
  const c = req.headers.get("cookie") || "";
  for (const part of c.split(";")) { const [k, ...v] = part.trim().split("="); if (k === name) return v.join("="); }
  return "";
}
async function app(req, env, url, root) {
  const rel = url.pathname.slice(root.length);
  if (rel === "") return Response.redirect(url.origin + root + "/", 301);
  const secHeaders = { "x-frame-options": "DENY", "referrer-policy": "no-referrer", "x-content-type-options": "nosniff" };
  if (rel === "/" && req.method === "GET") {
    const html = (await env.RE_KV.get("app_html")) || FALLBACK_HTML;
    return new Response(html, { headers: { ...secHeaders, "content-type": "text/html; charset=utf-8", "cache-control": "no-store",
      "content-security-policy": "default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data:; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'" } });
  }
  if (rel === "/api/login" && req.method === "POST") return login(req, env, root);
  if (!rel.startsWith("/api/")) return new Response("Not found", { status: 404 });
  const pinStored = await env.RE_KV.get("pin_hash");              // PATCH1-M7a: a session holds only while the PIN it was signed under is in KV
  if (!pinStored || !(await verifySession(env.SESSION_KEY, cookieToken(req, "re_s"), await sessionK(env.SESSION_KEY, pinStored)))) {
    const enrolled = !!pinStored;                                 // fix 2026-11-07: tell the page to run the two-entry PIN setup
    return json(enrolled ? { error: "Signed out" } : { error: "Create your PIN", setup: true }, 401);
  }
  if (rel === "/api/snapshot" && req.method === "GET") {
    const snap = await env.RE_KV.get("snapshot");
    return snap ? new Response(snap, { headers: { ...secHeaders, "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } })
                : json({ error: "No snapshot yet. The pipeline writes one on its next run." }, 404);
  }
  const thumb = rel.match(/^\/api\/thumb\/(EP[0-9]{6,14}|DRAFT[0-9]{6,14}|SH[0-9]{6,14}|BRK[0-9]{6,14})\/([ABC])$/);      // finish-7dec 19: a Short's id too (dash.THUMB_RX)
  if (thumb && req.method === "GET") {
    const img = await env.RE_KV.get(`thumb:${thumb[1]}:${thumb[2]}`, { type: "arrayBuffer" });
    return img ? new Response(img, { headers: { ...secHeaders, "content-type": "image/jpeg", "cache-control": "private, max-age=300" } })
               : new Response("", { status: 404 });
  }
  if (rel === "/api/input" && req.method === "POST") {             // v12 B-OWNER (PART 6): his words leave the Worker only encrypted; nothing is logged
    let body; try { body = await req.json(); } catch (e) { return json({ error: "Bad request" }, 400); }
    const text = String(body?.text ?? "").trim(), card = String(body?.card ?? "");
    if (text.length < 1 || text.length > 2000) return json({ error: "Type between 1 and 2,000 characters." }, 400);
    if (card !== "" && !/^[A-Za-z0-9_.:\-]{1,64}$/.test(card)) return json({ error: "That card is not known." }, 400);
    const id = crypto.randomUUID();
    const item = { id, verb: "INPUT", text, card, ts: Date.now(), src: "dash" };
    try { await keep(env, id, item); } catch (e) { return json({ error: "Not saved - nothing was kept. Try again in a minute." }, 503); }
    const sent = await dispatch(env, "dash_action", item).catch(() => false);
    return json({ ok: true, id, stored: true, sent });          // CE-1b: a 2xx means KEPT (CR-7-1); a refused dispatch is handled by the next run's drain
  }
  if (rel === "/api/action" && req.method === "POST") {
    let body; try { body = await req.json(); } catch (e) { return json({ error: "Bad request" }, 400); }
    const verb = String(body?.verb || "");
    if (!/^[A-Z]{2,12}(\|[A-Za-z0-9_.:+\-]{0,80}){0,3}$/.test(verb)) return json({ error: "That action is not allowed." }, 400);
    const id = crypto.randomUUID();
    const item = { id, verb, ts: Date.now(), src: "dash" };
    try { await keep(env, id, item); } catch (e) { return json({ error: "Not saved - nothing was kept. Try again in a minute." }, 503); }
    const sent = await dispatch(env, "dash_action", item).catch(() => false);
    return json({ ok: true, id, stored: true, sent });          // CE-1b: a 2xx means KEPT (CR-7-1); a refused dispatch is handled by the next run's drain
  }
  return json({ error: "Not found" }, 404);
}
async function login(req, env, root) {
  let body; try { body = await req.json(); } catch (e) { return json({ error: "Bad request" }, 400); }
  const pin = String(body?.pin || "").replace(/\D/g, "");
  if (pin.length !== 6) return json({ error: "The PIN has 6 digits." }, 400);
  const ip = req.headers.get("cf-connecting-ip") || "0";
  const failKey = "pinfail:" + ip, allKey = "pinfail:all";       // PATCH1-M7a: one count per address and one for every address together
  const fails = Number((await env.RE_KV.get(failKey)) || 0);
  if (fails >= 5) return json({ error: "Locked for 15 minutes after 5 wrong PINs." }, 429);
  const allFails = Number((await env.RE_KV.get(allKey)) || 0);
  if (allFails >= 20) return json({ error: "Locked for 15 minutes: too many wrong PINs." }, 429);
  let stored = await env.RE_KV.get("pin_hash");
  if (!stored) { stored = await pinHash(pin); await env.RE_KV.put("pin_hash", stored); }     // first login enrols the PIN (the secret path protects this moment)
  else if (!(await pinVerify(pin, stored))) {
    await env.RE_KV.put(failKey, String(fails + 1), { expirationTtl: 900 });
    await env.RE_KV.put(allKey, String(allFails + 1), { expirationTtl: 900 });
    return json({ error: `That PIN did not match (${4 - fails} tries left).` }, 401);
  }
  await env.RE_KV.delete(failKey);                               // a right PIN clears its own address only, never the count of every address
  const token = await signSession(env.SESSION_KEY, 30, await sessionK(env.SESSION_KEY, stored));
  return json({ ok: true }, 200, { "set-cookie": `re_s=${token}; Path=${root}; HttpOnly; Secure; SameSite=Strict; Max-Age=2592000` });
}

/* ---------------------------------------------------------------- router */
export default {
  async scheduled(event, env, ctx) { ctx.waitUntil(watchdog(env)); },      // v11: Cloudflare Cron Trigger "*/10 * * * *"
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname === "/webhook") {
      if (req.method === "GET") return waVerify(url, env);
      if (req.method === "POST") return waInbound(req, env);
      return new Response("", { status: 405 });
    }
    const pub = url.pathname.match(/^\/pub\/([a-f0-9]{32})\.jpg$/);      // short-lived public JPEGs for Instagram carousels (unguessable keys, 1-day TTL set by the pipeline)
    if (pub && req.method === "GET") {
      const img = await env.RE_KV.get("pub:" + pub[1], { type: "arrayBuffer" });
      return img ? new Response(img, { headers: { "content-type": "image/jpeg", "cache-control": "public, max-age=3600", "x-content-type-options": "nosniff" } })
                 : new Response("Not found", { status: 404 });
    }
    if (env.APP_PATH) {
      const root = "/app/" + env.APP_PATH;
      if (url.pathname === root || url.pathname.startsWith(root + "/")) return app(req, env, url, root);
    }
    return new Response("Not found", { status: 404 });
  }
};
