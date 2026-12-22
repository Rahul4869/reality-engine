// relay/test_worker.mjs — run with: node --test relay/test_worker.mjs   (Node 18+; uses global WebCrypto)
import test from "node:test";
import assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import worker, { hmacHex, encrypt, decrypt, pinHash, pinVerify, signSession, verifySession, sessionK, watchdog } from "./worker.js";
import { webcrypto } from "node:crypto";
if (!globalThis.crypto) globalThis.crypto = webcrypto;          // Node 18 only; Cloudflare and Node 20+ have it (never put this in worker.js)

const KEY = Buffer.from(new Uint8Array(32).map((_, i) => i * 7 + 3)).toString("base64");
function kv() {
  const m = new Map(), ttl = new Map();
  return { m, ttl, async get(k, o) { const v = m.get(k); if (v === undefined) return null; return o && o.type === "arrayBuffer" ? v : v; },
           async put(k, v, o) { m.set(k, v); ttl.set(k, o && o.expirationTtl); }, async delete(k) { m.delete(k); ttl.delete(k); } };
}
function env(extra = {}) {
  return { WA_VERIFY_TOKEN: "vt-123", WA_APP_SECRET: "app-secret", WA_RELAY_KEY: KEY, OWNER_WA: "919800000000",
           GH_DISPATCH_TOKEN: "ghp_test", GH_REPO: "owner/reality-engine", APP_PATH: "p".repeat(24), SESSION_KEY: "s".repeat(32), RE_KV: kv(), ...extra };
}
let sent = [];
globalThis.fetch = async (url, init) => { sent.push({ url, body: JSON.parse(init.body) }); return new Response(null, { status: 204 }); };
const root = e => "https://w.example/app/" + e.APP_PATH;
const req = (url, init = {}) => new Request(url, init);
const post = (url, body, headers = {}) => req(url, { method: "POST", headers: { "content-type": "application/json", ...headers }, body: JSON.stringify(body) });
// PATCH1-M7a: a session holds only while the PIN it was signed under is in KV - a signed-in cookie enrols a PIN and is bound to its hash
async function signedIn(e, days = 1, pin = "123456") {
  const stored = await pinHash(pin); await e.RE_KV.put("pin_hash", stored);
  return "re_s=" + await signSession(e.SESSION_KEY, days, await sessionK(e.SESSION_KEY, stored));
}

test("verify handshake", async () => {
  const e = env();
  let r = await worker.fetch(req("https://w.example/webhook?hub.mode=subscribe&hub.verify_token=vt-123&hub.challenge=42"), e);
  assert.equal(r.status, 200); assert.equal(await r.text(), "42");
  r = await worker.fetch(req("https://w.example/webhook?hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=42"), e);
  assert.equal(r.status, 403);
});

test("webhook: bad signature 401, owner forwarded encrypted, stranger dropped", async () => {
  const e = env(); sent = [];
  const body = JSON.stringify({ entry: [{ changes: [{ value: { messages: [
    { id: "wamid.1", from: "919800000000", timestamp: "1", type: "text", text: { body: "hello secret idea" } },
    { id: "wamid.2", from: "111", timestamp: "1", type: "text", text: { body: "spam" } } ] } }] }] });
  let r = await worker.fetch(req("https://w.example/webhook", { method: "POST", headers: { "x-hub-signature-256": "sha256=00" }, body }), e);
  assert.equal(r.status, 401); assert.equal(sent.length, 0);
  const sig = "sha256=" + await hmacHex("app-secret", body);
  r = await worker.fetch(req("https://w.example/webhook", { method: "POST", headers: { "x-hub-signature-256": sig }, body }), e);
  assert.equal(r.status, 200); assert.equal(sent.length, 1);
  assert.equal(sent[0].body.event_type, "wa_inbound");
  assert.ok(!JSON.stringify(sent[0].body).includes("hello secret idea"), "plain text must not leave the Worker");
  const p = await decrypt(KEY, sent[0].body.client_payload);
  assert.equal(p.messages.length, 1); assert.equal(p.messages[0].text, "hello secret idea");
  writeFileSync(new URL("./_interop_payload.json", import.meta.url), JSON.stringify({ key: KEY, payload: sent[0].body.client_payload }));
});

test("first visit asks for PIN setup; enrol; then plain sign-in prompt", async () => {
  const e = env();
  let r = await worker.fetch(req(root(e) + "/api/snapshot"), e);
  assert.equal(r.status, 401); assert.equal((await r.json()).setup, true);
  r = await worker.fetch(post(root(e) + "/api/login", { pin: "123456" }), e);
  assert.equal(r.status, 200);
  const cookie = r.headers.get("set-cookie"); assert.match(cookie, /re_s=.*HttpOnly; Secure; SameSite=Strict/);
  assert.match(e.RE_KV.m.get("pin_hash"), /^pbkdf2\$30000\$/);
  r = await worker.fetch(req(root(e) + "/api/snapshot"), e);
  assert.equal(r.status, 401); assert.equal((await r.json()).setup, undefined);
  const c = cookie.split(";")[0];
  r = await worker.fetch(req(root(e) + "/api/snapshot", { headers: { cookie: c } }), e);
  assert.equal(r.status, 404);                                   // no snapshot published yet
  await e.RE_KV.put("snapshot", JSON.stringify({ generated_at: "x", acks: [] }));
  r = await worker.fetch(req(root(e) + "/api/snapshot", { headers: { cookie: c } }), e);
  assert.equal(r.status, 200); assert.deepEqual((await r.json()).acks, []);
});

