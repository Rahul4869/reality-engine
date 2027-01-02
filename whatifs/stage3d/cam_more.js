// CAM_MORE: camera moves with weight, and the choice of a move for a moment of a story. The moves (PLAN, MOVES), the law (faults), the jolt and the choice
// (chooseAll) are pure: no three.js, no kit, no random. Only the last part, CAMS, fetches points out of the player's world. Loaded by name (parts.js).
// A move is MOVES.name(t, T, S, P, o) -> { p: eye [x,y,z], l: target [x,y,z], fov (degrees, up and down), focus (metres), dof?, size (metres in the height of the picture), fault }
//   t  seconds since the shot began; T its length.
//   S  the one we look at: { eyes(t), chest(t), hip(t), yaw(t) }   points [x,y,z], yaw in radians (0 looks along +z). S2 = o.to for whip and rack.
//   P  the place: { aspect (16/9 or 9/16), floor(x,z) -> height, free(a,b) -> nothing solid between, others: [S, ...] }
//   o  { size (metres), side (degrees: 0 front, 90 his left, 180 back), high (degrees), at (second in the shot), to (S2), carry, rise, move words }
import * as THREE from 'three';
import { Solids } from './upright.js';
const PI = Math.PI, RAD = PI / 180;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), mix = (a, b, k) => a + (b - a) * k;
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const len = a => Math.hypot(a[0], a[1], a[2]), norm = a => mul(a, 1 / (len(a) || 1)), lerp3 = (a, b, k) => add(a, mul(sub(b, a), k)), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dir = (az, el) => [Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)];
const tanH = fov => Math.tan(fov * RAD / 2), far = (size, fov) => size / 2 / tanH(fov);
const smoother = u => u * u * u * (u * (u * 6 - 15) + 10);

// ---------- weight. Every ease goes 0 -> 1.
export const EASE = {
  // leaves late, gathers, arrives very softly
  weigh: u => { const x = cl((cl(u) - 0.10) / 0.90), k = 6.5, c = (1 - (1 + k * x) * Math.exp(-k * x)) / (1 - (1 + k) * Math.exp(-k)); return mix(c, smoother(x), 0.45); },
  // already moving at the cut, lands softly: the cut goes on the same movement
  go: u => 1 - (1 - cl(u)) ** 2.6,
  // the long brake
  brake: u => 1 - (1 - cl(u)) ** 4,
  // gathers speed and stops dead, a hair over and back
  slam: u => { u = cl(u); return u < 0.75 ? (u / 0.75) ** 3 : 1 + 0.03 * Math.sin((u - 0.75) / 0.25 * PI) * (1 - u) * 4; },
};
const weigh = (u, o) => o.carry ? EASE.go(u) : EASE.weigh(u);

// ---------- framing
const floorAt = (P, p) => P.floor ? P.floor(p[0], p[2]) : 0;
// what the lens aims at for a picture of `size` metres: near pictures aim under the eyes (they sit a third from the top), wide ones at the body
function aimAt(S, t, size) { const e = S.eyes(t), h = S.hip(t), near = [e[0], e[1] - 0.13 * Math.min(size, 1.2), e[2]], body = lerp3(h, e, 0.25); return lerp3(near, body, cl((size - 1.2) / 2.0)); }
// an eye `size` metres of picture away from the aim, round him by side, up by high
function look(S, t, P, size, fov, side, high, yaw) { const l = aimAt(S, t, size), p = add(l, mul(dir((yaw ?? S.yaw(t)) + side * RAD, high * RAD), far(size, fov))); p[1] = Math.max(p[1], floorAt(P, p) + 0.22); return { p, l, fov, size, focus: len(sub(p, S.eyes(t))) }; }
export const lensFor = size => size <= 0.8 ? 24 : size <= 1.05 ? 27 : size <= 1.5 ? 31 : size <= 2.8 ? 33 : size <= 3.9 ? 37 : 42;

// where a point lands in the picture: [x, y, depth], the edge is 1
export function inPicture(c, q, aspect) { const f = norm(sub(c.l, c.p)), r = norm(cross(f, [0, 1, 0])), u = cross(r, f), d = sub(q, c.p), z = dot(d, f), k = tanH(c.fov); return [dot(d, r) / (z * k * aspect), dot(d, u) / (z * k), z]; }

// distance from point x to the piece a-b
function off(x, a, b) { const d = sub(b, a), k = cl(dot(sub(x, a), d) / (dot(d, d) || 1)); return [len(sub(x, add(a, mul(d, k)))), k]; }
const SIX = [[0.16, 0, 0], [-0.16, 0, 0], [0, 0.16, 0], [0, -0.16, 0], [0, 0, 0.16], [0, 0, -0.16]];

