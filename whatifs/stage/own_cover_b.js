// own=cover_b: a cover: the red bus an arm's length behind him, she leans out of its door and reaches; he looks at us and holds up the note. One still picture, the figures of own_stop.js in their places.
import { make as stop, scene as at } from './own_stop.js'; import { unseen, wordsign } from './daykit.js';
export const make = () => ({ ...stop(), note: wordsign(0.46, 0.42, '#ffdd37', '#201827') });
export function scene(c) {
  const base = at({ ...c, t: 3.9, dur: 4 }), id = c.base.hero ? 'hero' : 'you', people = { ...base.people }, x = -2.875, z = 2.1, yaw = -2.48, n = [-3.26, 1.6, 2.16];
  const P = people[id] = { ...c.carry(c.base[id], { x, z, y: 0.126, yaw }), gaze: false, still: 1, blink: 0, face: 'sly', eyes: [-4.2, 1.5, 0.6] }; for (const h of ['hL', 'hR', 'aL', 'aR', 'sit', 'hipY']) delete P[h];
  P.hL = [{ w: 1, p: [n[0] + 0.05, n[1] - 0.23, n[2] + 0.05], dir: [-0.1, 0.99, 0.05], nor: [-0.48, 0, -0.87] }];
  const B0 = base.people.nina, N = people.nina = { ...c.carry(B0, { x: B0.x - 0.36, z: B0.z - 0.2, y: B0.y, yaw: B0.yaw }), gaze: false, still: 1, blink: 0, lean: 0.3, eyes: [-3.5, 1.5, 1.4], face: { base: 'stunned', o: 1.0, w: 0.04, r: 0.9, biL: 0.04, biR: 0.04, boL: 0.01, boR: 0.01, apL: 1.35, apR: 1.35 } }, u = [-0.8, 0.6]; N.hL = [{ w: 1, p: [N.x + 0.36 * u[0], N.y + 1.22, N.z + 0.36 * u[1]], dir: [0.7 * u[0], 0.7, 0.7 * u[1]], nor: [-0.6, 0, -0.8] }]; N.gL = { curl: [0.05, 0.08, 0.1, 0.12, 0.2], spread: 0.4 };
  const th = { ...base.things, note: { show: true, at: n, turn: [0, -2.62, -0.05], set: c.words?.[0] || '' } }; for (const k of ['terrier', 'fetch', 'china', 'page', 'earlier', 'detail']) th[k] = { ...th[k], show: false };
  unseen(c, people); return { people, things: th, camera: { p: [-4.2, 1.5, 0.6], look: [-2.66, 1.42, 2.57], fov: 40 }, key: base.key, hide: base.hide }; }
