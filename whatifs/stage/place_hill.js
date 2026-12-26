// PLACE hill: a plain road going up a hill at night, a lay-by where it is flat, a guard rail at the edge, below it the dark slope and
// far off the glow of a town and the lamps of a runway, a wide sky. All far things are flat pictures. Main light: night.
// The contract is place_kitchen.js's head; the rail runs along z = 0, people stand on the flat road at z > 0.
import * as THREE from 'three'; import { U, mat } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, floorSheet, flat, stain, lights } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root }, add = x => { root.add(x); return x; };
  const asph = drawTex(256, 256, (g, w, h) => { g.fillStyle = '#5a5c60'; g.fillRect(0, 0, w, h); for (let i = 0; i < 80; i++) { g.fillStyle = i % 2 ? 'rgba(0,0,0,0.14)' : 'rgba(255,255,255,0.05)'; g.fillRect((i * 97) % w, (i * 61) % h, 3, 2); } }, { repeat: 1 });
  const verge = drawTex(128, 128, (g, w, h) => { g.fillStyle = '#56603e'; g.fillRect(0, 0, w, h); for (let i = 0; i < 90; i++) { g.fillStyle = 'rgba(30,40,20,0.3)'; g.fillRect((i * 37) % w, (i * 53) % h, 2, 5); } }, { repeat: 1 });
  add(floorSheet(26, 8, asph, 0, 4.2, [6, 2])); add(floorSheet(60, 5, verge, 0, 10.6, [30, 3])); const upg = group(-13, 0, 0); upg.rotation.z = -0.16; upg.add(floorSheet(30, 8, asph, -15, 4.2, [7, 2])); add(upg); // the road climbing away to the left
  const M = new Kit({ line: 0, cast: false, nosolid: true }); M.box(26, 0.004, 0.1, '#cfc8b4', 0, 0.004, 1.2).box(26, 0.004, 0.1, '#cfc8b4', 0, 0.004, 7.6); for (let i = 0; i < 9; i++) M.box(1.4, 0.004, 0.1, '#cfc8b4', -12 + i * 3, 0.004, 4.4); M.build(root);
  add(stain(2.6, 0.5, '#2a2a2c', 2.5, 0.006, 5.6, { rx: -Math.PI / 2, rz: 0.15 })); add(stain(2.2, 0.4, '#2a2a2c', 2.8, 0.006, 6.1, { rx: -Math.PI / 2, rz: 0.12 })); // old tyre marks
  // verge and the guard rail; one bent piece; a reflector post leaning; a can
