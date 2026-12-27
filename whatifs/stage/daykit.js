// DAYKIT: small parts for moments typed by hand (own_*.js): a crowd whose every place is a function of time, dogs and cats, cars, signs, a sky behind a town. See own.js for the form.
import * as THREE from 'three'; import { Kit, dark, car as stockCar } from './stock.js'; import { drawTex } from './shapes.js'; import { mat } from './ink.js';
import { crowd, poseAt, poseBones, stepsOf, TOPS } from './people_crowd.js'; import { animals } from './animals.js'; import { clamp } from './motion.js'; import { car as nearCar, CAR_COLS } from './things_street.js';
export const PI = Math.PI, hash = (n, s = 0) => { const v = Math.sin(n * 91.7 + s * 37.3) * 4373.1; return v - Math.floor(v); };
// the clothes of a crowd in the colours of the film: every top of the passers' list gets one of these; tops = another list (a team's shirts)
const GAY = ['#e8604c', '#3f8fc8', '#a86fc8', '#f0a83c', '#3f6fb0', '#e87f9c', '#4cb0a0', '#f2cf72', '#c8503c', '#ee8a4c', '#5a58a8', '#fae0a8', '#c8508c', '#8fc05a'];
export function repaint(root, pairs) { const c = pairs.map(([a, b]) => { const f = new THREE.Color(a), t = new THREE.Color(b); return [f.r, f.g, f.b, t.r, t.g, t.b]; }); root.traverse(m => { for (const n of ['aCol', 'aSh']) { const q = m.geometry?.getAttribute?.(n); if (!q) continue; const A = q.array; for (let i = 0; i < A.length; i += 3) for (const [r, g, b, R, G, B] of c) if (Math.abs(A[i] - r) + Math.abs(A[i + 1] - g) + Math.abs(A[i + 2] - b) < 0.004) { A[i] = R; A[i + 1] = G; A[i + 2] = B; break; } q.needsUpdate = true; } }); }
// a singing mouth: m 0..1 how far open
export const singing = m => ({ base: 'proud', apL: 0.42, apR: 0.42, biL: 0.024, biR: 0.024, w: 0.036 - 0.006 * m, o: 0.16 + 0.62 * m, r: 0.9, c: 0.1, s: 0, ch: 0.3, t: 0.3 });
export const CARS = ['#e8443a', '#f2b632', '#3fa7a0', '#f4e6c8', '#8d5fc0', '#ef7fa0', '#6fae4a'];
// a crowd that is placed by hand: at = [[x, z, yaw, deed], ...] (deeds of people_crowd.js); set({t, go: (i, home) => ({x, z, y, yaw, hidden, sing, look, lean}), walks: {i: [from, to, t0, t1]}})
export function mob(o) {
  const n = o.at.length, c = crowd({ n, seed: o.seed ?? 3, where: [-9.5, -9.5, 9.5, 9.5], deed: 'stand', front: true }), P = c.people.slice(0, n), G = o.tops || GAY; repaint(c.root, TOPS.flatMap(([a, b], i) => [[a, G[i % G.length]], [b, '#' + new THREE.Color(G[i % G.length]).multiplyScalar(0.62).getHexString()]])); c.people.slice(n).forEach(p => { p.hidden = 1; });
  P.forEach((p, i) => { const [x, z, yaw = 0, deed = 'stand'] = o.at[i]; Object.assign(p, { x, z, yaw, deed, home: { x, z, yaw, deed }, delay: 0.25 * hash(i, 4), pair: 0, o: { ...p.o, target: o.target } }); });
  const set = v => { P.forEach((p, i) => { const g = v.go?.(i, p.home) || {}, w = v.walks?.[i]; Object.assign(p, p.home, { y: 0, hidden: g.hidden ? 1 : 0 }); for (const k of ['x', 'z', 'y', 'yaw', 'deed']) if (g[k] !== undefined) p[k] = g[k]; p.o.target = g.look || v.look || o.target; if (g.look && !g.deed) p.deed = 'look_at';
      if (w) { const L = Math.hypot(w[1][0] - w[0][0], w[1][1] - w[0][1]); p.path = [w[0], w[1]]; p.moves = [{ t0: w[2], t1: w[3], d0: 0, d1: L }]; p.steps = stepsOf(p.moves, (L / (w[3] - w[2]) > 2 ? 0.95 : 0.5) * p.R.D.k, i % 2); p.hideOut = 0; p.hy = 0; } else p.path = null;
      p.P = poseAt(p, v.still ?? v.t); if (g.lean) p.P.lean = (p.P.lean || 0) + g.lean; if (g.roll) p.P.roll = (p.P.roll || 0) + g.roll; if (g.sing !== undefined) { p.P.mouth = g.sing; p.P.hp = -0.22 * g.sing; p.P.blink = Math.max(p.P.blink || 0, g.sing > 0.6 ? 0.8 : 0); } if (g.arms) { p.P.aL = { sw: g.arms, out: 0.5, el: 0.3 }; p.P.aR = { sw: g.arms, out: 0.5, el: 0.3 }; }
      c.joints[i] = poseBones(c.skin.mats[i], p.R, p.P); }); c.people.slice(n).forEach((p, k) => c.skin.mats[n + k].fill(0)); c.skin.commit(); };
  set({ t: 0 }); return { root: c.root, set, n: P.length }; }