// ---------- the law of the camera: never through a wall or a body, the face that matters never cut or hidden
export function faults(fn, T, S, P, o = {}) {
  let bad = 0, prev = null; const N = 20, why = {}, no = (w, k) => { bad += k; why[w] = (why[w] || 0) + 1; };
  for (let i = 0; i <= N; i++) {
    const t = T * i / N, c = fn(t), who = o.face ? o.face(t) : S, e = who.eyes(t);
    if (P.free) { if (!P.free(e, c.p)) no('wall', 3); if (SIX.some(d => !P.free(c.p, add(c.p, d)))) no('close to a wall', 1); if (prev && !P.free(prev, c.p)) no('through a wall', 4); }
    if (len(sub(c.p, e)) < 0.42) no('in his head', 4);
    for (const B of [who === S ? null : S, o.to === who ? null : o.to, ...(P.others || [])]) {
      if (!B || B === who) continue; const h = B.hip(t), top = B.eyes(t), m = lerp3(h, top, 0.5), feet = [h[0], h[1] - 0.85, h[2]];
      if (off(c.p, feet, top)[0] < 0.38) no('in a body', 4);
      for (const q of [top, m, h]) { const [d, k] = off(q, c.p, e); if (k > 0.08 && k < 0.93 && d < (q === top ? 0.20 : 0.25)) { no('face hidden', 1); break; } }
    }
    if (!o.loose?.(t)) for (const q of [[e[0], e[1] + 0.17, e[2]], [e[0], e[1] - 0.14, e[2]]]) { const [x, y, z] = inPicture(c, q, P.aspect); if (z < 0.2 || Math.abs(x) > 0.93 || Math.abs(y) > 0.93) no('face cut', 1); }
    prev = c.p;
  }
  return { bad, why };
}

// the first place that keeps the law, by the smallest turn away from what was asked
const TURNS = [0, 22, -22, 45, -45, 70, -70, 100, -100, 135, -135, 180], LIFTS = [0, 9, 20];
function place(make, T, S, P, o, turns = TURNS, lifts = LIFTS) {
  let best = null;
  for (const d of turns) for (const e of lifts) {
    const cost = Math.abs(d) / 60 + e / 14; if (best && best.bad === 0 && cost >= best.cost) continue;
    const fn = make(d, e), f = faults(fn, T, S, P, o), c = f.bad * 100 + cost; if (!best || c < best.c) best = { fn, c, cost, bad: f.bad, why: f.why };
  }
  const fn = best.fn; return Object.assign(t => { const c = fn(t); return best.bad ? { ...c, fault: Object.keys(best.why).join(', ') } : c; }, { bad: best.bad, why: best.why });
}

