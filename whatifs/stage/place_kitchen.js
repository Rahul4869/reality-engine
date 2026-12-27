// PLACE kitchen: the pattern every place_NAME.js follows. place(o) returns K:
//   root     THREE.Group with everything in it. Metres; the back wall is at z = 0, the floor at y = 0, people stand at z > 0 and the front camera looks towards -z. A person with yaw 0 faces +z.
//   spots    the six spots where people stand: {x, z, yaw}, each on free floor, at least 0.6 m from the next and from any thing. what = the thing that stands there, by its name in things
//   views    front, left, right: {p, look, fov}; from each the whole room reads and nothing stands before the lens
//   see(v)   shows what this view needs and hides the wall the camera looks through; the shell calls it once a shot
//   light(n) "day", "evening", "night" (a place may know more, by name, in K.states): sets the colours in U, returns {key: [x, y, z] towards the light, back: colour behind the room}
//   things   {name: {open(k) 0 to 1, at: [x, y, z] where a hand takes hold}}: what can be opened or worked
//   put      {name: [x, y, z]}: tops where a thing can be laid down (counter, table)
//   walls    {name: {x, y, z, yaw}}: flat free places 0.5 m wide where a note can hang
//   reset()  everything back as at the start; update(t) the small life of the room, t in seconds, the same t gives the same picture
//   weather  'dry' or 'wet' (o.weather, else ?weather= of the page): rain on the window and the street. A place may have more views than the three.
import * as THREE from 'three'; import { U } from './ink.js'; import { place as room, NIGHT } from './kitchen.js'; import { Kit, group } from './stock.js'; import { paint, pools, near } from './law.js'; import { doorway, suitcase, cup, phone } from './things.js'; import { cake, passport } from './props.js';
// THE LIGHT STATES, data of the room: any film takes one by name. paint = what each role of paint looks like, key = the way to the one key light, lit / shade = the two tones' tints, pool = the hard shapes of light and shade
const LAMP = [0.95, 2.2, 0.16];
export const STATES = {
  night: { paint: NIGHT, key: [-0.55, 0.72, 0.42], lit: '#fff1dc', shade: '#d2c2de', back: '#33264e',
    pool: [{ kind: 'cone', at: [0.95, 2.35, 0.75], to: [0.55, 1.45, 0], deg: 46, col: '#fff0d4', gain: 1.03 }, { kind: 'cone', at: [0.9, 2.9, 1.7], to: [0.1, 0.0, 2.25], deg: 27, col: '#ffe2ae', gain: 1.45 },
      { kind: 'shaft', at: [1.38, 1.62, 0.5], dir: [0, 0, -1], u: [0.55, -0.83, 0], v: [0.83, 0.55, 0], half: [0.7, 0.03], col: '#f4ecff', k: 0.9 }] }, // the lamp's bracket throws one dark diagonal down the wall
  day: { paint: { wall: '#ead4fc', fr: '#f4e6c2', fr2: '#cdb890', cab: '#c44e32', cab2: '#d8603e', wood: '#d99843', floor: '#a07a9c', trim: '#f8ecd0' }, key: [-0.4, 0.72, 0.55], lit: '#fffaf0', shade: '#97a6cc', back: '#9ecbe0',
    pool: [{ kind: 'shaft', at: [-1.45, 1.75, 0.02], dir: [0.46, -0.55, 0.7], half: [0.82, 0.54], bar: 0.06, col: '#fff0c8', gain: 1.38 }, { kind: 'shaft', at: [-2.5, 2.62, 1.0], dir: [-0.35, -0.12, -1], half: [0.75, 0.3], bar: 0.07, col: '#fff0c8', gain: 1.32 }] },
  evening: { paint: { wall: '#f2d6f6', fr: '#f8e4ba', fr2: '#c9ab80', cab: '#b95a43', cab2: '#cc6a4c', wood: '#e0a15d', floor: '#86607e', trim: '#f4d8ac' }, key: [-0.8, 0.22, 0.56], lit: '#fff1e2', shade: '#b09cc4', back: '#e8a070',
    pool: [{ kind: 'shaft', at: [-1.7, 1.3, 1.7], dir: [0.8, -0.14, -0.6], u: [0.6, 0, 0.8], half: [0.55, 0.13], col: '#ffdca0', gain: 1.5 }, { kind: 'shaft', at: [-2.2, 2.62, 1.2], dir: [0.62, -0.03, -0.78], u: [0.78, 0, 0.62], half: [1.1, 0.14], col: '#ffdca0', gain: 1.42 }] },
};
STATES.packed = { ...STATES.evening, pool: [...STATES.evening.pool] }; // the same evening, half cleared, boxes about
const C = h => new THREE.Color(h);
export const weather = o => o.weather || (globalThis.location ? new URLSearchParams(globalThis.location.search).get('weather') : '') || 'dry';
export function place(o = {}) {
  const R = room(o), K = { root: R.root, room: R, pal: { ...NIGHT }, sat: 1.35, edge: ['$cab', '$wood'], states: ['day', 'evening', 'night', 'morning', 'packed'] }, wet = weather(o) !== 'dry'; K.inside = [-3.15, 3.4, 0, 3.15, 0, 4.9];      // the inside box, from its own walls (kitchen.js: side walls at x -3.2 and 3.45, 3.2 high, ending at z 4.9; the back wall at z 0); the front is open
  K.spots = {
    back_left: { x: -2.3, z: 1.0, yaw: 0, what: '' }, back: { x: -0.1, z: 1.0, yaw: 0, what: 'window' }, back_right: { x: 2.45, z: 1.55, yaw: Math.PI, what: 'fridge' },
    left: { x: -2.3, z: 2.4, yaw: 0.9, what: '' }, right: { x: 2.4, z: 2.5, yaw: -0.9, what: '' }, front: { x: 0.2, z: 2.9, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.2, 1.45, 5.6], look: [0.2, 1.15, 0], fov: 38 }, left: { p: [-2.7, 1.6, 4.3], look: [1.3, 1.05, 0.6], fov: 42 }, right: { p: [2.9, 1.6, 4.3], look: [-1.2, 1.05, 0.6], fov: 42 }, back: { p: [1.0, 1.6, 0.75], look: [-0.5, 1.15, 4.6], fov: 50 } };
  K.see = v => { R.near.visible = false; R.back.visible = v === 'back'; };      // the side walls stay: no camera goes through them
  for (const w of [R.left, R.right]) w.traverse(o => { if (o.isMesh && o.material.uniforms?.uFlat) { o.castShadow = false; if (o.material.side !== THREE.BackSide) o.material.uniforms.uFlat.value = 1; } });
  // ---- what stands in every state: the lamp on the wall, the open door on the left with short marks on the wall beside it
  const add = x => { R.root.add(x); return x; }, L = new Kit({ line: 0.9 }); L.box(0.09, 0.2, 0.05, '#6a4a52', LAMP[0], LAMP[1] - 0.04, 0.025, { solid: false }).rod([LAMP[0], LAMP[1] - 0.04, 0.03], [LAMP[0], LAMP[1] + 0.02, 0.17], 0.014, '#6a4a52', { solid: false }); L.build(R.root);
  const Sh = new Kit({ line: 0.9, cast: false }); Sh.lathe([[0.155, -0.11], [0.14, -0.105], [0.085, 0.1], [0.05, 0.11], [0, 0.11]], '#e8702e', LAMP[0], LAMP[1] + 0.03, LAMP[2], { s: 16, solid: false }); const shade = Sh.build(R.root);
  const Bu = new Kit({ line: 0, glow: 1, cast: false }); Bu.ball(0.1, 0.03, 0.1, '#ffe9ae', LAMP[0], LAMP[1] - 0.085, LAMP[2], { solid: false }); const bulb = Bu.build(R.root);
  const dw = doorway({ w: 0.86, h: 2.08, leafCol: '#c9563d' }); dw.root.position.set(-3.14, 0, 2.3); dw.root.rotation.y = Math.PI / 2; add(dw.root); dw.open(1); // past the view from the left: its leaf stands outside that picture
  const mk = new Kit({ line: 0 }); for (let i = 0; i < 9; i++) mk.box(0.012, 0.014, i % 3 ? 0.05 : 0.085, '#f7e5c9', -3.1, 0.65 + i * 0.112, 2.98, { solid: false }); mk.build(R.root);
  // ---- what a state adds: each its own group
  const extra = Object.fromEntries(['night', 'day', 'packed'].map(n => [n, add(group())]));
  const sc = suitcase({ col: '#8a3f3a' }); sc.root.position.set(-3.0, 0, 1.4); sc.root.rotation.y = Math.PI / 2; extra.day.add(sc.root);
  [[-2.45, '#2f8f5a'], [-2.28, '#316ea2']].forEach(([x, c]) => { const u = cup({ col: '#f4ecd8' }); u.root.position.set(x, 0.95, 0.45); u.root.scale.setScalar(1.25); extra.day.add(u.root); const band = new Kit({ line: 0 }); band.cyl(0.047, 0.043, 0.035, c, x, 1.0, 0.45, { s: 14, solid: false }); band.build(extra.day); });
  const bx = new Kit({ line: 1 }); for (const [x, y, ry] of [[-2.47, 1.11, 0.08], [-1.98, 1.11, -0.1]]) { bx.box(0.42, 0.3, 0.34, '#c9914e', x, y, 0.3, { ry }); bx.box(0.43, 0.06, 0.09, '#f0d9a8', x, y + 0.13, 0.3, { ry, line: 0.4, solid: false }); } bx.build(extra.packed);
  const pale = new Kit({ line: 0 }); for (const [x, y, w, h] of [[0.2, 2.55, 0.42, 0.34], [2.78, 2.62, 0.34, 0.44], [-2.9, 2.5, 0.3, 0.4]]) pale.box(w, h, 0.008, '#4a86b4', x, y, 0.006, { solid: false }); pale.box(0.34, 0.018, 0.012, '#e8d8a8', -3.12, 1.62, 3.0, { solid: false }).box(0.022, 0.92, 0.008, '#e8d8a8', -3.085, 1.1, 2.98, { solid: false }); pale.box(0.2, 0.012, 0.13, '#d9b06a', 0.55, 0.955, 0.4, { solid: false }).box(0.04, 0.008, 0.02, '#c9ccd4', 0.6, 0.967, 0.4, { solid: false }); pale.build(extra.packed);
  // ---- before the lens of the wide picture: the table's top
  const table = (k, w, h) => { k.box(w, 0.05, 0.24, '$wood', 0, -0.025, -0.07); k.box(w * 0.96, 0.09, 0.03, '$cab', 0, -0.105, 0.04); for (const x of [-0.42, 0.42]) k.box(0.06, h, 0.06, '$cab', x * w, -0.06 - h / 2, 0.0); };
  const fg = near(K, 'front', { x: -0.3, top: 0.09, w: 0.56, d: 1.5 }, table), on = Object.fromEntries(['night', 'day', 'packed'].map(n => { const g = group(); g.visible = false; fg.add(g); return [n, g]; }));
  const W = 0.56 * 2 * 1.5 * Math.tan(38 * Math.PI / 360) * 16 / 9;
  { const k = new Kit({ line: 0.7, cast: false, nosolid: true }); k.box(0.05, 0.045, 0.012, '#d9a86a', 0.42 * W, -0.16 - 0.3, 0.035, { rz: 0.2 }); k.build(on.night); } // a folded card under one leg
  { const c = cake(); c.root.position.set(-0.12 * W, 0, -0.1); on.day.add(c.root); const p = passport(); p.root.position.set(-0.12 * W + 0.13, 0.002, -0.04); p.root.rotation.y = 0.9; on.day.add(p.root); }
  { const k = new Kit({ line: 0.7, cast: false, nosolid: true }); for (const x of [-0.24, 0.2]) k.cyl(0.11, 0.1, 0.012, '#f4ecd8', x * W, 0.006, -0.1, { s: 20 }); k.cyl(0.032, 0.028, 0.1, '#bfe0ea', 0.06 * W, 0.05, -0.2, { s: 10 }); k.build(on.packed); const ph = phone(); ph.root.position.set(0.06 * W, 0.076, -0.14); ph.root.rotation.x = -0.21; on.packed.add(ph.root); }
  K.light = n => { const s = n === 'morning' ? 'day' : STATES[n] ? n : 'day', S = STATES[s]; R.view.set(s === 'packed' ? 'evening' : s, wet); paint(R.root, S.paint); Object.entries(extra).forEach(([m, g]) => { g.visible = m === s; }); Object.entries(on).forEach(([m, g]) => { g.visible = m === s; }); shade.visible = bulb.visible = s !== 'packed';
    U.uMoonOn.value = 0; U.uLampOn.value = 0; U.uRimOn.value = s === 'night' ? 1 : 0; U.uFrOn.value = 0; pools(S.pool); bulb.children[0].material.uniforms.uGlow.value = s === 'night' ? 1 : 0.25;
    U.uKeyRoom.value.copy(C(S.lit)); U.uShRoom.value.copy(C(S.shade)); U.uKeyFig.value.copy(C('#fff6e6')); U.uShFig.value.copy(C('#b3a6c4')); return { key: S.key, back: S.back }; };
  K.things = { fridge: { root: R.fridgeRoot, open: k => { R.door.rotation.y = 1.9 * k; U.uFrAng.value = 1.9 * k; U.uFrOn.value = Math.abs(R.fridgeRoot.position.x - 2.45) < 1e-6 ? k : 0; }, at: [2.06, 1.22, 0.95], move: x => { R.moveFridge(x); if (Math.abs(R.fridgeRoot.position.x - 2.45) > 1e-6) U.uFrOn.value = 0; } },
    door: { open: k => R.backDoor.open(k), at: [1.2, 1.0, 4.53] } }; // the fridge's light is drawn at its place by the wall: away from it, it stays off
  K.put = { counter: [0.9, 0.95, 0.4] }; K.walls = { fridge: { x: 2.46, y: 1.42, z: 0.894, yaw: 0 } };
  K.reset = () => { R.reset(); R.moveFridge(2.45); K.things.fridge.open(0); K.things.door.open(0); R.note.visible = false; R.plate.visible = false; }; K.update = t => R.update(t, 0); return K;
}
