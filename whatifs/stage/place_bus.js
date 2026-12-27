// PLACE bus: the inside of the bus of stock.js (its nose at +x, its doors on the +z side, the aisle along z = 0). Driver's seat and wheel,
// the mirror, rows of seats with an aisle, the back row, the steps; outside the windows the town and its lamps pass with t.
// Walls and window frames are one calm middle blue behind faces; the seats brick red with a gold stripe, the ceiling a step darker; the light state paints the windows (sky above the heads, the town under them) and lays the pools: lamps at night, the sun by day.
// The contract is place_kitchen.js's head; here the people stand in the aisle and by the doors, and the views look along the bus.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, bus, BUS, flat, lights, cable } from './stock.js'; import { pools, near } from './law.js'; import { rounded } from './props.js';
const SEAT = '#b5432f', SH = '#963a2c', LIP = '#7c2a20', PANEL = '#3f7aa8', GOLD = '#d7a94c', CREAM = '#ffe3b2', NAVY = '#18374d', CEIL = '#2e5c8b', BROWN = '#7a5232';
// a seat: a cushion rounded at its front edge with a dark lip under it, a round back standing clear of it (a gap between), a gold stripe, a grab handle on the aisle side
const seatRow = (I, x, z, w) => { const f = BUS.floor, a = z < 0 ? 1 : -1, bx = x - 0.24;
  I.shape(rounded(-0.22, -0.055, 0.2, 0.055, [0.015, 0.05, 0.05, 0.02]), w - 0.04, SEAT, x, f + 0.45, z, { sh: SH }); I.box(0.035, 0.035, w - 0.08, LIP, x + 0.17, f + 0.38, z, { solid: false, line: 0.4 });
  I.shape(rounded(-w / 2, -0.26, w / 2, 0.26, [0.05, 0.05, 0.16, 0.16]), 0.08, SEAT, bx, f + 0.84, z, { ry: Math.PI / 2, sh: SH }); I.box(0.012, 0.04, w * 0.84, GOLD, bx + 0.046, f + 0.93, z, { line: 0.4, solid: false });
  for (const s of [-1, 1]) I.box(0.05, 0.12, 0.05, NAVY, bx, f + 0.54, z + s * (w / 2 - 0.08), { solid: false });   // the back stands on two brackets, clear of the cushion
  const hz = z + a * (w / 2 + 0.01), hx = bx; I.rod([hx, f + 0.9, hz - a * 0.03], [hx, f + 0.9, hz + a * 0.05], 0.016, GOLD, { solid: false }).rod([hx, f + 0.9, hz + a * 0.05], [hx, f + 1.1, hz + a * 0.05], 0.016, GOLD, { solid: false }).rod([hx, f + 1.1, hz + a * 0.05], [hx, f + 1.1, hz - a * 0.03], 0.016, GOLD, { solid: false });   // the grab handle on the aisle edge of the back
  I.box(0.06, 0.4, 0.06, NAVY, x, f + 0.2, z); };
