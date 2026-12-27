// own=cover_a: a cover: a big man sings against his will, one hand on his heart; at the left a small calm one holds up the note. One still picture.
import { PI, unseen, wordsign, kit } from './daykit.js';
const tone = (c, two) => kit(k => { k.ball(0.075, 0.055, 0.03, c, 0, 0, 0).rod([0.062, 0.01, 0], [0.062, 0.32, 0], 0.013, c); if (two) k.ball(0.075, 0.055, 0.03, c, 0.24, 0.03, 0).rod([0.302, 0.04, 0], [0.302, 0.35, 0], 0.013, c).rod([0.062, 0.31, 0], [0.302, 0.34, 0], 0.028, c); else k.rod([0.062, 0.32, 0], [0.16, 0.2, 0], 0.02, c); });
export const make = () => ({ note: wordsign(0.62, 0.5, '#ffdd37', '#201827'), n1: tone('#ffd23c', 1), n2: tone('#ff5a4a', 0), n3: tone('#fff2dc', 0), ...Object.fromEntries([0, 1, 2].map(i => ['drop' + i, kit(k => k.ball(0.022, 0.036, 0.02, '#8fdcff', 0, 0, 0))])) });
export function scene(c) {
  const id = c.base.hero ? 'hero' : 'you', o = Object.keys(c.base).find(n => n !== id), B = c.base[id], G = c.base[o], people = {}, x = G.x + 1, z = G.z, gx = x + 0.33;
  const A = people[o] = { ...c.carry(G, { x: gx, z, yaw: -0.12 }), gaze: false, still: 1, blink: 0, lean: -0.1, hp: -0.16, hr: 0.07, eyes: [gx - 0.5, 2.6, z + 3], face: { base: 'stunned', o: 1.05, w: 0.044, r: 0.85, biL: 0.036, biR: 0.036, boL: 0.004, boR: 0.004, apL: 1.3, apR: 1.3 } };
  for (const h of ['hL', 'hR', 'aL', 'aR', 'sit', 'hipY']) delete A[h];
  A.hR = [{ w: 1, p: [gx - 0.05, 1.17, z + 0.31], dir: [0.93, 0.35, 0.05], nor: [0, 0, -1] }]; A.hL = [{ w: 1, p: [gx + 0.6, 1.36, z + 0.42], dir: [0.75, 0.45, 0.45], nor: [0, 0.8, -0.5] }]; A.gL = { curl: [0.1, 0.1, 0.15, 0.2, 0.25], spread: 0.25 };
  const hx = x - 0.5, hz = z - 0.42, nx = x - 0.33, ny = 1.12, nz = hz + 0.46, P = people[id] = { ...c.carry(B, { x: hx, z: hz, yaw: 0.12 }), gaze: false, still: 1, blink: 0, eyes: [x, 1.5, z + 3], face: 'sly' };
  for (const h of ['hL', 'hR', 'aL', 'aR', 'sit', 'hipY']) delete P[h];
  for (const [h, g] of [['L', 1], ['R', -1]]) P['h' + h] = [{ w: 1, p: [nx + 0.24 * g, ny - 0.24, nz - 0.04], dir: [-0.2 * g, 0.95, 0.1], nor: [0, 0, 1] }];
  const th = { note: { show: true, at: [nx, ny, nz], turn: [-0.05, 0.06, 0.04], set: c.words?.[0] || '' }, n1: { show: true, at: [x - 0.32, 1.92, z + 0.1], turn: [0, 0, 0.12] }, n2: { show: true, at: [x + 0.75, 1.82, z], turn: [0, 0, -0.15] }, n3: { show: true, at: [x - 0.74, 1.8, z - 0.2], turn: [0, 0, -0.1] } }; [[-0.27, 1.74, 0.5], [0.27, 1.76, -0.5], [0.33, 1.62, -0.9]].forEach(([a, y, r], i) => { th['drop' + i] = { show: true, at: [gx + a, y, z + 0.12], turn: [0, 0, r] }; });
  void PI; unseen(c, people); return { people, things: th, camera: { p: [x - 0.02, 1.4, z + 2.55], look: [x + 0.02, 1.5, z], fov: 34 } }; }
