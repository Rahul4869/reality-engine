// PLACE street: a row of old town houses (z = 0 is their fronts), a pavement, a kerb at z = 3, the road beyond it with room for the bus
// (it stands at its stop, right, doors to the pavement) and a line of parked cars; lamp posts, a bin. Dry or wet (o.weather / ?weather=).
// The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js'; import { weather } from './place_kitchen.js';
import { Kit, group, dark, houseFront, lampPost, bin, car, bus, CAR_COLS, tiles, floorSheet, flat, stain, cable, lights } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root }, wet = weather(o) !== 'dry', add = x => { root.add(x); return x; };
  // ground: pavement, kerb, road with its marks, a drain, puddles when wet
  add(floorSheet(44, 3.2, tiles('#ada08e', '#a39684', '#00000030', 2), 0, 1.5, [40 / 1.2, 3.2 / 1.2]));
  const road = drawTex(256, 256, (g, w, h) => { g.fillStyle = '#5c6068'; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(0,0,0,0.12)'; for (let i = 0; i < 60; i++) g.fillRect((i * 97) % w, (i * 61) % h, 3 + i % 4, 2); g.fillStyle = 'rgba(255,255,255,0.05)'; for (let i = 0; i < 40; i++) g.fillRect((i * 53) % w, (i * 131) % h, 2, 2); }, { repeat: 1 });
  K.road = add(floorSheet(40, 9, road, 0, 7.5, [10, 2.25])); const R = new Kit({ line: 0.8 }); R.box(40, 0.13, 0.22, '#b5afa4', 0, 0.065, 3.1); const M = new Kit({ line: 0, cast: false, nosolid: true });
  for (let i = 0; i < 14; i++) M.box(1.6, 0.004, 0.12, '#d8d2c0', -19 + i * 3, 0.003, 7.4); M.box(40, 0.004, 0.1, '#c9b46a', 0, 0.003, 3.45); M.box(2.4, 0.004, 0.1, '#d8d2c0', 13.8, 0.003, 5.2); R.box(0.6, 0.02, 0.35, '#3c3f44', -4.0, 0.01, 3.4, { solid: false, line: 0.5 }); R.build(root); M.build(root);
  K.puddles = new THREE.Group(); for (const [x, z, a, b] of [[-2.5, 5.0, 2.2, 0.9], [3.8, 6.4, 1.6, 0.7], [-9, 4.6, 2.6, 1.1], [1.2, 1.9, 1.1, 0.5]]) K.puddles.add(stain(a, b, '#c9d2da', x, 0.012, z, { rx: -Math.PI / 2 })); add(K.puddles);
  // houses: four fronts in quiet colours, each its own; one real window a house that opens
  const H = [['#a87c64', '#d9cdb8', '#5a4b46'], ['#7fa294', '#d6d2c4', '#4f5552'], ['#bf9c6c', '#e0d6c0', '#5e5048'], ['#8e889c', '#dad2ca', '#524a54'], ['#9fa074', '#d9d4c0', '#55524a'], ['#b07464', '#dccfbc', '#584846']];
  K.houses = H.map(([col, trim, roof], i) => { const h = houseFront({ w: 6, floors: 3, col, trim, roof, n: 3, balcony: i === 2 ? 1 : -1, real: i === 2 ? [[1, 0]] : [], seed: i, door: i !== 3 }); h.root.position.set(-15 + i * 6, 0, 0); add(h.root); return h; });
  const far = drawTex(512, 256, (g, w, h) => { g.clearRect(0, 0, w, h); ['#8d7a6c', '#7f8c86', '#9a8a72', '#86808e', '#8a7468'].forEach((c, i) => { const x = i * w / 5, top = 40 + (i * 37) % 60; g.fillStyle = c; g.fillRect(x, top, w / 5 + 1, h); g.fillStyle = '#4c5058'; for (let yy = top + 18; yy < h - 20; yy += 34) for (let xx = x + 12; xx < x + w / 5 - 14; xx += 26) g.fillRect(xx, yy, 12, 18); }); });
  K.far = [-21, 21].map(x => add(flat(15, 7.5, far, x, 3.75, 6, { ry: x < 0 ? Math.PI / 2 : -Math.PI / 2, transparent: true })));
  const S = new Kit({ line: 0.8 }); S.box(1.1, 1.6, 0.06, '#6a6e6a', -1.0, 1.15, 0.03, { solid: false }); for (let i = 0; i < 9; i++) S.box(1.05, 0.02, 0.07, '#5a5e5a', -1.0, 0.45 + i * 0.16, 0.06, { solid: false, line: 0.4 }); // a shop shutter, down
  cable(S, [-6, 7.6, 0.1], [0, 7.2, 0.1], 0.5); cable(S, [0, 7.2, 0.1], [6, 7.8, 0.1], 0.4); S.box(0.5, 0.36, 0.02, '#7a6e5e', -7.6, 2.9, 0.02, { solid: false, rz: 0.03 }); S.build(root); // a wire across, an old sign board left blank
  add(stain(1.4, 1.0, '#4a4440', 4.6, 0.75, 0.02)); // damp on a wall
  // lamp posts, bin, the cars, the bus at its stop
  K.lamps = [-7.5, -1.95, 5.0].map(x => { const l = lampPost({ h: 3.8 }); l.root.position.set(x, 0, 2.72); l.root.rotation.y = Math.PI / 2; return add(l.root) && l; });
  const b = bin({ post: true }); b.root.position.set(3.5, 0, 2.6); add(b.root); const bag = new Kit({ line: 0.7 }); bag.box(0.25, 0.3, 0.18, '#b9935e', 3.85, 0.15, 2.45, { ry: 0.4, sh: '#8e6c42' }); bag.build(root);
  [[-11.5, 0], [-6.8, 1], [9.2, 2]].forEach(([x, c], i) => { const k = car({ col: CAR_COLS[c] }); k.root.position.set(x, 0, 4.25); k.root.rotation.y = i === 1 ? Math.PI : 0; add(k.root); });
  const B = K.bus = bus({}); B.root.position.set(14.5, 0, 6.6); B.root.rotation.y = Math.PI; add(B.root);
  // rain: three flat curtains of streaks that fall with t, only when wet
  const rt = drawTex(256, 512, (g, w, h) => { g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(225,232,240,0.55)'; g.lineWidth = 1.5; for (let i = 0; i < 90; i++) { const x = (i * 83.7) % w, y = (i * 151.3) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 3, y + 26); g.stroke(); } }, { repeat: 1 });
  K.rain = [1.0, 4.1, 8.8].map((z, i) => { const m = flat(36, 18, rt, 0, 9, z - 0.5, { transparent: true, glow: 0.6, order: 2 }); m.material.uniforms.uTile.value.set(10 + i * 3, 3); m.material.uniforms.uColor.value.set('#ffffff'); m.castShadow = false; return add(m); });
  K.spots = { a: { x: -3.6, z: 1.3, yaw: 0.2, what: '' }, b: { x: -1.5, z: 1.25, yaw: 0, what: 'house door' }, c: { x: 0.9, z: 1.3, yaw: -0.2, what: '' },
    d: { x: -2.6, z: 2.35, yaw: 0.4, what: '' }, e: { x: 0.0, z: 2.3, yaw: Math.PI, what: 'kerb' }, f: { x: 2.2, z: 2.2, yaw: -0.5, what: 'bin' } };
  K.views = { front: { p: [-0.4, 1.55, 9.2], look: [-0.4, 1.6, 0], fov: 42 }, left: { p: [-5.0, 1.6, 8.2], look: [2.0, 1.4, 1.0], fov: 44 }, right: { p: [5.3, 1.6, 8.6], look: [-2.2, 1.4, 1.0], fov: 44 } };
  K.see = () => {};
  K.light = n => { K.lamps.forEach(l => l.set(n)); K.houses.forEach(h => h.set(n, wet)); K.puddles.visible = wet; K.rain.forEach(m => m.visible = wet); K.road.material.uniforms.uColor.value.set(wet ? '#a8adb3' : '#ffffff'); const L = lights(wet && n === 'day' ? 'evening' : n, { lamp: [-1.95, 3.4, 2.9, 2.6], back: { day: wet ? '#8e979e' : '#93bad6', evening: wet ? '#4c5260' : '#6a5f7a', night: '#141a2e' } });
    if (wet && n === 'day') { U.uKeyRoom.value.set('#d9dde2'); U.uLampOn.value = 0; } return L; };
  K.things = { window: { open: k => K.houses[2].open(k), at: [-2.6, 4.55, 0.1] }, bus: { open: k => B.open(k), at: [10.4, 1.2, 5.3] } };
  K.put = { bin: [3.5, 0.79, 2.6] }; K.walls = { house: { x: -6.3, y: 1.6, z: 0.012, yaw: 0 }, lamp: { x: -7.5, y: 1.6, z: 2.79, yaw: 0 }, bus: { x: 17.1, y: 0.78, z: 5.34, yaw: Math.PI } };
  K.reset = () => { K.things.window.open(0); B.open(0); }; K.update = t => { K.rain.forEach((m, i) => { m.position.y = 9 - ((t * (5 + 1.5 * i)) % 6); }); }; // the streaks repeat every 6 m: falling is a shift
  return K;
}
