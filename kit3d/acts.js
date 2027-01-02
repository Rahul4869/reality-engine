// ACTS: the deeds of this scene, each once: the fall, the waking, the look, the call, the hands on the bandage, the shot.
import * as THREE from 'three';
import { run, fall, body, place, play, K, seg, eul, breathe, mix, E, lerp } from './motion.js';
import { clamp, sst } from './sdf.js';
const PI = Math.PI;
export const RUN = { v: 5.4, T: 0.68 };
// he runs along +x, the shot comes from +z and throws him away from it (-z). t counts from the hit
export function FALL(fig, hitAt, r = {}) { const dt = 1 / 120, o = { ...RUN, ...r }, p0 = run(hitAt - dt, o), p1 = run(hitAt, o);
  const PUSH = { hd: [0.5, 0.1, -0.6], nk: [0.6, 0.3, -1.7], sL: [0.5, 0.4, -1.7], sR: [1.3, 0.5, -3.3], hL: [0, 0, -0.5], hR: [0.2, 0.1, -0.9], eR: [1.8, 1.2, -3.0], wR: [2.2, 2.4, -2.6], eL: [-0.4, 0.8, -1.2], wL: [-1.0, 1.4, -0.6] };
  return fall(p0, p1, fig, dt, { len: 3, push: n => PUSH[n] || [0, 0, 0], still: 1.75, air: 0.2, mu: (t, n) => /^a/.test(n) ? (t < 0.25 ? 0.55 : 0.22) : /^[ewh]/.test(n) ? 0.20 : 0.24,
    tone: t => t < 0.22 ? [['hd', [0, 0.14, -0.13], 16], ['wL', [0.38, 0.05, 0.05], 9], ['wR', [-0.34, 0.20, -0.20], 9], ['kL', [0.05, -0.40, 0.16], 10], ['kR', [-0.05, -0.42, 0.10], 10], ['aL', [0.05, -0.70, -0.15], 8], ['aR', [-0.05, -0.66, -0.22], 8]] : t < 0.75 ? [['hd', [0, 0.19, 0.05], 12 * (0.75 - t) / 0.5], ['wL', [0.16, -0.18, 0.40], 11 * (0.75 - t) / 0.5], ['wR', [-0.16, -0.20, 0.36], 7 * (0.75 - t) / 0.5], ['kL', [0.05, -0.28, 0.34], 6], ['kR', [-0.06, -0.38, 0.20], 6]] : t < 1.3 ? [['hd', [0, 0.20, 0.0], 3], ['kL', [0.05, -0.30, 0.30], 2.5]] : null }); }