test("wrong PIN five times locks for 15 minutes", async () => {
  const e = env(); await e.RE_KV.put("pin_hash", await pinHash("111111"));
  for (let i = 0; i < 5; i++) {
    const r = await worker.fetch(post(root(e) + "/api/login", { pin: "222222" }, { "cf-connecting-ip": "1.2.3.4" }), e);
    assert.equal(r.status, 401);
  }
  const r = await worker.fetch(post(root(e) + "/api/login", { pin: "111111" }, { "cf-connecting-ip": "1.2.3.4" }), e);
  assert.equal(r.status, 429);
});

test("action: verb regex, session required, encrypted dispatch", async () => {
  const e = env(); sent = [];
  let r = await worker.fetch(post(root(e) + "/api/action", { verb: "PICK|EP202611140|B" }), e);
  assert.equal(r.status, 401);
  const c = await signedIn(e, 1);
  r = await worker.fetch(post(root(e) + "/api/action", { verb: "rm -rf /" }, { cookie: c }), e);
  assert.equal(r.status, 400); assert.equal(sent.length, 0);
  r = await worker.fetch(post(root(e) + "/api/action", { verb: "PICK|EP202611140|B" }, { cookie: c }), e);
  assert.equal(r.status, 200); assert.equal(sent.length, 1); assert.equal(sent[0].body.event_type, "dash_action");
  const p = await decrypt(KEY, sent[0].body.client_payload);
  assert.equal(p.verb, "PICK|EP202611140|B"); assert.equal(p.src, "dash"); assert.ok(p.id);
});

test("input (v12 B-OWNER): session required, 1 to 2,000 characters, a card's id or none, his words leave only encrypted", async () => {
  const e = env(); sent = [];
  let r = await worker.fetch(post(root(e) + "/api/input", { text: "more wonder please", card: "" }), e);
  assert.equal(r.status, 401); assert.equal(sent.length, 0);                                       // signed out
  const c = await signedIn(e, 1);
  for (const bad of [{ text: "   " }, { text: "x".repeat(2001) }, { text: "ok", card: "two words" }, { text: "ok", card: "c".repeat(65) }]) {
    r = await worker.fetch(post(root(e) + "/api/input", bad, { cookie: c }), e);
    assert.equal(r.status, 400, JSON.stringify(bad).slice(0, 60));
  }
  assert.equal(sent.length, 0);
  const words = "Make the first second of every Short louder, please";
  r = await worker.fetch(post(root(e) + "/api/input", { text: "  " + words + "  ", card: "A2026111912000000000001" }, { cookie: c }), e);
  assert.equal(r.status, 200); assert.equal(sent.length, 1); assert.equal(sent[0].body.event_type, "dash_action");
  assert.ok(!JSON.stringify(sent[0].body).includes("first second of every Short"), "his words must not leave the Worker in plain text");
  const p = await decrypt(KEY, sent[0].body.client_payload);
  assert.equal(p.verb, "INPUT"); assert.equal(p.text, words); assert.equal(p.card, "A2026111912000000000001"); assert.equal(p.src, "dash"); assert.ok(p.id);
  r = await worker.fetch(post(root(e) + "/api/input", { text: "y".repeat(2000) }, { cookie: c }), e);
  assert.equal(r.status, 200); assert.equal(sent.length, 2); assert.equal((await decrypt(KEY, sent[1].body.client_payload)).card, "");
});

test("thumb route and wrong path", async () => {
  const e = env(); const c = await signedIn(e, 1);
  await e.RE_KV.put("thumb:EP202611140:A", new Uint8Array([255, 216, 255]).buffer);
  let r = await worker.fetch(req(root(e) + "/api/thumb/EP202611140/A", { headers: { cookie: c } }), e);
  assert.equal(r.status, 200); assert.equal(r.headers.get("content-type"), "image/jpeg");
  await e.RE_KV.put("thumb:SH202612070132:A", new Uint8Array([255, 216, 255]).buffer);      // finish-7dec 19: a Short's picture (dash.put_thumb), live after this Worker's deploy
  r = await worker.fetch(req(root(e) + "/api/thumb/SH202612070132/A", { headers: { cookie: c } }), e);
  assert.equal(r.status, 200); assert.equal(r.headers.get("content-type"), "image/jpeg");
  r = await worker.fetch(req(root(e) + "/api/thumb/SH202612070133/A", { headers: { cookie: c } }), e);
  assert.equal(r.status, 404);                                                              // none stored: the page drops the picture
  r = await worker.fetch(req("https://w.example/app/wrongpath/api/snapshot", { headers: { cookie: c } }), e);
  assert.equal(r.status, 404);
});

