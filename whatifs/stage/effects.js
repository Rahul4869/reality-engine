// EFFECTS: drawn dust, impact, splash, sparks, speed lines, scraps and steam for every deed, a depth veil on far things and drifting clouds, all a pure function of the film's time and the row's number. See docs/CURRENT/SYSTEM.md.
import * as THREE from 'three';
import { mat, inked, U } from './ink.js';
import { clamp, lerp } from './motion.js';
import { eventOf, GAITS, WALK4 } from './actions.js';
import { headBox, pointBox } from './shot.js';
export const DUR = { dust: 0.45, impact: 0.16, splash: 0.45, sparks: 0.4, scraps: 0.8 };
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
  if (d.own || readsRow(d)) return [];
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
const centreOf = (e, t) => e.kind === 'speed' ? bodyPos(e, t) : e.kind === 'dust' ? [e.at[0], e.at[1] + 0.07, e.at[2]] : e.kind === 'steam' ? [e.at[0], e.at[1] + 0.07, e.at[2]] : e.kind === 'scraps' ? [e.at[0], e.at[1] + 0.1, e.at[2]] : e.at;
const radiusOf = e => e.kind === 'speed' ? 0.38 : e.kind === 'scraps' ? 0.2 : e.kind === 'splash' ? 0.18 : e.kind === 'dust' ? 0.17 : 0.13;
export function makePool() {
  const root = new THREE.Group(); root.name = 'fx';
  const sph = new THREE.SphereGeometry(1, 14, 10);
  const cone = new THREE.CylinderGeometry(0.03, 0.5, 1, 4, 1); cone.rotateZ(-PI / 2);
  const ring = new THREE.TorusGeometry(1, 0.05, 6, 28); ring.rotateX(PI / 2);
  const plane = new THREE.PlaneGeometry(1, 1.35), box = new THREE.BoxGeometry(1, 1, 1);
  const dustM = mat('#eef4fb', { fig: 1, rim: 0, shade: '#a9bfe0' }), impM = mat('#fff6e8', { fig: 1, flat: 1, rim: 0 }), spkM = mat('#ffc44d', { fig: 1, flat: 1, rim: 0 }),
    splM = mat('#cfe8f4', { fig: 1, flat: 1, rim: 0, shade: '#8fb6cc' }), ringM = mat('#e8f4fa', { fig: 1, flat: 1, rim: 0 }), spdM = mat('#f4f7fa', { fig: 1, flat: 1, rim: 0 }),
    scrM = mat('#f7f1e2', { fig: 1, flat: 1, rim: 0, shade: '#d8cbb2', side: THREE.DoubleSide }), stmM = mat('#eef3f6', { fig: 1, rim: 0, shade: '#b9c8d4' });
  const cloudMat = mat('#ffffff', { fig: 1, flat: 1, rim: 0 });
  const put = (o, list) => { o.visible = false; o.traverse(m => { if (m.isMesh) { m.castShadow = false; m.receiveShadow = false; m.frustumCulled = false; } }); root.add(o); list.push(o); return o; };
  const pool = { root, cloudMat, dust: [], impact: [], drops: [], sparks: [], speed: [], scraps: [], steam: [], clouds: [], ring: null };
  for (let i = 0; i < 6; i++) put(inked(sph, dustM, { line: 0.7 }), pool.dust);
  for (let i = 0; i < 7; i++) put(inked(cone, impM, { line: 0.6 }), pool.impact);
  for (let i = 0; i < 5; i++) put(new THREE.Mesh(sph, splM), pool.drops);
  pool.ring = put(new THREE.Mesh(ring, ringM), []);
  for (let i = 0; i < 5; i++) put(new THREE.Mesh(cone, spkM), pool.sparks);
  for (let i = 0; i < 5; i++) put(new THREE.Mesh(box, spdM), pool.speed);
  for (let i = 0; i < 5; i++) put(new THREE.Mesh(plane, scrM), pool.scraps);
  for (let i = 0; i < 2; i++) put(inked(sph, stmM, { line: 0.5 }), pool.steam);
  for (let i = 0; i < 3; i++) put(new THREE.Mesh(sph, cloudMat), pool.clouds);
  let n = 0; root.traverse(m => { if (m.isMesh) n++; }); pool.meshes = n; return pool;
}
function hideAll(pool) {
  for (const list of [pool.dust, pool.impact, pool.drops, pool.sparks, pool.speed, pool.scraps, pool.steam, pool.clouds]) for (const o of list) o.visible = false;
  if (pool.ring) pool.ring.visible = false;
}
function show(o, x, y, z) { o.visible = true; o.position.set(x, y, z); }
function drawDust(pool, e, t) {
  const age = t - e.t0, n = Math.min(6, 3 + Math.floor(ih(e.seed, 1) * 4)), perp = [e.dir[1], -e.dir[0]];
  for (let i = 0; i < n; i++) { const ui = (age - i * 0.018) / 0.4; if (ui <= 0 || ui >= 1) continue;
    const h = ih(e.seed, i * 3 + 1), h2 = ih(e.seed, i * 7 + 2), back = 1 - (1 - ui) ** 3, s = 0.06 * (e.size || 1) * (0.55 + 0.75 * h2) * Math.sin(PI * ui ** 0.55);
    if (s < 0.004) continue; const o = pool.dust[i];
    show(o, e.at[0] - e.dir[0] * back * (0.05 + 0.2 * h) + perp[0] * ((i % 3) - 1) * 0.055 * (0.4 + ui), e.at[1] + 0.025 + 0.09 * ui * (1 - h2) + 0.02 * ih(e.seed, i * 11 + 3), e.at[2] - e.dir[1] * back * (0.05 + 0.2 * h) + perp[1] * ((i % 3) - 1) * 0.055 * (0.4 + ui));
    o.scale.set(s, s * 0.78, s); o.rotation.set(0, ih(e.seed, i) * 6, 0); }
}
function drawImpact(pool, e, t, bs) {
  const age = t - e.t0, u = clamp(age / 0.16), env = Math.sin(PI * clamp(u * 1.08, 0, 1)); if (env <= 0.02) return;
  const n = 5 + Math.floor(ih(e.seed, 5) * 3), jit = ih(e.seed, 99) * 0.8, cx = e.at[0] - bs.f[0] * 0.03, cy = e.at[1] - bs.f[1] * 0.03, cz = e.at[2] - bs.f[2] * 0.03;
  for (let i = 0; i < n; i++) { const a = (i / n) * 2 * PI + jit, dc = [bs.r[0] * Math.cos(a) + bs.u[0] * Math.sin(a), bs.r[1] * Math.cos(a) + bs.u[1] * Math.sin(a), bs.r[2] * Math.cos(a) + bs.u[2] * Math.sin(a)];
    const len = (0.05 + 0.045 * ih(e.seed, i * 5 + 6)) * (0.35 + 0.65 * env) * (1 - u * 0.35), dist = 0.07 + 0.07 * u + (ih(e.seed, i * 3 + 4) - 0.5) * 0.02, o = pool.impact[i];
    show(o, cx + dc[0] * (dist + len / 2), cy + dc[1] * (dist + len / 2), cz + dc[2] * (dist + len / 2));
    o.quaternion.setFromUnitVectors(X, _a.set(dc[0], dc[1], dc[2])); o.scale.set(len, 0.03 * (0.4 + 0.6 * env), 0.03 * (0.4 + 0.6 * env)); }
}
function drawSplash(pool, e, t) {
  const u = clamp((t - e.t0) / 0.45);
  if (pool.ring) { const R = 0.05 + 0.2 * u; show(pool.ring, e.at[0], e.at[1] + 0.012, e.at[2]); pool.ring.scale.set(R, 0.35, R); pool.ring.quaternion.identity(); }
  for (let i = 0; i < 5; i++) { const a = ih(e.seed, i * 3) * 2 * PI, h = ih(e.seed, i * 7 + 1), rr = (0.04 + 0.17 * u) * (0.5 + 0.5 * h), s = 0.018 * (1 - u * 0.35) * (0.7 + 0.6 * ih(e.seed, i * 11));
    show(pool.drops[i], e.at[0] + Math.cos(a) * rr, e.at[1] + 0.02 + 0.11 * Math.sin(PI * u) * (0.4 + 0.6 * h), e.at[2] + Math.sin(a) * rr); pool.drops[i].scale.setScalar(Math.max(s, 0.003)); }
}
function drawSparks(pool, e, t, bs) {
  const age = t - e.t0, u = clamp(age / 0.4);
  for (let i = 0; i < 5; i++) { const a = ih(e.seed, i * 3 + 2) * PI, dc = [bs.r[0] * Math.cos(a) + bs.u[0] * Math.sin(a), bs.r[1] * Math.cos(a) + bs.u[1] * Math.sin(a), bs.r[2] * Math.cos(a) + bs.u[2] * Math.sin(a)];
    const dist = (0.08 + 0.22 * ih(e.seed, i * 7)) * u, len = (0.03 + 0.03 * ih(e.seed, i * 11)) * (1 - u * 0.6), o = pool.sparks[i];
    show(o, e.at[0] + dc[0] * dist, e.at[1] + dc[1] * dist - 1.4 * age * age, e.at[2] + dc[2] * dist);
    o.quaternion.setFromUnitVectors(X, _a.set(dc[0], dc[1], dc[2])); o.scale.set(Math.max(len, 0.004), 0.016, 0.016); }
}
function drawSpeed(pool, e, t) {
  const u = clamp((t - e.t0) / Math.max(e.t1 - e.t0, 0.05)), env = Math.sin(PI * u) ** 0.6; if (env < 0.05) return;
  const c = bodyPos(e, t), dl = Math.hypot(e.dir[0], e.dir[1]) || 1, dx = e.dir[0] / dl, dz = e.dir[1] / dl, px = -dz, pz = dx, n = 3 + Math.floor(ih(e.seed, 3) * 3), ys = [0.55, 1.05, 0.8, 1.25, 0.65];
  for (let i = 0; i < n; i++) { const side = i % 2 ? -1 : 1, lat = side * (0.27 + 0.15 * ih(e.seed, i * 3 + 1)) * (i > 2 ? 1.3 : 1), len = (0.2 + 0.24 * ih(e.seed, i * 13)) * (0.4 + 0.6 * env) * clamp(e.speed / 3.5, 0.7, 1.3), o = pool.speed[i];
    show(o, c[0] - dx * (0.18 + 0.3 * ih(e.seed, i * 11)) + px * lat, ys[i % 5], c[2] - dz * (0.18 + 0.3 * ih(e.seed, i * 11)) + pz * lat);
    o.quaternion.setFromUnitVectors(X, _a.set(dx, 0, dz)); o.scale.set(len, 0.014, 0.014); }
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
  for (let c = 0; c < 2; c++) { const period = 2.3, uu = (((t - e.t0 + c * 1.15) % period) + period) % period / period, s = (0.02 + 0.035 * uu) * Math.sqrt(Math.max(Math.sin(PI * Math.min(uu * 1.15, 1)), 0));
    if (s < 0.004) continue; const o = pool.steam[c];
    show(o, e.at[0] + (c ? 0.028 : -0.028) + 0.02 * Math.sin(uu * 8 + e.seed + c * 2) * uu, e.at[1] + 0.04 + 0.17 * uu, e.at[2] + 0.01 * Math.cos(uu * 6 + e.seed));
    o.scale.set(s * 0.75, s * 2.1, s * 0.75); o.rotation.set(0, 0, 0.35 * Math.sin(uu * 7 + e.seed + c)); }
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
// set or hidden here, from t and the row alone. heads = [{x,z,k,eye,hair}] (shot.js marks). opts = {outdoor, sky, far}.
export function update(pool, events, t, cam, asp = 16 / 9, heads = [], opts = {}) {
  if (!pool) return [];
  if (opts.far > 0) { U.uVeilOn.value = 1; U.uVeilFar.value = opts.far; if (opts.sky) U.uVeilCol.value.set(opts.sky); } else U.uVeilOn.value = 0;
  hideAll(pool);
  if (!cam) return [];
  const bs = basis(cam), boxes = [];
  for (const m of heads || []) { const b = headBox(cam, m, asp); if (b) boxes.push(b); }
  const touching = b => b && boxes.some(h => b[0] < h[1] + 0.005 && b[1] > h[0] - 0.005 && b[2] < h[3] + 0.005 && b[3] > h[2] - 0.005);
  const cands = activeAt(events, t).filter(e => { const b = pointBox(cam, centreOf(e, t), asp, radiusOf(e)); return b && !touching(b); });
  const picked = [];
  for (const kind of PRIORITY) { if (picked.length >= 2) break; const e = cands.find(q => q.kind === kind); if (e) picked.push(e); }
  for (const e of picked) {
    if (e.kind === 'dust') drawDust(pool, e, t); else if (e.kind === 'impact') drawImpact(pool, e, t, bs);
    else if (e.kind === 'splash') drawSplash(pool, e, t); else if (e.kind === 'sparks') drawSparks(pool, e, t, bs);
    else if (e.kind === 'speed') drawSpeed(pool, e, t); else if (e.kind === 'scraps') drawScraps(pool, e, t);
    else if (e.kind === 'steam') drawSteam(pool, e, t);
  }
  if (opts.outdoor) drawClouds(pool, t, cam, bs, asp, opts.sky);
  return picked.map(e => e.kind);
}
