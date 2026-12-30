// own=part: in the stopped street a splash hangs in the air; he puts one finger to it and every drop glides aside; he has understood something.
import { lerp, seg } from './motion.js'; import { hash } from './daykit.js'; import { throwTo } from './own_rush.js'; import { body, hand, many, done, FINGER } from './deedkit.js';
const N = 56; export const make = () => many('drop', N, (k, i) => { const s = 0.011 + 0.017 * hash(i, 1); k.ball(s, s * 1.15, s, i % 3 ? '#8fdcf8' : '#e4faff', 0, 0, 0, { line: 0.6 }); });
export function scene(c) {
  const k = c.t - c.rowAt, B = c.base.hero, x = B.x, z = B.z, th = {}, poke = throwTo(k, 0.3, 0.62), wave = seg(k, 0.95, 1.5, 'io'), a = Math.sin(wave * Math.PI), P = body(c, 'hero', { face: k < 0.85 ? 'surprised' : 'sly', card: k < 0.85 ? 'shocked' : 'sly', lean: 0.12 * poke, hr: 0.1 * wave }), F = [x - 0.1 + 0.36 * a, 1.36 + 0.1 * a, z + lerp(0.3, 0.72, poke)];
  hand(P, 'R', [F[0] - 0.02, F[1] - 0.12, F[2] - 0.06], [0.1, 0.75, 0.6], [0, -0.7, 0.7], FINGER); P.eyes = k < 1.5 ? F : [x, 1.5, z + 3];
  for (let i = 0; i < N; i++) { const X = x - 0.52 + 1.04 * hash(i, 5), Y = 1.02 + 0.74 * hash(i, 6), Z = z + 0.62 + 0.2 * hash(i, 7), dx = X - F[0], dy = Y - F[1], d = Math.hypot(dx, dy) || 0.01, r = 0.3 * Math.min(1, poke), far = Math.max(d, r + 0.25 * d * (d < r)); th['drop' + i] = { show: true, at: [F[0] + dx / d * far, F[1] + dy / d * far, Z], turn: [0, 0, 0.3 * hash(i, 8)] }; }
  return done(c, { hero: P }, th, { p: [x + 0.05, 1.46, z + 1.9 - 0.12 * k], look: [x, 1.4, z], fov: 38 }); }