// ---------- the moves. Each one: PLAN.name(T, S, P, o) -> (t -> camera)
export const PLAN = {
  // arrives, brakes, then creeps: the calm one. Never quite frozen.
  settle(T, S, P, o) {
    const e1 = S.eyes(T * 0.7), h1 = S.hip(T * 0.7), lies = e1[1] - floorAt(P, e1) < 0.6, axis = lies ? Math.atan2(e1[0] - h1[0], e1[2] - h1[2]) : undefined;
    const size = o.size ?? (lies ? 1.7 : 1.5), fov = lensFor(size), D = Math.min(1.7, 0.75 * T);
    if (lies) return place((d, e) => t => { const k = (o.carry ? EASE.go : EASE.brake)(t / D), s = size * mix(1.16, 1, k) * (1 - 0.018 * Math.max(0, t - D)); return look(S, t, P, s, fov, (o.side ?? 55) + d, (o.high ?? 42) + e, axis); }, T, S, P, { ...o, loose: t => t < T * 0.45 }, [0, -110, 20, -130, -20, -90, 40, -150], [0, 10, 20]);
    return place((d, e) => t => { const k = (o.carry ? EASE.go : EASE.brake)(t / D), s = size * mix(1.16, 1, k) * (1 - 0.018 * Math.max(0, t - D)); return look(S, t, P, s, fov, (o.side ?? 32) + d, (o.high ?? 4) + e); }, T, S, P, o);
  },
  // from high and far down to him: "you are being taken there". The aim gets there 0.3 s before the eye.
  dive(T, S, P, o) {
    const size = o.size ?? 2.8, wide = Math.max(9, size * 3.5), D = Math.min(2.8, 0.85 * T);
    return place((d, e) => t => { const k = smoother(cl(t / D) ** (o.carry ? 0.7 : 0.9)), kl = smoother(cl((t + 0.3) / D)), s = mix(wide, size, k), fov = mix(44, lensFor(size), k);
      const a = look(S, t, P, s, fov, (o.side ?? 150) + d, mix(30, o.high ?? 6, k) + e * (1 - k)); const l = lerp3(aimAt(S, t, wide), aimAt(S, t, size), kl); return { ...a, l }; }, T, S, P, { ...o, loose: t => t < D * 0.6 });
  },
  // behind him, on the way he himself came: so it goes through the door he went through, never through its frame
  follow(T, S, P, o) {
    const back = o.back ?? 2.7, up = o.up ?? 0.12, H = 4.0, DT = 0.1, trail = [];
    for (let t = -H; t <= T + 1e-6; t += DT) trail.push(S.hip(t));
    const flat = (a, b) => Math.hypot(a[0] - b[0], a[2] - b[2]);
    const behind = (t, dist) => { let i = Math.round((cl(t, 0, T) + H) / DT), q = trail[i], left = dist;
      while (i > 0) { const n = trail[i - 1], d = flat(q, n); if (d >= left) return lerp3(q, n, left / d); left -= d; q = n; i--; }
      const y = S.yaw(-H + DT); return [q[0] - Math.sin(y) * left, q[1], q[2] - Math.cos(y) * left]; };
    const way = t => { const a = behind(t, 0.9), h = S.hip(t); let f = [h[0] - a[0], 0, h[2] - a[2]]; if (len(f) < 0.15) f = dir(S.yaw(t), 0); return norm(f); };
    const tall = P.aspect < 1, fov = tall ? 52 : 44, ahead = P.others?.[0];
    const raw = (dist, side, high) => { const ideal = t => { const k = weigh(t / T, { carry: true }), q = behind(t, mix(dist * 1.18, dist * 0.86, k)), f = way(t), r = [f[2], 0, -f[0]], p = add(q, mul(r, side)); p[1] = S.eyes(t)[1] + high; return p; };
      // how far along the line from his eyes to the wished place the eye may stand, sampled, then made smooth (never over what is free)
      const N = Math.max(2, Math.ceil(T / DT) + 1), may = []; for (let i = 0; i < N; i++) { const t = Math.min(T, i * DT), e = S.eyes(t), w = ideal(t); let k = 1; if (P.free) while (k > 0.3 && !(P.free(e, lerp3(e, w, k)) && SIX.every(d => P.free(lerp3(e, w, k), add(lerp3(e, w, k), d))))) k -= 0.07; may.push(k); }
      const low = may.map((_, i) => Math.min(...may.slice(Math.max(0, i - 3), i + 4))), soft = low.map((_, i) => { const a = low.slice(Math.max(0, i - 3), i + 4); return a.reduce((x, y) => x + y, 0) / a.length; });
      return t => { const x = cl(t / DT, 0, N - 1), i = Math.min(N - 2, Math.floor(x)), k = mix(soft[i], soft[i + 1], x - i), e = S.eyes(t), p = lerp3(e, ideal(t), k), f = way(t);
        let l = add(e, mul(f, 2.2)); l[1] -= 0.3; if (ahead && dot(sub(ahead.eyes(t), e), f) > 0.3) l = lerp3(l, ahead.eyes(t), 0.75); return { p, l, fov, size: 2.4, focus: len(sub(ahead ? ahead.eyes(t) : l, p)) }; }; };
    const o2 = { ...o, loose: () => true }, sd = tall ? 0.26 : 0.52, hi = tall ? 0.46 : 0.30;
    let best = null;
    for (const [dist, side, high] of [[back, sd, hi], [back, -sd, hi], [back * 0.75, sd, hi], [back * 0.75, -sd, hi], [back * 0.55, sd, hi], [back * 0.55, -sd, hi], [back * 0.55, sd * 0.6, hi * 0.7], [1.1, 0, hi]]) { const fn = raw(dist, side, high), f = faults(fn, T, S, P, o2); if (!best || f.bad < best.f.bad) best = { fn, f }; if (!f.bad) break; }
    return Object.assign(t => best.f.bad ? { ...best.fn(t), fault: Object.keys(best.f.why).join(', ') } : best.fn(t), { bad: best.f.bad, why: best.f.why });
  },
  // the eye stays, the head of the camera snaps to another face and settles there. A pan: it cannot go through anything.
  whip(T, S, P, o) {
    const B = o.to, size = o.size ?? 1.15, at = cl(o.at ?? 0.42 * T, 0.2, T - 0.5), D = 0.26;
    const make = (d, e) => { const a0 = S.eyes(at), b0 = B.eyes(at), m = lerp3(a0, b0, 0.5), ab = sub(b0, a0), span = Math.max(0.6, Math.hypot(ab[0], ab[2]));
      let n = Math.atan2(ab[2], -ab[0]); if (dot(dir(n, 0), add(dir(S.yaw(at), 0), dir(B.yaw(at), 0))) < 0) n += PI;
      const dist = cl(span * 1.25, 1.8, 5), p = add(m, mul(dir(n + d * RAD, (3 + e) * RAD), dist)); p[1] = Math.max(p[1], floorAt(P, p) + 0.5);
      return t => { const u = (t - at) / D, r = t - at - D; const k = u <= 0 ? 0 : u < 1 ? smoother(u) : 1 + 0.04 * Math.exp(-r / 0.09) * Math.sin(r * 28);
        const A = aimAt(S, Math.min(t, at), size), Bq = aimAt(B, Math.max(t, at), size), va = sub(A, p), vb = sub(Bq, p), da = len(va), db = len(vb);
        const v = norm(lerp3(norm(va), norm(vb), k)), dl = mix(da, db, cl(k)), fov = 2 * Math.atan(size / 2 / dl) / RAD * (1 + 0.14 * Math.sin(cl(u) * PI)) * (1 - 0.015 * Math.max(0, t - at - D));
        return { p, l: add(p, mul(v, dl)), fov, size, focus: dl }; }; };
    return place(make, T, S, P, { ...o, face: t => t < at + D / 2 ? S : B, loose: t => t > at - 0.02 && t < at + D + 0.1 }, [0, 20, -20, 38, -38, 55, -55], [0, 9, 18]);
  },
  // from his chest into his eyes in a third of a second
  crash(T, S, P, o) {
    const s0 = o.size ?? 1.5, s1 = Math.max(0.52, 0.42 / P.aspect), at = cl(o.at ?? 0.40 * T, 0.15, T - 0.6), D = 0.34, fov = 26;
    return place((d, e) => t => { const k = EASE.slam((t - at) / D), s = s0 * (1 - 0.03 * Math.min(t, at)) * (1 - k) + s1 * k * (1 - 0.012 * Math.max(0, t - at - D)); return look(S, t, P, s, fov, (o.side ?? 14) + d, (o.high ?? 2) + e * 0.5); }, T, S, P, { ...o, loose: t => t >= at });
  },
  // a blow: the camera is thrown in as it lands, then holds
  blow(T, S, P, o) {
    if (o.to) { const B = o.to, at = cl(o.at ?? 0.35 * T, 0.12, T - 0.3), a0 = S.eyes(0), b0 = B.eyes(0), ab = sub(b0, a0), span = Math.max(0.5, Math.hypot(ab[0], ab[2])), fit = (span + 0.8) / P.aspect, s0 = o.size ?? Math.max(2.4, fit * 1.3), s1 = Math.max(o.size ? o.size * 0.62 : 1.7, fit), fov = lensFor(s0), n = Math.atan2(ab[2], -ab[0]);
      const mid = f => t => lerp3(S[f](t), B[f](t), 0.5), M = { eyes: mid('eyes'), chest: mid('chest'), hip: mid('hip'), yaw: () => n };
      // as one falls they spread: the aim stays in the middle of all four points and the picture opens so that no head is cut
      const framed = (d, e) => t => { const k = EASE.slam((t - at + 0.16) / 0.24), planned = mix(s0, s1, k) * (1 - 0.012 * Math.max(0, t - at)), yaw = n + ((o.side ?? 0) + d) * RAD, r = [Math.cos(yaw), 0, -Math.sin(yaw)];
        const pts = [S.eyes(t), B.eyes(t), S.hip(t), B.hip(t)], xs = pts.map(q => dot(q, r)), lo = Math.min(...xs), hi = Math.max(...xs), s = Math.max(planned, (hi - lo + 0.55) / P.aspect);
        const c = look(M, t, P, s, fov, (o.side ?? 0) + d, (o.high ?? 5) + e), shift = mul(r, (lo + hi) / 2 - dot(c.l, r)); return { ...c, p: add(c.p, shift), l: add(c.l, shift) }; };
      return place(framed, T, M, { ...P, others: P.others }, { ...o, to: null, loose: t => t > at }, [0, 180, 20, -20, 160, -160, 40, -40, 140, -140]); }
    const s0 = o.size ?? 2.6, s1 = s0 * 0.62, at = cl(o.at ?? 0.35 * T, 0.12, T - 0.3), fov = lensFor(s0);
    return place((d, e) => t => { const k = EASE.slam((t - at + 0.16) / 0.24), s = mix(s0, s1, k) * (1 - 0.012 * Math.max(0, t - at)); return look(S, t, P, s, fov, (o.side ?? 70) + d, (o.high ?? 3) + e); }, T, S, P, o);
  },
  // a threat: the eye sinks (or rises from his feet) to knee height and looks up at him
  loom(T, S, P, o) {
    const size = o.size ?? 2.2;
    return place((d, e) => t => { const k = weigh(t / Math.min(T, 2.4), o), yaw = S.yaw(t), s = mix(size * 1.15, size * 0.80, k), fov = mix(33, 40, k), ey = S.eyes(t), h = S.hip(t);
      const p = add(h, mul(dir(yaw + ((o.side ?? 22) + d) * RAD, 0), far(s, fov))), fl = floorAt(P, p);
      let l; if (o.rise) { p[1] = fl + mix(0.24, 0.85, k) + e * 0.03; l = lerp3([h[0], h[1] - 0.45, h[2]], [ey[0], ey[1] - 0.22, ey[2]], k); }
      else { p[1] = fl + mix(ey[1] - fl - 0.05, 0.34, k) + e * 0.03; l = lerp3([ey[0], ey[1] - 0.2, ey[2]], [ey[0], ey[1] - 0.32, ey[2]], k); }
      return { p, l, fov, size: s, focus: len(sub(p, ey)) }; }, T, S, P, { ...o, loose: t => o.rise && t < T * 0.6 });
  },
  // the decision: round him, once, with weight
  round(T, S, P, o) {
    const size = o.size ?? 1.4, fov = lensFor(size), yaw = S.yaw(0);
    let best = null;
    for (const sw of [105, -105, 75, -75, 50, -50]) {
      const f = place((d, e) => t => { const k = weigh(t / (0.96 * T), o); return look(S, t, P, size * mix(1.08, 0.88, k), fov, (o.side ?? 0) - sw * 0.5 + sw * k + d, (o.high ?? 2) + e, yaw); }, T, S, P, o, [0, 30, -30, 60, -60, 150, 180], [0, 9]);
      if (!best || f.bad < best.bad) best = f; if (!f.bad) break;
    }
    return best;
  },
  // from one face back and up until the whole truth is seen; a long brake
  reveal(T, S, P, o) {
    const s0 = o.size ?? 0.95, s1 = o.size2 ?? 7.5;
    return place((d, e) => t => { const k = weigh(t / (0.95 * T), o), s = s0 * Math.pow(s1 / s0, k), a = look(S, t, P, s, mix(27, 42, k), (o.side ?? 12) + d, mix(2, o.high ?? 24, k) + e * k);
      return { ...a, l: lerp3(aimAt(S, t, s0), aimAt(S, t, s1), k) }; }, T, S, P, o);
  },
  // sideways past something near, which slides by at the edge and gives depth
  past(T, S, P, o) {
    const size = o.size ?? 2.4, fov = lensFor(size), way = o.way ?? 1.4;
    const make = (d, e) => t => { const k = weigh(t / T, o), a = look(S, t, P, size, fov, (o.side ?? 40) + d, (o.high ?? 3) + e), f = norm(sub(a.l, a.p)), r = norm(cross(f, [0, 1, 0])); return { ...a, p: add(a.p, mul(r, way * (k - 0.5))) }; };
    const near = fn => { let n = 0; for (let i = 0; i <= 8; i++) { const c = fn(T * i / 8), f = norm(sub(c.l, c.p)), r = norm(cross(f, [0, 1, 0])), D = len(sub(c.l, c.p));
        for (const x of [-0.75, 0.75]) { const q = add(c.p, mul(norm(add(f, mul(r, x * tanH(c.fov) * P.aspect))), D * 0.55));
          if (P.free && !P.free(c.p, q)) n++; for (const B of P.others || []) if (off(lerp3(B.hip(0), B.eyes(0), 0.5), c.p, q)[0] < 0.35) n++; } } return n; };
    let best = null;
    for (const d of TURNS) for (const e of [0, 8]) { const fn = make(d, e), f = faults(fn, T, S, P, o), c = f.bad * 100 - Math.min(8, near(fn)) + Math.abs(d) / 90; if (!best || c < best.c) best = { fn, c, f }; }
    return Object.assign(best.fn, { bad: best.f.bad, why: best.f.why });
  },
  // over A's shoulder: sharp on A, then the focus goes to B (or to B's face from A's)
  rack(T, S, P, o) {
    const B = o.to, size = o.size ?? 1.25, at = cl(o.at ?? 0.40 * T, 0.2, T - 0.6), D = 0.5;
    const make = (d, e) => t => { const a = S.eyes(t), b = B.eyes(t), ab = norm([a[0] - b[0], 0, a[2] - b[2]]), r = [ab[2], 0, -ab[0]], tall = P.aspect < 1, sgn = d < 0 ? -1 : 1;
      const p = add(add(a, mul(ab, (tall ? 1.5 : 1.0) + Math.abs(d) / 90)), mul(r, sgn * ((tall ? 0.30 : 0.50) + Math.abs(d) / 120))); p[1] = a[1] + 0.06 + e * 0.02;
      const db = len(sub(b, p)), da = len(sub(a, p)), l = lerp3([b[0], b[1] - 0.12, b[2]], [a[0], a[1] - 0.1, a[2]], tall ? 0.30 : 0.28), k = EASE.weigh(cl((t - at) / D) * 0.9 + 0.1);
      const fov = cl(2 * Math.atan(size / 2 / db) / RAD * 1.15, 20, 44) * (1 - 0.012 * t);
      return { p, l, fov, size, focus: mix(da, db, t <= at ? 0 : k), dof: 1.0 }; };
    // here A is meant to stand at the edge in front: only B's face has to be free and whole
    const o2 = { face: () => B, to: null }, Pn = { ...P, others: P.others };
    let best = null;
    for (const d of [10, -10, 30, -30, 60, -60]) for (const e of [0, 6]) { const fn = make(d, e), f = faults(fn, T, B, Pn, o2); let cut = 0; for (const t of [0, T * 0.5, T]) { const c = fn(t), [x, y, z] = inPicture(c, S.eyes(t), P.aspect); if (z < 0.3 || Math.abs(x) > 1.05 || Math.abs(y) > 0.9) cut++; }
      const cost = f.bad * 100 + cut * 10 + Math.abs(d) / 60 + e / 20; if (!best || cost < best.c) best = { fn, c: cost, f }; }
    return Object.assign(best.fn, { bad: best.f.bad, why: best.f.why });
  },
  // it is said: up over the heads and on, the world is big
  leave(T, S, P, o) {
    const size = o.size ?? 1.9, fov = lensFor(size);
    return place((d, e) => { const a = look(S, 0, P, size, fov, (o.side ?? 160) + d, 5 + e), f = norm([a.l[0] - a.p[0], 0, a.l[2] - a.p[2]]), D = len(sub(a.l, a.p));
      return t => { const u = cl((t - 0.3 * T) / (0.7 * T)), up = smoother(cl(u * 1.7)) * 3.4, on = (cl((u - 0.25) / 0.75) ** 2) * (D + 5), c = look(S, t, P, size, fov, (o.side ?? 160) + d, 5 + e);
        const p = add(add(c.p, mul(f, on)), [0, up, 0]), ey = S.eyes(t), l = lerp3(c.l, add(ey, mul(f, 14)), smoother(cl(u * 1.4))); return { p, l, fov: mix(fov, 46, u), size, focus: len(sub(l, p)) }; }; }, T, S, P, { ...o, loose: t => t > 0.4 * T });
  },
};

