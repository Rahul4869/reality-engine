// DAYKIT: small parts for moments typed by hand (own_*.js): a crowd whose every place is a function of time, dogs and cats, cars, signs, a sky behind a town. See own.js for the form.
import * as THREE from 'three'; import { Kit, dark, car as stockCar } from './stock.js'; import { drawTex } from './shapes.js'; import { mat } from './ink.js';
import { crowd, poseAt, poseBones, stepsOf } from './people_crowd.js'; import { animals } from './animals.js'; import { clamp } from './motion.js';
export const PI = Math.PI, hash = (n, s = 0) => { const v = Math.sin(n * 91.7 + s * 37.3) * 4373.1; return v - Math.floor(v); };
export const CARS = ['#e8443a', '#f2b632', '#3fa7a0', '#f4e6c8', '#8d5fc0', '#ef7fa0', '#6fae4a'];
// a crowd that is placed by hand: at = [[x, z, yaw, deed], ...] (deeds of people_crowd.js); set({t, go: (i, home) => ({x, z, y, yaw, hidden, sing, look, lean}), walks: {i: [from, to, t0, t1]}})
export function mob(o) {
  const n = o.at.length, c = crowd({ n, seed: o.seed ?? 3, where: [-9.5, -9.5, 9.5, 9.5], deed: 'stand', front: true }), P = c.people.slice(0, n); c.people.slice(n).forEach(p => { p.hidden = 1; });
  P.forEach((p, i) => { const [x, z, yaw = 0, deed = 'stand'] = o.at[i]; Object.assign(p, { x, z, yaw, deed, home: { x, z, yaw, deed }, delay: 0.25 * hash(i, 4), pair: 0, o: { ...p.o, target: o.target } }); });
  const set = v => { P.forEach((p, i) => { const g = v.go?.(i, p.home) || {}, w = v.walks?.[i]; Object.assign(p, p.home, { y: 0, hidden: g.hidden ? 1 : 0 }); for (const k of ['x', 'z', 'y', 'yaw', 'deed']) if (g[k] !== undefined) p[k] = g[k]; p.o.target = g.look || v.look || o.target; if (g.look && !g.deed) p.deed = 'look_at';
      if (w) { const L = Math.hypot(w[1][0] - w[0][0], w[1][1] - w[0][1]); p.path = [w[0], w[1]]; p.moves = [{ t0: w[2], t1: w[3], d0: 0, d1: L }]; p.steps = stepsOf(p.moves, (L / (w[3] - w[2]) > 2 ? 0.95 : 0.5) * p.R.D.k, i % 2); p.hideOut = 0; p.hy = 0; } else p.path = null;
      p.P = poseAt(p, v.still ?? v.t); if (g.lean) p.P.lean = (p.P.lean || 0) + g.lean; if (g.roll) p.P.roll = (p.P.roll || 0) + g.roll; if (g.sing !== undefined) { p.P.mouth = g.sing; p.P.hp = -0.22 * g.sing; p.P.blink = Math.max(p.P.blink || 0, g.sing > 0.6 ? 0.8 : 0); } if (g.arms) { p.P.aL = { sw: g.arms, out: 0.5, el: 0.3 }; p.P.aR = { sw: g.arms, out: 0.5, el: 0.3 }; }
      c.joints[i] = poseBones(c.skin.mats[i], p.R, p.P); }); c.people.slice(n).forEach((p, k) => c.skin.mats[n + k].fill(0)); c.skin.commit(); };
  set({ t: 0 }); return { root: c.root, set, n: P.length }; }
// dogs and cats: the list of animals.js; set(t)
export const pets = (list, seed = 1) => { const a = animals(list, { seed }); return { root: a.root, set: t => a.at(t) }; };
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
