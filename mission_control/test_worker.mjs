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
test("JOB91-1: a failed status keeps Meta's error code and title, nothing else of it", async () => {
  const e = env(); sent.length = 0;
  const raw = JSON.stringify({ entry: [{ changes: [{ value: { statuses: [{ id: "wamid.E1", status: "failed", timestamp: "4", recipient_id: e.OWNER_WA,
    errors: [{ code: 131047, title: "Re-engagement message", message: "more words", error_data: { details: "kept out" } }] }] } }] }] });
  const r = await worker.fetch(new Request("https://re.test/webhook", { method: "POST", headers: { "x-hub-signature-256": "sha256=" + await hmacHex(e.WA_APP_SECRET, raw) }, body: raw }), e);
  assert.equal(r.status, 200);
  const kept = await decrypt(e.WA_RELAY_KEY, JSON.parse(e.RE_KV.m.get("inbox:wa:status:wamid.E1")));
  assert.deepEqual(kept.statuses, [{ id: "wamid.E1", status: "failed", ts: "4", code: 131047, title: "Re-engagement message" }]);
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

// 24 Dec 2026: both clocks stopped and nobody told him - the outside clock looks when a run last ended WELL and calls him itself
const H1 = 3600e3;
async function clockAt({ okH = 0, newestMin = 20, take = 204, roads = [200, 200, 200], letter = true }) {
  const e = env(), out = [], real = globalThis.fetch; let now = Date.UTC(2026, 11, 24, 12); const okAt = now - okH * H1;
  if (letter) await e.RE_KV.put("wd_letter", JSON.stringify(await encrypt(KEY, {
    wa: { url: "https://graph.facebook.com/v1/1/messages", auth: "wa-key" }, mail: { at: "https://oauth2.googleapis.com/x", form: { grant_type: "r" }, url: "https://gmail.googleapis.com/send" },
    refused: { wa: { say: "refused" }, raw: "cmVmdXNlZA" }, silent: { wa: { say: "silent" }, raw: "c2lsZW50" } })));
  globalThis.fetch = async (url, opt = {}) => {
    url = String(url);
    if (url.includes("/dispatches")) { if (take === "cut") throw new TypeError("network"); return new Response(null, { status: take }); }
    if (url.includes("status=success")) return new Response(JSON.stringify({ workflow_runs: [{ created_at: new Date(okAt).toISOString(), updated_at: new Date(okAt).toISOString() }] }));
    if (url.includes("/actions/workflows/")) return new Response(JSON.stringify({ workflow_runs: [{ created_at: new Date(now - newestMin * 60e3).toISOString() }] }));
    out.push([url, opt.body]);
    if (url.includes("graph.facebook")) return new Response("{}", { status: roads[0] });
    if (url.includes("oauth2")) return new Response(JSON.stringify({ access_token: "t" }), { status: roads[1] });
    return new Response("{}", { status: roads[2] });
  };
  const status = async () => JSON.parse(await e.RE_KV.get("wd_status"));
  return { e, out, status, look: async (min = 10) => { const r = await watchdog(e, now); now += min * 60e3; return r; }, done: () => { globalThis.fetch = real; } };
}
test("no run ended well for three hours: he is called by WhatsApp and by e-mail, once a day", async () => {
  const c = await clockAt({ okH: 3.1 });
  try {
    await c.look(); assert.deepEqual(c.out.map(x => new URL(x[0]).host), ["graph.facebook.com", "oauth2.googleapis.com", "gmail.googleapis.com"]);
    assert.match(c.out[0][1], /silent/); assert.match(c.out[2][1], /c2lsZW50/);
    for (let i = 0; i < 30; i++) await c.look(); assert.equal(c.out.length, 3);
    for (let i = 0; i < 24; i++) await c.look(60); assert.ok(c.out.length >= 6 && c.out.length <= 9);
  } finally { c.done(); }
});
test("1 Jan 2027: GitHub's list of good runs hands over an old one - the hour never goes back, and nobody is called", async () => {
  const c = await clockAt({ okH: 1 }), real = globalThis.fetch; let old = false;
  globalThis.fetch = async (url, opt) => {
    const u = String(url); if (!old || !u.includes("/actions/workflows/")) return real(url, opt);
    if (u.includes("status=success")) return new Response(JSON.stringify({ workflow_runs: [{ created_at: "2026-12-20T00:00:00Z", updated_at: "2026-12-20T00:05:00Z" }] }));
    return real(url, opt);
  };
  try { await c.look(); old = true; for (let i = 0; i < 6; i++) await c.look(); assert.equal(c.out.length, 0); const s = await c.status(); assert.equal(s.ok, "2026-12-24T11:00:00.000Z"); assert.equal(s.v, 2); } finally { c.done(); }
});
test("1 Jan 2027: the plain list alone is enough to see that a run ended well", async () => {
  const c = await clockAt({ okH: 9 }), real = globalThis.fetch;
  globalThis.fetch = async (url, opt) => { const u = String(url);
    return u.includes("/actions/workflows/") && !u.includes("status=success") ? new Response(JSON.stringify({ workflow_runs: [{ created_at: "2026-12-24T11:50:00Z", conclusion: null }, { created_at: "2026-12-24T11:20:00Z", updated_at: "2026-12-24T11:30:00Z", conclusion: "success" }] })) : real(url, opt); };
  try { await c.look(); assert.equal(c.out.length, 0); assert.equal((await c.status()).ok, "2026-12-24T11:30:00.000Z"); } finally { c.done(); }
});
test("runs that end well: nobody is called, and the last good hour is on record", async () => {
  const c = await clockAt({ okH: 1 });
  try { for (let i = 0; i < 5; i++) await c.look(); assert.equal(c.out.length, 0); assert.equal((await c.status()).ok, "2026-12-24T11:00:00.000Z"); } finally { c.done(); }
});
for (const take of [401, 500, "cut"]) test(`GitHub does not take two starts in a row (${take}): he is called, not at the first`, async () => {
  const c = await clockAt({ okH: 1, newestMin: 70, take });
  try { await c.look(); assert.equal(c.out.length, 0); await c.look(); assert.equal(c.out.length, 3); assert.match(c.out[0][1], /refused/); assert.equal((await c.status()).refused, 2); } finally { c.done(); }
});
test("a road that is shut hides no other; with every road shut the next look tries again", async () => {
  let c = await clockAt({ okH: 4, roads: [400, 200, 200] });
  try { await c.look(); await c.look(); assert.equal(c.out.length, 3); } finally { c.done(); }
  c = await clockAt({ okH: 4, roads: [400, 400, 200] });
  try { await c.look(); await c.look(); assert.equal(c.out.length, 4); assert.equal((await c.status()).told, null); } finally { c.done(); }
  c = await clockAt({ okH: 4, letter: false });
  try { await c.look(); assert.equal(c.out.length, 0); assert.equal((await c.status()).ok, "2026-12-24T08:00:00.000Z"); } finally { c.done(); }
});
// M9b: a lost phone - a new PIN ends every login at once, and only a phone where the PIN was just typed may set it
test("M9b: a new PIN ends every login, this phone's too; the old PIN is dead and the new one opens", async () => {
  const e = env(); await e.RE_KV.put("snapshot", JSON.stringify({ generated_at: "x", acks: [] }));
  const stored = await pinHash("123456"); await e.RE_KV.put("pin_hash", stored);
  const lost = "re_s=" + await signSession(e.SESSION_KEY, 29, await sessionK(e.SESSION_KEY, stored));     // a phone signed in a day ago
  const snap = c => worker.fetch(req(root(e) + "/api/snapshot", { headers: { cookie: c } }), e);
  let r = await worker.fetch(post(root(e) + "/api/pin", { next: "654321" }, { cookie: lost }), e);
  assert.equal(r.status, 403); assert.equal(e.RE_KV.m.get("pin_hash"), stored);       // the old PIN was not typed just now: nothing changes
  r = await worker.fetch(post(root(e) + "/api/login", { pin: "123456" }), e);
  const mine = r.headers.get("set-cookie").split(";")[0];
  r = await worker.fetch(post(root(e) + "/api/pin", { next: "654321" }, { cookie: mine }), e);
  assert.equal(r.status, 200); assert.match(r.headers.get("set-cookie"), /re_s=;.*Max-Age=0/);
  for (const c of [lost, mine]) { r = await snap(c); assert.equal(r.status, 401); assert.equal((await r.json()).setup, undefined); }
  assert.equal((await worker.fetch(post(root(e) + "/api/login", { pin: "123456" }), e)).status, 401);
  r = await worker.fetch(post(root(e) + "/api/login", { pin: "654321" }), e);
  assert.equal(r.status, 200); assert.equal((await snap(r.headers.get("set-cookie").split(";")[0])).status, 200);
});
test("M9b: a new PIN needs a login and six digits", async () => {
  const e = env();
  const stored = await pinHash("123456"); await e.RE_KV.put("pin_hash", stored);
  let r = await worker.fetch(post(root(e) + "/api/pin", { next: "654321" }), e);
  assert.equal(r.status, 401);
  const c = (await worker.fetch(post(root(e) + "/api/login", { pin: "123456" }), e)).headers.get("set-cookie").split(";")[0];
  for (const next of ["12345", "1234567", "", "abcdef"]) {
    r = await worker.fetch(post(root(e) + "/api/pin", { next }, { cookie: c }), e); assert.equal(r.status, 400, next);
  }
  assert.equal(e.RE_KV.m.get("pin_hash"), stored);
});
