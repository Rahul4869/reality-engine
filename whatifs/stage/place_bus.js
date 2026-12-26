// PLACE bus: the inside of the bus of stock.js (its nose at +x, its doors on the +z side, the aisle along z = 0). Driver's seat and wheel,
// the mirror, rows of seats with an aisle, the back row, the steps; outside the windows the town and its lamps pass with t.
// The contract is place_kitchen.js's head; here the people stand in the aisle and by the doors, and the views look along the bus.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, bus, BUS, flat, lights, cable, stain } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root }, add = x => { root.add(x); return x; }, B = bus({ inside: true, seat: '#3f6488', inner: '#d6c29a', col: '#9cb498' }); add(B.root); const { L, W, H, floor } = BUS;
  const sm = new Kit({ line: 0.7 }); sm.box(0.3, 0.003, 0.2, '#e8e2d4', -1.5, floor + 0.025, 0.12, { ry: 0.5, line: 0.4, solid: false }); sm.box(0.22, 0.14, 0.12, '#b9935e', -3.2, floor + 0.62, -0.73, { sh: '#8e6c42' }); cable(sm, [5.35, H - 0.34, 0.2], [5.38, H - 0.15, 0.9], 0.08); sm.build(root); // a ticket on the floor, a bag left on a seat, a loose wire by the mirror
  add(stain(0.5, 0.3, '#8a8478', 0.9, floor + 0.024, -0.05, { rx: -Math.PI / 2 }));
  // outside: a far town and a near row of lamps, two flat strips each side that slide past with t
  const town = drawTex(1024, 256, () => {}), lampT = drawTex(512, 64, (g, w, h) => { g.clearRect(0, 0, w, h); for (let i = 0; i < 4; i++) { const x = 64 + i * 128, q = g.createRadialGradient(x, 32, 2, x, 32, 30); q.addColorStop(0, 'rgba(255,236,180,1)'); q.addColorStop(0.35, 'rgba(255,214,140,0.55)'); q.addColorStop(1, 'rgba(255,214,140,0)'); g.fillStyle = q; g.fillRect(x - 32, 0, 64, 64); } }, { repeat: 1 });
  const drawTown = n => town.redraw((g, w, h) => { const sky = { day: ['#a2bcce', '#cfd8d4'], evening: ['#5a5878', '#d39a7a'], night: ['#10162c', '#222c48'] }[n], q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, sky[0]); q.addColorStop(1, sky[1]); g.fillStyle = q; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 24; i++) { const x = i * w / 24, top = h * (0.35 + ((i * 37) % 9) * 0.04); g.fillStyle = n === 'day' ? ['#8e8478', '#7d8a86', '#988a78'][i % 3] : n === 'evening' ? '#4a4658' : '#161a2c'; g.fillRect(x, top, w / 24 + 1, h); if (n !== 'day') { g.fillStyle = '#e2b866'; for (let k = 0; k < 6; k++) if ((i * 5 + k * 3) % 4 === 0) g.fillRect(x + 6 + (k % 3) * 12, top + 12 + Math.floor(k / 3) * 22, 6, 9); } } });
  K.strips = []; for (const s of [-1, 1]) { const tn = add(flat(90, 8, town, 0, 2.6, s * 9, { ry: s > 0 ? Math.PI : 0 })); tn.material.uniforms.uTile.value.set(4, 1); const lp = add(flat(90, 1.6, lampT, 0, 3.2, s * 3.2, { ry: s > 0 ? Math.PI : 0, transparent: true, glow: 1, order: 2 })); lp.material.uniforms.uTile.value.set(16, 1); K.strips.push({ tn, lp }); }
  town.wrapS = THREE.RepeatWrapping; drawTown('day');
  K.spots = { front: { x: 2.75, z: 0.0, yaw: Math.PI / 2, what: 'seats' }, aisle1: { x: 1.6, z: 0.0, yaw: -Math.PI / 2, what: 'seats' }, mid_door: { x: 0.25, z: 0.62, yaw: Math.PI, what: 'middle door' },
    aisle2: { x: -0.9, z: 0.0, yaw: -Math.PI / 2, what: 'seats' }, aisle3: { x: -1.95, z: 0.0, yaw: Math.PI / 2, what: 'seats' }, back: { x: -3.0, z: 0.0, yaw: Math.PI / 2, what: 'back row' } };
  K.views = { front: { p: [4.85, 1.95, 0.15], look: [-5, 1.25, 0], fov: 58 }, left: { p: [-5.0, 2.08, -0.3], look: [4.5, 1.15, 0.45], fov: 56 }, right: { p: [4.3, 1.7, 0.75], look: [-4, 1.2, -0.55], fov: 56 } };
  K.see = () => {};
  K.light = n => { drawTown(n); K.strips.forEach(s => s.lp.visible = n !== 'day'); const l = lights(n, { lamp: [0.5, 2.6, 0, 3.5], back: { day: '#b9c8d0', evening: '#4a4660', night: '#0e1426' }, key: { day: [0.2, 0.9, 0.35], evening: [0.5, 0.6, 0.6], night: [0.1, 0.95, 0.2] } }); U.uLampOn.value = n === 'day' ? 0 : 1; U.uKeyRoom.value.set(n === 'day' ? '#ffffff' : n === 'evening' ? '#f0e2cc' : '#e6e2d6'); return l; };
  K.things = { doors: { open: k => B.open(k), at: B.at } };
  K.put = { seat: [-3.2, floor + 0.5, -0.73] }; K.walls = { inside: { x: -1.3, y: floor + 0.45, z: -(W / 2 - 0.13), yaw: 0 }, ...B.walls };
  K.reset = () => B.open(0); K.update = t => { K.strips.forEach(({ tn, lp }, i) => { tn.position.x = ((t * 2.0) % 22.5) - 11.25; lp.position.x = ((t * 11) % 5.625) - 2.8; }); }; // the lamps pass five times faster than the town
  return K;
}
