// ALIVE: nobody in a picture is a picture. Over the deed of a row lies a second one: quick poses, each with a small wind-up, an overshoot and a settle; hips first, then chest, head and the free hand. A speaker strikes them on his stressed words, a listener slower.
// Only what turns above the feet is touched (the feet stay where they stand); a hand that holds or points keeps its place. Who is frozen, asleep or on his way stays as he is. Pure in t: every browser draws the same picture.
const S = Math.sin, C = Math.cos, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), hash = (n, s = 0) => { const v = S(n * 91.7 + s * 37.3) * 4373.1; return v - Math.floor(v); };
export const GOES = new Set(['walk', 'run', 'flee', 'chase', 'jump', 'fall', 'climb', 'dance', 'celebrate', 'slip', 'faint', 'hit', 'dodge', 'sleep', 'swim', 'fly']);      // these move by themselves
// where the world stands still (moments typed by hand, by name) only he who stopped it lives
const STOPPED = /^(stop|rush|shove|swerve|after|post|frozen|last|alone)(_|$)/, FREE = ['hero', 'you'];
// may this person act in this moment, and is he free although the moment holds his body still
export const lives = (own, who) => !own || !STOPPED.test(own) ? { may: true, free: false } : { may: FREE.includes(who), free: FREE.includes(who) };
// how big: a body that is small in the picture plays bigger. cam = {p, fov}, at = [x, y, z]
export const size = (cam, at) => { if (!cam?.p || !cam.fov) return 1; const d = Math.hypot(cam.p[0] - at[0], cam.p[1] - at[1], cam.p[2] - at[2]), metre = 1 / (2 * Math.max(0.3, d) * Math.tan(cam.fov * Math.PI / 360)); return clamp(0.47 / metre, 0.75, 1.9); };
const GAP = 0.36, LEAD = 0.09;
// the seconds of the poses between a and b: on the stressed words first, then where nothing happened for long
export function beats({ a, b, words = [], seed = 0 }) {
  const on = []; for (const pass of [true, false]) for (const w of words) if (!!w.stress === pass && w.a >= a && w.a < b && on.every(t => Math.abs(t - w.a) >= GAP)) on.push(w.a);
  on.sort((x, y) => x - y); const out = [], fill = (from, to, first) => { let t = from + (first ? 0.12 + 0.25 * hash(1, seed) : 0.5 + 0.28 * hash(out.length, seed)); while (t < to - GAP) { out.push(t); t += 0.5 + 0.34 * hash(out.length + 3, seed); } };
  let last = a; on.forEach((t, i) => { fill(last, t, !i); out.push(t); last = t; }); fill(last, b, !on.length); return out; }
