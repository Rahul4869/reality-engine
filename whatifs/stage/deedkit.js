// DEEDKIT: what every hand-made deed (own_*.js) starts with: a person set down facing us with free, empty hands; a hand put somewhere; parts of a list put out of sight.
import { unseen, kit } from './daykit.js'; export { unseen };
export const OPEN = { curl: [0.12, 0.06, 0.06, 0.06, 0.1], spread: 0.26 }, FIST = { curl: [0.9, 1.35, 1.4, 1.4, 1.4], spread: 0.02 }, FINGER = { curl: [0.9, 0.03, 1.35, 1.4, 1.4], spread: 0.02 }, HOLD = { curl: [0.45, 0.6, 0.65, 0.7, 0.75], spread: 0.05 };
export const PALM = [0, 0, 1], BACK = [0, 0, -1], UP = [0, 0.95, 0.2], DOWN = [0, -0.95, 0.2];
export const body = (c, n, o = {}) => { const B = c.base[n], P = { ...c.carry(B, { x: o.x ?? B.x, z: o.z ?? B.z, yaw: o.yaw ?? 0.05 }), gaze: false, still: 1, empty: 1, ...o }; for (const h of ['hL', 'hR', 'aL', 'aR', ...(o.stand ? ['sit'] : [])]) delete P[h]; if (o.stand) P.y = 0; delete P.stand; return P; };
export const hand = (P, s, p, dir = [s === 'L' ? -0.4 : 0.4, 0.9, 0.1], nor = BACK, g = HOLD) => { P['h' + s] = [{ w: 1, p, dir, nor }]; P['g' + s] = g; };
export const gone = (th, names) => { for (const m of names) th[m] = { show: false }; return th; };
export const many = (name, n, f) => Object.fromEntries(Array.from({ length: n }, (_, i) => [name + i, kit(k => f(k, i))]));
export const ding = (k, t, w = 60, d = 8) => k > t ? Math.exp(-d * (k - t)) * Math.sin(w * (k - t)) : 0;
export const done = (c, people, things, camera, o = {}) => { unseen(c, people); return { people, things, camera, ...o }; };