test("old 100k hashes still verify; sessions expire; crypto round trip", async () => {
  assert.ok(await pinVerify("654321", await pinHash("654321", 100000)));
  assert.ok(!(await pinVerify("000000", await pinHash("654321"))));
  assert.ok(await verifySession("k".repeat(32), await signSession("k".repeat(32), 1)));
  assert.ok(!(await verifySession("k".repeat(32), await signSession("k".repeat(32), -1))));
  assert.deepEqual(await decrypt(KEY, await encrypt(KEY, { a: 1 })), { a: 1 });
});

test("PIN hash CPU time (informative)", async () => {
  const t0 = performance.now(); await pinHash("123456"); const ms = performance.now() - t0;
  console.log(`pinHash at 30,000 iterations took ${ms.toFixed(1)} ms in this Node sandbox`);
  const t1 = performance.now(); await pinHash("123456", 100000); console.log(`at 100,000: ${(performance.now() - t1).toFixed(1)} ms`);
});

test("public carousel image route: only 32-hex keys, jpeg, 404 when gone", async () => {
  const e = env(); const k = "a".repeat(32);
  await e.RE_KV.put("pub:" + k, new Uint8Array([255, 216, 255]).buffer);
  let r = await worker.fetch(req("https://w.example/pub/" + k + ".jpg"), e);
  assert.equal(r.status, 200); assert.equal(r.headers.get("content-type"), "image/jpeg");
  r = await worker.fetch(req("https://w.example/pub/" + "b".repeat(32) + ".jpg"), e); assert.equal(r.status, 404);
  r = await worker.fetch(req("https://w.example/pub/../snapshot"), e); assert.equal(r.status, 404);
  r = await worker.fetch(req("https://w.example/pub/" + k + ".jpg", { method: "POST" }), e); assert.equal(r.status, 404);
});



// v11: the watchdog clock
test("watchdog dispatches a tick only when the last pipeline run is stale", async () => {
  const calls = [];
  const realFetch = globalThis.fetch;
  const mk = (createdMinAgo, status = 200) => async (url, opt = {}) => {
    calls.push([String(url), opt.method || "GET"]);
    if (String(url).includes("/actions/workflows/")) {
      if (status !== 200) return new Response("no", { status });
      return new Response(JSON.stringify({ workflow_runs: [{ created_at: new Date(Date.now() - createdMinAgo * 60e3).toISOString() }] }), { status: 200 });
    }
    return new Response(null, { status: 204 });
  };
  try {
    const e = env();
    globalThis.fetch = mk(20); let r = await watchdog(e); assert.equal(r.due, false); assert.equal(r.sent, false);
    globalThis.fetch = mk(70); r = await watchdog(e); assert.equal(r.due, true); assert.equal(r.sent, true);
    assert.ok(calls.some(([u, m]) => u.endsWith("/dispatches") && m === "POST"));
    globalThis.fetch = mk(0, 403); calls.length = 0;
    r = await watchdog(e); assert.equal(r.seen, "http 403"); assert.equal(r.sent, false);   // blind mode: dispatched < 60 min ago -> wait
    const st = JSON.parse(await e.RE_KV.get("wd_status")); assert.equal(st.seen, "http 403");
  } finally { globalThis.fetch = realFetch; }
});