// dogs and cats: the list of animals.js; set(t)
export const pets = (list, seed = 1, tint = null) => { const a = animals(list, { seed }); if (tint) repaint(a.root, tint); return { root: a.root, set: t => a.at(t) }; };
export const car = (i = 0) => stockCar({ col: CARS[((i % 7) + 7) % 7] });
export const kit = (fn, o = {}) => { const k = new Kit({ line: 0.8, nosolid: true, ...o }), root = new THREE.Group(); fn(k); k.build(root); return { root }; };
// a flat sign: text in one or more lines, or a painter fn(g, W, H)
export function sign(w, h, text, bg = '#f2c230', fg = '#1b2348', o = {}) {
  const W = 512, H = Math.max(64, Math.round(512 * h / w)), tex = drawTex(W, H, (g) => { g.fillStyle = bg; g.fillRect(0, 0, W, H); if (typeof text === 'function') return text(g, W, H); const L = String(text).split('\n'), lh = H * 0.84 / L.length; g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
      L.forEach((s, i) => { g.font = `900 ${Math.round(lh * 0.84)}px Stage, "Arial Black", Impact, sans-serif`; const m = Math.max(g.measureText(s).width, 1); g.save(); g.translate(W / 2, H * 0.08 + lh * (i + 0.5)); g.scale(Math.min(W * 0.88 / m, 1.4), 1); g.fillText(s, 0, 0); g.restore(); }); });
  const root = new THREE.Group(), m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat('#ffffff', { map: tex, flat: 1, glow: o.glow ?? 0, side: THREE.DoubleSide })); m.castShadow = !!o.cast; root.add(m); return { root, tex }; }
// a sky of its own, far behind: bands of colour from the top down
export const sky = (cols, w = 120, h = 50) => { const s = sign(w, h, (g, W, H) => { const q = g.createLinearGradient(0, 0, 0, H); cols.forEach((c, i) => q.addColorStop(i / (cols.length - 1), c)); g.fillStyle = q; g.fillRect(0, 0, W, H); }, '#000', '#000', { glow: 0.55 }); return s; };
export const out = (t, a, b) => { const k = clamp((t - a) / (b - a)); return 1 - (1 - k) ** 3; };
// SLIDES ASIDE: k 0..1 of a thing at home that gives way by (dx, dz), with a small lean back at the hard stop
export const aside = (t, t0, len = 0.34) => { const k = out(t, t0, t0 + len), e = t > t0 + len ? Math.exp(-9 * (t - t0 - len)) * Math.sin(26 * (t - t0 - len)) : 0; return { k, tip: -0.16 * Math.sin(PI * clamp((t - t0) / len)) + 0.05 * e }; };
// who is named in the row and not placed by the moment itself stands out of sight, and not as a stranger at his own spot
export const unseen = (c, people) => { for (const n of Object.keys(c.base)) if (!people[n]) people[n] = { ...c.carry(c.base[n], { x: 0, z: -30 }), gaze: false }; };
// a car near the camera (things_street.js): doors, seats, see-through windows; i chooses its colour
export const carNear = (i = 0) => nearCar({ col: CAR_COLS[((i % 5) + 5) % 5], lamps: true });
// smoke out of one place: round pale puffs that grow, overlap and drift; put(show, name, t, [x, y, z], drift) lays the n puffs of one plume
export const puffs = (n = 14, cols = ['#efe6f2', '#ddd0e4', '#c9b8d4']) => Object.fromEntries(Array.from({ length: n }, (_, i) => ['puff' + i, kit(k => { for (const [x, y, z, r] of [[0, 0, 0, 0.5], [0.34, 0.12, 0.05, 0.36], [-0.33, 0.08, -0.04, 0.38], [0.06, 0.34, 0.02, 0.36]]) k.ball(r, r * 0.94, r * 0.8, cols[i % cols.length], x, y, z, { line: 0 }); }, { glow: 0.35, line: 0, cast: false })]).map(([n, q]) => [n, { root: q.root, set: v => q.root.scale.setScalar(v) }]));
export const smokeAt = (show, n, t, at, drift = [-1.3, 3.6, 0.3]) => { for (let i = 0; i < n; i++) { const u = (t * 0.3 + i / n) % 1, s = 0.35 + 1.15 * u, w = 0.22 * Math.sin(t * 1.7 + i * 2.4) * u; show('puff' + i, [at[0] + drift[0] * u * (0.7 + 0.6 * hash(i, 1)) + w, at[1] + drift[1] * u, at[2] + drift[2] * u + 0.2 * (hash(i, 2) - 0.5)], [0, 0, 0.5 * Math.sin(t + i)], s); } };
// flames: five tongues, yellow in orange in red, that lick up; set(t)
export const flames = (w = 0.9, h = 1.2) => { const root = new THREE.Group(), T = []; for (let i = 0; i < 5; i++) { const g = kit(k => { for (const [r, c, y, z] of [[1, '#ff4a26', 0, 0], [0.7, '#ff9a22', -0.04, 0.05], [0.4, '#ffe45a', -0.06, 0.1]]) k.shape([[-0.17 * r, 0.05], [-0.2 * r, 0.24 * r], [-0.1 * r, 0.52 * r], [0.03 * r, 1.0 * r], [0.12 * r, 0.6 * r], [0.21 * r, 0.3 * r], [0.17 * r, 0.05]], 0.04, c, 0, y + 0.04, z, { line: 0 }); }, { glow: 1, line: 0, cast: false }).root; g.position.set((i - 2) * w / 4.6, 0, 0.02 * (i % 2)); root.add(g); T.push(g); }
  return { root, set: t => T.forEach((g, i) => { g.scale.set(1.15 * w, h * (0.72 + 0.34 * Math.abs(Math.sin(t * 7.3 + i * 1.9)) + (i === 2 ? 0.2 : 0)), 1); g.rotation.z = 0.13 * Math.sin(t * 5.1 + i * 2.2); }) }; };
