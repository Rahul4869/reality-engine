// small things of the first minute: two boot prints in the snow, strokes cut into the wood of a sill
import { Hard } from './sdf.js';
import { geo, hex } from './paint.js';
import { part } from './forms.js';
import * as THREE from 'three';
const G = h => { const group = new THREE.Group(); group.add(part(geo([h.done()]))); return { group, set() { return this; } }; };
export const THINGS = {
  prints: () => { const h = new Hard(), dk = hex('#6d7a92'); for (const s of [-1, 1]) { const x = s * 0.12; h.box(x, 0.004, 0.07, 0.062, 0.003, 0.105, dk, 8, { line: 1 }); h.box(x, 0.004, -0.085, 0.052, 0.003, 0.048, dk, 8, { line: 1 }); for (let i = 0; i < 4; i++) h.box(x, 0.007, 0.00 + i * 0.045, 0.05, 0.002, 0.009, hex('#aab6c8'), 8, { line: 0 }); } return G(h); },
  strokes: (a = {}) => { const h = new Hard(), wd = hex('#3a2516'), cut = hex('#f0ddb4'); h.box(0.02, -0.006, 0, 0.16, 0.006, 0.09, hex('#8a6b49'), 4); for (let i = 0; i < (a.n || 2); i++) { const x = -0.03 + i * 0.055; h.box(x, 0.0015, 0, 0.011, 0.0012, 0.062, wd, 5, { line: 0, yaw: 0.14 }); h.box(x + 0.002, 0.003, 0, 0.0055, 0.0012, 0.058, cut, 5, { line: 0, yaw: 0.14 }); } return G(h); }
};