test("CE-1b: his words are kept in KV before the dispatch; a refused dispatch still answers stored", async () => {
  const e = env(), c = await signedIn(e, 30), real = globalThis.fetch;
  globalThis.fetch = async () => new Response(null, { status: 500 });                 // GitHub refuses the dispatch
  try {
    const r = await worker.fetch(post(root(e) + "/api/input", { text: "more wonder please", card: "" }, { cookie: c }), e), j = await r.json();
    assert.equal(r.status, 200); assert.equal(j.stored, true); assert.equal(j.sent, false);
    const kept = await decrypt(e.WA_RELAY_KEY, JSON.parse(e.RE_KV.m.get("inbox:" + j.id)));
    assert.deepEqual([kept.id, kept.verb, kept.text], [j.id, "INPUT", "more wonder please"]);
  } finally { globalThis.fetch = real; }
});
test("CE-1b: a status-only webhook starts no run; his message is kept under its id", async () => {
  const e = env(); sent.length = 0;
  const hook = async (value) => { const raw = JSON.stringify({ entry: [{ changes: [{ value }] }] });
    return worker.fetch(new Request("https://re.test/webhook", { method: "POST", headers: { "x-hub-signature-256": "sha256=" + await hmacHex(e.WA_APP_SECRET, raw) }, body: raw }), e); };
  await hook({ statuses: [{ id: "wamid.S1", status: "delivered", timestamp: "1", recipient_id: e.OWNER_WA }] });
  assert.equal(sent.length, 0);
  await hook({ messages: [{ id: "wamid.M1", from: e.OWNER_WA, type: "text", text: { body: "hi" }, timestamp: "1" }] });
  assert.equal(sent.length, 1); assert.ok(e.RE_KV.m.get("inbox:wa:wamid.M1"));
  e.RE_KV.put = async () => { throw new Error("kv down"); };
  const r = await hook({ messages: [{ id: "wamid.M2", from: e.OWNER_WA, type: "text", text: { body: "hi" }, timestamp: "1" }] });
  assert.equal(r.status, 503);                                                        // not kept: Meta delivers it again
});
test("CE-1b: the key is in KV when the dispatch leaves; a failed put answers 503 and starts no run", async () => {
  const e = env(), c = await signedIn(e, 30), real = globalThis.fetch; let before = null, calls = 0;
  globalThis.fetch = async () => { calls++; before = [...e.RE_KV.m.keys()].filter(k => k.startsWith("inbox:")).length; return new Response(null, { status: 204 }); };
  try {
    let r = await worker.fetch(post(root(e) + "/api/action", { verb: "PICK|EP202611140|B" }, { cookie: c }), e); const j = await r.json();
    assert.equal(r.status, 200); assert.equal(before, 1); assert.equal(j.stored, true); assert.equal(j.sent, true);
    e.RE_KV.put = async () => { throw new Error("kv down"); }; calls = 0;
    r = await worker.fetch(post(root(e) + "/api/input", { text: "more wonder please", card: "" }, { cookie: c }), e);
    assert.equal(r.status, 503); assert.equal(calls, 0);
  } finally { globalThis.fetch = real; }
});
test("CA5-3: a failed status of an alarm reaches a run, kept first (U1 fix 235, J19-1)", async () => {
  const e = env(); sent.length = 0;
  const hook = async (value) => { const raw = JSON.stringify({ entry: [{ changes: [{ value }] }] });
    return worker.fetch(new Request("https://re.test/webhook", { method: "POST", headers: { "x-hub-signature-256": "sha256=" + await hmacHex(e.WA_APP_SECRET, raw) }, body: raw }), e); };
  await hook({ statuses: [{ id: "wamid.D1", status: "delivered", timestamp: "1", recipient_id: e.OWNER_WA }] });
  assert.equal(sent.length, 0);                                                       // delivered / read alone: still no run
  const r = await hook({ statuses: [{ id: "wamid.F1", status: "failed", timestamp: "2", recipient_id: e.OWNER_WA }] });
  assert.equal(r.status, 200); assert.equal(sent.length, 1);                          // failed alone: a run
  const kept = await decrypt(e.WA_RELAY_KEY, JSON.parse(e.RE_KV.m.get("inbox:wa:status:wamid.F1")));
  assert.deepEqual(kept.messages, []); assert.deepEqual(kept.statuses.map(s => [s.id, s.status]), [["wamid.F1", "failed"]]);
  e.RE_KV.put = async () => { throw new Error("kv down"); };
  const r2 = await hook({ statuses: [{ id: "wamid.F2", status: "failed", timestamp: "3", recipient_id: e.OWNER_WA }] });
  assert.equal(r2.status, 503);                                                       // not kept: Meta delivers it again
});
test("PATCH1-M7a: 20 wrong PINs from 20 addresses lock every address for 15 minutes, even the right PIN", async () => {
  const e = env(); await e.RE_KV.put("pin_hash", await pinHash("111111"));
  const at = i => ({ "cf-connecting-ip": "10.0.0." + i });
  for (let i = 0; i < 19; i++) {
    const r = await worker.fetch(post(root(e) + "/api/login", { pin: "222222" }, at(i)), e);
    assert.equal(r.status, 401, "address " + i);
  }
  let r = await worker.fetch(post(root(e) + "/api/login", { pin: "111111" }, at(0)), e);
  assert.equal(r.status, 200);                                                        // 19 misses: the right PIN still signs in
  assert.equal(e.RE_KV.m.get("pinfail:10.0.0.0"), undefined);
  assert.equal(e.RE_KV.m.get("pinfail:all"), "19");                                   // a right PIN clears only its own address
  r = await worker.fetch(post(root(e) + "/api/login", { pin: "222222" }, at(19)), e);
  assert.equal(r.status, 401);
  assert.equal(e.RE_KV.m.get("pinfail:all"), "20");
  assert.equal(e.RE_KV.ttl.get("pinfail:all"), 900); assert.equal(e.RE_KV.ttl.get("pinfail:10.0.0.19"), 900);   // both counts end by themselves after 15 minutes
  r = await worker.fetch(post(root(e) + "/api/login", { pin: "111111" }, at(99)), e);  // the 21st try, from a fresh address, with the right PIN
  assert.equal(r.status, 429); assert.equal(r.headers.get("set-cookie"), null);
  assert.equal((await r.json()).error, "Locked for 15 minutes: too many wrong PINs.");
  e.RE_KV.m.delete("pinfail:all");                                                    // the 15 minutes pass (KV's expirationTtl ends the count)
  r = await worker.fetch(post(root(e) + "/api/login", { pin: "111111" }, at(99)), e);
  assert.equal(r.status, 200);
});
test("PATCH1-M7a: deleting pin_hash ends every session at once; the next login sets a new PIN and an old cookie stays out", async () => {
  const e = env(); await e.RE_KV.put("snapshot", JSON.stringify({ generated_at: "x", acks: [] }));
  let r = await worker.fetch(post(root(e) + "/api/login", { pin: "123456" }), e);
  assert.equal(r.status, 200);
  const c = r.headers.get("set-cookie").split(";")[0];
  r = await worker.fetch(req(root(e) + "/api/snapshot", { headers: { cookie: c } }), e);
  assert.equal(r.status, 200);                                                        // signed in
  await e.RE_KV.delete("pin_hash");                                                   // every session ends here
  r = await worker.fetch(req(root(e) + "/api/snapshot", { headers: { cookie: c } }), e);
  assert.equal(r.status, 401); assert.equal((await r.json()).setup, true);
  r = await worker.fetch(post(root(e) + "/api/action", { verb: "PICK|EP202611140|B" }, { cookie: c }), e);
  assert.equal(r.status, 401);
  r = await worker.fetch(post(root(e) + "/api/login", { pin: "654321" }), e);         // the next login sets a new PIN
  assert.equal(r.status, 200); assert.ok(await pinVerify("654321", e.RE_KV.m.get("pin_hash")));
  const c2 = r.headers.get("set-cookie").split(";")[0];
  r = await worker.fetch(req(root(e) + "/api/snapshot", { headers: { cookie: c } }), e);
  assert.equal(r.status, 401); assert.equal((await r.json()).setup, undefined);       // the old cookie stays out under the new PIN
  r = await worker.fetch(req(root(e) + "/api/snapshot", { headers: { cookie: c2 } }), e);
  assert.equal(r.status, 200);
  const bare = "re_s=" + await signSession(e.SESSION_KEY, 1);                         // a cookie without the PIN's k (as every cookie before this patch)
  r = await worker.fetch(req(root(e) + "/api/snapshot", { headers: { cookie: bare } }), e);
  assert.equal(r.status, 401);
  const s = "k".repeat(32), t = await signSession(s, 1, "abc");
  assert.ok(await verifySession(s, t, "abc")); assert.ok(!(await verifySession(s, t, "abd"))); assert.ok(await verifySession(s, t));
});