// the pure form asked for: (time, length, subject, place, options) -> camera
const memo = new WeakMap();
export const MOVES = Object.fromEntries(Object.keys(PLAN).map(name => [name, (t, T, S, P, o = {}) => { let m = memo.get(o); if (!m) memo.set(o, m = {}); return (m[name] ||= PLAN[name](T, S, P, o))(t); }]));

// a short jolt, only for a real impact at second t0: two and a half swings, gone in a third of a second
export function jolt(c, t, t0, strength = 1) {
  const r = t - t0; if (r < 0 || r > 0.36) return c; const a = 0.030 * strength * Math.exp(-r / 0.10) * len(sub(c.l, c.p)) / 2.5;
  const f = norm(sub(c.l, c.p)), right = norm(cross(f, [0, 1, 0])), d = add(mul([0, 1, 0], -a * Math.sin(r * 44)), mul(right, 0.5 * a * Math.sin(r * 31)));
  return { ...c, p: add(c.p, mul(d, 0.6)), l: add(c.l, d) };
}

// ---------- the choice: moment of the story -> move, when the paper leaves `cam` out
export const GREAT = ['dive', 'crash', 'whip', 'round', 'loom', 'reveal', 'leave'];
export const BUDGET = { perMinute: 3, apart: 10, sameKind: 60 };   // great moves stay rare so that they stay great
export const HITS = /^(lib_punch|lib_jab|punch_kick|fire|fall_shot|fall_standing|fall_back|lib_fall_dead)$/;
const STRIKES = /^(lib_punch|lib_jab|punch_kick|fire)$/, WALKS = /^(walk|walk_open_hands|lib_walk|lib_walk_formal|lib_crouch_walk)$/, RUNS = /^(run|lib_sprint|lib_jog|scramble)$/;
const THREATS = /^(aim|lib_pistol_aim|lib_pistol_ready|held_at_gunpoint)$/, LOSES = /^(kneel_down|sit_down|lib_sit_down|sink|drop_back|settle)$/, WONDER = /^(point|lib_lantern|lib_torch)$/;
export const TABLE = [
  ['wonder', 'reveal', 'someone points or looks up and out; a new place opens', 'from the face back and up until the thing is seen'],
  ['threat', 'loom', 'a weapon raised; fear in the face with the other in the picture', 'the eye sinks to knee height and looks up at who threatens'],
  ['decision', 'round', 'one alone, hard face, no way to walk', 'once round the face'],
  ['blow', 'blow', 'a punch, a shot, a fall', 'thrown in as it lands, a short jolt'],
  ['loss', 'reveal', 'sinks to the knees, pain, alone', 'slowly away: how small, how alone'],
  ['reveal', 'dive', 'first shot of a place', 'down from high to who it is about'],
  ['chase', 'follow', 'run or walk somewhere', 'behind, on the way they came'],
  ['tender', 'rack', 'two close who look at each other, quiet', 'over one shoulder, the focus goes to the other face'],
  ['silence', 'settle', 'nothing is done', 'arrives, brakes, creeps'],
  ['realising', 'crash', 'shock in a face', 'into the eyes'],
  ['new face', 'whip', 'somebody is suddenly there', 'the head of the camera snaps to them'],
];

