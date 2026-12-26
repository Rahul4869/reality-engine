// PLACE bus: the inside of the bus of stock.js (its nose at +x, its doors on the +z side, the aisle along z = 0). Driver's seat and wheel,
// the mirror, rows of seats with an aisle, the back row, the steps; outside the windows the town and its lamps pass with t.
// Everything a face stands before is one calm middle blue; the warm light falls in hard cones from the ceiling.
// The contract is place_kitchen.js's head; here the people stand in the aisle and by the doors, and the views look along the bus.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, bus, BUS, flat, lights, cable } from './stock.js'; import { pools, near } from './law.js'; import { rounded } from './props.js';
const SEAT = '#3a7a9c', PANEL = '#3f7aa8', GOLD = '#d7a94c', CREAM = '#ffe3b2', NAVY = '#18374d';
// a seat with a round back and a gold stripe across it
const seatRow = (I, x, z, w) => { I.box(w, 0.1, 0.44, SEAT, x, BUS.floor + 0.44, z); I.shape(rounded(-w / 2, -0.33, w / 2, 0.33, [0.02, 0.02, 0.2, 0.2]), 0.08, SEAT, x - 0.24, BUS.floor + 0.79, z, { ry: Math.PI / 2, rz: 0 }); I.box(0.095, 0.05, w * 0.86, GOLD, x - 0.245, BUS.floor + 0.92, z, { line: 0.4, solid: false }); I.box(0.06, 0.4, 0.06, NAVY, x, BUS.floor + 0.2, z); };
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.35, edge: [SEAT, GOLD] }, add = x => { root.add(x); return x; }, B = bus({ inside: true, seat: SEAT, inner: PANEL, col: PANEL, band: GOLD, glass: '#46749e', row: seatRow, lit: true }); add(B.root); const { L, W, H, floor } = BUS;
  const sm = new Kit({ line: 0.7 }); sm.box(0.3, 0.003, 0.2, CREAM, -1.5, floor + 0.025, 0.12, { ry: 0.5, line: 0.4, solid: false }); sm.box(0.22, 0.14, 0.12, '#b9935e', -3.2, floor + 0.62, -0.73, { sh: '#8e6c42' }); cable(sm, [5.35, H - 0.34, 0.2], [5.38, H - 0.15, 0.9], 0.08); // a ticket on the floor, a bag left on a seat, a loose wire by the mirror
  // the driver's place: a partition behind it, the mirror above the glass, a clock and a speed dial on the dash, the pedals
  sm.box(0.06, 0.95, 0.85, PANEL, 4.12, floor + 0.5, -0.75).box(0.08, 0.05, 0.87, GOLD, 4.12, floor + 1.0, -0.75, { solid: false }); sm.box(0.05, 0.2, 0.62, NAVY, 5.36, 2.4, -0.45, { solid: false }).box(0.02, 0.16, 0.56, '#8fb6d8', 5.33, 2.4, -0.45, { solid: false, line: 0 });
  sm.cyl(0.11, 0.11, 0.03, CREAM, 5.09, 1.3, -0.45, { rz: Math.PI / 2, s: 18, solid: false }).box(0.01, 0.075, 0.012, NAVY, 5.07, 1.33, -0.45, { solid: false, line: 0 }).box(0.01, 0.012, 0.05, NAVY, 5.07, 1.3, -0.428, { solid: false, line: 0 }).cyl(0.1, 0.1, 0.03, NAVY, 5.09, 1.27, -0.75, { rz: Math.PI / 2, s: 18, solid: false });
  for (const z of [-0.62, -0.86]) sm.box(0.14, 0.03, 0.1, NAVY, 5.1, floor + 0.12, z, { rz: 0.6 });
  // a repair on the side panel: a plate of another blue and its four screws
  sm.box(0.5, 0.34, 0.012, '#4a7ea8', -1.7, 0.83, -(W / 2 - 0.12), { solid: false }); for (const x of [-1.92, -1.48]) for (const y of [0.7, 0.96]) sm.ball(0.012, 0.012, 0.008, CREAM, x, y, -(W / 2 - 0.128), { solid: false, line: 0 }); sm.build(root);
  const needle = new THREE.Group(), nk = new Kit({ line: 0 }); nk.box(0.008, 0.085, 0.008, '#d94035', 0, 0.035, 0, { solid: false }); nk.build(needle); needle.position.set(5.07, 1.27, -0.75); add(needle);
  // the glass gives back a little of the inside: two slanted bars of light a window pane
  const glint = drawTex(512, 128, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = 'rgba(190,225,255,0.16)'; for (let i = 0; i < 4; i++) for (const [d, t] of [[18, 16], [46, 6]]) { const x = i * 128 + d; g.beginPath(); g.moveTo(x, h); g.lineTo(x + 46, 0); g.lineTo(x + 46 + t, 0); g.lineTo(x + t, h); g.fill(); } }, { repeat: 1 });
  for (const s of [-1, 1]) { const q = add(flat(L - 0.6, BUS.win[1] - BUS.win[0], glint, 0, (BUS.win[0] + BUS.win[1]) / 2, s * (W / 2 - 0.02), { ry: s > 0 ? Math.PI : 0, transparent: true, glow: 1, order: 3 })); q.material.uniforms.uTile.value.set(2.2, 1); q.material.depthWrite = false; q.userData.nosolid = true; q.castShadow = false; }
  // outside: a far town and a near row of lamps, two flat strips each side that slide past with t
  const town = drawTex(1024, 256, () => {}), lampT = drawTex(512, 64, (g, w, h) => { g.clearRect(0, 0, w, h); for (let i = 0; i < 4; i++) { const x = 64 + i * 128, q = g.createRadialGradient(x, 32, 2, x, 32, 30); q.addColorStop(0, 'rgba(255,236,180,1)'); q.addColorStop(0.35, 'rgba(255,214,140,0.55)'); q.addColorStop(1, 'rgba(255,214,140,0)'); g.fillStyle = q; g.fillRect(x - 32, 0, 64, 64); } }, { repeat: 1 });
  // the sky is a middle blue at the height of a head; the town stays under the sill
  const drawTown = n => town.redraw((g, w, h) => { const sky = { day: ['#46749e', '#5282ae', '#3e688e', '#365c80'], evening: ['#5a68a8', '#96708c', '#4a5684', '#44507c'], night: ['#4a6ea6', '#5478b0', '#34507e', '#2e4874'] }[n], q = g.createLinearGradient(0, 0, 0, h * 0.7); q.addColorStop(0, sky[0]); q.addColorStop(1, sky[1]); g.fillStyle = q; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 24; i++) { const x = i * w / 24, top = h * (0.62 + ((i * 37) % 9) * 0.016); g.fillStyle = sky[2 + i % 2]; g.fillRect(x, top, w / 24 + 1, h); if (n !== 'day') { g.fillStyle = '#e2b866'; for (let k = 0; k < 6; k++) if ((i * 5 + k * 3) % 4 === 0) g.fillRect(x + 6 + (k % 3) * 12, top + 8 + Math.floor(k / 3) * 18, 6, 8); } } });
  K.strips = []; for (const s of [-1, 1]) { const tn = add(flat(90, 8, town, 0, 2.6, s * 9, { ry: s > 0 ? Math.PI : 0 })); tn.material.uniforms.uTile.value.set(4, 1); const lp = add(flat(90, 1.6, lampT, 0, 3.2, s * 3.2, { ry: s > 0 ? Math.PI : 0, transparent: true, glow: 1, order: 2 })); lp.material.uniforms.uTile.value.set(16, 1); K.strips.push({ tn, lp }); }
  town.wrapS = THREE.RepeatWrapping; drawTown('day');
  B.root.traverse(o => { if (o.isMesh) o.castShadow = false; }); // the roof must not put the whole inside in shade
  K.spots = { front: { x: 2.75, z: 0.0, yaw: Math.PI / 2, what: 'seats' }, aisle1: { x: 1.6, z: 0.0, yaw: -Math.PI / 2, what: 'seats' }, mid_door: { x: 0.25, z: 0.62, yaw: Math.PI, what: 'middle door' },
    aisle2: { x: -0.9, z: 0.0, yaw: -Math.PI / 2, what: 'seats' }, aisle3: { x: -1.95, z: 0.0, yaw: Math.PI / 2, what: 'seats' }, back: { x: -3.0, z: 0.0, yaw: Math.PI / 2, what: 'back row' } };
  K.views = { front: { p: [4.85, 1.95, 0.15], look: [-5, 1.25, 0], fov: 58 }, left: { p: [-5.0, 2.08, -0.3], look: [4.5, 1.15, 0.45], fov: 56 }, right: { p: [4.3, 1.7, 0.75], look: [-4, 1.2, -0.55], fov: 56 } };
  K.see = () => {};
  const STATES = { night: { lit: '#f2f3ff', shade: '#8c9ad4', key: [0.45, 0.72, 0.52], back: '#4a6ea6', pool: 1.2 }, evening: { lit: '#fff0e0', shade: '#9a8cc4', key: [0.55, 0.55, 0.62], back: '#5a68a8', pool: 1.15 }, day: { lit: '#fffaf2', shade: '#aab8e0', key: [0.35, 0.78, 0.52], back: '#4e80b4', pool: 1.08 } };
  K.light = n => { const S = STATES[n] || STATES.day; drawTown(STATES[n] ? n : 'day'); K.strips.forEach(s => s.lp.visible = n !== 'day'); lights(n, {}); U.uRimOn.value = n === 'night' ? 1 : 0;
    U.uKeyRoom.value.set(S.lit).multiplyScalar(1.09); U.uShRoom.value.set(S.shade).multiplyScalar(1.12); pools([3.2, 0.8, -2.0].map(x => ({ kind: 'cone', at: [x, H - 0.1, 0], to: [x, 0, 0.15], deg: 29, col: CREAM, gain: S.pool }))); return { key: S.key, back: S.back }; };
  K.things = { doors: { open: k => B.open(k), at: B.at } };
  K.put = { seat: [-3.2, floor + 0.5, -0.73] }; K.walls = { inside: { x: -1.3, y: floor + 0.45, z: -(W / 2 - 0.13), yaw: 0 }, ...B.walls };
  // before the lens: the round top of the seat in front
  near(K, 'front', { x: -0.72, top: 0.24, w: 0.3, d: 0.9 }, (k, w, h) => { k.shape(rounded(-w / 2, -h, w / 2, 0, [0, 0, w * 0.3, w * 0.3]), 0.05, SEAT, 0, 0, 0, { line: 1.2 }); k.box(w * 0.9, 0.022, 0.06, GOLD, 0, -0.06, 0); });
  K.reset = () => B.open(0); K.update = t => { needle.rotation.x = 0.5 + 0.12 * Math.sin(t * 1.7) + 0.05 * Math.sin(t * 5.3); K.strips.forEach(({ tn, lp }, i) => { tn.position.x = ((t * 2.0) % 22.5) - 11.25; lp.position.x = ((t * 11) % 5.625) - 2.8; }); }; // the lamps pass five times faster than the town
  return K;
}