// ---------------------------------------------------------------- OUTSIDE 1 (22 Dec 2026): the alarm that lives outside GitHub
// 12 Dec 2026, read from GitHub's own record: it TOOK every start (204), made a run and ended it in 3 to 7 seconds as "failure", its one job without a
// machine and without a step; the reason stood in the job's annotation. The clock saw a young run and said nothing for ten hours.
const MIN = 60e3, HOUR = 3600e3, T0 = Date.parse("2026-12-12T09:00:00Z");
const BILL = "The job was not started because recent account payments have failed or your spending limit needs to be increased. Please check the 'Billing & plans' section in your settings";
const iso = t => new Date(t).toISOString().replace(/\.\d+Z$/, "Z");
const run = (at, kind = "ok", id = Math.round(at / 1000)) => ({ id, status: kind === "queued" ? "queued" : "completed", conclusion: kind === "queued" ? null : kind === "ok" ? "success" : "failure",
  created_at: iso(at), run_started_at: iso(at), updated_at: iso(at + (kind === "refused" ? 4e3 : 130e3)) });
const refusals = (now, n) => Array.from({ length: n }, (_, i) => run(now - 5 * MIN - i * 50 * MIN, "refused"));
/* GitHub and Meta as they answer: w.runs newest first; w.wa, w.start, w.read = the status codes; what was sent to him is in w.said */
function world(w = {}) {
  w = { runs: [], start: 204, read: 200, wa: 200, words: BILL, jobs: 200, flow: "active", said: [], calls: [], ...w };
  w.fetch = async (url, init = {}) => {
    const u = String(url); w.calls.push(u);
    const ok = o => new Response(JSON.stringify(o), { status: 200 });
    if (u.startsWith("https://graph.facebook.com/")) { w.said.push({ url: u, auth: init.headers.authorization, body: JSON.parse(init.body) }); return new Response("{}", { status: w.wa }); }
    if (u.endsWith("/dispatches")) return new Response(null, { status: w.start });
    if (u.includes("/annotations")) return w.words === null ? new Response("no", { status: 403 }) : ok([{ annotation_level: "failure", message: w.words }]);
    if (/\/runs\/\d+\/jobs/.test(u)) { const r = w.runs.find(x => u.includes("/" + x.id + "/")), ran = Date.parse(r.updated_at) - Date.parse(r.run_started_at) > 9e3 || w.crash;
      return w.jobs === 200 ? ok({ jobs: [{ id: 77, conclusion: "failure", runner_id: ran ? 5 : 0, steps: ran ? [{ name: "Set up job" }] : [] }] }) : new Response("no", { status: w.jobs }); }
    if (u.includes("/pipeline.yml/runs")) { if (w.read !== 200) return new Response("no", { status: w.read });
      const s = new URL(u).searchParams, l = s.get("status") === "success" ? w.runs.filter(r => r.conclusion === "success") : w.runs; return ok({ workflow_runs: l.slice(0, Number(s.get("per_page"))) }); }
    if (u.endsWith("/pipeline.yml")) return ok({ state: w.flow });
    throw new Error("an address nobody expected: " + u);
  };
  return w;
}
const snap = (at, engine = { status: "running", paused_until: "" }) => JSON.stringify({ generated_at: iso(at), engine, alarms: [] });
async function keyed(extra = {}) {                                 // the owner's Worker after his one step: the key typed, its first line sent, the number learned
  const e = env({ WA_TOKEN: "wa-token-1", ...extra }); await e.RE_KV.put("wa_phone_id", "555000");
  if (e.WA_TOKEN) await e.RE_KV.put("wd_hello", (await sessionK(KEY, e.WA_TOKEN)) + ":ok"); return e;
}
async function at(w, e, now) { const real = globalThis.fetch; globalThis.fetch = w.fetch; try { return await watchdog(e, now); } finally { globalThis.fetch = real; } }
const line = m => m.body.template.components[0].parameters.map(p => p.text).join(" | ");