const step = v => { if (v < -0.09) return 0; if (v < 0) return -0.13 * S(Math.PI * (v + 0.09) / 0.09); return 1 - Math.exp(-11 * v) * (C(14 * v) + 11 / 14 * S(14 * v)); };      // 0 -> 1: back a little, past it a little, there
const dip = v => v < 0 || v > 0.34 ? 0 : S(Math.PI * v / 0.34) ** 2;
// the k-th pose: which hip carries him, where chest and head go, what the leading hand does
function pose(k, seed, talks) { const h = n => hash(k * 7 + n, seed), s = (k + (seed % 2 ? 1 : 0)) % 2 ? 1 : -1, m = 0.8 + 0.45 * h(1), up = talks ? 0.35 + 0.65 * h(2) : 0.22 * h(2), left = h(3) > 0.5; return { sx: 0.062 * s * m, roll: -0.05 * s * m, side: 0.085 * s * m, tw: 0.17 * (h(4) - 0.5) * 2 * m, lean: (talks ? 0.10 : 0.05) * (h(5) - 0.35) * 2, hr: 0.13 * -s * m * (h(6) > 0.25 ? 1 : -0.6), hy: 0.20 * (h(7) - 0.5) * 2, hp: 0.12 * (h(8) - 0.45) * 2, shrug: 0.4 * h(9) * (talks ? 1 : 0.5), L: left ? up : up * 0.25, R: left ? up * 0.25 : up, out: h(10) }; }
const LIST = new Map(), LAG = { sx: 0, roll: 0, side: 0.03, tw: 0.03, lean: 0.03, shrug: 0.04, hr: 0.07, hy: 0.07, hp: 0.07, L: 0.09, R: 0.09, outL: 0.09, outR: 0.09 };
// Q = the pose of the row's own deed at second t; c = {a, b: the row, words: what he says in it [{a, b, stress}], seed, action, key: a name for him in this row, k: how strong}
export function act(Q, t, c) {
  if (Q.frozen || Q.asleep || (Q.still > 0.5 && !c.free) || Q.held || Q.gone || Q.trail || c.k === 0) return Q; const goes = GOES.has(c.action); if (goes) return Q;
  let l = LIST.get(c.key); if (!l) { const T = beats(c); l = { T, P: T.map((_, i) => pose(i, c.seed, (c.words || []).length > 0)) }; if (LIST.size > 400) LIST.clear(); LIST.set(c.key, l); }
  const d = {}, zero = {}; let bend = 0; for (let i = 0; i < l.T.length; i++) { const v = t - l.T[i] + LEAD; if (v < -0.1) break; const p = l.P[i], o = i ? l.P[i - 1] : zero; bend += dip(v) * (0.7 + 0.5 * hash(i, c.seed)); for (const n in LAG) { const g = x => n === 'outL' ? (x.L || 0) * (x.out || 0) : n === 'outR' ? (x.R || 0) * (x.out || 0) : x[n] || 0; d[n] = (d[n] || 0) + (g(p) - g(o)) * step(v - LAG[n]); } }
  const k = c.k ?? 1, sits = Q.sit ? 1 : 0, w = t * 2.6 + c.seed, add = (n, v) => { Q[n] = (Q[n] || 0) + v * k; };
  add('sx', sits ? 0 : (d.sx || 0) + 0.008 * S(w)); add('dy', sits ? 0 : -0.034 * bend); add('roll', sits ? 0 : d.roll || 0); add('side', (d.side || 0) * (sits ? 1.3 : 1)); add('tw', d.tw || 0); add('lean', (d.lean || 0) + 0.01 * S(w * 0.8)); add('shrug', d.shrug || 0); add('hr', d.hr || 0); if (Q.gaze !== false) add('hy', d.hy || 0); add('hp', (d.hp || 0) + 0.05 * bend);
  for (const s of ['L', 'R']) { if ((Q['h' + s] || []).some(x => x && x.w > 0.05)) continue; const u = (d[s] || 0) * k, o = Q['a' + s] || { sw: 0.05, out: 0.13, el: 0.34 }; Q['a' + s] = { ...o, sw: (o.sw || 0) + 0.55 * u, out: (o.out ?? 0.12) + 0.14 * Math.abs(u) + 0.4 * (d['out' + s] || 0) * k, el: Math.min(2.2, (o.el ?? 0.34) + 1.15 * Math.max(0, u)) }; }
  return Q; }
// a bystander at second t: the same poses, smaller and at his own times; they look about, shift from leg to leg. {x: to his left, dy, lean, roll, hy, hp}
export function bystander(t, seed) { const Q = { gaze: 1 }, u = t + 7 * hash(1, seed), n = Math.floor(u / 12), at = u - 12 * n, sd = (seed * 13 + n * 5) | 0; act(Q, at, { a: 0, b: 12, seed: sd, action: 'idle', key: `by|${seed}|${n}`, k: 0.9 * Math.min(1, at * 3, (12 - at) * 3) }); return { x: Q.sx, dy: Q.dy, lean: Q.lean, roll: Q.roll + 0.5 * Q.side, hy: 2.2 * Q.hy, hp: Q.hp }; }
