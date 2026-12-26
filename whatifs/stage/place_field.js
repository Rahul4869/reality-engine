// PLACE field: wet grass, a wire fence along z = 0, beyond it a long lit runway, a puddle that mirrors nothing (a flat light shape),
// a dark line of trees and the sky far off. Main light: night. The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, floorSheet, flat, stain, lights, fence } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root }, add = x => { root.add(x); return x; };
  const grass = drawTex(256, 256, () => {}); const drawGrass = n => grass.redraw((g, w, h) => { g.fillStyle = n === 'day' ? '#647c4a' : n === 'evening' ? '#4e5c40' : '#2c4a32'; g.fillRect(0, 0, w, h); for (let i = 0; i < 320; i++) { g.fillStyle = i % 3 ? 'rgba(20,30,20,0.3)' : 'rgba(190,210,200,0.16)'; g.fillRect((i * 97.3) % w, (i * 57.1) % h, 2, 5 + i % 4); } }); grass.wrapS = grass.wrapT = THREE.RepeatWrapping;
  add(floorSheet(120, 60, grass, 0, -14, [60, 30]));
  const run = drawTex(512, 64, (g, w, h) => { g.fillStyle = '#3c4046'; g.fillRect(0, 0, w, h); g.fillStyle = '#c9c4b0'; for (let i = 0; i < 16; i++) g.fillRect(i * 32 + 4, h / 2 - 1, 16, 2); g.fillRect(0, 4, w, 2); g.fillRect(0, h - 6, w, 2); }, { repeat: 1 });
  const rw = floorSheet(240, 30, run, 0, -26, [12, 1]); rw.position.y = 0.01; add(rw); const L = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); for (let i = 0; i < 48; i++) { const x = -120 + i * 5; L.box(0.4, 0.2, 0.4, '#f6e4a4', x, 0.15, -11.2); L.box(0.4, 0.2, 0.4, '#f6e4a4', x, 0.15, -40.8); L.box(0.3, 0.05, 0.3, '#e8f0f4', x + 2.5, 0.05, -26); }
  for (let i = 0; i < 9; i++) L.box(0.45, 0.2, 0.45, '#e06050', -40 - (i % 3) * 0.9, 0.15, -12.5 - Math.floor(i / 3) * 1.2); K.lights = L.build(root); // a short red row where it ends
  // fence: posts, three wires, one post leaning, a gate that hangs open a little
  const f = fence({ l: 70, h: 1.6, col: '#6a6e70', wire: true }); f.root.position.set(0, 0, 0); add(f.root); const P = new Kit({ line: 0.8 }); P.box(0.08, 1.7, 0.08, '#6a6e70', 4.3, 0.8, 0.1, { rz: 0.12 }); { const gm = new THREE.Matrix4().makeRotationY(0.25).setPosition(5.4, 0, 0.2); for (const [w, h, x, y] of [[1.8, 0.05, 0.9, 1.35], [1.8, 0.05, 0.9, 0.1], [0.05, 1.3, 0.0, 0.72], [0.05, 1.3, 1.8, 0.72], [1.8, 0.04, 0.9, 0.72]]) P.box(w, h, 0.04, '#7a7e80', x, y, 0, { m: gm, solid: false, line: 0.6 }); } P.build(root);
  // far: a line of trees, the sky
  const far = drawTex(1024, 128, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = '#141a1c'; for (let i = 0; i < 70; i++) { g.beginPath(); g.arc((i * 61.3) % w, h - 20 - (i * 17) % 34, 16 + (i * 7) % 16, 0, 7); g.fill(); } g.fillRect(0, h - 24, w, 24); });
  add(flat(380, 24, far, 0, 6, -90, { transparent: true })); for (const x of [-150, 150]) add(flat(200, 24, far, x, 6, 0, { ry: x < 0 ? Math.PI / 2 : -Math.PI / 2, transparent: true }));
  const sky = drawTex(512, 256, () => {}); const drawSky = n => sky.redraw((g, w, h) => { g.clearRect(0, 0, w, h); /* only the stars: the sky itself is the background colour, so no edge shows from any side */ if (n === 'night') { g.fillStyle = '#d8dcd0'; for (let i = 0; i < 90; i++) { const a = Math.sin(i * 12.9898) * 43758.5453, b = Math.sin(i * 78.233) * 12345.678; g.fillRect((a - Math.floor(a)) * w, (b - Math.floor(b)) * h * 0.6, 1.5, 1.5); } } });
  add(flat(900, 180, sky, 0, 60, -185, { transparent: true, glow: 1 })); K.sky = sky;
  // the puddle: a flat pale shape that mirrors nothing; a few tufts; a plastic bag caught on the fence
  K.puddle = add(stain(2.6, 1.2, '#b8c6d0', 0.8, 0.012, 4.4, { rx: -Math.PI / 2, rz: 0.2 })); add(stain(1.0, 0.5, '#b8c6d0', -3.4, 0.012, 6.2, { rx: -Math.PI / 2 }));
  const T = new Kit({ line: 0.6 }); for (let i = 0; i < 9; i++) T.ball(0.18, 0.12, 0.18, '#3e5236', -6 + i * 1.7, 0.06, 1.1 + (i * 37) % 7 * 0.7, { solid: false, s: 6, s2: 4 }); T.box(0.3, 0.22, 0.02, '#d8d4c8', -2.2, 0.95, 0.04, { rz: 0.4, solid: false, line: 0.4 }); T.build(root);
  K.spots = { fence_l: { x: -2.6, z: 1.3, yaw: Math.PI, what: 'fence' }, fence_m: { x: 0.0, z: 1.25, yaw: Math.PI, what: 'fence' }, fence_r: { x: 2.6, z: 1.35, yaw: Math.PI + 0.2, what: 'fence' },
    grass_a: { x: -1.4, z: 3.2, yaw: 0.4, what: '' }, puddle: { x: 2.3, z: 3.6, yaw: -0.5, what: 'puddle' }, back: { x: -0.4, z: 5.6, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.0, 1.7, 10.8], look: [0.0, 1.3, 0], fov: 46 }, left: { p: [-7.2, 1.7, 9.0], look: [1.5, 1.1, 1.2], fov: 48 }, right: { p: [7.2, 1.7, 9.0], look: [-1.5, 1.1, 1.2], fov: 48 } };
  K.see = () => {};
  K.light = n => { drawSky(n); drawGrass(n); K.lights.visible = n !== 'day'; const l = lights(n, { back: { day: '#9fb8cc', evening: '#4a4462', night: '#16224a' }, key: { day: [-0.4, 0.75, 0.5], evening: [-0.7, 0.4, -0.4], night: [0.35, 0.8, 0.45] } }); if (n === 'night') { U.uKeyRoom.value.set('#a8b8e0'); U.uShRoom.value.set('#46548a'); } return l; };
  K.things = {}; K.put = {}; K.walls = { post: { x: -1.0, y: 1.0, z: 0.05, yaw: 0 }, gate: { x: 6.3, y: 0.75, z: 0.43, yaw: 0.25 } };
  K.reset = () => {}; K.update = t => {};
  return K;
}