test("OUTSIDE 1: 12 December again - six starts refused in a row reach him once a day for three days with GitHub's reason, then 'it runs again' once", async () => {
  const e = await keyed(), w = world({ runs: refusals(T0, 6).concat(run(T0 - 6 * HOUR)) }); await e.RE_KV.put("snapshot", snap(T0 - 6 * HOUR));
  let r = await at(w, e, T0);
  assert.equal(r.alarm, "sent"); assert.equal(w.said.length, 1);
  const m = w.said[0]; assert.match(m.url, /^https:\/\/graph\.facebook\.com\/v\d+\.0\/555000\/messages$/); assert.equal(m.auth, "Bearer wa-token-1");
  assert.equal(m.body.to, e.OWNER_WA); assert.equal(m.body.type, "template"); assert.equal(m.body.template.name, "re_open_v1");
  assert.match(line(m), /GitHub refuses to start/); assert.match(line(m), /billing page/i); assert.match(line(m), /payments have failed/);
  for (let i = 1; i < 140; i++) { w.runs = refusals(T0 + i * 10 * MIN, 7); await at(w, e, T0 + i * 10 * MIN); }          // the whole day, every ten minutes
  assert.equal(w.said.length, 1, "once a day");
  for (let d = 1; d < 8; d++) { w.runs = refusals(T0 + d * 24 * HOUR, 7); await at(w, e, T0 + d * 24 * HOUR); }
  assert.equal(w.said.length, 3, "at most three days");
  const back = T0 + 8 * 24 * HOUR; w.runs = [run(back - 5 * MIN)].concat(refusals(back - HOUR, 6));
  r = await at(w, e, back); assert.equal(w.said.length, 4); assert.match(line(w.said[3]), /^It runs again \| /); assert.equal(r.alarm, "over");
  await at(w, e, back + 10 * MIN); assert.equal(w.said.length, 4);
});

test("OUTSIDE 1: five refusals are not six; a run that ran and crashed is no refusal; one that crashed in seconds with a step is none either", async () => {
  let e = await keyed(), w = world({ runs: refusals(T0, 5).concat(run(T0 - 5 * HOUR)) });
  assert.equal((await at(w, e, T0)).alarm, ""); assert.equal(w.said.length, 0);
  w = world({ runs: Array.from({ length: 7 }, (_, i) => run(T0 - 5 * MIN - i * 50 * MIN, "crashed")).concat(run(T0 - 6 * HOUR)) });
  await at(w, e, T0); assert.equal(w.said.length, 0);
  w = world({ runs: refusals(T0, 6).concat(run(T0 - 6 * HOUR)), crash: true });
  await at(w, e, T0); assert.equal(w.said.length, 0);
});

