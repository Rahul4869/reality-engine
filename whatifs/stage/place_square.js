// PLACE square: a round fountain with moving water in the middle, a lamp post, house fronts round three sides; dry or in rain
// (o.weather / ?weather=). The contract is place_kitchen.js's head; the back row of houses stands at z = 0.
import * as THREE from 'three'; import { U, mat } from './ink.js'; import { drawTex } from './shapes.js'; import { weather } from './place_kitchen.js';
import { Kit, group, dark, houseFront, lampPost, bench, bin, tiles, floorSheet, flat, stain, lights } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, kind: 'outside', sat: 1.55, tint: true }, wet = weather(o) !== 'dry', add = x => { root.add(x); return x; }, F = [0, 0, 5.2];
  const cob = drawTex(256, 256, (g, w, h) => { g.fillStyle = '#b08458'; g.fillRect(0, 0, w, h); for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) { g.fillStyle = (r * 3 + c * 5) % 4 ? '#c09464' : '#a07850'; const x = c * 32 + (r % 2) * 16, y = r * 32; g.beginPath(); g.ellipse(x + 16, y + 16, 14, 13, 0, 0, 7); g.fill(); } }, { repeat: 1 });
  K.floor = add(floorSheet(30, 20, cob, 0, 8, [30 / 1.2, 20 / 1.2])); if (wet) K.floor.userData.mirror = 0.26;
  const H = [['#9c667b', '#cc8e78', -6], ['#a0684a', '#cc8e78', 0], ['#9c667b', '#cc8e78', 6]], S2 = [['#a0684a', '#cc8e78'], ['#9c667b', '#cc8e78']];
  K.houses = H.map(([col, trim, x], i) => { const h = houseFront({ w: 6, floors: 3, col, trim, glass: '#35688c', doorCol: '#9a5a48', n: 3, balcony: i === 1 ? 1 : -1, real: [], seed: i + 2, door: true }); h.root.position.set(x, 0, 0); return add(h.root) && h; });
  for (const s of [-1, 1]) S2.forEach(([col, trim], i) => { const h = houseFront({ w: 6, floors: 3, col: s > 0 ? col : dark(col, 0.97), trim, glass: '#35688c', doorCol: '#9a5a48', n: 3, balcony: -1, real: [], seed: i + (s > 0 ? 5 : 7), door: i === 0 }); h.root.position.set(s * 9.2, 0, 3.2 + i * 6); h.root.rotation.y = -s * Math.PI / 2; add(h.root); K.houses.push(h); h.root.traverse(o => { if (o.isMesh && o.material.side !== THREE.BackSide && o.material.uniforms?.uFlat) { o.material.uniforms.uFlat.value = 1; o.castShadow = false; } }); });
  // the fountain: basin, column, bowl; water: a falling curtain that turns, drops on their arcs, a surface that turns slowly
  const FK = new Kit({ line: 0.9 }); FK.lathe([[1.45, 0], [1.7, 0], [1.72, 0.48], [1.62, 0.5], [1.56, 0.12], [0, 0.12]], '#d0a878', F[0], 0, F[2], { s: 28, sh: '#a07850' }); FK.cyl(0.16, 0.22, 1.2, '#c89c70', F[0], 0.6, F[2], { s: 12 }); FK.lathe([[0, 1.15], [0.62, 1.2], [0.66, 1.32], [0.6, 1.33], [0, 1.27]], '#d0a878', F[0], 0, F[2], { s: 22, sh: '#a07850' }); FK.cyl(0.07, 0.09, 0.4, '#c09468', F[0], 1.5, F[2], { s: 10, solid: false }); FK.build(root);
  const wt = drawTex(128, 128, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = 'rgba(200,225,235,0.42)'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(255,255,255,0.6)'; g.lineWidth = 2; for (let i = 0; i < 14; i++) { g.beginPath(); g.moveTo((i * 37) % w, 0); g.lineTo((i * 37) % w + 4, h); g.stroke(); } }, { repeat: 1 });
  const wm = mat('#ffffff', { map: wt, transparent: true, flat: 1, glow: 0.35, side: THREE.DoubleSide, tile: new THREE.Vector2(6, 1) }); wm.depthWrite = false;
  K.curtain = new THREE.Mesh(new THREE.LatheGeometry([[0.64, 1.3], [0.72, 1.0], [0.82, 0.6], [0.88, 0.16]].map(p => new THREE.Vector2(...p)), 20), wm); K.curtain.position.set(F[0], 0, F[2]); K.curtain.renderOrder = 2; K.curtain.userData.nosolid = true; add(K.curtain);
  const jet = new THREE.Mesh(new THREE.LatheGeometry([[0.0, 1.7], [0.06, 1.9], [0.04, 2.1], [0.0, 2.2]].map(p => new THREE.Vector2(...p)), 12), wm); jet.position.set(F[0], 0, F[2]); jet.renderOrder = 2; jet.userData.nosolid = true; add(jet); K.jet = jet;
  const surf = drawTex(128, 128, (g, w, h) => { g.fillStyle = '#3d8ab0'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(220,235,240,0.5)'; g.lineWidth = 2; for (let i = 1; i < 6; i++) { g.beginPath(); g.arc(64, 64, i * 11, 0, 7); g.stroke(); } });
  K.water = add(new THREE.Mesh(new THREE.CircleGeometry(1.56, 28), mat('#ffffff', { map: surf }))); K.water.rotation.x = -Math.PI / 2; K.water.position.set(F[0], 0.4, F[2]); K.water.userData.nosolid = true;
  const DK = new Kit({ fig: 0, line: 0, cast: false, nosolid: true, glow: 0.5 }); DK.ball(0.025, 0.04, 0.025, '#d8ecf2', 0, 0, 0, { s: 6, s2: 4 }); const drop = DK.build(); K.drops = Array.from({ length: 14 }, () => add(drop.clone()));
  // lamp post, two benches, a bin; a forgotten scarf on a bench; pigeon marks on the basin
  const lp = lampPost({ h: 3.8 }); lp.root.position.set(3.6, 0, 8.6); add(lp.root); K.lamp = lp;
  for (const [x, z, r] of [[-6.4, 6.0, Math.PI / 2], [6.4, 6.4, -Math.PI / 2]]) { const b = bench({ w: 1.6 }); b.root.position.set(x, 0, z); b.root.rotation.y = r; add(b.root); }
  const bn = bin({ post: true }); bn.root.position.set(-3.8, 0, 9.0); add(bn.root); const sc = new Kit({ line: 0.6 }); sc.box(0.5, 0.02, 0.12, '#8a5a5a', -6.35, 0.47, 6.2, { ry: 1.3, solid: false }); sc.build(root);
  add(stain(0.4, 0.25, '#e8e4d8', 1.2, 0.49, 6.1, { rx: -Math.PI / 2 }));
  // rain: like the street's, and puddles
  const rt = drawTex(256, 512, (g, w, h) => { g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(225,232,240,0.55)'; g.lineWidth = 1.5; for (let i = 0; i < 90; i++) { const x = (i * 83.7) % w, y = (i * 151.3) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 3, y + 26); g.stroke(); } }, { repeat: 1 });
  K.rain = [2.0, 8.0, 12.6].map((z, i) => { const m = flat(36, 18, rt, 0, 9, z, { transparent: true, glow: 0.6, order: 3 }); m.material.uniforms.uTile.value.set(10 + i * 3, 3); return add(m); });
  K.puddles = new THREE.Group(); for (const [x, z, a, b] of [[-3.2, 7.8, 1.8, 0.8], [2.6, 3.0, 1.2, 0.6], [4.8, 9.6, 2.2, 0.9]]) { const m = stain(a, b, '#c9d2da', x, 0.012, z, { rx: -Math.PI / 2 }); m.userData.mirror = 0.38; K.puddles.add(m); } add(K.puddles);
  K.spots = { front: { x: 1.0, z: 7.8, yaw: Math.PI, what: 'fountain' }, front_left: { x: -2.5, z: 6.7, yaw: 2.2, what: 'fountain' }, front_right: { x: 2.5, z: 6.8, yaw: -2.2, what: 'fountain' },
    back_left: { x: -2.6, z: 3.3, yaw: 0.9, what: 'fountain' }, back_right: { x: 2.6, z: 3.2, yaw: -0.9, what: 'fountain' }, lamp: { x: 4.6, z: 8.2, yaw: -1.6, what: 'lamp post' } };
  K.views = { front: { p: [0.0, 1.75, 14.4], look: [0.0, 1.5, 3.0], fov: 46 }, left: { p: [-7.2, 1.75, 13.0], look: [1.6, 1.3, 4.0], fov: 48 }, right: { p: [7.2, 1.75, 13.2], look: [-1.6, 1.3, 4.0], fov: 48 } };
  K.see = () => {};
  K.light = n => { lp.set(n); K.houses.forEach(h => h.set(n, wet)); K.puddles.visible = wet; K.rain.forEach(m => m.visible = wet); K.floor.material.uniforms.uColor.value.set(wet ? '#a4aab0' : '#ffffff'); const L = lights(wet && n === 'day' ? 'evening' : n, { lamp: [4.1, 3.4, 8.6, 2.8], back: { day: wet ? '#5a748c' : '#4a82c0', evening: wet ? '#565c7a' : '#6a5a9c', night: '#46609c' } }); if (wet && n === 'day') { U.uKeyRoom.value.set('#d9dde2'); U.uLampOn.value = 0; } return L; };
  K.things = {}; K.put = { basin: [1.6, 0.5, 5.2], bench: [-6.4, 0.47, 6.0] }; K.walls = { house: { x: -2.0, y: 1.6, z: 0.012, yaw: 0 }, lamp: { x: 3.6, y: 1.6, z: 8.67, yaw: 0 } };
  K.reset = () => {};
  K.update = t => { K.curtain.rotation.y = t * 0.9; K.jet.rotation.y = -t * 1.3; K.water.rotation.z = t * 0.15; K.rain.forEach((m, i) => { m.position.y = 9 - ((t * (5 + 1.5 * i)) % 6); });
    K.drops.forEach((d, i) => { const a = i / 14 * Math.PI * 2, k = ((t * 0.9 + i * 0.37) % 1), r = 0.08 + 0.6 * k; d.position.set(F[0] + Math.cos(a) * r, 2.15 + 0.9 * k - 2.0 * k * k, F[2] + Math.sin(a) * r); }); }; // each drop on its arc, a time apart
  return K;
}
