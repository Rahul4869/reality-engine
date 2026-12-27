// MOTION: eases, key tracks, springs, the walk. Everything is a function of time.
export const clamp = (x, a = 0, b = 1) => Math.min(Math.max(x, a), b), lerp = (a, b, k) => a + (b - a) * k;
export const E = {
  lin: k => k, io: k => k * k * (3 - 2 * k), in: k => k * k, in3: k => k * k * k, out: k => 1 - (1 - k) ** 2, out3: k => 1 - (1 - k) ** 3, io5: k => k * k * k * (k * (k * 6 - 15) + 10),
  back: k => 1 + 2.4 * (k - 1) ** 3 + 1.4 * (k - 1) ** 2,            // passes the mark, comes back
  settle: k => 1 - Math.exp(-6 * k) * Math.cos(9.5 * k) * (1 - k),   // rings and rests
};
// keys: [[t,v,ease],...] ease belongs to the move that ENDS at the key. v number or array
export function K(t, keys) {
  if (t <= keys[0][0]) return keys[0][1]; const n = keys.length; if (t >= keys[n - 1][0]) return keys[n - 1][1];
  let i = 1; while (keys[i][0] < t) i++; const [t0, a] = keys[i - 1], [t1, b, e] = keys[i]; const k = (E[e || 'io'])((t - t0) / (t1 - t0));
  return Array.isArray(a) ? a.map((x, j) => lerp(x, b[j], k)) : lerp(a, b, k);
}
export const seg = (t, a, b, e = 'io') => E[e](clamp((t - a) / (b - a)));
export const ring = (t, t0, f = 5, d = 5) => t < t0 ? 0 : Math.exp(-d * (t - t0)) * Math.sin((t - t0) * f * 2 * Math.PI);
// A STRUCK THING ON A WALL (lamp, picture, clock): one large swing that dies, never a flicker. Degrees round its fixing, t0 = the moment it is struck; size 1 = 13 degrees. Its shadow follows by itself
const WOB = [[0, 0], [2, -13], [5, 8], [8, -4.5], [12, 2.2], [16, -0.9], [19, 0]];
export function wobble(t, t0, size = 1) { const x = (t - t0) * 25; if (x <= 0 || x >= 19) return 0; let i = 1; while (WOB[i][0] < x) i++; const [a, p] = WOB[i - 1], [b, q] = WOB[i]; return size * (p + (q - p) * (0.5 - 0.5 * Math.cos(Math.PI * (x - a) / (b - a)))); }
export const noise = (t, s = 0) => (Math.sin(t * 1.7 + s * 5.1) + Math.sin(t * 2.9 + s * 2.3) * 0.6 + Math.sin(t * 5.3 + s * 7.7) * 0.25) / 1.85;
export const blink = (t, times, len = 0.2) => { let b = 0; for (const x of times) { const k = (t - x) / len; if (k > 0 && k < 1) b = Math.max(b, k < 0.35 ? k / 0.35 : k < 0.5 ? 1 : 1 - (k - 0.5) / 0.5); } return b; };
// pose data: plain objects of numbers / arrays, mixed part by part
export function mix(a, b, k) { const o = {}; for (const n of new Set([...Object.keys(a), ...Object.keys(b)])) { const x = a[n] ?? b[n], y = b[n] ?? a[n]; o[n] = typeof x === 'number' ? lerp(x, y, k) : Array.isArray(x) ? x.map((q, i) => lerp(q, y[i], k)) : typeof x === 'object' ? mix(x, y, k) : (k < 0.5 ? x : y); } return o; }
export function seq(t, keys) { let p = keys[0][1]; for (let i = 1; i < keys.length; i++) { const [t1, b, d = 0.3, e = 'io'] = keys[i]; if (t > t1) p = mix(p, b, E[e](clamp((t - t1) / d))); } return p; } // [start, pose, length, ease]
export class Spring { constructor(k = 120, c = 10, n = 3) { this.k = k; this.c = c; this.x = Array(n).fill(0); this.v = Array(n).fill(0); } step(f, dt) { for (let i = 0; i < this.x.length; i++) { this.v[i] += (-this.k * this.x[i] - this.c * this.v[i] + f[i]) * dt; this.x[i] += this.v[i] * dt; } } reset() { this.x.fill(0); this.v.fill(0); } }

