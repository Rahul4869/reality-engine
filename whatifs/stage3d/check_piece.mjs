// The numbers of one grown piece, built by the very reader that draws it (data_parts.js). Every line "MEND ..." is something its writer must change.  node check_piece.mjs PIECE.json
import fs from 'node:fs'; import { register } from 'node:module';
const THREE_URL = new URL('../stage/node_modules/three/build/three.module.js', import.meta.url).href, HERE = new URL('./', import.meta.url).href;
register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, next) { if (s === 'three') return { url: ${JSON.stringify(THREE_URL)}, format: 'module', shortCircuit: true }; const r = await next(s, c); return r.url.startsWith(${JSON.stringify(HERE)}) && r.url.endsWith('.js') ? { ...r, format: 'module' } : r; }
export async function load(u, c, next) { return next(u, u.startsWith(${JSON.stringify(HERE)}) && u.endsWith('.js') ? { ...c, format: 'module' } : c); }`), import.meta.url);
const pen = () => new Proxy({}, { get: (t, k) => k === 'getImageData' || k === 'createImageData' ? (x, y, w, h) => ({ data: new Uint8ClampedArray((w * (h ?? y) || x * y) * 4).fill(128) }) : k === 'measureText' ? s => ({ width: String(s).length * 20 }) : /Gradient$/.test(String(k)) ? () => ({ addColorStop() {} }) : () => {}, set: () => true });
globalThis.document = { createElement: () => ({ width: 0, height: 0, getContext: pen }) };
const D = await import('./data_parts.js'), DD = await import('./data_deeds.js');
const p = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), name = p.name, mend = [], say = s => { if (mend.length < 25 && !mend.includes(s)) mend.push(s); };
const f2 = v => +v.toFixed(2), where = d => `"${d?.id || d?.shape || 'group'}"` + (d?.at ? ' at [' + d.at.join(', ') + ']' : '');
// one box for every part and copy
function boxes(items) { const m = new Map(); for (const it of items) { if (!it.sh && !it.card) continue; const key = it.d, k2 = it.copy || 0; let per = m.get(key); if (!per) m.set(key, per = new Map()); const b = it.sh ? D.boxOf(it) : null; if (!b) continue; const o = per.get(k2); if (!o) per.set(k2, { d: it.d, lo: b[0].slice(), hi: b[1].slice(), free: !!(it.d?.hang || it.fx || it.light || it.noink) }); else { for (let i = 0; i < 3; i++) { o.lo[i] = Math.min(o.lo[i], b[0][i]); o.hi[i] = Math.max(o.hi[i], b[1][i]); } o.free ||= !!(it.fx || it.light); } } return [...m.values()].flatMap(per => [...per.values()]); }
const touch = (a, b, m) => [0, 1, 2].every(i => a.lo[i] <= b.hi[i] + m && b.lo[i] <= a.hi[i] + m);
function held(list, isBase, margin = 0.045) { const ok = new Set(list.filter(isBase)); for (let grew = 1; grew;) { grew = 0; for (const a of list) if (!ok.has(a)) for (const b of ok) if (touch(a, b, margin)) { ok.add(a); grew = 1; break; } } return list.filter(a => !ok.has(a)); }
const under = (a, list) => Math.max(0, ...list.filter(b => b !== a && b.hi[1] <= a.lo[1] && a.lo[0] < b.hi[0] && b.lo[0] < a.hi[0] && a.lo[2] < b.hi[2] && b.lo[2] < a.hi[2]).map(b => b.hi[1]));
const SIZES = [[/phone|telephone/, 0.1, 0.45], [/pan|pot|kettle/, 0.2, 0.75], [/cup|mug|glass|bottle|knife|key|coin|ring|egg|apple/, 0.04, 0.45], [/crown|hat|helmet|mask/, 0.14, 0.55], [/sword|spear|staff|oar|ladder/, 0.6, 3.2], [/chair|stool/, 0.4, 1.4], [/table|desk|bench|bed/, 0.6, 3.5], [/door|gate|wardrobe|shelf/, 1.2, 4], [/car|truck|bus|boat|wagon|tank|plane|rocket|train/, 1.5, 30], [/tree|tower|statue|ship|house/, 1, 60], [/torch|lamp|lantern|candle|book|letter|box|bag|radio|camera/, 0.08, 1.2]];
function sizeOf(box, what) { const size = [0, 1, 2].map(i => box[1][i] - box[0][i]), big = Math.max(...size), hit = SIZES.find(([re]) => what.split('_').some(w => re.test(w) && w.match(re)[0] === w)); if (hit && (big < hit[1] * 0.8 || big > hit[2] * 1.25)) say(`${what} is ${f2(big)} m in its longest way; a real one is ${hit[1]} to ${hit[2]} m: change the sizes`); return size; }
try {
  if (p.form === 'place') {
    const r = D.makePlace(p, name), B = boxes(r.items), tris = Math.round(D.trisOf(r.items));
    if (tris > 90000) say(`the place has ${tris} triangles, at most 90000: fewer copies (times, ring) of small or round things`);
    if ((p.parts || []).length < 8) say('the place is bare: give it at least 8 parts (furniture, small things, lights, wear)');
    const wall = a => r.inside && (a.lo[0] <= -r.W / 2 + 0.15 || a.hi[0] >= r.W / 2 - 0.15 || a.lo[2] <= -r.D / 2 + 0.15);
    for (const a of held(B, a => a.lo[1] <= (/leaves|grass|vine|tree/.test(a.d?.shape) ? 0.22 : 0.08) || a.free || wall(a))) say(`part ${where(a.d)} hangs in the air: its underside is at ${f2(a.lo[1])} m with nothing under it. Set its "at" height to ${f2(under(a, B))}, or give it "hang": true if it hangs from above`);
    const S = Object.entries(r.spots || {}); if (S.length < 3) say('give at least 3 spots where people stand or sit');
    for (const [k, v] of S) { const [x, y, z] = v, seat = (r.fits[k] || []).some(s => /chair|sit|kneel|lie/.test(s));
      if (r.inside && (Math.abs(x) > r.W / 2 - 0.2 || Math.abs(z) > r.D / 2 - 0.2)) say(`spot "${k}" [${f2(x)}, ${f2(z)}] is in or beyond a wall: keep it 0.3 m inside the ground size`);
      if (!seat) { const hit = B.find(a => !a.free && a.lo[1] < y + 1.4 && a.hi[1] > y + 0.35 && x > a.lo[0] - 0.12 && x < a.hi[0] + 0.12 && z > a.lo[2] - 0.12 && z < a.hi[2] + 0.12 && (a.hi[0] - a.lo[0]) < r.W * 0.7); if (hit) say(`spot "${k}" [${f2(x)}, ${f2(z)}] is inside part ${where(hit.d)}: move the spot at least 0.5 m away from it`); } }
  } else if (p.form === 'thing') {
    const mk = D.makeThing(p, name), box = mk.box || mk({}).box;
    const size = sizeOf(box, name);
    if (p.body) { if (size.some(v => !Number.isFinite(v))) say('the creature has no size: give "size": [length, height]'); }
    else { const B = boxes(mk.items || []), tris = Math.round(D.trisOf(mk.items || []));
      if (tris > 12000) say(`the thing has ${tris} triangles, at most 12000: fewer or simpler parts`);
      if (box[0][1] > 0.05) say(`the thing's underside is ${f2(box[0][1])} m above 0: lower all "at" heights by that`);
      const low = Math.min(...B.map(a => a.lo[1]));
      for (const a of held(B, a => a.lo[1] <= low + 0.02 || a.free)) say(`part ${where(a.d)} does not touch the rest of the thing: move it until it does`); }
    const o = mk({}); for (const [n, fn] of Object.entries(o.DO || {})) { const m = fn({ from: [0, 0], to: [2, 0], y: 0, yaw: 0, state: {} }); for (let i = 0; i <= 8; i++) { const q = m.at(m.len * i / 8); if (q.p && !q.p.every(Number.isFinite)) { say(`move "${n}" gives no numbers`); break; } if (q.p && q.p[1] < -0.35) { say(`move "${n}" sinks the thing ${f2(-q.p[1])} m into the floor`); break; } } }
  } else if (p.form === 'deed') {
    const len = +p.len; if (!(len >= 0.3 && len <= 30)) say('"len" is the deed\'s seconds, 0.3 to 30');
    if (p.face && !DD.FACES[p.face]) say(`face "${p.face}" is not known: ${Object.keys(DD.FACES).join(', ')}`);
    const things = {}; if (p.prop?.thing && p.prop_is) things[p.prop.thing] = p.prop_is;
    const r = DD.deed(p, name, things);
    for (const [k, mk] of Object.entries(r.DEEDS)) { const d = mk({}, { from: [0, 0], yaw: 0, floor: 0, name: 'x', with: { at: [0, 0], yaw: 0 }, thing: p.prop ? { is: p.prop.thing, at: p.prop.rest || [0, 0.9, 0.5] } : undefined });
      let last = null; const dt = 0.05; for (let t = 0; t <= d.len + 1e-6; t += dt) { const P = d.pose(t); if (Object.values(P).some(v => Array.isArray(v) && v.some(x => !Number.isFinite(x)))) { say(`at ${f2(t)} s the body has no numbers: look at the keys there`); break; }
        if (last) for (const [j, n, max] of [['hL', 'hand_l', 9], ['hR', 'hand_r', 9], ['aL', 'foot_l', 6], ['aR', 'foot_r', 6], ['hip', 'hips', 4]]) { const v = Math.hypot(...P[j].map((x, i) => x - last[j][i])) / dt; if (v > max) say(`at ${f2(t)} s ${n} moves ${f2(v)} m a second, more than a body can: give that move more time or a nearer target`); } last = P; }
      if (k === name) { for (const s of d.plan.short) if (s.short > 0.06) say(`at ${s.t} s ${s.hand} is ${s.short} m beyond reach: bring the target nearer (the hand reaches 0.6 m from the shoulder at height 1.46) or lean the chest and lower the hips`);
        for (const c of d.plan.contacts) if (c.miss > 0.05) say(`at ${c.t} s the ${c.who}'s hand misses "${c.what}" by ${c.miss} m: set "partner" "at" nearer (0.5 to 0.8 m)`); } }
  } else if (p.form === 'person') { if (!/^(man|woman|boy|girl)$/.test(p.look?.is || '')) say('"look" needs "is": man, woman, boy or girl'); }
  else say('"form" is place, thing, deed or person');
} catch (e) { say(`the piece cannot be built: ${String(e.message).slice(0, 200)}`); }
for (const n of D.NOTES) say(n);
for (const m of mend) console.log('MEND ' + m);
console.log(mend.length + ' to mend'); process.exit(mend.length ? 1 : 0);