add(floorSheet(60, 1.2, verge, 0, 0.6, [30, 1]));
  const slope = floorSheet(200, 60, verge, 0, -30, [40, 12]); slope.rotation.x = -Math.PI / 2 - 0.42; slope.position.set(0, -12.3, -27.5); add(slope);
  const R = new Kit({ line: 0.8 }); for (let i = 0; i <= 12; i++) { const x = -12 + i * 2; R.box(0.12, 0.75, 0.1, '#6c7076', x, 0.375, 0.35, { rz: i === 9 ? 0.08 : 0 }); }
  for (let s = 0; s < 6; s++) { const x = -11 + s * 4, bent = s === 4; R.box(4.0, 0.3, 0.05, '#a3a8ac', x, 0.62, bent ? 0.46 : 0.42, { ry: bent ? 0.04 : 0, sh: '#787d84' }); R.box(4.0, 0.05, 0.08, '#8a8f94', x, 0.62, bent ? 0.48 : 0.44, { solid: false, line: 0.4 }); }
  R.box(0.1, 1.0, 0.1, '#d8d2c0', 7.2, 0.5, 0.9, { rz: 0.18 }).box(0.08, 0.12, 0.02, '#c9763a', 7.28, 0.88, 0.95, { rz: 0.18, solid: false, line: 0 }); R.cyl(0.033, 0.033, 0.12, '#8a3a34', -3.6, 0.06, 1.0, { rz: Math.PI / 2, s: 8, solid: false }); R.box(0.1, 2.2, 0.1, '#5a5e64', -9, 1.1, 8.4).box(0.7, 0.7, 0.05, '#4a4e54', -9, 2.0, 8.4, { solid: false }); R.build(root); // the back of a road sign
  // far: the sky, the town's glow, the runway's lamps
  const sky = drawTex(1024, 512, () => {}); const drawSky = n => sky.redraw((g, w, h) => { const c = { day: ['#7fa6c8', '#c8d6dc'], evening: ['#3c3a5c', '#c88a6a'], night: ['#081430', '#24345e'] }[n], q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, c[0]); q.addColorStop(1, c[1]); g.fillStyle = q; g.fillRect(0, 0, w, h);
    if (n === 'night') { g.fillStyle = '#e6e2cc'; for (let i = 0; i < 220; i++) { const s = 2 + (i % 7 === 0) * 2; g.fillRect((i * 137.3) % w, (i * 71.7) % (h * 0.75), s, s); } g.beginPath(); g.arc(w * 0.78, h * 0.18, 14, 0, 7); g.fill(); } });
  add(flat(560, 180, sky, 0, 25, -190)); // inside the camera's far plane (200 m) K.sky = sky;
  const town = drawTex(1024, 256, () => {}); const drawTown = n => town.redraw((g, w, h) => { g.clearRect(0, 0, w, h); const night = n !== 'day';
    if (night) { g.save(); g.translate(w * 0.35, h * 0.88); g.scale(1, 0.32); const q = g.createRadialGradient(0, 0, 10, 0, 0, w * 0.3); q.addColorStop(0, n === 'night' ? 'rgba(240,180,110,0.7)' : 'rgba(240,190,140,0.35)'); q.addColorStop(1, 'rgba(240,190,120,0)'); g.fillStyle = q; g.fillRect(-w, -h * 3, w * 2, h * 6); g.restore(); } // the glow: a low wide ellipse, never touching the picture's edge
    g.fillStyle = night ? '#141826' : '#6e7480'; g.beginPath(); g.moveTo(0, h); for (let x = 0; x <= w; x += 16) g.lineTo(x, h * 0.86 - 12 * Math.sin(x * 0.02) - ((x * 7) % 23) * 0.6); g.lineTo(w, h); g.fill();
    if (night) { g.fillStyle = '#f0c27a'; for (let i = 0; i < 420; i++) { const x = w * 0.08 + ((i * 97.7) % (w * 0.55)), y = h * 0.88 + ((i * 31.3) % (h * 0.1)); g.fillRect(x, y, 2, 2); } g.fillStyle = '#e8f0ff'; for (let i = 0; i < 26; i++) { g.fillRect(w * 0.7 + i * 9, h * 0.95 - i * 0.6, 3, 2); g.fillRect(w * 0.7 + i * 9, h * 0.975 - i * 0.4, 3, 2); } g.fillStyle = '#e05a4a'; g.fillRect(w * 0.7 - 6, h * 0.955, 3, 3); g.fillRect(w * 0.7 + 26 * 9 + 3, h * 0.94, 3, 3); } });
  add(flat(320, 80, town, 0, 20, -140, { transparent: true })); K.town = town;
  K.spots = { rail_left: { x: -2.6, z: 1.6, yaw: Math.PI, what: 'rail' }, rail_mid: { x: 0.1, z: 1.5, yaw: Math.PI, what: 'rail' }, rail_right: { x: 2.8, z: 1.7, yaw: Math.PI + 0.3, what: 'rail' },
    road_a: { x: -1.4, z: 3.3, yaw: 0.3, what: '' }, road_b: { x: 1.5, z: 3.5, yaw: -0.4, what: '' }, road_c: { x: 0.0, z: 5.6, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.0, 1.7, 10.5], look: [0.0, 1.4, 0], fov: 46 }, left: { p: [-7.0, 1.7, 8.8], look: [1.5, 1.1, 1.2], fov: 48 }, right: { p: [7.0, 1.7, 8.8], look: [-1.5, 1.1, 1.2], fov: 48 } };
  K.see = () => {};
  K.light = n => { drawSky(n); drawTown(n); const l = lights(n, { back: { day: '#9fb8cc', evening: '#3a3a58', night: '#081430' }, key: { day: [-0.4, 0.75, 0.5], evening: [-0.7, 0.4, -0.4], night: [0.35, 0.8, 0.45] } }); if (n === 'night') { U.uKeyRoom.value.set('#a8b8e0'); U.uShRoom.value.set('#46548a'); } return l; }; // moonlight
  K.things = {}; K.put = { rail: [0.0, 0.78, 0.42] }; K.walls = { sign: { x: -9, y: 2.0, z: 8.43, yaw: 0 }, rail: { x: -5.0, y: 0.62, z: 0.46, yaw: 0 } };
  K.reset = () => {}; K.update = t => {};
  return K;
}