// WALK: feet are planted by rule: a stance foot never moves. from,to {x,z}; returns body and feet.
// style: { step (m), rate (s a step), lift, bob, crouch, toe (0 flat..1 tiptoe), lean, width }
export const WALKS = {
  sneak: { step: 0.46, rate: 0.42, lift: 0.25, bob: 0.075, crouch: 0.10, toe: 1.0, lean: 0.30, width: 0.07, sway: 0.035, arm: 0.30, armF: 0.70, el: 1.45 },
  strut: { step: 0.36, rate: 0.36, lift: 0.07, bob: 0.030, crouch: 0.012, toe: 0.15, lean: -0.05, width: 0.08, sway: 0.035, arm: 0.55, armF: 0.05, el: 0.45 },
};
export function walk(t, { from, to, t0 = 0, style = 'sneak', first = 1, stop = true }) {
  const w = WALKS[style], dx = to.x - from.x, dz = to.z - from.z, L = Math.hypot(dx, dz), yaw = Math.atan2(dx, dz), n = Math.max(1, Math.round(L / w.step)), sl = L / n, u = (t - t0) / w.rate;
  const fx = Math.sin(yaw), fz = Math.cos(yaw), lx = Math.cos(yaw), lz = -Math.sin(yaw);
  const foot = side => { // side +1 = left, -1 = right. step i (0..n) is taken by first*(-1)^i ; lands at (i+1)*sl, the last one closes at L
    let a = 0, b = 0, k = 1, moving = false; const mine = i => (i % 2 === 0 ? first : -first) === side;
    const land = i => i < 0 ? 0 : Math.min((i + 1) * sl, L);
    for (let i = 0; i <= n; i++) if (mine(i)) { const p = (u - i + 0.04) / 0.92; if (p >= 1) { b = land(i); } else if (p > 0) { a = i - 2 >= -1 ? land(i - 2) : 0; k = p; moving = true; b = land(i); break; } else break; }
    let d, y = 0, pitch, toe = 0; const rest = 0.75 * w.toe;
    if (moving) { const s = E.io(clamp(k * 1.05)); d = lerp(a, b, s); y = w.lift * Math.sin(Math.PI * clamp(k)) ** 0.8 * (1 - 0.25 * k); pitch = K(k, [[0, rest * 0.6 + 0.5], [0.4, 0.75], [0.8, -0.1 + rest * 0.8], [1, rest]]); toe = K(k, [[0, 0], [0.3, 0.5], [0.8, w.toe ? 0.35 : -0.35], [1, 0]]); }
    else { d = b; let roll = 0; for (let i = 0; i <= n; i++) if (mine(i)) { const q = u - i; if (q > -0.45 && q < -0.04 && i > 0) roll = E.io((q + 0.45) / 0.41); } pitch = rest + roll * (0.5 - rest * 0.4); }
    const wd = side * w.width; return { p: [from.x + fx * d + lx * wd, y, from.z + fz * d + lz * wd], yaw, pitch, toe };
  };
  const uu = clamp(u, 0, n + 1), prog = n > 0 ? clamp((uu + 0.12 * Math.sin(uu * 2 * Math.PI) / 1) / (n + 0.5)) : 1, s = E.lin(prog) * L * 1.0;
  const on = clamp(u * 1.5) * clamp((n + 1 - u) * 1.2), ph = u * Math.PI, sd = first * Math.sin(ph) * on; // + = weight over the standing leg's side flips every step
  const d = Math.min(Math.max(s, 0), L);
  return { yaw, L: foot(1), R: foot(-1), x: from.x + fx * d - lx * w.sway * sd, z: from.z + fz * d - lz * w.sway * sd,
    dy: -w.crouch * clamp(0.25 + on) - w.bob * on * Math.cos(2 * ph) * 0.5 - 0.0, roll: 0.07 * sd, hipYaw: 0.16 * first * Math.cos(ph) * on, tw: -0.26 * first * Math.cos(ph) * on, lean: w.lean * clamp(0.2 + on),
    swing: first * Math.cos(ph) * on, w, on, done: u > n + 0.9, tiptoe: w.toe };
}