test("OUTSIDE 1: no good end for over 12 hours is told with what is true then: it breaks off, its clock is off, GitHub is down", async () => {
  const crashed = n => Array.from({ length: n }, (_, i) => run(T0 - 5 * MIN - i * 50 * MIN, "crashed"));
  let e = await keyed(), w = world({ runs: crashed(14).concat(run(T0 - 11.5 * HOUR)) });
  await at(w, e, T0); assert.equal(w.said.length, 0);                                              // 11 and a half hours: not yet
  w = world({ runs: crashed(15).concat(run(T0 - 12.5 * HOUR)) }); await at(w, e, T0);
  assert.equal(w.said.length, 1); assert.match(line(w.said[0]), /breaks off every time/); assert.doesNotMatch(line(w.said[0]), /billing/i);
  e = await keyed(); w = world({ runs: [run(T0 - 13 * HOUR)], flow: "disabled_inactivity" }); await at(w, e, T0);
  assert.equal(w.said.length, 1); assert.match(line(w.said[0]), /switched off/); assert.match(line(w.said[0]), /Enable workflow/);
  e = await keyed(); w = world({ read: 503, start: 503 }); await e.RE_KV.put("snapshot", snap(T0 - 13 * HOUR)); await at(w, e, T0);
  assert.equal(w.said.length, 1); assert.match(line(w.said[0]), /GitHub itself does not answer/);
  e = await keyed(); w = world({ read: 503, start: 503 }); await e.RE_KV.put("snapshot", snap(T0 - 2 * HOUR));
  for (let i = 0; i < 12; i++) await at(w, e, T0 + i * 10 * MIN);
  assert.equal(w.said.length, 0, "GitHub down for two hours is no refusal");
});

test("OUTSIDE 1: a start answered 401 six times in a row names the key; a start that goes clears the count", async () => {
  const e = await keyed(), w = world({ read: 401, start: 401 }); await e.RE_KV.put("snapshot", snap(T0 - HOUR));
  for (let i = 0; i < 5; i++) await at(w, e, T0 + i * 10 * MIN);
  assert.equal(w.said.length, 0);
  w.start = 204; await at(w, e, T0 + 50 * MIN); w.start = 401;                                      // it went once: the row is broken
  const t = T0 + 3 * HOUR; for (let i = 0; i < 5; i++) await at(w, e, t + i * 10 * MIN);
  assert.equal(w.said.length, 0);
  await at(w, e, t + 50 * MIN); assert.equal(w.said.length, 1);
  assert.match(line(w.said[0]), /answer 401/); assert.match(line(w.said[0]), /GH_DISPATCH_TOKEN/);
});

test("OUTSIDE 1: GitHub's own reason is said when it is another one, and unread it is not guessed", async () => {
  let e = await keyed(), w = world({ runs: refusals(T0, 6), words: "The job was not acquired by Runner of type hosted even after multiple attempts" });
  await at(w, e, T0); assert.match(line(w.said[0]), /not acquired by Runner/); assert.doesNotMatch(line(w.said[0]), /billing/i);
  e = await keyed(); w = world({ runs: refusals(T0, 6), words: null }); await at(w, e, T0);
  assert.match(line(w.said[0]), /GitHub refuses to start/); assert.match(line(w.said[0]), /billing page/i); assert.doesNotMatch(line(w.said[0]), /payments have failed/);
  for (const m of w.said) assert.ok(m.body.template.components[0].parameters.every(p => !/[\n\t]| {5,}/.test(p.text)), "Meta refuses a line break in a template");
});

test("OUTSIDE 1: paused for good is no fault; a pause with an end date still tells him", async () => {
  let e = await keyed(), w = world({ runs: refusals(T0, 7) }); await e.RE_KV.put("snapshot", snap(T0 - 20 * HOUR, { status: "paused", paused_until: "" }));
  assert.equal((await at(w, e, T0)).alarm, "paused"); assert.equal(w.said.length, 0);
  await e.RE_KV.put("snapshot", snap(T0 - 20 * HOUR, { status: "paused" })); await at(w, e, T0 + 10 * MIN); assert.equal(w.said.length, 0);      // a copy of before this patch
  await e.RE_KV.put("snapshot", snap(T0 - 20 * HOUR, { status: "paused", paused_until: iso(T0 + 48 * HOUR) })); await at(w, e, T0 + 20 * MIN); assert.equal(w.said.length, 1);
});

test("OUTSIDE 1: without the key nothing is sent, the dashboard shows the alarm on top, and the message goes once the key is there", async () => {
  const e = await keyed({ WA_TOKEN: "" }), w = world({ runs: refusals(T0, 6) }); await e.RE_KV.put("snapshot", snap(T0 - 6 * HOUR));
  let r = await at(w, e, T0); assert.equal(r.alarm, "no key"); assert.equal(w.said.length, 0);
  assert.equal(JSON.parse(await e.RE_KV.get("wd_status")).alarm, "no key");
  let s = JSON.parse(await e.RE_KV.get("snapshot")); assert.equal(s.alarms.length, 1); assert.equal(s.alarms[0].id, "OUTSIDE"); assert.match(s.alarms[0].text, /GitHub refuses to start/);
  assert.equal(s.generated_at, iso(T0 - 6 * HOUR), "the copy stays as old as it is");
  await at(w, e, T0 + 10 * MIN); s = JSON.parse(await e.RE_KV.get("snapshot")); assert.equal(s.alarms.length, 1);
  e.WA_TOKEN = "wa-token-1"; await e.RE_KV.put("wd_hello", (await sessionK(KEY, e.WA_TOKEN)) + ":ok");
  r = await at(w, e, T0 + 20 * MIN); assert.equal(r.alarm, "sent"); assert.equal(w.said.length, 1);
});