// SHOTS: [{ a, b, pl, who: { name: { do: [[deed, start, target]], face, look, at } }, cam? }]. Returns a cam for every shot (the paper's own where it has one).
export function chooseAll(SHOTS, groups = {}) {
  const great = [], face = {}, out = [], everIn = new Set(), places = new Set(); let prev = null;
  const may = (a, m) => great.filter(g => g[0] > a - 60).length < BUDGET.perMinute && !great.some(g => a - g[0] < BUDGET.apart || (g[1] === m && a - g[0] < BUDGET.sameKind));
  for (const S of SHOTS) {
    const T = (S.b ?? S.a + 3) - S.a, names = [], deeds = [], now = {};   // now: a face written in THIS shot is the moment
    for (const k in S.who || {}) for (const n of groups[k] || [k]) { names.push(n); const w = S.who[k]; for (const d of w.do || []) deeds.push({ n, d: d[0], on: d[2] || '', when: d[1] });
      const f = w.face; if (f) face[n] = now[n] = Array.isArray(f) ? f[f.length - 1][0] : f; }
    const first = !places.has(S.in || S.pl); places.add(S.in || S.pl); const news = names.filter(n => !everIn.has(n)); names.forEach(n => everIn.add(n));
    const find = re => deeds.find(x => re.test(x.d)), feel = f => names.find(n => now[n] === f), other = n => names.find(x => x !== n);
    let m = 'settle', on = names[0], on2;
    const strike = find(STRIKES) || find(HITS), threat = find(THREATS), run = find(RUNS), walk = find(WALKS), lose = find(LOSES), wonder = find(WONDER);
    if (strike) { m = 'blow'; on = strike.n; if (names.includes(strike.on) && strike.on !== strike.n) on2 = strike.on; }
    else if (threat) { m = 'loom'; on = threat.n; }
    else if (run) { m = 'follow'; on = run.n; }
    else if (first && names.length && !walk) { m = 'dive'; on = names[0]; }
    else if (feel('shock')) { m = 'crash'; on = feel('shock'); }
    else if (feel('fear') && names.length > 1) { m = 'loom'; on = other(feel('fear')); }
    else if (lose || (names.length === 1 && feel('pain'))) { m = 'reveal'; on = lose?.n || names[0]; }
    else if (wonder) { m = 'reveal'; on = wonder.n; }
    else if (names.length === 1 && feel('hard') && !walk) { m = 'round'; on = names[0]; }
    else if (walk) { m = 'follow'; on = walk.n; }
    else if (names.length === 2 && news.length === 1 && everIn.size > 1 && prev && names.includes(prev.on)) { m = 'whip'; on = prev.on; on2 = news[0]; }
    else if (names.length === 2 && names.every(n => ['calm', 'cold', undefined].includes(now[n]))) { m = 'rack'; on = names[0]; on2 = names[1]; }
    // great moves stay rare: too soon or too many -> the calm one. A walk is followed and a blow is felt however often they come.
    if (!S.cam && GREAT.includes(m)) { if (may(S.a, m) && T >= 1.6) great.push([S.a, m]); else { m = 'settle'; on = names[0]; on2 = undefined; } }
    if ((m === 'whip' || m === 'rack') && T < 1.8) { m = 'settle'; on2 = undefined; }
    const carry = deeds.some(x => x.n === on && String(x.when || '').startsWith('-')) || (prev && ['follow', 'dive'].includes(prev.move) && walk?.n === on);
    const cam = { move: m, on: on2 ? [on, on2] : on, ...(carry ? { carry: 1 } : {}), auto: 1 };
    // the paper's own great move keeps the same rules: 10 s apart, three a minute, never the same one twice in a row; else it is filmed calm
    let own = S.cam; if (own && GREAT.includes(own.move)) { const last = great[great.length - 1]; if (great.filter(g => g[0] > S.a - 60).length >= BUDGET.perMinute || last && (S.a - last[0] < BUDGET.apart || last[1] === own.move)) own = { ...own, move: 'settle', on: [own.on ?? names[0]].flat()[0], calmed: own.move }; else great.push([S.a, own.move]); }
    out.push(own || (on ? cam : {})); prev = { move: own?.move || m, on: [].concat(own?.on || on)[0] };
  }
  return out;
}

