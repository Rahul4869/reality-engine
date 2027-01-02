// A LIVING ANIMAL FROM DATA: one skeleton for each body (four legs, bird, fish), a smooth body carved around it in our own paint, and the movements walk, run, sit, look, bark, fly, swim.
import * as THREE from 'three';
import { mats, geo, thing, hex } from './paint.js';
import { mesh, limb, ell, smin, clamp, sst } from './sdf.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = (x = 0, y = 0, z = 0) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, 'YXZ'));
const num = (v, d, a, b) => Number.isFinite(+v) && v !== null && v !== '' ? clamp(+v, a, b) : d, col = (c, d) => hex(/^#[0-9a-f]{6}$/i.test(c || '') ? c : d), mixc = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
const noise = (x, y, z) => { const s = Math.sin(x * 61.7 + y * 113.1 + z * 83.3) * 43758.5453; return s - Math.floor(s); };
// bones: [name, parent, joint], parts: [bone, from, to, r1, r2] capsules or {bone, at, r: [x, y, z]} rounds
function fourLegs(L, H, def) {
  const sh = H * 0.72, w = L * 0.095, B = [], P = [], bone = (n, par, j) => B.push({ n, par, j: V(...j) }) - 1, cap = (b, a, c, r1, r2, k) => P.push({ b, a, c, r1: r1 * L, r2: r2 * L, k }), rnd = (b, at, r) => P.push({ b, at, r: r.map(v => v * L) });
  const head = String(def.head || ''), ears = String(def.ears || 'up'), muzzle = /short|round|cat/.test(head) ? 0.5 : /long|horse/.test(head) ? 1.5 : 1, thick = clamp(num(def.thick, 1, 0.6, 1.8), 0.6, 1.8);
  const hips = bone('hips', -1, [0, sh * 0.98, -L * 0.24]), chest = bone('chest', hips, [0, sh, L * 0.02]), neck = bone('neck', chest, [0, sh * 1.06, L * 0.22]), hd = bone('head', neck, [0, sh * 1.36, L * 0.34]);
  rnd(chest, [0, sh * 0.96, L * 0.14], [0.135 * thick, 0.165 * thick, 0.19]); rnd(hips, [0, sh * 0.97, -L * 0.23], [0.115 * thick, 0.14 * thick, 0.16]); cap(hips, [0, sh * 0.98, -L * 0.2], [0, sh * 0.97, L * 0.1], 0.11 * thick, 0.125 * thick, 'belly');
  cap(neck, [0, sh * 1.02, L * 0.21], [0, sh * 1.38, L * 0.35], 0.095 * thick, 0.068 * thick); rnd(hd, [0, sh * 1.43, L * 0.39], [0.088, 0.086, 0.095]);
  const tip = [0, sh * 1.33, L * (0.42 + 0.14 * muzzle)]; cap(hd, [0, sh * 1.39, L * 0.43], tip, 0.056, 0.032, 'muzzle'); const jaw = bone('jaw', hd, [0, sh * 1.34, L * 0.42]); cap(jaw, [0, sh * 1.33, L * 0.43], [0, sh * 1.28, L * (0.42 + 0.11 * muzzle)], 0.03, 0.018, 'muzzle');
  for (const s of [1, -1]) { const e = bone('ear' + s, hd, [s * L * 0.055, sh * 1.5, L * 0.37]);
    if (ears === 'down') { cap(e, [s * L * 0.065, sh * 1.5, L * 0.37], [s * L * 0.118, sh * 1.34, L * 0.39], 0.034, 0.026, 'ear'); } else cap(e, [s * L * 0.052, sh * 1.49, L * 0.365], [s * L * 0.082, sh * 1.5 + L * (ears === 'long' ? 0.2 : 0.1), L * 0.35], 0.036, 0.007, 'ear'); }
  const legs = {};
  for (const s of [1, -1]) {
    const a = [s * w, sh * 0.86, L * 0.19], b = [s * w, sh * 0.49, L * 0.16], c = [s * w, L * 0.055, L * 0.19], up = bone('fu' + s, chest, a), lo = bone('fl' + s, up, b), paw = bone('fp' + s, lo, c);
    cap(up, a, b, 0.062 * thick, 0.04 * thick, 'leg'); cap(lo, b, c, 0.04 * thick, 0.027 * thick, 'leg'); cap(paw, [s * w, L * 0.032, L * 0.19], [s * w, L * 0.028, L * 0.235], 0.033 * thick, 0.03 * thick, 'paw'); legs['f' + s] = [up, lo, paw];
    const h = [s * w * 0.95, sh * 0.9, -L * 0.24], k = [s * w * 1.1, sh * 0.56, -L * 0.17], o = [s * w, sh * 0.28, -L * 0.33], f = [s * w, L * 0.05, -L * 0.29], th = bone('bu' + s, hips, h), sn = bone('bl' + s, th, k), hk = bone('bh' + s, sn, o), bp = bone('bp' + s, hk, f);
    cap(th, h, k, 0.082 * thick, 0.044 * thick, 'leg'); cap(sn, k, o, 0.042 * thick, 0.026 * thick, 'leg'); cap(hk, o, f, 0.027 * thick, 0.025 * thick, 'leg'); cap(bp, [s * w, L * 0.03, -L * 0.29], [s * w, L * 0.028, -L * 0.245], 0.032 * thick, 0.029 * thick, 'paw'); legs['b' + s] = [th, sn, hk, bp];
  }
  const tl = String(def.tail || 'up'), bushy = /bushy|horse/.test(tl) ? 2 : 1, j0 = [0, sh * 1.03, -L * 0.36], j1 = [0, sh * (tl === 'down' || /horse/.test(tl) ? 0.88 : 1.16), -L * 0.49], j2 = [0, sh * (tl === 'down' || /horse/.test(tl) ? 0.55 : 1.36), -L * 0.54];
  const t1 = bone('t1', hips, j0), t2 = bone('t2', t1, j1); if (tl !== 'none') { cap(t1, j0, j1, 0.035 * bushy, 0.027 * bushy * 1.2, 'tail'); cap(t2, j1, j2, 0.027 * bushy * 1.2, 0.009 * bushy, 'tail'); }
  const eyes = [1, -1].map(s => ({ at: [s * L * 0.043, sh * 1.455, L * 0.468], r: L * 0.0135 })), nose = { at: [tip[0], tip[1] + L * 0.008, tip[2] + L * 0.026], r: L * 0.02 };
  return { B, P, eyes, nose, head: hd, legs, sh, L, kind: 'four_legs', pale: (p, k) => k === 'paw' || k === 'muzzle' || (k === 'belly' && p[1] < sh * 0.93) || (p[2] > L * 0.2 && p[1] < sh * 1.22 && p[1] > sh * 0.6 && Math.abs(p[0]) < L * 0.07) };
}
function bird(L, H, def) {
  const B = [], P = [], bone = (n, par, j) => B.push({ n, par, j: V(...j) }) - 1, cap = (b, a, c, r1, r2, k) => P.push({ b, a, c, r1: r1 * L, r2: r2 * L, k }), rnd = (b, at, r) => P.push({ b, at, r: r.map(v => v * L) });
  const y = Math.max(H * 0.55, L * 0.24), body = bone('hips', -1, [0, y, 0]), neck = bone('neck', body, [0, y + L * 0.08, L * 0.18]), hd = bone('head', neck, [0, y + L * 0.22, L * 0.27]);
  rnd(body, [0, y, 0], [0.13, 0.15, 0.25]); cap(neck, [0, y + L * 0.05, L * 0.16], [0, y + L * 0.22, L * 0.27], 0.085, 0.06, 'belly'); rnd(hd, [0, y + L * 0.25, L * 0.29], [0.085, 0.082, 0.092]); cap(hd, [0, y + L * 0.245, L * 0.35], [0, y + L * 0.215, L * 0.47], 0.035, 0.005, 'beak');
  const jaw = bone('jaw', hd, [0, y + L * 0.22, L * 0.35]), tail = bone('t1', body, [0, y - L * 0.02, -L * 0.22]); for (const s of [-1, 0, 1]) cap(tail, [s * L * 0.03, y - L * 0.02, -L * 0.2], [s * L * 0.09, y - L * 0.05, -L * 0.52], 0.04, 0.012, 'tail');
  const wings = {}; for (const s of [1, -1]) { const w1 = bone('w' + s, body, [s * L * 0.11, y + L * 0.05, L * 0.06]), w2 = bone('v' + s, w1, [s * L * 0.42, y + L * 0.05, L * 0.02]); wings[s] = [w1, w2];
    for (let i = 0; i < 4; i++) { const x = 0.12 + i * 0.095, z = 0.08 - i * 0.02; P.push({ b: w1, blade: 1, a: [s * L * x, y + L * 0.055, L * z], c: [s * L * (x + 0.04), y + L * 0.045, L * (z - 0.24 + i * 0.012)], r1: L * 0.055, r2: L * 0.028, k: 'wing' }); }
    for (let i = 0; i < 5; i++) { const x = 0.42 + i * 0.07; P.push({ b: w2, blade: 1, a: [s * L * x, y + L * 0.055, L * (0.04 - i * 0.012)], c: [s * L * (x + 0.13), y + L * 0.045, -L * (0.2 - i * 0.022)], r1: L * 0.042, r2: L * 0.01, k: 'wing' }); }
    cap(w1, [s * L * 0.1, y + L * 0.06, L * 0.08], [s * L * 0.42, y + L * 0.065, L * 0.05], 0.045, 0.03, 'wing'); }
  const legs = {}; for (const s of [1, -1]) { const a = [s * L * 0.06, y - L * 0.1, L * 0.0], c = [s * L * 0.06, L * 0.02, L * 0.02], g = bone('l' + s, body, a); cap(g, a, c, 0.022, 0.012, 'beak'); cap(g, c, [s * L * 0.06, L * 0.012, L * 0.1], 0.012, 0.008, 'beak'); cap(g, c, [s * L * 0.1, L * 0.012, L * 0.07], 0.01, 0.007, 'beak'); legs[s] = g; }
  return { B, P, eyes: [1, -1].map(s => ({ at: [s * L * 0.065, y + L * 0.27, L * 0.33], r: L * 0.014 })), head: hd, legs, wings, y, L, kind: 'bird', pale: (p, k) => k === 'belly' || (k !== 'wing' && p[1] < y - L * 0.04) };
}
function fish(L, H, def) {
  const B = [], P = [], bone = (n, par, j) => B.push({ n, par, j: V(...j) }) - 1, cap = (b, a, c, r1, r2, k) => P.push({ b, a, c, r1: r1 * L, r2: r2 * L, k }), rnd = (b, at, r) => P.push({ b, at, r: r.map(v => v * L) });
  const y = Math.max(H * 0.5, L * 0.16), root = bone('hips', -1, [0, y, L * 0.05]), t1 = bone('t1', root, [0, y, -L * 0.13]), t2 = bone('t2', t1, [0, y, -L * 0.29]), hd = bone('head', root, [0, y, L * 0.25]), shark = /shark/.test(String(def.head) + def.name);
  rnd(root, [0, y, L * 0.08], [0.085, 0.135, 0.25]); rnd(hd, [0, y, L * 0.3], [0.065, 0.095, 0.17]); cap(root, [0, y, 0], [0, y, -L * 0.16], 0.11, 0.07, 'belly'); cap(t1, [0, y, -L * 0.13], [0, y, -L * 0.3], 0.07, 0.035); cap(t2, [0, y, -L * 0.29], [0, y, -L * 0.4], 0.035, 0.022);
  const blade = (b, a, c, r1, r2) => P.push({ b, blade: 1, a, c, r1: L * r1, r2: L * r2, k: 'wing' }), q = (x, yy, z) => [x * L, y + yy * L, z * L];
  blade(t2, q(0, 0, -0.38), q(0, 0.17, -0.52), 0.05, 0.006); blade(t2, q(0, 0, -0.38), q(0, -0.13, -0.5), 0.045, 0.006); blade(root, q(0, 0.1, 0.06), q(0, shark ? 0.29 : 0.22, -0.06), shark ? 0.07 : 0.05, 0.006); for (const s of [1, -1]) blade(root, q(s * 0.07, -0.05, 0.16), q(s * 0.19, -0.13, 0.04), 0.038, 0.006);
  return { B, P, eyes: [1, -1].map(s => ({ at: q(s * 0.06, 0.03, 0.37), r: L * 0.016 })), head: hd, t1, t2, y, L, kind: 'fish', pale: p => p[1] < y - L * 0.03 };
}
const segDist = (p, q) => { if (q.at) return ell(p[0] - q.at[0], p[1] - q.at[1], p[2] - q.at[2], ...q.r); if (q.blade) { const x = p[0] - (q.a[0] + q.c[0]) / 2; void x; return limb(p[0], p[1] * 1, p[2], q.a, q.c, q.r1, q.r2); } return limb(p[0], p[1], p[2], q.a, q.c, q.r1, q.r2); };
function carve(S, def) {
  const L = S.L, c1 = col(def.tint, S.kind === 'bird' ? '#4a4d55' : S.kind === 'fish' ? '#6c7f8e' : '#8a6038'), c2 = col(def.tint2, '#e6d8bc'), beak = col(def.beak, '#c98a2e'), solid = S.P.filter(q => !q.blade), thin = S.P.filter(q => q.blade);
  const blend = L * (S.kind === 'bird' ? 0.025 : 0.032), h = clamp(L / 88, 0.004, 0.03);
  const colour = (p, k) => { if (k === 'beak') return beak; let c = S.pale([...p], k) ? c2 : c1; if (k === 'ear') c = mixc(c1, [0.05, 0.03, 0.02], 0.25); const n = noise(Math.round(p[0] / L * 9), Math.round(p[1] / L * 9), Math.round(p[2] / L * 9)); return mixc(c, [0.04, 0.03, 0.03], n * 0.13); };
  const near = p => { let best = solid[0], d = 1e9; for (const q of solid) { const v = segDist(p, q); if (v < d) { d = v; best = q; } } return best; };
  const field = (x, y, z) => { let d = 1e9; for (const q of solid) { const v = segDist([x, y, z], q); d = d > 1e8 ? v : smin(d, v, q.k === 'paw' || q.k === 'beak' ? blend * 0.4 : blend); } return d; };
  const weights = (x, y, z) => { const ds = solid.map(q => [q.b, segDist([x, y, z], q)]), lo = Math.min(...ds.map(a => a[1])), m = new Map(); for (const [b, d] of ds) { const w = Math.exp(-(d - lo) / (L * 0.018)); if (w > 0.02) m.set(b, Math.max(m.get(b) || 0, w)); } return [...m]; };
  const box = list => { const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const q of list) for (const [p, r] of q.at ? [[q.at, Math.max(...q.r)]] : [[q.a, q.r1], [q.c, q.r2]]) for (let i = 0; i < 3; i++) { lo[i] = Math.min(lo[i], p[i] - r - L * 0.03); hi[i] = Math.max(hi[i], p[i] + r + L * 0.03); } return [...lo, ...hi]; };
  const out = [mesh(field, box(solid), h, { col: (x, y, z) => colour([x, y, z], near([x, y, z]).k), weights, kind: 10, ao: L * 0.08, line: 1 })];
  // feathers and fins: flat blades, each on its own bone
  for (const q of thin) { const f = (x, y, z) => { const mid = (q.a[1] + q.c[1]) / 2, flat = S.kind === 'bird' ? [1, 3.4, 1] : [3.4, 1, 1], o = S.kind === 'bird' ? [0, mid, 0] : [(q.a[0] + q.c[0]) / 2, 0, 0], m = p => [o[0] + (p[0] - o[0]) * flat[0], o[1] + (p[1] - o[1]) * flat[1], p[2]]; return limb(...m([x, y, z]), m(q.a), m(q.c), q.r1, q.r2) / 2.2; };
    out.push(mesh(f, box([q]), h * 0.75, { col: mixc(c1, [0.03, 0.03, 0.05], 0.18 + 0.2 * noise(q.a[0] * 40, q.a[2] * 40, 1)), weights: () => [[q.b, 1]], kind: 10, ao: 0.02, line: 0.8 })); }
  const dot = (at, r, c, kind) => mesh((x, y, z) => Math.hypot(x - at[0], y - at[1], z - at[2]) - r, [...at.map(v => v - r * 1.6), ...at.map(v => v + r * 1.6)], r / 3.2, { col: c, weights: () => [[S.head, 1]], kind, ao: 0.001, line: 0.6 });
  for (const e of S.eyes) { out.push(dot(e.at, e.r, [0.05, 0.035, 0.025], 3), dot([e.at[0] * 1.12, e.at[1] + e.r * 0.45, e.at[2] + e.r * 0.7], e.r * 0.3, [0.95, 0.96, 0.9], 5)); }
  if (S.nose) out.push(dot(S.nose.at, S.nose.r, [0.06, 0.045, 0.045], 3));
  return out;
}
const MOVES = { four_legs: ['walk', 'run', 'sit', 'look', 'bark', 'lie'], bird: ['walk', 'fly', 'land', 'look', 'bark'], fish: ['swim', 'look'] };
export function creature(def, name = 'creature') {
  const kind = MOVES[def.body] ? def.body : 'four_legs', size = Array.isArray(def.size) ? def.size : [], L = num(size[0], kind === 'bird' ? 0.4 : kind === 'fish' ? 0.5 : 1, 0.08, 12), H = num(size[1], L * (kind === 'four_legs' ? 0.75 : 0.5), 0.05, 8);
  const S = (kind === 'bird' ? bird : kind === 'fish' ? fish : fourLegs)(L, H, { ...def, name }); let parts = null;
  const mk = () => {
    parts ||= geo(carve(S, def)); const nb = S.B.length, data = new Float32Array(nb * 4 * 4 * 2), tex = new THREE.DataTexture(data, nb * 4, 2, THREE.RGBAFormat, THREE.FloatType), m = mats({ uBones: { value: tex } }, { SKIN: 1 }), body = thing(parts, m), group = new THREE.Group(); group.add(body);
    const W = S.B.map(() => new THREE.Matrix4()), byName = Object.fromEntries(S.B.map((b, i) => [b.n, i])); let fresh = 1;
    const set = (t = 0, st = {}) => { st ||= {};
      const R = {}, T = {}, rot = (n, x = 0, y = 0, z = 0) => { if (n in byName) (R[n] ||= Q()).multiply(Q(x, y, z)); }, lift = V();
      const ph = (st.phase || 0) * Math.PI * 2, amp = st.amp ?? (st.gait ? 1 : 0), sit = st.sit || 0, lie = st.lie || 0, bark = st.bark || 0, look = st.look || 0, idle = 1 - amp;
      const yap = bark * Math.max(0, Math.sin(t * 11));
      if (S.kind === 'four_legs') {
        const sh = S.sh, run = st.gait === 'run';
        lift.y += (run ? Math.abs(Math.sin(ph)) * sh * 0.12 : Math.abs(Math.sin(ph * 2)) * sh * 0.02) * amp + Math.sin(t * 2.4) * sh * 0.004 * idle;
        rot('hips', (run ? Math.sin(ph) * 0.1 : 0) * amp - 0.6 * sit + 0.05 * lie); lift.y -= sh * 0.5 * sit + sh * 0.6 * lie;
        rot('chest', (run ? -Math.sin(ph) * 0.07 : 0) * amp + 0.08 * sit);
        for (const s of [1, -1]) {
          const f = run ? ph + (s > 0 ? 0 : 0.5) : ph + (s > 0 ? 0 : Math.PI), b = run ? ph + Math.PI + (s > 0 ? 0 : 0.5) : ph + (s > 0 ? Math.PI : 0), A = run ? 0.75 : 0.38;
          rot('fu' + s, -Math.sin(f) * A * amp + 0.52 * sit - 0.9 * lie); rot('fl' + s, -Math.max(0, Math.cos(f)) * (run ? 1.2 : 0.7) * amp - 0.55 * lie); rot('fp' + s, Math.max(0, Math.cos(f)) * 0.6 * amp + 1.45 * lie);
          rot('bu' + s, -Math.sin(b) * A * amp - 0.72 * sit - 0.5 * lie, 0, s * 0.12 * sit); rot('bl' + s, Math.max(0, Math.cos(b)) * (run ? 0.9 : 0.5) * amp + 1.5 * sit + 1.1 * lie); rot('bh' + s, -Math.max(0, Math.cos(b)) * 0.6 * amp - 1.5 * sit - 1.3 * lie); rot('bp' + s, 0.4 * Math.max(0, Math.cos(b)) * amp + 1.32 * sit + 0.65 * lie);
          rot('ear' + s, 0.05 * Math.sin(t * 3.1 + s) * idle - (run ? 0.5 : 0) * amp, 0, s * 0.12 * bark);
        }
        rot('neck', (run ? 0.18 : 0.04 * Math.sin(ph * 2)) * amp + 0.3 * sit - 0.22 * yap, look * 0.55);
        rot('head', (run ? -0.12 : 0) * amp + 0.18 * sit - 0.18 * yap + Math.sin(t * 1.3) * 0.04 * idle, look * 0.55, Math.sin(t * 0.7) * 0.06 * idle); rot('jaw', 0.5 * yap + (run ? 0.18 : 0.04) * amp);
        const wag = Math.sin(t * (bark || st.glad ? 14 : 7)) * (0.18 + 0.4 * (st.glad || sit) + 0.25 * bark); rot('t1', (run ? -0.35 : 0) * amp - 0.5 * sit, wag * (1 - 0.6 * amp)); rot('t2', 0, wag * 0.8);
      } else if (S.kind === 'bird') {
        const fly = st.fly || 0, beat = Math.sin(st.flap ?? t * 9);
        lift.y += fly * -beat * S.L * 0.06 + Math.abs(Math.sin(ph)) * S.L * 0.05 * amp;
        rot('hips', -0.25 * (1 - fly) + 0.08 * fly + Math.sin(t * 1.7) * 0.03 * idle);
        for (const s of [1, -1]) { rot('w' + s, 0, s * (1.38 * (1 - fly) + 0.06 * fly), s * (-0.25 * (1 - fly) + fly * (0.75 * beat + 0.12))); rot('v' + s, 0, s * 0.35 * (1 - fly), s * fly * 0.6 * Math.sin((st.flap ?? t * 9) - 0.9)); rot('l' + s, 1.2 * fly + Math.sin(ph + (s > 0 ? 0 : Math.PI)) * 0.6 * amp); }
        rot('neck', 0.18 * fly - 0.15 * yap + Math.max(0, Math.sin(t * 0.9)) * 0.1 * idle, look * 0.8); rot('head', 0, look * 0.6, Math.sin(t * 0.8) * 0.1 * idle);
      } else {
        const sw = st.flap ?? t * 5, A = 0.16 + 0.3 * amp;
        rot('hips', 0, Math.sin(sw) * A * 0.25); rot('t1', 0, Math.sin(sw - 0.8) * A); rot('t2', 0, Math.sin(sw - 1.6) * A * 1.4); rot('head', 0, -Math.sin(sw) * A * 0.2 + look * 0.3); lift.y += Math.sin(t * 1.3) * S.L * 0.02;
      }
      group.updateMatrix(); const root = group.matrixAutoUpdate ? group.matrix : group.matrix.clone(), n = nb * 16;
      for (let i = 0; i < nb; i++) { const b = S.B[i], par = b.par < 0 ? null : S.B[b.par], local = new THREE.Matrix4().compose(par ? b.j.clone().sub(par.j) : b.j.clone().add(lift), R[b.n] || Q(), V(1, 1, 1)); W[i].multiplyMatrices(par ? W[b.par] : root, local); }
      // whatever would dip under the ground it stands on is lifted back onto it (a paw in a hard turn, a sitting haunch)
      if (S.kind !== 'fish' && !st.fly) { const g = group.position.y; let low = 1e9; for (const q of S.P) for (const [p, r] of q.at ? [[q.at, q.r[1]]] : [[q.a, q.r1], [q.c, q.r2]]) { const y = V(...p).sub(S.B[q.b].j).applyMatrix4(W[q.b]).y - r - g; if (y < low) low = y; } if (low < -0.004 * S.L || (sit + lie > 0 && low > 0.02 * S.L)) { const up = new THREE.Matrix4().makeTranslation(0, -low, 0); for (const w of W) w.premultiply(up); } }
      if (fresh) for (let i = 0; i < nb; i++) data.set(W[i].clone().multiply(new THREE.Matrix4().makeTranslation(-S.B[i].j.x, -S.B[i].j.y, -S.B[i].j.z)).elements, i * 16);
      data.copyWithin(n, 0, n); for (let i = 0; i < nb; i++) data.set(W[i].clone().multiply(new THREE.Matrix4().makeTranslation(-S.B[i].j.x, -S.B[i].j.y, -S.B[i].j.z)).elements, i * 16); tex.needsUpdate = true; fresh = 0; };
    const stride = kind === 'four_legs' ? L * 1.05 : L * 0.5, speeds = { walk: L * 1.1 + 0.2, run: L * 2.6 + 1.2, fly: L * 6 + 2, swim: L * 1.5 + 0.3 };
    // going somewhere: from where it is to the goal, stopping a little short of whoever stands there
    const go = how => a => { const p0 = [a.from[0], a.y || 0, a.from[1]], near = L * 0.5 + 0.45, yaw0 = a.yaw || 0; let tx, tz; if (a.to) { const dx = a.to[0] - p0[0], dz = a.to[1] - p0[2], d = Math.hypot(dx, dz), k = d > near ? (d - near) / d : 0; tx = p0[0] + dx * k; tz = p0[2] + dz * k; } else { tx = p0[0] + Math.sin(yaw0) * 3; tz = p0[2] + Math.cos(yaw0) * 3; }
      const dist = Math.hypot(tx - p0[0], tz - p0[2]), yaw = dist > 0.05 ? Math.atan2(tx - p0[0], tz - p0[2]) : yaw0, sp = speeds[how], len = dist / sp + 0.45, air = how === 'fly', s0 = a.state || {};
      return { len, at: t => { const u = clamp(t / (len - 0.2)), e = u * u * (3 - 2 * u) * 0.35 + u * 0.65, go1 = dist * e, moving = sst(0, 0.2, t) * (1 - sst(len - 0.35, len, t)), turn = sst(0, 0.25, t), dy = Math.atan2(Math.sin(yaw - yaw0), Math.cos(yaw - yaw0)), y = yaw0 + dy * turn;
          const end = dist > 0.05 ? y : yaw0, state = { ...s0, sit: (s0.sit || 0) * (1 - sst(0, 0.3, t)), lie: (s0.lie || 0) * (1 - sst(0, 0.4, t)), gait: how, amp: moving, phase: go1 / stride, glad: a.to ? 1 : 0 }; if (air) { state.fly = 1 - sst(len - 0.45, len, t) * (s0.perch ? 1 : 0); state.flap = t * 10; } if (how === 'swim') state.flap = t * 7;
          return { p: [p0[0] + (tx - p0[0]) * e, p0[1] + (air ? Math.sin(u * Math.PI) * Math.min(2.5, 0.6 + dist * 0.25) + (a.to ? 0 : e * 1.5) : 0), p0[2] + (tz - p0[2]) * e], q: Q(0, end, 0).toArray(), state }; } }; };
    const still = (key, secs, extra = {}) => a => { const s0 = a.state || {}, yaw = a.yaw || 0, goal = a.to ? Math.atan2(a.to[0] - a.from[0], a.to[1] - a.from[1]) : yaw, off = clamp(Math.atan2(Math.sin(goal - yaw), Math.cos(goal - yaw)), -1.2, 1.2);
      return { len: secs, at: t => { const k = sst(0, Math.min(0.6, secs * 0.6), t), state = { ...s0, amp: 0, gait: null, ...extra }; if (key === 'sit') { state.sit = Math.max(s0.sit || 0, k); state.lie = (s0.lie || 0) * (1 - k); } if (key === 'lie') { state.lie = Math.max(s0.lie || 0, k); state.sit = (s0.sit || 0) * (1 - k); } if (key === 'look') state.look = (s0.look || 0) + (off - (s0.look || 0)) * k; if (key === 'bark') state.bark = k * (1 - sst(secs - 0.25, secs, t)); if (key === 'land') state.fly = (s0.fly || 0) * (1 - k); return { state }; } }; };
    const DO = { walk: go('walk'), run: go('run'), sit: still('sit', 0.9), lie: still('lie', 1.2), look: still('look', 0.8), bark: still('bark', 1.6, { glad: 1 }), fly: go('fly'), land: still('land', 0.8), swim: go('swim') };
    for (const k in DO) if (!MOVES[kind].includes(k)) delete DO[k];
    set(0, {}); return { group, set, DO, wear: 'chest', grip: [0, H * 0.6, 0], box: mk.box, hold: null, mid: [0, H * 0.55, 0] };
  };
  const wide = kind === 'bird' ? L * 0.5 : kind === 'fish' ? L * 0.2 : L * 0.17; mk.box = [[-wide, 0, -L * 0.56], [wide, H, L * 0.62]]; mk.items = []; mk.moves = Object.fromEntries(MOVES[kind].map(k => [k, {}]));
  return mk;
}
