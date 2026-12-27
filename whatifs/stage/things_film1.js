// THINGS_FILM1: the film things (a sailboat, a captain's cap, an alarm clock, a notepad block, barber clippers and a cooked fish on a plate). Each returns {root, grip} in the thing's own metres, like things.js, and is entered in things.js ALL the same way. Lit like the figures. See docs/CURRENT/SYSTEM.md.
import * as THREE from 'three';
import { mat } from './ink.js'; import { drawTex } from './shapes.js'; import { Kit, group, dark } from './stock.js';
const kit = (o = {}) => new Kit({ fig: 1, rim: 0, line: 0.8, nosolid: true, ...o });
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const clamp01 = k => clamp(+k || 0, 0, 1);
// ---- sailboat: an open-hulled sailing dinghy 3.4 m long (x, bow at +x), masthead 3 m up, one white sail, a planked bow deck a
// person can stand on; stand() returns that deck point and rock(t) rolls her gently round her long axis; o.text rides on the cream
// ribbon along the near side of the hull, big enough to read when the boat fills two thirds of a 960-wide picture
export function sailboat(o = {}) {
  const root = group(), body = group(); root.add(body);
  const K = kit({ line: 0.9 }), col = o.col || '#2a6f8e', N = 14;
  const hw = t => Math.max(0.02, 0.56 * Math.pow(Math.sin(Math.PI * clamp(t, 0.015, 0.985)), 0.6));
  const topY = t => 0.54 + 0.22 * Math.pow(Math.abs(t * 2 - 1), 3) + (t > 0.8 ? 0.05 * (t - 0.8) / 0.2 : 0);
  const botY = t => 0.03 + 0.30 * Math.pow(Math.abs(t * 2 - 1), 2.8);
  const outer = t => { const w = hw(t), tp = topY(t), bt = botY(t), md = (tp + bt) / 2; return [[-w, tp], [-w * 0.97, md], [-w * 0.62, bt + 0.03], [0, bt], [w * 0.62, bt + 0.03], [w * 0.97, md], [w, tp]]; };
  const inner = t => { const w = Math.max(0.012, hw(t) - 0.05), tp = topY(t) - 0.02, bt = botY(t) + 0.05, md = (tp + bt) / 2; return [[-w, tp], [-w * 0.96, md + 0.01], [-w * 0.58, bt + 0.01], [0, bt], [w * 0.58, bt + 0.01], [w * 0.96, md + 0.01], [w, tp]]; };
  const shell = (fn, flip) => { const pos = [], idx = [], M = 7; for (let i = 0; i <= N; i++) { const t = i / N, x = -1.7 + 3.4 * t; for (const p of fn(t)) pos.push(x, p[1], p[0]); } for (let i = 0; i < N; i++) for (let j = 0; j < M - 1; j++) { const a = i * M + j, b = a + 1, c = (i + 1) * M + j, d = c + 1; flip ? idx.push(a, b, c, b, d, c) : idx.push(a, c, b, b, c, d); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g; };
  K.add(shell(outer, false), col, 0, 0, 0, { sh: dark(col, 0.72), hard: true });
  K.add(shell(inner, true), '#c9a878', 0, 0, 0, { sh: '#9a7c54', hard: true });
  const RK = kit({ line: 0.9, side: THREE.DoubleSide });
  for (const s of [-1, 1]) { const pos = [], idx = []; for (let i = 0; i <= N; i++) { const t = i / N, x = -1.7 + 3.4 * t, a = outer(t)[s < 0 ? 0 : 6], b = inner(t)[s < 0 ? 0 : 6]; pos.push(x, a[1], a[0], x, b[1], b[0]); } for (let i = 0; i < N; i++) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); RK.add(g, '#8a6844', 0, 0, 0, { sh: '#66502f', hard: true }); }
  RK.build(body);
  for (const s of [-1, 1]) { for (let i = 0; i < N; i++) { const t0 = i / N, t1 = (i + 1) / N, x0 = -1.7 + 3.4 * t0, x1 = -1.7 + 3.4 * t1; K.rod([x0, topY(t0) + 0.004, s * hw(t0)], [x1, topY(t1) + 0.004, s * hw(t1)], 0.024, '#7a5a44', { s: 6, sh: '#5a4230' }); } }
  for (let i = 1; i < N; i++) { const t0 = i / N, t1 = (i + 1) / N, tm = (t0 + t1) / 2, x0 = -1.7 + 3.4 * t0, x1 = -1.7 + 3.4 * t1, wdt = Math.min(0.4, 1.3 * Math.max(0.02, hw(tm) - 0.05)); K.box(x1 - x0 + 0.04, 0.016, wdt, '#a67c52', (x0 + x1) / 2, botY(tm) + 0.058, 0, { rz: Math.atan2(botY(t1) - botY(t0), x1 - x0), sh: '#7d5c38' }); }
  for (const bx of [-0.72, 0.62]) { const t = (bx + 1.7) / 3.4, wi = Math.max(0.012, hw(t) - 0.05), y = topY(t) - 0.13; K.box(0.3, 0.028, 2 * wi + 0.04, '#b08256', bx, y, 0, { sh: '#86603c' }); for (const s of [-1, 1]) K.box(0.05, 0.15, 0.045, '#8a6844', bx, y - 0.085, s * (wi - 0.02), { solid: false }); }
  K.box(0.16, 0.36, 0.026, dark(col, 0.8), -1.55, 0.2, 0, { rz: 0.32, sh: dark(col, 0.6) }).box(0.05, 0.05, 0.03, '#7a5a44', -1.62, 0.36, 0, { line: 0.5 });
  K.build(body);
  // the bow deck: three planks across the forefoot at the bow, the middle one's top is where stand() puts a person's feet
  const DK = kit({ line: 0.9 });
  DK.box(0.26, 0.024, 0.66, '#b08256', 1.06, 0.575, 0, { rz: 0.06, sh: '#86603c' }).box(0.26, 0.024, 0.52, '#b08256', 1.3, 0.635, 0, { rz: 0.1, sh: '#86603c' }).box(0.24, 0.024, 0.34, '#b08256', 1.52, 0.695, 0, { rz: 0.16, sh: '#86603c' });
  for (const s of [-1, 1]) DK.box(0.2, 0.1, 0.04, '#8a6844', 1.06, 0.52, s * 0.27, { solid: false });
  DK.cyl(0.02, 0.026, 0.14, '#7a5a44', 1.66, 0.74, 0, { s: 8, rz: -0.35 });
  DK.build(body);
  const stand = () => [1.3, 0.65, 0];
  // mast, boom, the one white sail and her rigging; the masthead is at 3.0 m
  const MK = kit({ line: 0.85 });
  MK.cyl(0.024, 0.04, 2.9, '#7a5a44', 0.3, 1.55, 0, { s: 10, sh: '#59402c' }).ball(0.038, 0.038, 0.038, '#7a5a44', 0.3, 2.99, 0, { s: 8, s2: 6, sh: '#59402c' });
  MK.rod([0.3, 0.94, 0], [-1.28, 1.04, 0], 0.024, '#7a5a44', { s: 8, sh: '#59402c' });
  MK.shape([[0.34, 0.99], [0.31, 2.82], [-0.3, 2.1], [-1.24, 1.08], [-0.55, 0.97]], 0.018, '#f7f3e6', 0, 0, 0, { sh: '#cfc8b4' });
  for (const y of [1.45, 1.95, 2.45]) { const xl = 0.31 - 1.55 * (2.82 - y) / 1.74; MK.rod([0.325, y, 0.011], [xl + 0.06, y - 0.07, 0.011], 0.006, '#c9c2ae', { s: 5, line: 0.35 }); }
  MK.rod([0.3, 2.94, 0], [1.62, 0.74, 0], 0.008, '#3a3d42', { s: 5, line: 0.4 }).rod([0.3, 2.94, 0], [-1.56, 0.72, 0], 0.008, '#3a3d42', { s: 5, line: 0.4 })
    .rod([0.3, 2.6, 0], [0.02, 0.56, 0.5], 0.008, '#3a3d42', { s: 5, line: 0.4 }).rod([0.3, 2.6, 0], [0.02, 0.56, -0.5], 0.008, '#3a3d42', { s: 5, line: 0.4 });
  MK.ball(0.05, 0.05, 0.05, '#c0392b', 0.3, 2.9, 0, { s: 8, s2: 6, line: 0.5 });
  MK.build(body);
  // the ribbon along the near side of the hull, following her flare, with o.text on it when the caller gives words
  const prof = (t, s) => { const P = outer(t).slice(4), f = clamp(s, 0, 1) * (P.length - 1), i = Math.min(Math.floor(f), P.length - 2), u = f - i; return [P[i][0] + (P[i + 1][0] - P[i][0]) * u, P[i][1] + (P[i + 1][1] - P[i][1]) * u]; };
  const rPos = [], rUv = [], rIdx = [], M2 = 16, rows = [[0.3, 0], [0.5, 0.33], [0.72, 0.66], [0.9, 1]];
  for (let i = 0; i <= M2; i++) { const t = 0.17 + 0.66 * i / M2, x = -1.7 + 3.4 * t; for (const [s, v] of rows) { const p = prof(t, s); rPos.push(x, p[1], p[0] * 1.02 + 0.02); rUv.push(i / M2, v); } }
  for (let i = 0; i < M2; i++) for (let j = 0; j < rows.length - 1; j++) { const a = i * rows.length + j; rIdx.push(a, a + rows.length, a + 1, a + 1, a + rows.length, a + rows.length + 1); }
  const rGeo = new THREE.BufferGeometry(); rGeo.setAttribute('position', new THREE.Float32BufferAttribute(rPos, 3)); rGeo.setAttribute('uv', new THREE.Float32BufferAttribute(rUv, 2)); rGeo.setIndex(rIdx); rGeo.computeVertexNormals();
  const rTex = drawTex(2048, 256, (g, W, H) => { g.fillStyle = '#f4ecd8'; g.fillRect(0, 0, W, H); g.fillStyle = '#a33a2c'; g.fillRect(0, 0, W, 18); g.fillRect(0, H - 18, W, 18); if (o.text) { g.fillStyle = '#173a5e'; g.font = '900 170px "Arial Black", Impact, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; const m = Math.max(g.measureText(o.text).width, 1); g.save(); g.translate(W / 2, H / 2 + 4); g.scale(Math.min(W * 0.9 / m, 1.15), 1); g.fillText(o.text, 0, 0); g.restore(); } });
  const ribbon = new THREE.Mesh(rGeo, mat('#ffffff', { map: rTex, fig: 1, rim: 0, side: THREE.DoubleSide })); ribbon.castShadow = true; body.add(ribbon);
  const rock = t => { const tt = +t || 0; body.rotation.x = 0.055 * Math.sin(tt * 1.7); body.rotation.z = 0.018 * Math.sin(tt * 1.3 + 0.7); body.position.y = 0.025 * Math.sin(tt * 2.1 + 1.2); };
  rock(o.t === undefined ? 0 : o.t);
  return { root, grip: [0, 0.5, 0.3], stand, rock };
}
// ---- captaincap: a white-topped peaked cap 0.35 m across (these figures' heads are big), dark band and peak, a gold anchor badge on the front; head is where
// the head sits inside it, so it can be worn (put that point on a head, turned as the head is) as well as held by its band
export function captaincap(o = {}) {
  const top = group(), root = group(), K = kit({ line: 0.85 }), navy = o.col || '#1d2a4a', BIG = 1.45; root.scale.setScalar(BIG); top.add(root);
  K.ball(0.12, 0.033, 0.112, '#f7f3e6', 0, 0.056, 0, { sh: '#cfc8b4', s: 22, s2: 14 });
  K.cyl(0.112, 0.12, 0.056, navy, 0, 0.028, 0, { s: 16, sh: dark(navy, 0.65) });
  K.ball(0.085, 0.01, 0.062, navy, 0, 0.014, 0.126, { rx: 0.14, sh: dark(navy, 0.6), s: 12, s2: 8 });
  K.cyl(0.01, 0.012, 0.01, '#d9a441', 0, 0.084, 0, { s: 10, sh: '#a87c28' });
  K.build(root);
  const badge = group(0, 0.03, 0.119); badge.scale.setScalar(1.2); root.add(badge); const B = kit({ line: 0.5 });
  B.add(new THREE.TorusGeometry(0.0085, 0.0042, 5, 10), '#d9a441', 0, 0.017, 0.003, { sh: '#a87c28' });
  B.box(0.009, 0.044, 0.005, '#d9a441', 0, -0.002, 0.003, { sh: '#a87c28' }).box(0.03, 0.007, 0.005, '#d9a441', 0, 0.007, 0.003, { sh: '#a87c28' });
  B.rod([0, -0.02, 0.003], [-0.016, -0.007, 0.003], 0.005, '#d9a441', { s: 6 }).rod([0, -0.02, 0.003], [0.016, -0.007, 0.003], 0.005, '#d9a441', { s: 6 });
  B.box(0.011, 0.013, 0.005, '#d9a441', -0.017, -0.004, 0.003, { rz: 0.7, sh: '#a87c28' }).box(0.011, 0.013, 0.005, '#d9a441', 0.017, -0.004, 0.003, { rz: -0.7, sh: '#a87c28' });
  B.build(badge);
  return { root: top, grip: [0.1 * BIG, 0.045 * BIG, 0.02 * BIG], head: [0, 0.03 * BIG, 0] };
}
// ---- alarmclock: a round twin-bell alarm clock 0.16 m tall on two splayed feet, cream face with hands at ten past ten;
// ring(t) shakes the whole clock and swings the hammer between the bells
export function alarmclock(o = {}) {
  const root = group(), shake = group(); root.add(shake);
  const K = kit({ line: 0.9 }), red = o.col || '#c0392b', darkm = '#2e3138';
  K.cyl(0.056, 0.056, 0.036, red, 0, 0.08, 0, { rx: Math.PI / 2, s: 20, sh: dark(red, 0.7) });
  K.cyl(0.049, 0.049, 0.008, '#f4ecd8', 0, 0.08, 0.02, { rx: Math.PI / 2, s: 20, line: 0.5, sh: '#cfc8b4' });
  for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; K.box(0.006, i % 3 ? 0.011 : 0.015, 0.003, '#2a2520', Math.sin(a) * 0.04, 0.08 + Math.cos(a) * 0.04, 0.025, { rz: -a, line: 0 }); }
  K.build(shake);
  const hands = group(0, 0.08, 0.026); shake.add(hands); const HK = kit({ line: 0.3 });
  HK.box(0.008, 0.03, 0.003, '#1d1a22', 0, 0.01, 0, { line: 0 }); HK.build(hands); hands.rotation.z = 0.96;
  const mins = group(0, 0.08, 0.029); shake.add(mins); const MK2 = kit({ line: 0.3 });
  MK2.box(0.0055, 0.042, 0.003, '#1d1a22', 0, 0.015, 0, { line: 0 }); MK2.build(mins); mins.rotation.z = -1.05;
  const CK = kit({ line: 0.5 });
  CK.cyl(0.0065, 0.0065, 0.006, darkm, 0, 0.08, 0.031, { rx: Math.PI / 2, s: 10 });
  for (const s of [-1, 1]) { CK.rod([s * 0.028, 0.118, 0], [s * 0.048, 0.134, 0], 0.007, darkm, { s: 8 }).ball(0.024, 0.019, 0.024, darkm, s * 0.049, 0.138, 0, { sh: '#17191e', s: 12, s2: 9 });
    CK.rod([s * 0.032, 0.036, 0], [s * 0.05, 0.004, 0], 0.0075, darkm, { s: 8 }).box(0.026, 0.008, 0.02, darkm, s * 0.053, 0.004, 0, { line: 0.5 }); }
  CK.add(new THREE.TorusGeometry(0.038, 0.0045, 6, 16, Math.PI), '#3a3d42', 0, 0.117, 0, { sh: '#23262b' });
  CK.box(0.03, 0.02, 0.01, '#8a9096', 0, 0.08, -0.022, { line: 0.5 }).cyl(0.008, 0.008, 0.012, '#3a3d42', 0, 0.08, -0.028, { rx: Math.PI / 2, s: 8, line: 0.4 });
  CK.build(shake);
  const hammer = group(0, 0.118, 0); shake.add(hammer); const HM = kit({ line: 0.6 });
  HM.rod([0, 0, 0], [0, 0.028, 0], 0.006, darkm, { s: 8 }).ball(0.011, 0.011, 0.011, '#c9ccd0', 0, 0.031, 0, { sh: '#83898f', s: 10, s2: 7 });
  HM.build(hammer);
  const ring = t => { const tt = +t || 0, s = Math.sin(tt * 40); shake.rotation.z = 0.045 * s; shake.rotation.x = 0.03 * Math.sin(tt * 40 + 1.1); shake.position.set(0.0018 * s, 0.0022 * Math.abs(Math.sin(tt * 20)), 0.0012 * Math.sin(tt * 47)); hammer.rotation.z = 0.55 * Math.sin(tt * 40 + 0.4); };
  ring(o.t === undefined ? 0 : o.t);
  return { root, grip: [0, 0.152, 0], ring };
}
// ---- notepad: a block of yellow notes 0.16 by 0.16 by 0.05 m, its sides ruled by the stacked sheets and a plain top sheet
// (o.text puts words on that top sheet)
export function notepad(o = {}) {
  const root = group(), K = kit({ line: 0.8 });
  K.box(0.16, 0.046, 0.16, '#eeda55', 0, 0.023, 0, { sh: '#c2a83c' });
  for (const s of [-1, 1]) for (const y of [0.012, 0.023, 0.034]) K.box(0.158, 0.0022, 0.0015, '#c9ad3d', 0, y, s * 0.0805, { line: 0 });
  for (const s of [-1, 1]) for (const y of [0.018, 0.03]) K.box(0.0015, 0.0022, 0.158, '#c9ad3d', s * 0.0805, y, 0, { line: 0 });
  K.box(0.157, 0.004, 0.157, '#f7e27a', 0.001, 0.048, -0.001, { ry: 0.03, sh: '#d9bc4a' });
  K.build(root);
  if (o.text) { const tex = drawTex(512, 512, (g, W, H) => { g.fillStyle = '#f7e27a'; g.fillRect(0, 0, W, H); g.fillStyle = '#2a2517'; g.font = '900 120px "Arial Black", Impact, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; const m = Math.max(g.measureText(o.text).width, 1); g.save(); g.translate(W / 2, H / 2); g.scale(Math.min(W * 0.88 / m, 1.4), 1); g.fillText(o.text, 0, 0); g.restore(); });
    const p = new THREE.Mesh(new THREE.PlaneGeometry(0.15, 0.15), mat('#ffffff', { map: tex, fig: 1, rim: 0 })); p.rotation.x = -Math.PI / 2; p.rotation.z = 0.03; p.position.set(0.001, 0.0505, -0.001); root.add(p); }
  return { root, grip: [0, 0.012, 0] };
}
// ---- clippers: a barber's electric hair clippers 0.17 m tall, body in the palm, silver comb blade on top; buzz(t) trembles the
// blade head; grip is bang in the middle of the body, so a hand that holds "clippers" closes round it
export function clippers(o = {}) {
  const root = group(), K = kit({ line: 0.85 }), bodyCol = o.col || '#35506e';
  K.box(0.05, 0.115, 0.043, bodyCol, 0, 0.0675, 0, { sh: dark(bodyCol, 0.7) });
  K.ball(0.026, 0.022, 0.022, bodyCol, 0, 0.02, 0, { sh: dark(bodyCol, 0.7), s: 12, s2: 9 });
  K.box(0.032, 0.018, 0.003, '#c9ccd0', 0, 0.096, 0.0225, { line: 0.4, sh: '#83898f' }).box(0.02, 0.014, 0.004, '#c0392b', 0, 0.032, 0.0225, { line: 0.4 });
  for (const y of [0.052, 0.062, 0.072]) K.box(0.036, 0.0035, 0.002, dark(bodyCol, 0.62), 0, y, 0.0225, { line: 0 });
  K.build(root);
  const bladeG = group(0, 0.12, 0); root.add(bladeG); const B = kit({ line: 0.8 });
  B.box(0.062, 0.036, 0.046, '#9aa0a8', 0, 0.022, 0, { sh: '#6e747c' }).box(0.06, 0.026, 0.006, '#d5dade', 0, 0.026, 0.024, { sh: '#9aa0a8', line: 0.5 });
  for (let i = 0; i < 7; i++) B.box(0.0055, 0.014, 0.005, '#c2c8ce', -0.025 + i * 0.0083, 0.041, 0.024, { sh: '#83898f', line: 0.35 });
  B.box(0.006, 0.024, 0.012, '#454a52', 0.03, 0.01, 0, { rz: -0.3, line: 0.5 });
  B.build(bladeG);
  const buzz = t => { const tt = +t || 0; bladeG.rotation.z = 0.035 * Math.sin(tt * 46); bladeG.position.x = 0.0012 * Math.sin(tt * 46 + 1.3); };
  buzz(o.t === undefined ? 0 : o.t);
  return { root, grip: [0, 0.06, -0.005], buzz };
}
// ---- fishplate: one whole cooked fish, golden brown with its tail and fins, lying on an oval plate 0.36 m long (x); the big
// round eye on the near side turns with eye(x), x from -1 to 1
export function fishplate(o = {}) {
  const root = group(), K = kit({ line: 0.85 });
  const plateGeo = new THREE.LatheGeometry([[0.001, 0.004], [0.1, 0.001], [0.13, 0.004], [0.176, 0.02], [0.178, 0.025], [0.12, 0.011], [0.001, 0.009]].map(p => new THREE.Vector2(p[0], p[1])), 20);
  plateGeo.scale(1, 1, 0.66);
  K.add(plateGeo, o.col || '#f1ebdf', 0, 0, 0, { sh: '#b8b2a4', hard: true });
  K.build(root);
  const gold = o.fish || '#b06a3a', fsh = dark(gold, 0.72);
  const F = kit({ line: 0.9 });
  F.shape([[0.155, 0.062], [0.12, 0.09], [0.03, 0.102], [-0.07, 0.095], [-0.115, 0.075], [-0.12, 0.06], [-0.115, 0.045], [-0.05, 0.028], [0.05, 0.022], [0.12, 0.032], [0.15, 0.048]], 0.055, gold, 0, 0, 0, { sh: fsh });
  F.shape([[-0.108, 0.062], [-0.163, 0.104], [-0.147, 0.06], [-0.161, 0.016]], 0.02, fsh, 0, 0, 0, { sh: dark(gold, 0.55) });
  F.shape([[-0.045, 0.098], [-0.005, 0.116], [0.05, 0.096]], 0.014, fsh, 0, 0, 0, { sh: dark(gold, 0.55) });
  F.ball(0.022, 0.013, 0.005, fsh, 0.05, 0.038, 0.029, { ry: -0.4, sh: dark(gold, 0.55), s: 10, s2: 7 });
  F.add(new THREE.TorusGeometry(0.03, 0.0035, 5, 12, 2.1), dark(gold, 0.55), 0.084, 0.06, 0.0285, { rz: -0.9, line: 0.4 });
  F.build(root);
  const eyeBase = [0.104, 0.072, 0.028];
  const EK = kit({ line: 0.7 });
  EK.ball(0.019, 0.019, 0.0105, '#f7f3e6', eyeBase[0], eyeBase[1], eyeBase[2], { sh: '#cfc8b4', s: 14, s2: 10 });
  EK.build(root);
  const pupil = group(eyeBase[0], eyeBase[1], eyeBase[2] + 0.007); root.add(pupil); const PK = kit({ line: 0.4 });
  PK.ball(0.0095, 0.0095, 0.005, '#17151c', 0, 0, 0, { s: 12, s2: 9 }).ball(0.0032, 0.0032, 0.002, '#ffffff', 0.0035, 0.0035, 0.0045, { s: 7, s2: 5, line: 0 });
  PK.build(pupil);
  const eye = x => { const q = clamp(+x || 0, -1, 1); pupil.position.set(eyeBase[0] + q * 0.0082, eyeBase[1] + q * 0.0018, eyeBase[2] + 0.007); };
  eye(o.eye === undefined ? 0 : o.eye);
  return { root, grip: [0.14, 0.015, 0.055], eye };
}
export const ALL_FILM1 = { sailboat, captaincap, alarmclock, notepad, clippers, fishplate };
