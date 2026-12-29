import { seg, ring, lerp } from './motion.js'; import { kit, sign, unseen } from './daykit.js';
export const make = () => ({
  frame: kit(k => { k.box(0.34, 0.44, 0.03, '#c8923e', 0, 0, -0.02); k.box(0.06, 0.34, 0.02, '#8a5f2a', 0, -0.04, -0.08, { rx: 0.35 }); }),
  mum: sign(0.28, 0.37, (g, W, H) => { const o = (c, x, y, rx, ry) => { g.fillStyle = c; g.beginPath(); g.ellipse(W * x, H * y, W * rx, H * ry, 0, 0, 7); g.fill(); };
    g.fillStyle = '#f4e2bd'; g.fillRect(0, 0, W, H); o('#7a4b2e', 0.5, 0.42, 0.36, 0.30); o('#7a9ac0', 0.5, 1.02, 0.46, 0.30); o('#f0c29c', 0.5, 0.45, 0.25, 0.23); o('#7a4b2e', 0.5, 0.26, 0.27, 0.09);
    o('#2a1c14', 0.41, 0.43, 0.035, 0.025); o('#2a1c14', 0.59, 0.43, 0.035, 0.025); g.strokeStyle = '#a04838'; g.lineWidth = W * 0.03; g.beginPath(); g.arc(W * 0.5, H * 0.50, W * 0.11, 0.35, 2.8); g.stroke(); }, '#f4e2bd', '#000', { glow: 0 }) });
export function scene(c) {
  const t = c.t, go = seg(t, 0.04, 0.36, 'out'), pull = seg(t, 2.03, 2.9, 'io'), set = ring(t, 0.36), people = {};
  const at = [0.66, 1.17, 0.52], turn = [0, -0.45, 0];
  if (c.base.hero) { const P = c.carry(c.base.hero, { x: -0.04, z: 0.98, yaw: 1.15 });
    for (const n of ['hL', 'hR', 'aL', 'aR', 'sit']) delete P[n];
    const rest = [0.1, 0.92, 0.86], touch = [0.52, 1.27 + 0.012 * set - 0.05 * pull, 0.54];
    P.hL = [{ w: 1, p: rest.map((v, i) => lerp(v, touch[i], go)), dir: [0.85, 0.3, -0.4], nor: [0.2, -0.5, -0.85] }];
    P.gL = { curl: [0.5, 0.2, 0.3, 0.4, 0.5], spread: 0.08 };
    P.hR = undefined; P.aR = { sw: 0.05, out: 0.09, el: 0.34 };
    Object.assign(P, { lean: 0.06 + 0.17 * go, hp: 0.14 + 0.06 * go + 0.1 * pull, hr: 0.14 * pull, hy: 0, gaze: false, still: 0, face: t < 2.9 ? 'sad' : 'cry', eyes: [0.66, 1.2, 0.52], eyesK: 1 });
    people.hero = P; }
  unseen(c, people);
  return { people, things: { frame: { show: true, at, turn }, mum: { show: true, at: [at[0] - 0.001, at[1], at[2] + 0.001], turn }, keys: { show: true, at: [1.04, 0.975, 0.52], turn: [-1.57, 0.5, 0] } },
    camera: { p: [1.45 - 0.08 * seg(t, 0, 3.7), 1.58, 2.78 - 0.16 * seg(t, 0, 3.7)], look: [0.46, 1.33, 0.68], fov: 32 } }; }