export function place(o = {}) {
  const root = new THREE.Group(), inner = new THREE.Group(), K = { root, sat: 1.35, edge: [SEAT, GOLD] }, add = x => { inner.add(x); return x; }, B = bus({ inside: true, seat: SEAT, inner: PANEL, col: PANEL, band: GOLD, glass: '#46749e', row: seatRow, lit: true, ceil: CEIL, floorCol: BROWN }); add(B.root); const { L, W, H, floor } = BUS; root.add(inner); inner.position.y = -floor;      // the people of a scene stand at height nought: the bus is let down until its floor lies there (27 Dec 2026: they stood 42 cm deep in it)
  const sm = new Kit({ line: 0.7 }); sm.box(0.3, 0.003, 0.2, CREAM, -1.5, floor + 0.025, 0.12, { ry: 0.5, line: 0.4, solid: false }); sm.box(0.22, 0.14, 0.12, '#b9935e', -3.2, floor + 0.62, -0.73, { sh: '#8e6c42' }); cable(sm, [5.35, H - 0.34, 0.2], [5.38, H - 0.15, 0.9], 0.08); // a ticket on the floor, a bag left on a seat, a loose wire by the mirror
  // the driver's place: a partition behind it, the mirror above the glass, a clock and a speed dial on the dash, the pedals
  sm.box(0.06, 0.95, 0.85, PANEL, 4.12, floor + 0.5, -0.75).box(0.08, 0.05, 0.87, GOLD, 4.12, floor + 1.0, -0.75, { solid: false }); sm.box(0.05, 0.2, 0.62, NAVY, 5.36, 2.4, -0.45, { solid: false }).box(0.02, 0.16, 0.56, '#8fb6d8', 5.33, 2.4, -0.45, { solid: false, line: 0 });
  sm.cyl(0.11, 0.11, 0.03, CREAM, 5.09, 1.3, -0.45, { rz: Math.PI / 2, s: 18, solid: false }).box(0.01, 0.075, 0.012, NAVY, 5.07, 1.33, -0.45, { solid: false, line: 0 }).box(0.01, 0.012, 0.05, NAVY, 5.07, 1.3, -0.428, { solid: false, line: 0 }).cyl(0.1, 0.1, 0.03, NAVY, 5.09, 1.27, -0.75, { rz: Math.PI / 2, s: 18, solid: false });
  for (const z of [-0.62, -0.86]) sm.box(0.14, 0.03, 0.1, NAVY, 5.1, floor + 0.12, z, { rz: 0.6 });
  // a repair on the side panel: a plate of another blue and its four screws
  sm.box(0.5, 0.34, 0.012, '#4a7ea8', -1.7, 0.83, -(W / 2 - 0.12), { solid: false }); for (const x of [-1.92, -1.48]) for (const y of [0.7, 0.96]) sm.ball(0.012, 0.012, 0.008, CREAM, x, y, -(W / 2 - 0.128), { solid: false, line: 0 }); sm.build(inner);
  const needle = new THREE.Group(), nk = new Kit({ line: 0 }); nk.box(0.008, 0.085, 0.008, '#d94035', 0, 0.035, 0, { solid: false }); nk.build(needle); needle.position.set(5.07, 1.27, -0.75); add(needle);
  // outside: a far town and a near row of lamps, two flat strips each side that slide past with t
  const town = drawTex(1024, 256, () => {}), lampT = drawTex(512, 64, (g, w, h) => { g.clearRect(0, 0, w, h); for (let i = 0; i < 4; i++) { const x = 64 + i * 128, q = g.createRadialGradient(x, 32, 2, x, 32, 30); q.addColorStop(0, 'rgba(255,236,180,1)'); q.addColorStop(0.35, 'rgba(255,214,140,0.55)'); q.addColorStop(1, 'rgba(255,214,140,0)'); g.fillStyle = q; g.fillRect(x - 32, 0, 64, 64); } }, { repeat: 1 });
  // the windows are a picture of the time. Seen from inside, the head of a person falls on the band of the strip between 0.5 and 3 m: that band is one calm
  // middle tone; the sky and the light are above it (the top of a window), the town and its lit windows under it (the bottom of a window)
  const TOWN = { day: { sky: ['#a6d2f0', '#5a8ab6'], band: '#4a78a6', roof: ['#ead6aa', '#dcc290'], win: '#9cc9ea' },
    evening: { sky: ['#f29a52', '#a86c90'], band: '#86689a', roof: ['#3a2f5c', '#322a52'], win: '#f2b45c' },
    night: { sky: ['#16264c', '#3c5a92'], band: '#4f6fa6', roof: ['#1a2a4e', '#14223f'], win: '#f2c46a' } };
  const drawTown = n => town.redraw((g, w, h) => { const T = TOWN[n], y0 = h * 0.36, y1 = h * 0.61, q = g.createLinearGradient(0, 0, 0, y0); q.addColorStop(0, T.sky[0]); q.addColorStop(0.3, T.sky[0]); q.addColorStop(0.55, T.sky[1]); q.addColorStop(0.8, T.band); q.addColorStop(1, T.band); g.fillStyle = q; g.fillRect(0, 0, w, y0);
    g.fillStyle = T.band; g.fillRect(0, y0, w, h * 0.72 - y0);
    for (let i = 0; i < 24; i++) { const x = i * w / 24, top = y1 + h * ((i * 37) % 7) * 0.012; g.fillStyle = T.roof[i % 2]; g.fillRect(x, top, w / 24 + 1, h - top);
      if (T.win) { g.fillStyle = T.win; for (let k = 0; k < 8; k++) if ((i * 5 + k * 3) % 4 === 0) { const big = (i + k) % 3 === 0; g.fillRect(x + 5 + (k % 4) * 10, top + 10 + Math.floor(k / 4) * 22, big ? 8 : 4, big ? 11 : 5); } } } });
  K.strips = []; for (const s of [-1, 1]) { const tn = add(flat(90, 10, town, 0, 1.6, s * 9, { ry: s > 0 ? Math.PI : 0 })); tn.material.uniforms.uTile.value.set(4, 1); const lp = add(flat(90, 1.6, lampT, 0, 3.2, s * 3.2, { ry: s > 0 ? Math.PI : 0, transparent: true, glow: 1, order: 2 })); lp.material.uniforms.uTile.value.set(16, 1); K.strips.push({ tn, lp }); }
  town.wrapS = THREE.RepeatWrapping; drawTown('day');
  B.root.traverse(o => { if (o.isMesh) o.castShadow = false; }); // the roof must not put the whole inside in shade
  K.spots = { front: { x: 2.75, z: 0.0, yaw: Math.PI / 2, what: 'seats' }, aisle1: { x: 1.6, z: 0.0, yaw: -Math.PI / 2, what: 'seats' }, mid_door: { x: 0.25, z: 0.62, yaw: Math.PI, what: 'middle door' },
    aisle2: { x: -0.9, z: 0.0, yaw: -Math.PI / 2, what: 'seats' }, aisle3: { x: -1.95, z: 0.0, yaw: Math.PI / 2, what: 'seats' }, back: { x: -3.0, z: 0.0, yaw: Math.PI / 2, what: 'back row' } };
  K.views = { front: { p: [4.85, 1.95, 0.15], look: [-5, 1.25, 0], fov: 58 }, left: { p: [-5.0, 2.08, -0.3], look: [4.5, 1.15, 0.45], fov: 56 }, right: { p: [4.3, 1.7, 0.75], look: [-4, 1.2, -0.55], fov: 56 } };
  K.see = () => {};
  // night: the room a tone darker, the lamps over the front rows throw hard warm pools on the seats and the floor; evening: one softer lamp; day: no lamp,
  // the sun comes through a window across from the doors and lays hard window-shaped patches on the floor and the seats across the aisle
  const lamp = (x, g, deg) => ({ kind: 'cone', at: [x, H - floor - 0.12, 0], to: [x, 0, 0], deg, col: '#ffd890', gain: g }), sunPane = { kind: 'shaft', at: [2.85, 1.75 - floor, -W / 2 + 0.05], dir: [-0.3, -0.62, 0.72], u: [1, 0, 0], v: [0, 1, 0], half: [0.55, 0.5], bar: 0.06, col: '#fff2c4', gain: 1.9 };
  const STATES = { night: { lit: '#e4e4f6', shade: '#7c88c4', key: [0.45, 0.72, 0.52], back: '#4f6fa6', k: 1.0, pool: [lamp(3.0, 1.85, 25), lamp(0.6, 1.85, 25)] }, evening: { lit: '#fff0e0', shade: '#9a8cc4', key: [0.55, 0.55, 0.62], back: '#86689a', k: 1.05, pool: [lamp(1.6, 1.25, 31)] },
    day: { lit: '#fffaf2', shade: '#aab8e0', key: [0.3, 0.62, -0.72], back: '#4a78a6', k: 1.03, pool: [sunPane] } };
  K.light = n => { const S = STATES[n] || STATES.day; drawTown(STATES[n] ? n : 'day'); K.strips.forEach(s => s.lp.visible = n === 'night'); lights(n, {}); U.uRimOn.value = n === 'night' ? 1 : 0;
    U.uKeyRoom.value.set(S.lit).multiplyScalar(S.k); U.uShRoom.value.set(S.shade).multiplyScalar(S.k * 1.03); pools(S.pool); return { key: S.key, back: S.back }; };
  const low = o => Object.fromEntries(Object.entries(o).map(([n, w]) => [n, { ...w, y: w.y - floor }]));
  K.things = { doors: { open: k => B.open(k), at: [B.at[0], B.at[1] - floor, B.at[2]] } };
  K.put = { seat: [-3.2, 0.5, -0.73] }; K.walls = { inside: { x: -1.3, y: 0.45, z: -(W / 2 - 0.13), yaw: 0 }, ...low(B.walls) };
  // before the lens: the round top of the seat in front
  near(K, 'front', { x: -0.72, top: 0.24, w: 0.3, d: 0.9 }, (k, w, h) => { k.shape(rounded(-w / 2, -h, w / 2, 0, [0, 0, w * 0.3, w * 0.3]), 0.05, SEAT, 0, 0, 0, { line: 1.2 }); k.box(w * 0.9, 0.022, 0.06, GOLD, 0, -0.06, 0); });
  K.reset = () => B.open(0); K.update = t => { needle.rotation.x = 0.5 + 0.12 * Math.sin(t * 1.7) + 0.05 * Math.sin(t * 5.3); K.strips.forEach(({ tn, lp }, i) => { tn.position.x = ((t * 2.0) % 22.5) - 11.25; lp.position.x = ((t * 11) % 5.625) - 2.8; }); }; // the lamps pass five times faster than the town
  return K;
}
