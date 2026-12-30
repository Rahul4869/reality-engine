// PLACE park: a path along x with three benches in a row at its back edge, each far enough from the next that two strangers sit alone;
// grass, two trees, a bin; behind the benches a calm pond that runs into a sky of the same colour, so a face stands on one flat ground. The contract is place_kitchen.js's head; two of the six
// spots are seats: the spot is the free ground in front of a bench, spot.seat = [x, y, z] is where that person sits on it.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, floorSheet, flat, stain, lights, bench, tree, bin, lampPost } from './stock.js'; import { pools, near } from './law.js'; import { cityBus } from './props.js';
// the backdrop by state: sky and pond one calm colour at the height of a head; far = the bank, sun = the low light at the upper right
const SKY = { day: ['#c8ecff', '#7cc4ea', '#5a9cc8', '#fff4cc'], evening: ['#8c70a8', '#80649e', '#5e4c84', '#f4a860'], night: ['#566cb4', '#4a5e9e', '#2a3666', '#8a9ad8'] };
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, kind: 'outside', sat: 1.45, edge: ['#25404a', '#c87a32'] }, add = x => { root.add(x); return x; };
  const grass = drawTex(256, 256, (g, w, h) => { g.fillStyle = '#4f8246'; g.fillRect(0, 0, w, h); for (let i = 0; i < 300; i++) { g.fillStyle = i % 3 ? 'rgba(60,90,40,0.22)' : 'rgba(170,190,110,0.2)'; g.fillRect((i * 97.3) % w, (i * 57.1) % h, 2, 5 + i % 4); } }, { repeat: 1 });
  add(floorSheet(100, 24, grass, 0, 10, [50, 12]));
  const gravel = drawTex(256, 128, (g, w, h) => { g.fillStyle = '#c29862'; g.fillRect(0, 0, w, h); for (let i = 0; i < 260; i++) { g.fillStyle = i % 2 ? 'rgba(90,80,60,0.18)' : 'rgba(255,250,230,0.18)'; g.fillRect((i * 83.1) % w, (i * 41.7) % h, 3, 2); } }, { repeat: 1 });
  const path = floorSheet(60, 2.2, gravel, 0, 2.0, [20, 1]); path.position.y = 0.006; add(path); const E = new Kit({ line: 0.6, cast: false }); E.box(60, 0.05, 0.08, '#8a6a48', 0, 0.025, 0.9, { solid: false }).box(60, 0.05, 0.08, '#8a6a48', 0, 0.025, 3.1, { solid: false }); E.build(root);
  // the pond from behind the benches to the sky; a far bank only as a thin line at its edge; light lies on the water in short strokes
  const water = drawTex(512, 512, () => {}), sky = drawTex(1024, 512, () => {});
  const paint = n => { const c = SKY[n]; water.redraw((g, w, h) => { g.fillStyle = c[1]; g.fillRect(0, 0, w, h); g.fillStyle = c[3]; for (let i = 0; i < 46; i++) g.fillRect((i * 137) % w, h * 0.55 + (i * 53) % (h * 0.4), 18 + i % 4 * 9, 2); });
    sky.redraw((g, w, h) => { g.fillStyle = c[0]; g.fillRect(0, 0, w, h); const q = g.createRadialGradient(w * 0.78, h * 0.42, 10, w * 0.78, h * 0.42, w * 0.17); q.addColorStop(0, c[3]); q.addColorStop(0.55, c[3] + 'aa'); q.addColorStop(1, c[3] + '00'); g.fillStyle = q; g.fillRect(0, 0, w, h * 0.75);
      g.fillStyle = c[2]; g.fillRect(0, h - 10, w, 10); for (let i = 0; i < 26; i++) { g.beginPath(); g.ellipse((i * 41.7) % w, h - 8, 16 + (i * 7) % 14, 5 + (i * 5) % 6, 0, 0, 7); g.fill(); } }); };
  paint('day'); const w_ = floorSheet(110, 22, water, 0, -13, [1, 1]); w_.material.uniforms.uFlat.value = 1; w_.position.y = -0.005; add(w_);
  const back = [w_, add(flat(110, 26, sky, 0, 13, -24, {}))], pond = add(new THREE.Group()); for (const x of [-34, 34]) back.push(add(flat(46, 26, sky, x, 13, -1, { ry: x < 0 ? Math.PI / 2 : -Math.PI / 2 })));
  const Bk = new Kit({ line: 0.8 }); Bk.box(110, 0.14, 0.22, '#25404a', 0, 0.02, -2.0, { solid: false }).box(110, 0.2, 1.6, '#d8c49c', 0, 0.34, -20, { solid: false }).box(110, 0.07, 0.1, '#25404a', 0, 0.21, -19.15, { solid: false }); for (let x = -30; x <= 30; x += 4) Bk.box(0.5, 0.3, 0.3, '#25404a', x, 0.1, -19.3, { solid: false }); // the bridge across the water, where the bus passes
  for (let i = 0; i < 30; i++) { const x = -29 + i * 2; if (Math.abs(Math.abs(x) - 6) < 3 || Math.abs(x) < 3) continue; Bk.ball(0.55, 0.24, 0.4, '#25404a', x, 0.12, -1.9, { solid: false, s: 7, s2: 5 }); } Bk.build(pond);
  // three benches, two trees, a bin, a lamp post; a paper left on the middle bench, a worn patch where people cut across
  K.benches = [-4.6, 0, 4.6].map((x, i) => { const b = bench({ w: 1.6, col: '#c87a32', iron: '#25404a' }); b.root.position.set(x, 0, 0.55); add(b.root); return b; });
  const pp = new Kit({ line: 0.5 }); pp.box(0.3, 0.012, 0.4, '#e6e0d0', 0.3, 0.465, 0.5, { ry: 0.35, solid: false }).box(0.28, 0.01, 0.38, '#d8d2c2', 0.32, 0.475, 0.52, { ry: 0.5, solid: false }); pp.build(root);
  for (const [x, z, h] of [[-7.7, -1.2, 4.6], [7.7, -0.9, 4.2]]) { const t = tree({ h, col: '#2f6a4e', trunk: '#6a4030' }); t.root.position.set(x, 0, z); add(t.root); }
  const b = bin({ col: '#2f6a4e', post: true }); b.root.position.set(2.3, 0, 0.45); add(b.root); const lit = new Kit({ line: 0.6 }); lit.box(0.12, 0.08, 0.1, '#c9b48a', 2.75, 0.04, 0.6, { ry: 0.6, solid: false }).box(0.07, 0.02, 0.07, '#e6e0d0', 2.6, 0.01, 0.9, { solid: false }); lit.build(root);
  const lp = lampPost({ h: 3.6, col: '#25404a' }); lp.root.position.set(-7.4, 0, 0.4); add(lp.root); K.lamp = lp;
  add(stain(1.6, 0.9, '#8a6a48', 2.8, 0.008, 4.0, { rx: -Math.PI / 2, rz: 0.4 }));
  // the stop beyond the grass on the left, and a bus that only passes, far off across the water
  const st = new Kit({ line: 0.8 }); st.cyl(0.035, 0.035, 2.4, '#25404a', -8.4, 1.2, 3.3, { s: 8, solid: false }).box(0.42, 0.3, 0.05, '#c87a32', -8.4, 2.45, 3.3, { solid: false }).box(0.3, 0.1, 0.06, '#f4ecd8', -8.4, 2.46, 3.3, { solid: false, line: 0 }); st.build(root);
  const far = cityBus({}); far.root.position.set(6.5, 0.44, -20); far.root.scale.setScalar(0.7); add(far.root);
  K.spots = { bench_left: { x: -4.6, z: 1.15, yaw: 0, what: 'bench_left', seat: [-4.6, 0.46, 0.55] }, bench_right: { x: 4.6, z: 1.15, yaw: 0, what: 'bench_right', seat: [4.6, 0.46, 0.55] },
    path_a: { x: -2.2, z: 2.1, yaw: 0.6, what: '' }, path_b: { x: 0.3, z: 2.3, yaw: 0, what: '' }, path_c: { x: 2.6, z: 2.2, yaw: -0.6, what: '' }, grass: { x: -0.9, z: 4.1, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.0, 1.7, 8.6], look: [0.0, 1.35, 0], fov: 48 }, left: { p: [-8.8, 1.7, 4.2], look: [2.6, 1.05, 1.0], fov: 46 }, right: { p: [9.0, 1.7, 4.3], look: [-2.6, 1.05, 1.0], fov: 46 } };
  // before the lens: the arm of a near bench, and low leaves
  near(K, 'front', { x: -0.66, top: 0.11, w: 0.34, d: 1.7 }, (k, w, h) => { k.box(w, 0.045, 0.09, '#c87a32', 0, -0.02, 0); k.box(0.05, h, 0.05, '#25404a', w * 0.42, -0.04 - h / 2, 0); for (let i = 0; i < 9; i++) k.ball(w * 0.13, 0.05 + (i % 3) * 0.015, 0.06, '#25404a', -w / 2 + i * w / 9, -0.14 - (i % 2) * 0.03, -0.05, { s: 7, s2: 5 }); });
  K.see = () => {};
  const STATES = { day: { lit: '#fffaf0', shade: '#8f9cc6', key: [-0.5, 0.72, 0.48] }, evening: { lit: '#ffead6', shade: '#a896c4', key: [0.78, 0.4, 0.48] }, night: { lit: '#dde4ff', shade: '#6468a8', key: [0.35, 0.8, 0.46] } };
  K.light = n => { const s = STATES[n] ? n : 'day', S = STATES[s]; lp.set(s); paint(s); far.root.visible = true; lights(s, {}); U.uRimOn.value = s === 'night' ? 1 : 0; U.uKeyRoom.value.set(S.lit); U.uShRoom.value.set(S.shade);
    pools([...(s === 'night' ? [{ kind: 'cone', at: [-6.9, 3.6, 0.4], to: [-5.4, 0, 1.6], deg: 32, col: '#ffe2a0', gain: 1.45 }] : []), { kind: 'ground', at: [8, 0, 0.0], dir: [-1, 0, 0.14], len: 18, w: [0.35, 0.55], col: s === 'evening' ? '#ffc078' : '#fff2c8', gain: s === 'evening' ? 1.6 : 1.25, k: s === 'night' ? 0 : 1 }]);
    return { key: S.key, back: SKY[s][0] }; };
  K.update = t => { far.root.position.x = ((23.5 - t * 1.1) % 34 + 34) % 34 - 17; };
  // the painted view all round: it takes the place of pond, sky and bridge; the lawn goes on to its foot
  const lawn = add(floorSheet(100, 30, grass, 0, -16.9, [50, 15])); lawn.visible = false; back.push(pond, far.root);
  K.skin = { gain: { day: 1.3, evening: 1.3, night: 1.5 }, hide: back, front: [{ ring: { r: 21, n: 4, eye: 1.6, sky: 0.33 }, at: [0, 7], far: 1 }], shade: { day: '#8fb09a' }, ground: () => { lawn.visible = true; }, off: () => { lawn.visible = false; back.forEach(o => { o.visible = true; }); } };
  K.things = {}; // nothing here opens
  K.put = { bench: [0.0, 0.47, 0.5], bin: [2.3, 0.79, 0.45] }; K.walls = { lamp: { x: -7.4, y: 1.6, z: 0.47, yaw: 0 }, tree: { x: -7.7, y: 1.4, z: -1.02, yaw: 0 } };
  K.reset = () => {};
  return K;
}