test("OUTSIDE 1: a message Meta refused is tried again, at most three times a day; a store that takes no note sends nothing; the clock runs on", async () => {
  let e = await keyed(), w = world({ runs: refusals(T0, 7), wa: 400 });
  for (let i = 0; i < 20; i++) { const r = await at(w, e, T0 + i * 10 * MIN); assert.equal(r.seen, "runs"); }
  assert.equal(w.said.length, 3);
  e = await keyed(); w = world({ runs: refusals(T0, 7).map(r => ({ ...r, created_at: iso(T0 - 2 * HOUR) })) }); const put = e.RE_KV.put;
  e.RE_KV.put = async (k, v, o) => { if (k === "wd_alarm") throw new Error("kv down"); return put(k, v, o); };
  const r = await at(w, e, T0); assert.equal(w.said.length, 0, "never a message it cannot remember"); assert.equal(r.sent, true, "the start is still asked");
});

test("OUTSIDE 1: his number's id is learned from a signed webhook of his own, never from a stranger's", async () => {
  const e = env(), hook = async value => { const raw = JSON.stringify({ entry: [{ changes: [{ value }] }] });
    return worker.fetch(new Request("https://re.test/webhook", { method: "POST", headers: { "x-hub-signature-256": "sha256=" + await hmacHex(e.WA_APP_SECRET, raw) }, body: raw }), e); };
  await hook({ metadata: { phone_number_id: "999" }, messages: [{ id: "wamid.X", from: "111", type: "text", text: { body: "hi" }, timestamp: "1" }] });
  assert.equal(await e.RE_KV.get("wa_phone_id"), null);
  await hook({ metadata: { phone_number_id: "555000" }, statuses: [{ id: "wamid.S", status: "delivered", timestamp: "1", recipient_id: e.OWNER_WA }] });
  assert.equal(await e.RE_KV.get("wa_phone_id"), "555000");
});

test("OUTSIDE 1: a new key says so once by itself, also in a pause; a wrong key is tried three times and no more", async () => {
  let e = env({ WA_TOKEN: "wa-token-1" }), w = world({ runs: [run(T0 - 20 * MIN)] }); await e.RE_KV.put("snapshot", snap(T0 - 20 * MIN, { status: "paused", paused_until: "" }));
  await at(w, e, T0); assert.equal(w.said.length, 0, "his number's id is not known yet"); await e.RE_KV.put("wa_phone_id", "555000");
  for (let i = 1; i < 6; i++) { w.runs = [run(T0 + i * 10 * MIN - 20 * MIN)]; await at(w, e, T0 + i * 10 * MIN); }
  assert.equal(w.said.length, 1); assert.match(line(w.said[0]), /outside GitHub is on/);
  e.WA_TOKEN = "wa-token-2"; w.wa = 401; for (let i = 6; i < 15; i++) { w.runs = [run(T0 + i * 10 * MIN - 20 * MIN)]; await at(w, e, T0 + i * 10 * MIN); }
  assert.equal(w.said.length, 4);
});

test("OUTSIDE 1: no key, number or id of his is in what the store keeps in plain words; 0 hours switches the alarm off", async () => {
  const e = await keyed(), w = world({ runs: refusals(T0, 6) }); await e.RE_KV.put("snapshot", snap(T0 - 6 * HOUR)); await at(w, e, T0);
  for (const k of ["wd_status", "wd_alarm", "snapshot", "wd_hello"]) for (const x of [e.WA_TOKEN, e.OWNER_WA, e.GH_DISPATCH_TOKEN]) assert.ok(!String(await e.RE_KV.get(k)).includes(x), k);
  const off = await keyed({ WATCHDOG_ALARM_H: "0" }), v = world({ runs: refusals(T0, 7) }); assert.equal((await at(v, off, T0)).alarm, "off"); assert.equal(v.said.length, 0);
});

test("OUTSIDE 1: an alarm that never went does not hold back the next outage's, and no 'it runs again' follows it", async () => {
  const e = await keyed(), w = world({ runs: refusals(T0, 7), wa: 400 }); for (let i = 0; i < 4; i++) await at(w, e, T0 + i * 10 * MIN);
  assert.equal(w.said.length, 3); w.wa = 200; w.runs = [run(T0 + HOUR)].concat(refusals(T0, 6)); await at(w, e, T0 + HOUR + 10 * MIN);
  assert.equal(w.said.length, 3); w.runs = refusals(T0 + 8 * HOUR, 7); await at(w, e, T0 + 8 * HOUR); assert.equal(w.said.length, 4);
});