// ---------- into the player: the contract of player.js `more(S)`. Only this part knows the world.
const HIT = { lib_punch: [0.45], lib_jab: [0.30], punch_kick: [0.88, 1.56], fire: [0.02], fall_shot: [0], fall_standing: [0.54] };
const SIZES = { eyes: 0.46, face: 0.8, bust: 1.05, waist: 1.5, full: 2.8, group: 3.9, wide: 5.2, house: 40 }, SIDES = { front: 0, front_left: 32, left: 90, back_left: 145, back: 180, back_right: -145, right: -90, front_right: -32 }, HIGH = { low: -7, eye: 3, high: 18, top: 87 };
export const SAY = {
  settle: 'arrives, brakes and creeps', dive: 'from high and far down to him', follow: 'behind him on the way he came, through his door', whip: 'snaps from the first face to the second ("on":[a,b]; "at": when)',
  crash: 'into the eyes ("at": when)', blow: 'thrown in as a blow lands, a short jolt', loom: 'sinks to knee height and looks up at him', round: 'once round the face', reveal: 'back and up from the face until all is seen',
  past: 'sideways, something near slides by', rack: 'over the first one\'s shoulder, the focus goes to the second ("on":[a,b])', leave: 'up over his head and on',
};
export function makeMove(mv, w, S, h = {}) {
  const c = S.cam || {}, T = S.b - S.a, members = h.members || (n => [n]), ons = [c.on ?? S.people[0]].flat(), V = a => new THREE.Vector3(...a);
  const subject = on => { const o = String(on).split('.')[0], ms = members(o), man = !!w.items[ms[0]], since = (w.ep?.[ms[0]] || []).filter(x => x <= S.a + 1e-6).pop() ?? -1e9, lo = Math.max(S.a - 4, since), hi = S.b - 0.03, at = t => Math.max(lo, Math.min(hi, S.a + t));
    const pt = size => t => w.point(on, size, at(t)).toArray();
    if (!man) return { eyes: pt('full'), chest: pt('full'), hip: pt('full'), yaw: t => w.facing(on, at(t)), name: o };
    return { eyes: pt('face'), chest: pt('waist'), hip: t => { let p = [0, 0, 0]; for (const n of ms) p = add(p, w.pose(n, at(t)).hip); return mul(p, 1 / ms.length); }, yaw: t => w.facing(on, at(t)), name: o }; };
  const A = subject(ons[0]), B = ons[1] ? subject(ons[1]) : null, mine = ons.flatMap(x => members(String(x).split('.')[0])), group = !w.items[String(ons[0]).split('.')[0]], others = group && !h.members ? [] : S.people.filter(n => !mine.includes(n)).map(subject);
  const G = w.place(S.pl).ground || (() => 0), m0 = mine[0], y = w.items[m0] ? w.piece(m0, S.a + 0.02)?.st.y : undefined;
  const walls = (w.walls ||= {})[S.pl] ||= new Solids(w.place(S.pl).group);
  const P = { aspect: w.cam.aspect, floor: (x, z) => y ?? G(x, z), free: (a, b) => walls.free(V(a), V(b), 0.02), others };
  const o = { to: B, carry: !!c.carry }, n1 = (v, table) => typeof v === 'number' ? v : table[v];
  if (c.size !== undefined) { o.size = n1([c.size].flat()[0], SIZES); if (Array.isArray(c.size)) o.size2 = n1(c.size[1], SIZES); }
  if (c.side !== undefined) o.side = n1([c.side].flat()[0], SIDES); if (c.high !== undefined) o.high = n1([c.high].flat()[0], HIGH); if (c.rise) o.rise = 1;
  const hits = []; for (const n of S.people) for (const it of w.items[n] || []) if (it.k === 'do' && HIT[it.d]) for (const d of HIT[it.d]) { const t = it.t + d; if (t >= S.a && t < S.b && !hits.some(x => Math.abs(x - t) < 0.12)) hits.push(t); }
  hits.sort((a, b) => a - b);
  if (h.at !== undefined) o.at = h.at; else if (/^\+[\d.]+$/.test(c.at || '')) o.at = +c.at; else if (mv === 'blow' && hits.length) o.at = hits[0] - S.a;
  let move = mv; if ((move === 'whip' || move === 'rack') && !B) move = 'settle';
  let fn = PLAN[move](T, A, P, o);
  if (fn.bad && move !== 'settle') { const alt = PLAN.settle(T, A, P, { carry: o.carry, side: o.side }); if (alt.bad < fn.bad) { (w.blocked ||= []).push([S.n, move, fn.why, 'the calm one instead']); fn = alt; move = 'settle'; } }
  if (fn.bad) (w.blocked ||= []).push([S.n, move, fn.why]);
  S.ownTall = true; S.size = fn(T * 0.6).size || 1.5;
  return t => { let r = { ...fn(Math.max(0, Math.min(T, t - S.a))), roll: 0 }; for (const x of hits) r = jolt(r, t, x); return r; };
}
export const CAMS = Object.fromEntries(Object.entries(SAY).map(([name, say]) => [name, { say, make: (w, S, h) => { const f = makeMove(name, w, S, h); return t => f(t); } }]));
