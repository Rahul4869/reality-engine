// EFFECTS: drawn dust, impact, splash, sparks, speed lines, scraps and steam for every deed, a depth veil on far things in a deed's frame and clouds only when a caller asks, all a pure function of the film's time and the row's number. See docs/CURRENT/SYSTEM.md.
import * as THREE from 'three';
import { mat, inked, U } from './ink.js';
import { drawTex } from './shapes.js';
import { clamp, lerp } from './motion.js';
import { eventOf, GAITS, WALK4 } from './actions.js';
import { headBox, pointBox } from './shot.js';
export const DUR = { dust: 0.56, impact: 0.16, splash: 0.56, sparks: 0.4, scraps: 0.8 };
export const FX_COLS = { dustLight: '#caa96f', dustShade: '#8f6f42', dustRim: '#3a2a1a', starOuter: '#ffb52e', starInner: '#fff8ee', ink: '#170f1c', drop: '#79bfe9', dropEdge: '#ffffff' };
export const PRIORITY = ['impact', 'sparks', 'splash', 'dust', 'scraps', 'speed', 'steam'];   // at most two kinds in one picture: the momentary ones first, steam (always there) last
export const VEIL_MAX = 0.22, VEIL_NEAR = 6;
export const ROOM_HOT = { kitchen: [[1.55, 1.17, 0.25]] };   // the kettle on the kitchen counter (kitchen.js): steam with no thing in the row
const ALIAS = { hug: 'comfort', pull: 'pull_resist', cry_c3: 'cry', laugh_c3: 'laugh' }, PI = Math.PI;
const ih = (n, s = 0) => { let x = (Math.imul(n | 0, 2654435761) + Math.imul((s | 0) + 1, 2246822519)) >>> 0; x ^= x >>> 16; x = Math.imul(x, 3266489917) >>> 0; x ^= x >>> 13; return (x >>> 0) / 4294967296; };   // whole-number hash: the same in every browser
const actOf = a => ALIAS[a] || a;
const hitOff = (act, d) => { try { const e = eventOf(act, { d: d || 1, seed: 0, from: { x: 0, z: 0, yaw: 0 } }); return e === null || e === undefined || !Number.isFinite(e) ? null : e; } catch (e) { return null; } };
// how fast a walking piece goes, by gait() own sums (actions.js): the steps, the rate a piece's seconds allow, the peak speed
function estMove(p) {
  const act = actOf(p.action), G = act === 'run' ? (p.mood === 'afraid' ? GAITS.flee : GAITS.run) : act === 'walk' ? (WALK4[p.mood] || WALK4.calm) : act === 'sneak' ? GAITS.sneak : act === 'walk_rec' ? { step: 0.59, rate: 0.44 } : act === 'step_back' ? { step: 0.34, rate: 0.26 } : null;
  if (!G || !p.to) return { speed: 0, total: 0, rate: 1, n: 0 };
  const dx = p.to[0] - p.from[0], dz = p.to[1] - p.from[1], L = Math.hypot(dx, dz); if (L < 0.05) return { speed: 0, total: 0, rate: 1, n: 0 };
  const sz = p.k || 1; let n = Math.max(1, Math.round(L / (G.step * sz))), rate = G.rate * Math.sqrt(sz);
  if (p.d) rate = clamp(p.d / (n + 1), G.rate * 0.72, G.rate * 1.6); if (G.walk) rate = clamp(rate, 9 / 25, 12 / 25);
  const total = (n + 1) * rate + 9 / 25; return { speed: (L / n) / rate, total, rate, n };   // gait()'s own speed: a stride divided by its rate (fn.speed in actions.js)
}
export const readsRow = d => d.kind === 'insert' || !!d.insert || (d.things || []).some(t => String(t.text || '').trim());
// veilFactor(dist, far): 0 up to 6 m, rising in a straight line to VEIL_MAX at the far distance, never more
export function veilFactor(dist, far) { return far > VEIL_NEAR ? VEIL_MAX * clamp((dist - VEIL_NEAR) / (far - VEIL_NEAR)) : 0; }
export const isOutdoor = (place, K) => !!(place === 'airport' || K?.kind === 'outside');
// veilFarFor(place, K): how far the farthest wall stands from a view's camera, capped: 0 where no veil lies (a room)
export function veilFarFor(place, K) {
  if (!isOutdoor(place, K) || !K?.root || !K?.views) return 0;
  K.root.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(K.root), far = Math.max(12, Math.min(40, ...Object.values(K.views).flatMap(v => {
    const c = []; for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) c.push(Math.hypot(x - v.p[0], y - v.p[1], z - v.p[2])); return c;
  }))); return far;
}
// planShot(desc): the events of one shot, made once for the shot (paper.js), from its deeds at their hit moment,
// its light (wet), its things, its crowd and its sound. desc = {fps,row,fromF,toF,light,sound,own,kind,insert,wet,place,
// things:[{what,text,at}], who:[{person,action,t0,d,from:[x,z,yaw],to:[x,z]|null,target:[x,y,z]|null,holds,holdPos,k,mood}],
// crowd:[{deed,t0,seed}], steamAt:[[x,y,z]], deskAt}. An event = {kind,t0,t1,dur,at,dir,seed,size,speed,from,to,midY,arc}.
export function planShot(d) {
  if (d.own || d.effects === false || readsRow(d)) return [];
  const fps = d.fps || 25, tStart = (d.fromF || 0) / fps, dur = Math.max(((d.toF || 0) - (d.fromF || 0)) / fps, 0.05), out = [];
  const thing = re => (d.things || []).find(t => re.test(t.what) && t.at)?.at || null;
  const seedOf = (kind, i) => (Math.imul((d.row || 0) + 1, 7919) + Math.imul(PRIORITY.indexOf(kind) + 1, 131) + i * 17) | 0;
  const push = (kind, t0, at, o = {}) => kind === 'dust' && d.wet ? push('splash', t0, at, o) : out.push({ kind, t0, t1: o.t1 !== undefined ? o.t1 : t0 + (DUR[kind] || 0), dur: DUR[kind] || 0, at, dir: o.dir || [0, 1], seed: seedOf(kind, out.length), size: o.size || 1, speed: o.speed || 0, from: o.from || null, to: o.to || null, midY: o.midY || 0.95, arc: o.arc || 0 });
  const hits = [];
  (d.who || []).forEach((p, j) => {
    const act = actOf(p.action), dd = p.d || 1, t0 = p.t0 !== undefined ? p.t0 : tStart, yaw = p.from[2] || 0, fwd = [Math.sin(yaw), Math.cos(yaw)];
    const to = p.to, L = to ? Math.hypot(to[0] - p.from[0], to[1] - p.from[1]) : 0, dir = L > 0.05 ? [(to[0] - p.from[0]) / L, (to[1] - p.from[1]) / L] : fwd;
    const feet = [p.from[0], 0.02, p.from[1]], front = (dist = 0.6, y = 1.15) => [p.from[0] + fwd[0] * dist, y, p.from[1] + fwd[1] * dist];
    const contact = p.target || front();
    const off = hitOff(act, dd), hit = off === null ? t0 + 0.45 * dd : t0 + off;
    if (['hit', 'stick', 'push', 'put_down'].includes(act)) hits.push(hit);
    const move = estMove(p);
    if (act === 'run') push('dust', t0 + 0.04, feet, { dir });
    if (act === 'stop' || act === 'stop_short') push('dust', hit, feet, { dir, size: act === 'stop_short' ? 0.8 : 1 });
    if (act === 'jump') { push('dust', hit, feet, { dir }); push('dust', off === null ? t0 + 0.6 * dd : t0 + off * 3.08, to ? [to[0], 0.02, to[1]] : feet, { dir }); }
    if (act === 'fall') push('dust', hit, [p.from[0] + fwd[0] * 0.25, 0.02, p.from[1] + fwd[1] * 0.25], { dir: fwd });
    if (act === 'dive') push('dust', hit, to ? [to[0], 0.02, to[1]] : [p.from[0] + fwd[0] * 1.2, 0.02, p.from[1] + fwd[1] * 1.2], { dir });
    if (['hit', 'stick', 'push'].includes(act)) push('impact', hit, contact, { dir });
    if (act === 'put_down' && contact[1] >= 0.55 && contact[1] <= 1.3) push('impact', hit, contact, { dir });
    if (act === 'throw' && /paper|note|envelope|booklet/.test(p.holds || '')) push('scraps', hit, contact, { dir });
    if (/^(cup|kettle)$/.test(p.holds || '') && p.holdPos) push('steam', t0, [p.holdPos[0], p.holdPos[1] + 0.1, p.holdPos[2]], { t1: t0 + dd });
    if (d.wet && ['walk', 'run', 'sneak', 'walk_rec', 'step_back'].includes(act) && to && move.rate > 0) {
      for (let tt = t0 + move.rate * 0.9, n = 0; tt < t0 + Math.min(dd, move.total) - 0.05 && n < 8; tt += move.rate, n++) {
        const f = clamp((tt - t0) / Math.max(move.total, 0.05)); push('splash', tt, [lerp(p.from[0], to[0], f), 0.02, lerp(p.from[1], to[1], f)], { dir });
      }
    }
    if (move.speed > 2.5 && to) push('speed', t0 + Math.min(0.12, 0.15 * dd), feet, { t1: t0 + Math.min(dd, move.total) * 0.94, dir, speed: move.speed, from: [p.from[0], p.from[1]], to: [to[0], to[1]] });
    if (act === 'dive') { const Dd = L > 0.2 ? L : 1.7, sp = Dd / Math.max(dd, 0.2) * 1.35; if (sp > 2.5) push('speed', t0 + 0.2, feet, { t1: t0 + dd * 0.55, dir, speed: sp, from: [p.from[0], p.from[1]], to: [p.from[0] + dir[0] * Dd, p.from[1] + dir[1] * Dd], midY: 0.75, arc: 0.35 }); }
  });
  for (const t of d.things || []) if (/cup|kettle/.test(t.what) && t.at) push('steam', tStart, [t.at[0], t.at[1] + 0.14, t.at[2]], { t1: tStart + dur });
  for (const s of d.steamAt || []) push('steam', tStart, s, { t1: tStart + dur });
  const desk = d.deskAt || thing(/desk|counter|table/);
  for (const c of d.crowd || []) if (c.deed === 'jump_back' && desk) push('scraps', (c.t0 !== undefined ? c.t0 : tStart) + 0.12, [desk[0], Math.max(desk[1], 0.95), desk[2]], { dir: [0, -1] });   // c.t0 is the crowd deed's scene second (people_crowd.js delay); a crowd with none jumps as its shot begins
  const snd = String(d.sound || '').toLowerCase(), first = d.who && d.who[0], fYaw = first ? (first.from[2] || 0) : 0, fPos = first ? first.from : [0, 0, 0];
  const frontAt = (dist, y) => [fPos[0] + Math.sin(fYaw) * dist, y, fPos[1] + Math.cos(fYaw) * dist];
  const sTime = hits.length ? Math.min(...hits) : tStart + 0.4 * dur;
  if (snd === 'table_bang') { const at = thing(/table|desk|counter/); push('impact', sTime, at ? [at[0], at[1] + 0.04, at[2]] : frontAt(0.6, 0.95), {}); }
  else if (snd === 'splat') { const at = thing(/cup/); push('splash', sTime, at ? [at[0], Math.max(at[1], 0.02), at[2]] : frontAt(0.4, 0.9), {}); }
  else if (snd === 'metal_clang' || snd === 'trolley') { const at = thing(/trolley|metal|kettle|tray|pan/) || (first?.target || null); push('sparks', sTime, at || frontAt(0.6, 1), {}); }
  else if (snd === 'tyres' || snd === 'bus_brakes') { const at = thing(/bus|car|trolley|truck/); push('sparks', sTime, at ? [at[0], 0.35, at[2]] : frontAt(0.8, 0.3), {}); }
  else if (snd === 'umbrella_drop') { const at = thing(/umbrella/) || (first?.holdPos || null); const pos = at ? [at[0], 0.02, at[2]] : [fPos[0] + Math.sin(fYaw) * 0.5, 0.02, fPos[1] + Math.cos(fYaw) * 0.5]; push(d.wet ? 'splash' : 'dust', sTime, pos, {}); }
  return out.sort((a, b) => a.t0 - b.t0 || a.seed - b.seed);
}
export function activeAt(events, t) {
  return (events || []).filter(e => e.kind === 'steam' || e.kind === 'speed' ? (t >= e.t0 && t <= e.t1) : (t >= e.t0 && t < e.t0 + (e.dur || DUR[e.kind] || 0)));
}
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _m = new THREE.Matrix4(), X = new THREE.Vector3(1, 0, 0);
function basis(cam) {   // the camera's forward, right and up, as plain arrays
  const f = [cam.look[0] - cam.p[0], cam.look[1] - cam.p[1], cam.look[2] - cam.p[2]], fl = Math.hypot(...f) || 1; for (let i = 0; i < 3; i++) f[i] /= fl;
  let r = [-f[2], 0, f[0]], rl = Math.hypot(r[0], r[2]);   // forward x world-up: the screen's right
  if (rl < 1e-6) r = [1, 0, 0]; else { r[0] /= rl; r[2] /= rl; }
  const u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
  return { f, r, u };
}
const bodyPos = (e, t) => { const u = clamp((t - e.t0) / Math.max(e.t1 - e.t0, 0.05)), f = u * 0.55 + (u * u * (3 - 2 * u)) * 0.45; return [lerp(e.from[0], e.to[0], f), (e.midY || 0.95) + (e.arc || 0) * Math.sin(PI * u), lerp(e.from[1], e.to[1], f)]; };
const centreOf = (e, t) => e.kind === 'speed' ? [bodyPos(e, t)[0], 0.72, bodyPos(e, t)[2]] : e.kind === 'dust' ? [e.at[0], e.at[1] + 0.09, e.at[2]] : e.kind === 'steam' ? [e.at[0], e.at[1] + 0.03, e.at[2]] : e.kind === 'scraps' ? [e.at[0], e.at[1] + 0.1, e.at[2]] : e.at;
const radiusOf = e => e.kind === 'speed' ? 0.2 : e.kind === 'scraps' ? 0.2 : e.kind === 'splash' ? 0.2 : e.kind === 'dust' ? 0.2 : e.kind === 'impact' ? 0.2 : e.kind === 'steam' ? 0.08 : 0.13;
// DRAWN AGAIN (27 Dec 2026): the old pool drew solid stones, cones and sticks in 3-D, which at a thumb's size read as a white stone, a hoop and three sticks. These are flat pictures painted once on a canvas (drawTex, as the smoke of things_fire.js), carried on camera-facing sprites: a jagged two-tone star, a two-tone puff cluster with ink only under it, a pointed drop, a tapering streak, a wavy ribbon. One texture each, shared by the pool; every sprite has its own material for its own opacity, tint and turn.
const TEX = {};
function starPath(g, cx, cy, R, n, rot, irr) {
  g.beginPath();
  for (let i = 0; i < n * 2; i++) {
    const a = rot + i * PI / n, outer = i % 2 === 0, rr = R * (outer ? irr[(i / 2 | 0) % n] : 0.52 + 0.1 * irr[(i * 3 + 1) % n]);
    const x = cx + Math.cos(a) * rr, y = cy + Math.sin(a) * rr;
    if (i === 0) g.moveTo(x, y); else g.lineTo(x, y);
  }
  g.closePath();
}
function fxTex(name, w, h, paint) { if (!TEX[name]) TEX[name] = drawTex(w, h, paint); return TEX[name]; }
export function fxTextures() {
  const star = fxTex('star', 512, 512, g => {
    g.clearRect(0, 0, 512, 512); g.lineJoin = 'round';
    const irr = [1, 0.82, 0.96, 0.74, 0.9, 1, 0.78, 0.93, 0.85, 0.97];
    starPath(g, 256, 256, 238, 10, -PI / 2 + 0.12, irr);
    g.fillStyle = FX_COLS.starOuter; g.fill();
    g.strokeStyle = FX_COLS.ink; g.lineWidth = 17; g.stroke();
    starPath(g, 256, 256, 238 * 0.56, 10, -PI / 2 + 0.12 + PI / 10, irr);
    g.fillStyle = FX_COLS.starInner; g.fill();
    g.lineWidth = 10; g.stroke();
    g.beginPath(); g.arc(256, 256, 34, 0, 7); g.fillStyle = FX_COLS.starOuter; g.fill(); g.strokeStyle = FX_COLS.ink; g.lineWidth = 8; g.stroke();
  });
  const dust = fxTex('dust', 256, 256, g => {
    g.clearRect(0, 0, 256, 256); g.lineJoin = 'round'; g.lineCap = 'round';
    const cluster = (cx, cy, s, col, rim) => {
      g.fillStyle = col;
      const blobs = [[0, 6, 52], [-52, 22, 40], [50, 24, 42], [-28, -28, 38], [30, -26, 39], [-4, 38, 40], [-64, -4, 28], [64, 0, 29]];
      for (const [x, y, r] of blobs) { g.beginPath(); g.arc(cx + x * s, cy + y * s, r * s, 0, 7); g.fill(); }
      if (rim) { g.strokeStyle = col; g.lineWidth = 11 * s; for (const [x, y, r] of blobs) { g.beginPath(); g.arc(cx + x * s, cy + y * s, r * s, PI * 0.12, PI * 0.88); g.stroke(); } }
    };
    cluster(136, 140, 1, FX_COLS.dustShade, true);            // shade tone, down and to the right, its own lower rim
    g.strokeStyle = FX_COLS.dustRim; g.lineWidth = 13;        // the ink line only under the puff: the bottom of the shade cluster
    for (const [x, y, r] of [[0, 6, 52], [-52, 22, 40], [50, 24, 42], [-4, 38, 40]]) { g.beginPath(); g.arc(136 + x, 140 + y, r - 3, PI * 0.22, PI * 0.78); g.stroke(); }
    cluster(104, 104, 0.82, FX_COLS.dustLight, false);       // light tone over it, up and to the left (never white: the ground's own warm light)
    const fade = g.createRadialGradient(128, 130, 84, 128, 130, 127);
    fade.addColorStop(0, 'rgba(0,0,0,1)'); fade.addColorStop(1, 'rgba(0,0,0,0)');
    g.globalCompositeOperation = 'destination-in'; g.fillStyle = fade; g.fillRect(0, 0, 256, 256); g.globalCompositeOperation = 'source-over';
  });
  const drop = fxTex('drop', 128, 192, g => {
    g.clearRect(0, 0, 128, 192); g.lineJoin = 'round';
    const path = (cx, cy, s) => { g.beginPath();
      g.moveTo(cx, cy + 108 * s);
      g.bezierCurveTo(cx - 16 * s, cy + 72 * s, cx - 38 * s, cy + 34 * s, cx - 36 * s, cy - 8 * s);
      g.bezierCurveTo(cx - 34 * s, cy - 42 * s, cx - 18 * s, cy - 62 * s, cx, cy - 66 * s);
      g.bezierCurveTo(cx + 18 * s, cy - 62 * s, cx + 34 * s, cy - 42 * s, cx + 36 * s, cy - 8 * s);
      g.bezierCurveTo(cx + 38 * s, cy + 34 * s, cx + 16 * s, cy + 72 * s, cx, cy + 108 * s); g.closePath(); };
    path(64, 74, 1); g.strokeStyle = FX_COLS.dropEdge; g.lineWidth = 12; g.stroke();
    path(64, 74, 0.8); g.fillStyle = FX_COLS.drop; g.fill();
    g.beginPath(); g.arc(52, 44, 8, 0, 7); g.fillStyle = 'rgba(255,255,255,0.85)'; g.fill();
  });
  const streak = fxTex('streak', 512, 64, g => {
    g.clearRect(0, 0, 512, 64);
    const grd = g.createLinearGradient(0, 0, 512, 0);
    grd.addColorStop(0, 'rgba(255,255,255,0)'); grd.addColorStop(0.45, 'rgba(255,255,255,0.55)'); grd.addColorStop(0.82, 'rgba(255,255,255,0.96)'); grd.addColorStop(1, 'rgba(255,255,255,1)');
    g.fillStyle = grd; g.beginPath();
    g.moveTo(6, 32);
    g.bezierCurveTo(150, 6, 330, 2, 430, 20);
    g.bezierCurveTo(472, 26, 496, 30, 508, 32);
    g.bezierCurveTo(496, 34, 472, 38, 430, 44);
    g.bezierCurveTo(330, 62, 150, 58, 6, 32); g.closePath(); g.fill();
  });
  const stroke = fxTex('stroke', 256, 32, g => {
    g.clearRect(0, 0, 256, 32);
    const grd = g.createLinearGradient(0, 0, 256, 0);
    grd.addColorStop(0, 'rgba(23,15,28,0)'); grd.addColorStop(0.25, 'rgba(23,15,28,0.95)'); grd.addColorStop(0.8, 'rgba(23,15,28,1)'); grd.addColorStop(1, 'rgba(23,15,28,0.9)');
    g.fillStyle = grd; g.beginPath();
    g.moveTo(4, 16); g.quadraticCurveTo(120, 4, 196, 12); g.lineTo(252, 16); g.lineTo(196, 20); g.quadraticCurveTo(120, 28, 4, 16); g.closePath(); g.fill();
  });
  const steam = fxTex('steam', 128, 256, g => {
    g.clearRect(0, 0, 128, 256); g.lineCap = 'round';
    const ribbon = (wdt, col, dx) => { const grd = g.createLinearGradient(0, 0, 0, 256);
      grd.addColorStop(0, col.replace('A', '0')); grd.addColorStop(0.25, col.replace('A', '0.85')); grd.addColorStop(0.7, col.replace('A', '0.7')); grd.addColorStop(1, col.replace('A', '0'));
      g.strokeStyle = grd; g.lineWidth = wdt; g.beginPath();
      for (let y = 8; y <= 248; y += 12) { const x = 64 + dx + 26 * Math.sin(y / 256 * PI * 2.2 + dx); if (y === 8) g.moveTo(x, y); else g.lineTo(x, y); }
      g.stroke(); };
    ribbon(48, 'rgba(176,192,205,A)', 0);
    ribbon(27, 'rgba(240,246,249,A)', 0);
  });
  const ring = fxTex('ring', 256, 256, g => {
    g.clearRect(0, 0, 256, 256);
    g.beginPath(); g.arc(128, 128, 102, 0, 7); g.strokeStyle = 'rgba(110,175,220,0.95)'; g.lineWidth = 17; g.stroke();
    g.beginPath(); g.arc(128, 128, 114, 0, 7); g.strokeStyle = 'rgba(255,255,255,0.95)'; g.lineWidth = 7; g.stroke();
  });
  return { star, dust, drop, streak, stroke, steam, ring };
}
export function makePool() {
  const root = new THREE.Group(); root.name = 'fx';
  const T = fxTextures();
  const sph = new THREE.SphereGeometry(1, 14, 10);
  const cone = new THREE.CylinderGeometry(0.03, 0.5, 1, 4, 1); cone.rotateZ(-PI / 2);
  const plane = new THREE.PlaneGeometry(1, 1.35);
  const spkM = mat('#ffc44d', { fig: 1, flat: 1, rim: 0 }),
    scrM = mat('#f7f1e2', { fig: 1, flat: 1, rim: 0, shade: '#d8cbb2', side: THREE.DoubleSide });
  const cloudMat = mat('#ffffff', { fig: 1, flat: 1, rim: 0 });
  const put = (o, list) => { o.visible = false; o.traverse(m => { if (m.isMesh) { m.castShadow = false; m.receiveShadow = false; m.frustumCulled = false; } }); root.add(o); list.push(o); return o; };
  const spr = (tex, list, order = 8) => { const m = new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, opacity: 0 }); const s = new THREE.Sprite(m); s.renderOrder = order; s.frustumCulled = false; return put(s, list); };
  const pool = { root, cloudMat, dust: [], impact: [], drops: [], sparks: [], speed: [], scraps: [], steam: [], clouds: [], ring: null };
  for (let i = 0; i < 6; i++) spr(T.dust, pool.dust);
  spr(T.star, pool.impact); for (let i = 0; i < 5; i++) spr(T.stroke, pool.impact);   // the burst, then its five flying strokes: six drawn pieces in all
  for (let i = 0; i < 9; i++) spr(T.drop, pool.drops);
  const ringM = new THREE.MeshBasicMaterial({ map: T.ring, transparent: true, depthWrite: false, opacity: 0 });
  const ringGeo = new THREE.PlaneGeometry(1, 1); ringGeo.rotateX(-PI / 2);
  pool.ring = put(new THREE.Mesh(ringGeo, ringM), []); pool.ring.renderOrder = 7;
  for (let i = 0; i < 5; i++) put(new THREE.Mesh(cone, spkM), pool.sparks);
  for (let i = 0; i < 12; i++) spr(T.streak, pool.speed, 6);
  for (let i = 0; i < 5; i++) put(new THREE.Mesh(plane, scrM), pool.scraps);
  for (let i = 0; i < 3; i++) spr(T.steam, pool.steam);
  for (let i = 0; i < 3; i++) put(new THREE.Mesh(sph, cloudMat), pool.clouds);
  let n = 0; root.traverse(m => { if (m.isMesh) n++; }); pool.meshes = n; return pool;
}
function hideAll(pool) {
  for (const list of [pool.dust, pool.impact, pool.drops, pool.sparks, pool.speed, pool.scraps, pool.steam, pool.clouds]) for (const o of list) o.visible = false;
  if (pool.ring) pool.ring.visible = false;
}
function show(o, x, y, z) { o.visible = true; o.position.set(x, y, z); }
const _white = new THREE.Color('#ffffff'), _colA = new THREE.Color(), _colB = new THREE.Color();
function drawDust(pool, e, t, bs) {
  const age = t - e.t0, perp = [e.dir[1], -e.dir[0]];   // six puffs, the largest as high as the shin, rolling away behind the foot and thinning over 14 frames
  for (let i = 0; i < 6; i++) { const ui = (age - i * 0.025) / 0.48; if (ui <= 0 || ui >= 1) continue;
    const h = ih(e.seed, i * 3 + 1), h2 = ih(e.seed, i * 7 + 2), back = 1 - (1 - ui) ** 2, o = pool.dust[i];
    const d = (0.32 + 0.26 * h2) * (e.size || 1) * (0.45 + 0.8 * ui), y = e.at[1] + 0.05 + d * 0.3 + 0.08 * ui * (1 - h2), trail = 0.06 + 0.3 * h + i * 0.1;
    show(o, e.at[0] - e.dir[0] * back * trail + perp[0] * (((i % 3) - 1) * 0.12 * (0.5 + ui) + (h - 0.5) * 0.18 * ui) - (bs ? bs.f[0] * 0.13 : 0), y, e.at[2] - e.dir[1] * back * trail + perp[1] * (((i % 3) - 1) * 0.12 * (0.5 + ui) + (h - 0.5) * 0.18 * ui) - (bs ? bs.f[2] * 0.13 : 0));
    o.scale.set(d, d * (0.68 + 0.18 * h), 1);
    o.material.opacity = Math.pow(Math.max(Math.sin(PI * Math.min(ui * 1.1, 1)), 0), 0.5);
    o.material.rotation = (h - 0.5) * 0.7 + ui * (h2 - 0.5) * 1.4;
    o.material.color.copy(_colA.copy(_white).lerp(U.uKeyRoom.value, 0.35)).multiplyScalar(1.0 - 0.12 * ui); }
}
function drawImpact(pool, e, t, bs) {
  const age = t - e.t0; if (age < 0 || age >= 0.16) return;
  const u = age / 0.16, grow = clamp(age / 0.04, 0.55, 1), fade = u < 0.72 ? 1 : 1 - (u - 0.72) / 0.28, env = grow * fade;
  // why the old burst showed nothing: it was centred 3 cm behind the contact point, and a hit on a person names his middle, so the whole star stood inside his body; and at the contact frame its envelope was 0. Now it stands 17 cm towards the camera (in front of the body it struck, its centre under the fist), at over half size on that first frame and full size one frame later, for 4 frames.
  const jit = ih(e.seed, 99) * 0.8, D = 0.72 * (e.size || 1) * grow, cx = e.at[0] - bs.f[0] * 0.17, cy = e.at[1] - bs.f[1] * 0.17, cz = e.at[2] - bs.f[2] * 0.17, star = pool.impact[0];
  show(star, cx, cy, cz); star.scale.set(D * (0.9 + 0.1 * fade), D, 1); star.material.opacity = Math.min(1, fade * 1.5); star.material.rotation = jit + age * 0.5;
  for (let i = 0; i < 5; i++) { const a = jit + i / 5 * 2 * PI + 0.35 * ih(e.seed, i * 7 + 3), dc = [bs.r[0] * Math.cos(a) + bs.u[0] * Math.sin(a), bs.r[1] * Math.cos(a) + bs.u[1] * Math.sin(a), bs.r[2] * Math.cos(a) + bs.u[2] * Math.sin(a)], o = pool.impact[i + 1];
    const len = (0.18 + 0.09 * ih(e.seed, i * 5 + 6)) * env, dist = D * 0.5 + (0.04 + 0.18 * u) * (0.7 + 0.6 * ih(e.seed, i * 3 + 4));
    show(o, cx + dc[0] * dist, cy + dc[1] * dist, cz + dc[2] * dist);
    o.scale.set(len, len * 0.2, 1); o.material.opacity = Math.min(1, fade * 1.6); o.material.rotation = Math.atan2(Math.sin(a), Math.cos(a)); }
}
function drawSplash(pool, e, t, bs) {
  const u = clamp((t - e.t0) / 0.56), fade = Math.pow(Math.max(Math.sin(PI * Math.min(u * 1.08, 1)), 0), 0.5);
  if (pool.ring) { const d = 0.36 + 0.85 * u; show(pool.ring, e.at[0], e.at[1] + 0.015, e.at[2]); pool.ring.scale.set(d, 1, d); pool.ring.quaternion.identity(); pool.ring.material.opacity = 0.95 * (1 - u * 0.75) * Math.min(1, u * 8 + 0.3); }
  for (let i = 0; i < 9; i++) { const h = ih(e.seed, i * 3 + 1), h2 = ih(e.seed, i * 7 + 2), h3 = ih(e.seed, i * 11 + 3), o = pool.drops[i];
    const av = (i / 8 - 0.5) * 2.3 + (h - 0.5) * 0.35, H = 0.34 + 0.26 * h2, yy = 0.03 + 4 * H * u * (1 - u) * (0.45 + 0.55 * Math.cos(av)), lat = Math.sin(av) * (0.09 + 0.48 * u) * (0.7 + 0.5 * h), dep = (h3 - 0.5) * 0.24 * u - 0.06 * u;
    show(o, e.at[0] + bs.r[0] * lat + bs.f[0] * dep, e.at[1] + yy, e.at[2] + bs.r[2] * lat + bs.f[2] * dep);
    o.material.rotation = Math.atan2(yy * bs.u[1], lat) - PI / 2;   // pointed back to where it came from, bulb out along the crown
    const len = (0.13 + 0.06 * h) * (1 - 0.22 * u); o.scale.set(len * 0.66, len, 1); o.material.opacity = 0.98 * fade;
    o.material.color.copy(U.uKeyRoom.value).lerp(_white, 0.25); }
}
function drawSparks(pool, e, t, bs) {
  const age = t - e.t0, u = clamp(age / 0.4);
  for (let i = 0; i < 5; i++) { const a = ih(e.seed, i * 3 + 2) * PI, dc = [bs.r[0] * Math.cos(a) + bs.u[0] * Math.sin(a), bs.r[1] * Math.cos(a) + bs.u[1] * Math.sin(a), bs.r[2] * Math.cos(a) + bs.u[2] * Math.sin(a)];
    const dist = (0.08 + 0.22 * ih(e.seed, i * 7)) * u, len = (0.03 + 0.03 * ih(e.seed, i * 11)) * (1 - u * 0.6), o = pool.sparks[i];
    show(o, e.at[0] + dc[0] * dist, e.at[1] + dc[1] * dist - 1.4 * age * age, e.at[2] + dc[2] * dist);
    o.quaternion.setFromUnitVectors(X, _a.set(dc[0], dc[1], dc[2])); o.scale.set(Math.max(len, 0.004), 0.016, 0.016); }
}
function drawSpeed(pool, e, t, bs, opts = {}) {
  const u = clamp((t - e.t0) / Math.max(e.t1 - e.t0, 0.05)), env = Math.pow(Math.max(Math.sin(PI * u), 0), 0.5); if (env < 0.04) return;
  const c = bodyPos(e, t), dl = Math.hypot(e.dir[0], e.dir[1]) || 1, dx = e.dir[0] / dl, dz = e.dir[1] / dl, px = -dz, pz = dx, age = t - e.t0;
  const light = _colA.set(opts.sky || '#8fb6cc').lerp(_white, 0.38), dark = _colB.set(opts.sky || '#8fb6cc').multiplyScalar(0.45);
  const phi = Math.atan2(dx * bs.u[0] + dz * bs.u[2], dx * bs.r[0] + dz * bs.r[2]);
  for (let i = 0; i < 12; i++) { const h = ih(e.seed, i * 3 + 1), h2 = ih(e.seed, i * 7 + 2), h3 = ih(e.seed, i * 11 + 3), o = pool.speed[i];
    const yy = 0.14 + 1.82 * h, cyc = ((h2 * 7.3 + age * (0.55 + 0.5 * h)) % 1 + 1) % 1, lon = 0.3 + cyc * 2.1, lat = (h3 - 0.5) * 0.85;
    const len = (0.5 + 1.15 * ih(e.seed, i * 13 + 5)) * clamp(e.speed / 3.5, 0.75, 1.3) * (0.4 + 0.6 * env), thick = 0.045 + 0.04 * h;
    show(o, c[0] - dx * lon + px * lat + bs.f[0] * 0.38, yy, c[2] - dz * lon + pz * lat + bs.f[2] * 0.38);
    o.scale.set(len, thick, 1); o.material.rotation = phi; o.material.opacity = Math.min(1, 1.05 * env) * (0.55 + 0.45 * Math.sin(PI * cyc)) * (0.75 + 0.25 * h);
    o.material.color.copy(i % 2 ? dark : light); }
}
function drawScraps(pool, e, t) {
  const age = t - e.t0, u = clamp(age / 0.8), perp = [e.dir[1], -e.dir[0]];
  for (let i = 0; i < 5; i++) { const h = ih(e.seed, i * 3 + 1), h2 = ih(e.seed, i * 7 + 2), h3 = ih(e.seed, i * 11 + 3), o = pool.scraps[i];
    show(o, e.at[0] + e.dir[0] * (0.08 + 0.35 * u * (0.5 + h)) + perp[0] * (h2 - 0.5) * 0.3 * u,
      e.at[1] + 0.05 + 0.2 * Math.sin(PI * Math.min(u * 1.2, 1)) * (0.4 + h3) - 0.22 * u * u + 0.05 * h,
      e.at[2] + e.dir[1] * (0.08 + 0.35 * u * (0.5 + h)) + perp[1] * (h2 - 0.5) * 0.3 * u);
    o.rotation.set(ih(e.seed, i) * 6 + t * (2 + h * 3), ih(e.seed, i * 5) * 6 + t * (1.5 + h2 * 2), t * (2.5 + h3 * 2)); o.scale.set(0.09, 0.09, 1); }
}
function drawSteam(pool, e, t) {
  for (let c = 0; c < 3; c++) { const period = 1.2, uu = (((t - e.t0) / period + c / 3 + ih(e.seed, c * 3 + 1) * 0.06) % 1 + 1) % 1, o = pool.steam[c];   // three ribbons on a 30-frame cycle, rising, bending and fading
    show(o, e.at[0] + (c - 1) * 0.06 + 0.06 * Math.sin(uu * 6 + c * 2.1 + e.seed) * uu, e.at[1] + 0.06 + 0.34 * uu, e.at[2] + 0.02 * Math.cos(uu * 5 + c + e.seed));
    o.scale.set(0.16 + 0.08 * uu, 0.4 + 0.2 * uu, 1);
    o.material.opacity = 0.8 * Math.pow(Math.max(Math.sin(PI * Math.min(uu * 1.12, 1)), 0), 0.8);
    o.material.rotation = (c - 1) * 0.14 + 0.2 * Math.sin(uu * 7 + c + e.seed) * uu;
    o.material.color.copy(U.uKeyRoom.value).lerp(_white, 0.35).multiplyScalar(0.92); }
}
function drawClouds(pool, t, camRef, bs, asp, sky) {
  const D = 30, tan = Math.tan((camRef.fov || 40) * PI / 360), H = 2 * D * tan, W = H * asp, range = 1.5 * W, drift = 0.02 * W * t;
  if (sky) pool.cloudMat.uniforms.uColor.value.set(sky).lerp(new THREE.Color('#ffffff'), 0.45);
  _m.makeBasis(_a.set(...bs.r), _b.set(...bs.u), _c.set(...bs.f));
  for (let i = 0; i < 3; i++) { const base = (ih(77, i * 17) - 0.5) * range, x = (((base + drift) % range) + range) % range - range / 2, yo = H * (0.24 + 0.1 * ih(78, i)), o = pool.clouds[i];
    show(o, camRef.p[0] + bs.f[0] * D + bs.r[0] * x + bs.u[0] * yo, camRef.p[1] + bs.f[1] * D + bs.r[1] * x + bs.u[1] * yo, camRef.p[2] + bs.f[2] * D + bs.r[2] * x + bs.u[2] * yo);
    o.quaternion.setFromRotationMatrix(_m); o.scale.set(W * (0.16 + 0.08 * ih(79, i)), H * 0.045, H * 0.02); }
}
// update(pool, events, t, cam, asp, heads, opts): lays the pool for the second t, in any order: every slot is
// set or hidden here, from t and the row alone. heads = [{x,z,k,eye,hair}] (shot.js marks). opts = {sky, far, clouds}.
// Clouds are drawn only when a caller asks for them (opts.clouds or opts.outdoor): paper.js asks for none, so no cloud stands in front of a roof or a building in a scene that asked for nothing. The veil likewise lies only in a frame where a deed's effect is drawn, so a scene without such a deed is drawn exactly as before.
export function update(pool, events, t, cam, asp = 16 / 9, heads = [], opts = {}) {
  if (!pool) return [];
  hideAll(pool);
  if (!cam) { U.uVeilOn.value = 0; return []; }
  const bs = basis(cam), boxes = [];
  for (const m of heads || []) { const b = headBox(cam, m, asp); if (b) boxes.push(b); }
  const touching = b => b && boxes.some(h => b[0] < h[1] + 0.005 && b[1] > h[0] - 0.005 && b[2] < h[3] + 0.005 && b[3] > h[2] - 0.005);
  const cands = activeAt(events, t).filter(e => { const b = pointBox(cam, centreOf(e, t), asp, radiusOf(e)); return b && !touching(b); });
  const picked = [];
  for (const kind of PRIORITY) { if (picked.length >= 2) break; const e = cands.find(q => q.kind === kind); if (e) picked.push(e); }
  if (opts.far > 0 && picked.length) { U.uVeilOn.value = 1; U.uVeilFar.value = opts.far; if (opts.sky) U.uVeilCol.value.set(opts.sky); } else U.uVeilOn.value = 0;
  for (const e of picked) {
    if (e.kind === 'dust') drawDust(pool, e, t, bs); else if (e.kind === 'impact') drawImpact(pool, e, t, bs);
    else if (e.kind === 'splash') drawSplash(pool, e, t, bs); else if (e.kind === 'sparks') drawSparks(pool, e, t, bs);
    else if (e.kind === 'speed') drawSpeed(pool, e, t, bs, opts); else if (e.kind === 'scraps') drawScraps(pool, e, t);
    else if (e.kind === 'steam') drawSteam(pool, e, t);
  }
  if (opts.clouds || opts.outdoor) drawClouds(pool, t, cam, bs, asp, opts.sky);
  return picked.map(e => e.kind);
}
