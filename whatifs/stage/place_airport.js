// PLACE airport: one bright hall. A queue of belt barriers (open(k) folds the belts back into their posts), a glass wall at its right
// side with a glass door, a small sign beside it with one person and one plane drawn by code; desks at the back, seats on the left.
// The contract is place_kitchen.js's head. No written word: the board shows blank rows.
import * as THREE from 'three'; import { U, mat } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, tiles, floorSheet, flat, stain, cable, lights, plant, bin, viewTex } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root }, add = x => { root.add(x); return x; }, W = 12, D = 9.5, HH = 4.6;
  add(floorSheet(W + 1, D + 1, tiles('#dcc6a0', '#cfb890', '#00000018', 2), 0, D / 2, [W / 1.5, D / 1.5]));
  const S = new Kit({ line: 0.8 }); S.box(W, HH, 0.12, '#98c2d2', 0, HH / 2, -0.06, { sh: '#7aa0b2' }); S.box(0.12, HH, D, '#92bac8', -W / 2 - 0.06, HH / 2, D / 2, { sh: '#7698a8' });  S.box(W, 1.1, 0.04, '#5f8c98', 0, 0.55, 0.02, { solid: false }); S.box(0.04, 1.1, D, '#5f8c98', -W / 2 + 0.02, 0.55, D / 2, { solid: false });
  for (let i = 0; i < 6; i++) S.box(0.5, HH, 0.25, '#dcd4c4', -5 + i * 2, HH / 2, 0.1); // pillars in the back wall
  S.box(W, 0.12, 0.04, '#7d8790', 0, 0.06, 0.02, { solid: false }); S.box(0.04, 0.12, D, '#7d8790', -W / 2 + 0.02, 0.06, D / 2, { solid: false });
  // desks at the back with a belt for bags, a screen each
  for (let i = 0; i < 3; i++) { const x = -3.2 + i * 2.6; S.box(1.8, 1.05, 0.7, '#3d6e7a', x, 0.525, 0.95, { sh: '#2c525c' }).box(1.85, 0.05, 0.75, '#d9d6ce', x, 1.07, 0.95).box(0.6, 0.06, 0.6, '#2c3036', x + 1.25, 0.33, 1.05).box(0.04, 0.32, 0.45, '#2c3036', x + 0.4, 1.3, 0.8, { ry: 0.25 }); }
  // the board high on the back wall: blank rows, no words
  S.box(4.4, 1.3, 0.1, '#262b33', 0, 3.35, 0.12, { solid: false }); const brd = drawTex(512, 160, (g, w, h) => { g.fillStyle = '#1c2028'; g.fillRect(0, 0, w, h); for (let r = 0; r < 6; r++) for (let c = 0; c < 18; c++) { g.fillStyle = (r * 5 + c * 3) % 7 < 2 ? '#c9a95a' : '#3c4452'; g.fillRect(12 + c * 27.5, 10 + r * 24, 22, 16); } });
  add(flat(4.2, 1.15, brd, 0, 3.35, 0.18, { glow: 0.6 }));
  // seats on the left: a row joined on one beam; a cup someone left; a plant; a bin; a cable taped across the floor
  for (let i = 0; i < 5; i++) { const z = 2.8 + i * 0.62; S.box(0.5, 0.06, 0.5, '#b07a52', -5.25, 0.46, z, { sh: '#86583a' }).box(0.08, 0.5, 0.5, '#b07a52', -5.52, 0.72, z, { rz: 0.12 }); } S.box(0.1, 0.06, 3.1, '#3a3f46', -5.25, 0.4, 4.04).box(0.08, 0.4, 0.08, '#3a3f46', -5.25, 0.2, 3.0).box(0.08, 0.4, 0.08, '#3a3f46', -5.25, 0.2, 5.1);
  S.cyl(0.04, 0.035, 0.1, '#e6e0d4', -5.2, 0.54, 4.06, { s: 8, solid: false }); cable(S, [-4.4, 0.01, 0.2], [-4.4, 0.01, 2.0], 0.0, '#3a3a40'); S.box(0.12, 0.003, 1.8, '#c9a85a', -4.4, 0.004, 1.1, { line: 0, solid: false });
  S.box(0.08, 1.5, 2.6, '#2c3036', -W / 2 + 0.05, 2.4, 6.2, { solid: false }); const pst = drawTex(256, 160, (g, w, h) => { const q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#e2b98a'); q.addColorStop(1, '#9ab8c0'); g.fillStyle = q; g.fillRect(0, 0, w, h); g.fillStyle = '#5c7a86'; g.beginPath(); g.moveTo(0, h); g.lineTo(70, 70); g.lineTo(120, 110); g.lineTo(175, 50); g.lineTo(w, h); g.fill(); g.fillStyle = '#f2e2c0'; g.beginPath(); g.arc(190, 40, 16, 0, 7); g.fill(); g.fillStyle = '#3e5a64'; g.fillRect(0, h * 0.86, w, h); });
  add(flat(2.4, 1.35, pst, -W / 2 + 0.1, 2.4, 6.2, { ry: Math.PI / 2, glow: 0.5 })); // a light box with a picture of hills, no words
  const Cl = new Kit({ line: 0.8, cast: false }); Cl.box(W + 0.4, 0.1, D + 0.4, '#e0d6c2', 0, HH + 0.05, D / 2, { solid: false, sh: '#cdbfa6' }); Cl.build(root); const Lt = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) Lt.box(1.6, 0.03, 0.3, '#f6f0e0', -4.5 + i * 3, HH - 0.02, 1.8 + j * 2.8); Lt.build(root);
  S.build(root); const p = plant({ h: 1.2 }); p.root.position.set(-5.4, 0, 7.4); add(p.root); const b = bin({ col: '#5b6670' }); b.root.position.set(-1.4, 0, 1.6); add(b.root);
  add(stain(0.8, 0.5, '#8a8070', 1.6, 0.006, 5.6, { rx: -Math.PI / 2 })); // a dull patch where a mop missed
  // the glass wall at the right side, a glass door in it, the outside behind
  const out = viewTex('field', 1024, 512); out.set('day'); const view = add(flat(D + 4, 6, out, W / 2 + 3.5, 2.6, D / 2, { ry: -Math.PI / 2 })); K.out = out;
  const G = new Kit({ line: 0.9 }); for (let i = 0; i <= 6; i++) G.box(0.08, HH, 0.08, '#7f8a92', W / 2, HH / 2, i * D / 6); G.box(0.1, 0.08, D, '#7f8a92', W / 2, 2.6, D / 2, { solid: false }).box(0.1, 0.1, D, '#7f8a92', W / 2, 0.05, D / 2); G.build(root);
  const gt = drawTex(64, 64, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = 'rgba(200,225,235,0.22)'; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(255,255,255,0.18)'; g.beginPath(); g.moveTo(0, h * 0.8); g.lineTo(w * 0.5, 0); g.lineTo(w * 0.62, 0); g.lineTo(w * 0.12, h * 0.8); g.fill(); }); add(flat(D, HH, gt, W / 2 - 0.01, HH / 2, D / 2, { ry: -Math.PI / 2, transparent: true, glow: 0.7, order: 3 }));
  const door = group(W / 2 - 0.05, 0, 3.5), dk = new Kit({ line: 0.9 }); dk.box(0.06, 2.3, 0.05, '#5d6870', 0, 1.15, 0, { solid: false }).box(0.06, 2.3, 0.05, '#5d6870', 0, 1.15, 1.5, { solid: false }).box(0.06, 0.06, 1.5, '#5d6870', 0, 2.3, 0.75, { solid: false }).box(0.06, 0.06, 1.5, '#5d6870', 0, 0.03, 0.75, { solid: false }).box(0.05, 0.4, 0.03, '#c9ccce', -0.05, 1.05, 1.32, { solid: false }); dk.build(door); add(door);
  // the sign: one person and one plane, drawn by code, white on dark blue
  const sg = drawTex(256, 128, (g, w, h) => { g.fillStyle = '#2a3a5c'; g.fillRect(0, 0, w, h); g.fillStyle = '#eef0f0'; g.beginPath(); g.arc(62, 30, 13, 0, 7); g.fill(); g.fillRect(50, 46, 24, 40); g.fillRect(50, 84, 9, 34); g.fillRect(65, 84, 9, 34); g.fillRect(40, 48, 8, 34); g.fillRect(76, 48, 8, 34);
    g.save(); g.translate(176, 64); g.rotate(-0.5); g.beginPath(); g.moveTo(-50, 0); g.lineTo(44, -6); g.quadraticCurveTo(58, 0, 44, 6); g.lineTo(-50, 4); g.closePath(); g.fill(); g.beginPath(); g.moveTo(0, 0); g.lineTo(-22, -38); g.lineTo(-10, -38); g.lineTo(22, 0); g.lineTo(-10, 38); g.lineTo(-22, 38); g.closePath(); g.fill(); g.beginPath(); g.moveTo(-40, 0); g.lineTo(-52, -16); g.lineTo(-44, -16); g.lineTo(-30, 0); g.lineTo(-44, 16); g.lineTo(-52, 16); g.closePath(); g.fill(); g.restore(); });
  const sb = new Kit({ line: 0.8 }); sb.box(0.06, 0.48, 0.92, '#1c2433', W / 2 - 0.1, 2.85, 2.6, { solid: false }); sb.build(root); add(flat(0.88, 0.44, sg, W / 2 - 0.14, 2.85, 2.6, { ry: -Math.PI / 2, glow: 0.4 }));
  // the queue: posts and belts; open(k) folds each belt back into its post
  const posts = [[-1.4, 3.0], [0.6, 3.0], [2.6, 3.0], [-1.4, 4.3], [0.6, 4.3], [2.6, 4.3]], P = new Kit({ line: 0.8 }); posts.forEach(([x, z]) => P.cyl(0.18, 0.2, 0.04, '#40464e', x, 0.02, z, { s: 12 }).cyl(0.03, 0.03, 0.95, '#b9bec2', x, 0.5, z, { s: 8 }).cyl(0.045, 0.045, 0.12, '#40464e', x, 0.95, z, { s: 8 })); P.build(root);
  K.belts = [[0, 1], [1, 2], [3, 4], [4, 5], [2, 5]].map(([a, c]) => { const [x0, z0] = posts[a], [x1, z1] = posts[c], g = group(x0, 0.92, z0, -Math.atan2(z1 - z0, x1 - x0)), L = Math.hypot(x1 - x0, z1 - z0), bk = new Kit({ line: 0.6 }); bk.box(L, 0.05, 0.01, '#3a4c74', L / 2, 0, 0); bk.build(g); return add(g); });
  K.spots = { desk: { x: -3.2, z: 1.9, yaw: 0, what: 'desk' }, queue: { x: -0.4, z: 3.65, yaw: 0.0, what: 'queue' }, queue2: { x: 1.6, z: 3.65, yaw: Math.PI / 2, what: 'queue' },
    glass: { x: 4.9, z: 2.6, yaw: -Math.PI / 2, what: 'glass door' }, seats: { x: -4.2, z: 4.6, yaw: -1.3, what: 'seats' }, front: { x: 0.8, z: 6.2, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.2, 1.6, 9.2], look: [0.2, 1.5, 0], fov: 46 }, left: { p: [-5.3, 1.65, 8.9], look: [2.5, 1.3, 2.0], fov: 46 }, right: { p: [5.4, 1.65, 8.9], look: [-2.2, 1.3, 2.0], fov: 46 } };
  K.see = () => {};
  K.light = n => { out.set(n); const L = lights(n, { back: { day: '#cfd8dc', evening: '#5c5870', night: '#1a2034' }, key: { day: [-0.3, 0.85, 0.45], evening: [-0.6, 0.6, 0.5], night: [-0.2, 0.9, 0.4] } }); U.uKeyRoom.value.set(n === 'day' ? '#ffffff' : n === 'evening' ? '#f2e6d8' : '#e2e4ec'); U.uShRoom.value.set(n === 'day' ? '#c2c8d4' : '#9aa0b8'); return L; }; // the hall stays bright: inside light all day
  K.things = { barrier: { open: k => K.belts.forEach(g => g.scale.x = Math.max(1 - k, 0.02)), at: [0.6, 0.95, 3.0] }, door: { open: k => { door.rotation.y = -1.2 * k; }, at: [W / 2 - 0.1, 1.05, 4.8] } };
  K.put = { desk: [-3.2, 1.1, 0.95] }; K.walls = { pillar: { x: -1.0, y: 1.6, z: 0.23, yaw: 0 }, glass: { x: W / 2 - 0.03, y: 1.5, z: 6.5, yaw: -Math.PI / 2 } };
  K.reset = () => { K.things.barrier.open(0); K.things.door.open(0); }; K.update = t => {};
  return K;
}
