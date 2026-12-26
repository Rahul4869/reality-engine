// PLACE park: a path along x with three benches in a row at its back edge, each far enough from the next that two strangers sit alone;
// grass, two trees, a bin, a hedge, houses far behind (a flat picture). By day. The contract is place_kitchen.js's head; two of the six
// spots are seats: the spot is the free ground in front of a bench, spot.seat = [x, y, z] is where that person sits on it.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, floorSheet, flat, stain, lights, bench, tree, bin, lampPost } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root }, add = x => { root.add(x); return x; };
  const grass = drawTex(256, 256, (g, w, h) => { g.fillStyle = '#7c965e'; g.fillRect(0, 0, w, h); for (let i = 0; i < 300; i++) { g.fillStyle = i % 3 ? 'rgba(60,90,40,0.22)' : 'rgba(170,190,110,0.2)'; g.fillRect((i * 97.3) % w, (i * 57.1) % h, 2, 5 + i % 4); } }, { repeat: 1 });
  add(floorSheet(100, 60, grass, 0, -8, [50, 30]));
  const gravel = drawTex(256, 128, (g, w, h) => { g.fillStyle = '#b4a690'; g.fillRect(0, 0, w, h); for (let i = 0; i < 260; i++) { g.fillStyle = i % 2 ? 'rgba(90,80,60,0.18)' : 'rgba(255,250,230,0.18)'; g.fillRect((i * 83.1) % w, (i * 41.7) % h, 3, 2); } }, { repeat: 1 });
  const path = floorSheet(60, 2.2, gravel, 0, 2.0, [20, 1]); path.position.y = 0.006; add(path); const E = new Kit({ line: 0.6, cast: false }); E.box(60, 0.05, 0.08, '#8e8676', 0, 0.025, 0.9, { solid: false }).box(60, 0.05, 0.08, '#8e8676', 0, 0.025, 3.1, { solid: false }); E.build(root);
  // far: a line of houses behind trees, and the sky
  const far = drawTex(1024, 256, (g, w, h) => { g.clearRect(0, 0, w, h); const cols = ['#a49282', '#8e9c98', '#b09e84', '#948aa0', '#a8907e', '#98a08a']; for (let i = 0; i < 16; i++) { const x = i * w / 16, top = 60 + (i * 41) % 70; g.fillStyle = cols[i % 6]; g.fillRect(x, top, w / 16 + 1, h); g.fillStyle = '#5c5a5a'; g.fillRect(x - 2, top - 8, w / 16 + 5, 10); g.fillStyle = '#4e5662'; for (let yy = top + 16; yy < h - 70; yy += 30) for (let xx = x + 9; xx < x + w / 16 - 12; xx += 20) g.fillRect(xx, yy, 9, 14); }
    g.fillStyle = '#5d7848'; for (let i = 0; i < 40; i++) { g.beginPath(); g.arc((i * 61.3) % w, h - 40 - (i * 17) % 30, 26 + (i * 7) % 18, 0, 7); g.fill(); } g.fillRect(0, h - 44, w, 44); });
  add(flat(110, 14, far, 0, 6.2, -24, { transparent: true })); for (const x of [-34, 34]) add(flat(46, 14, far, x, 6.2, -2, { ry: x < 0 ? Math.PI / 2 : -Math.PI / 2, transparent: true })); // the far line goes round the ends too
  const Hd = new Kit({ line: 0.8 }); for (let i = 0; i < 22; i++) Hd.ball(1.4, 0.75, 0.8, i % 2 ? '#5f7d4c' : '#58744a', -31 + i * 2.9, 0.55, -5.5 - (i % 3) * 0.2, { solid: false, s: 8, s2: 6 }); Hd.build(root);
  // three benches, two trees, a bin, a lamp post; a paper left on the middle bench, a worn patch where people cut across
  K.benches = [-4.6, 0, 4.6].map((x, i) => { const b = bench({ w: 1.6 }); b.root.position.set(x, 0, 0.55); add(b.root); return b; });
  const pp = new Kit({ line: 0.5 }); pp.box(0.3, 0.012, 0.4, '#e6e0d0', 0.3, 0.465, 0.5, { ry: 0.35, solid: false }).box(0.28, 0.01, 0.38, '#d8d2c2', 0.32, 0.475, 0.52, { ry: 0.5, solid: false }); pp.build(root);
  for (const [x, z, h] of [[-3.1, -1.4, 4.6], [6.9, -0.9, 4.0]]) { const t = tree({ h, col: '#5e7c4a' }); t.root.position.set(x, 0, z); add(t.root); }
  const b = bin({ col: '#4e5c50', post: true }); b.root.position.set(2.3, 0, 0.45); add(b.root); const lit = new Kit({ line: 0.6 }); lit.box(0.12, 0.08, 0.1, '#c9b48a', 2.75, 0.04, 0.6, { ry: 0.6, solid: false }).box(0.07, 0.02, 0.07, '#e6e0d0', 2.6, 0.01, 0.9, { solid: false }); lit.build(root);
  const lp = lampPost({ h: 3.6, col: '#3a3e44' }); lp.root.position.set(-7.4, 0, 0.4); add(lp.root); K.lamp = lp;
  add(stain(1.6, 0.9, '#8a7a56', 2.8, 0.008, 4.0, { rx: -Math.PI / 2, rz: 0.4 }));
  K.spots = { bench_left: { x: -4.6, z: 1.15, yaw: 0, what: 'bench_left', seat: [-4.6, 0.46, 0.55] }, bench_right: { x: 4.6, z: 1.15, yaw: 0, what: 'bench_right', seat: [4.6, 0.46, 0.55] },
    path_a: { x: -2.2, z: 2.1, yaw: 0.6, what: '' }, path_b: { x: 0.3, z: 2.3, yaw: 0, what: '' }, path_c: { x: 2.6, z: 2.2, yaw: -0.6, what: '' }, grass: { x: -0.9, z: 4.1, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.0, 1.7, 8.6], look: [0.0, 1.35, 0], fov: 48 }, left: { p: [-8.8, 1.7, 4.2], look: [2.6, 1.05, 1.0], fov: 46 }, right: { p: [9.0, 1.7, 4.3], look: [-2.6, 1.05, 1.0], fov: 46 } };
  K.see = () => {};
  K.light = n => { lp.set(n); return lights(n, { back: { day: '#9fc0d6', evening: '#6a6280', night: '#141a30' }, key: { day: [-0.45, 0.75, 0.5], evening: [0.8, 0.35, 0.5], night: [0.3, 0.85, 0.4] } }); };
  K.things = {}; // nothing here opens
  K.put = { bench: [0.0, 0.47, 0.5], bin: [2.3, 0.79, 0.45] }; K.walls = { lamp: { x: -7.4, y: 1.6, z: 0.47, yaw: 0 }, tree: { x: -3.1, y: 1.4, z: -1.22, yaw: 0 } };
  K.reset = () => {}; K.update = t => {};
  return K;
}
