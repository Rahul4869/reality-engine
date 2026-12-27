// THINGS_STREET: street things that stand on the floor or on wheels (car, van, bikes, piano, televisions, pram, ladder, suitcase). Each returns {root, grip} in the thing's own metres, lit like the figures, grip where a palm closes on it. See docs/CURRENT/SYSTEM.md.
import * as THREE from 'three';
import { mat } from './ink.js'; import { Kit, group, dark } from './stock.js';
const kit = (o = {}) => new Kit({ fig: 1, rim: 0, line: 0.8, nosolid: true, ...o });
const clamp01 = k => Math.min(1, Math.max(0, +k || 0));
const glassMat = () => new THREE.MeshBasicMaterial({ color: '#a8cede', transparent: true, opacity: 0.24, depthWrite: false, side: THREE.DoubleSide });
function stripe(len) { const m = new THREE.Mesh(new THREE.PlaneGeometry(len, 0.04), new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.38, depthWrite: false, side: THREE.DoubleSide })); m.renderOrder = 4; return m; }
function pane(w, h, x, y, z, o = {}) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), glassMat()); m.position.set(x, y, z); m.rotation.set(o.rx || 0, o.ry || 0, o.rz || 0); m.renderOrder = 3; return m; }
function shapedPane(pts, z, cx, cy, len = 0.3) { const sh = new THREE.Shape(pts.map(p => new THREE.Vector2(p[0], p[1]))); const m = new THREE.Mesh(new THREE.ShapeGeometry(sh), glassMat()); m.position.set(0, 0, z); m.renderOrder = 3; const s = stripe(len); s.position.set(cx, cy, z > 0 ? 0.003 : -0.003); s.rotation.z = -0.55; m.add(s); return m; }
function steeringHub(root, c, q) { const n = new THREE.Vector3(0, 0, 1).applyQuaternion(q); if (n.x < 0) n.negate(); const al = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2);
  for (const [r, t, d2, col] of [[0.062, 0.018, -0.012, '#26282e'], [0.05, 0.02, -0.02, '#d8dce2']]) { const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, t, 16), mat(col, { fig: 1, rim: 0 })); m.quaternion.copy(q).multiply(al); m.position.copy(V3(c)).addScaledVector(n, d2); m.castShadow = true; root.add(m); } }
function V3(a) { return new THREE.Vector3(a[0], a[1], a[2]); }
function wheel(x, y, z, r, wdt, hub = '#c9ccd2') { const g = group(x, y, z), K = kit({ line: 0.8 }); K.cyl(r, r, wdt, '#20242b', 0, 0, 0, { rx: Math.PI / 2, s: 18, sh: '#101216' }).cyl(r * 0.42, r * 0.42, wdt + 0.02, hub, 0, 0, 0, { rx: Math.PI / 2, s: 14, sh: '#7d838c' });
  K.build(g); return g; }
function lampPair(root, x, y, zs, r, on) { const ms = []; for (const z of zs) { const m = mat(on ? '#ffe9ae' : '#c9cfc8', { fig: 1, rim: 0, glow: on ? 0.95 : 0 }); const c = new THREE.Mesh(new THREE.CylinderGeometry(r, r * 1.08, 0.05, 14), m); c.rotation.z = Math.PI / 2; c.position.set(x, y, z); c.castShadow = true; root.add(c); ms.push(m); } 
  const set = v => { const q = v === true || +v > 0; for (const m of ms) { m.uniforms.uGlow.value = q ? 0.95 : 0; m.uniforms.uColor.value.set(q ? '#ffe9ae' : '#c9cfc8'); } }; set(on); return set; }
export const CAR_COLS = ['#c0392b', '#2e6ea8', '#e0a83c', '#4d8a6a', '#e8e2d4'];
// car: a small round town car seen from outside, 3.9 m long, two doors, see-through windows, four wheels rolled by roll(radians), lamps by o.lamps; o.col one of CAR_COLS
export function car(o = {}) { const root = group(), K = kit({ line: 0.9 }), col = CAR_COLS.includes(o.col) ? o.col : CAR_COLS[0], sh = dark(col, 0.74);
  const prof = [[-1.72, 0.30], [-1.90, 0.42], [-1.95, 0.62], [-1.88, 0.80], [-1.60, 0.90], [-0.6, 0.94], [1.45, 0.92], [1.70, 0.89], [1.88, 0.80], [1.94, 0.64], [1.87, 0.44], [1.66, 0.30]];
  K.shape(prof, 1.62, col, 0, 0, 0, { sh });
  K.box(3.35, 0.16, 1.60, dark(col, 0.82), 0, 0.30, 0, { sh: dark(col, 0.66) });
  K.shape([[-1.08, 1.24], [-0.92, 1.38], [-0.45, 1.44], [0.40, 1.44], [0.68, 1.36], [0.82, 1.26], [0.78, 1.22], [-1.04, 1.20]], 1.46, col, 0, 0, 0, { sh });
  K.ball(0.78, 0.075, 0.66, col, -0.12, 1.43, 0, { sh });
  for (const s of [-1, 1]) { K.box(0.09, 0.52, 0.09, col, 0.80, 1.14, s * 0.70, { rz: 0.38, sh }).box(0.10, 0.48, 0.09, col, -1.04, 1.13, s * 0.70, { rz: -0.45, sh }).box(0.07, 0.46, 0.07, col, -0.16, 1.15, s * 0.71, { sh });
    K.box(1.24, 0.60, 0.030, dark(col, 0.88), 0.30, 0.62, s * 0.825, { sh: dark(col, 0.7), line: 0.7 }).box(0.16, 0.03, 0.04, '#26282e', -0.20, 0.84, s * 0.86, { line: 0.5 }).box(2.9, 0.035, 0.02, dark(col, 0.8), -0.1, 0.46, s * 0.83, { line: 0.5 });
    K.rod([0.88, 0.98, s * 0.80], [0.94, 1.06, s * 0.90], 0.012, '#26282e', { s: 6 }).box(0.045, 0.10, 0.15, '#26282e', 0.96, 1.08, s * 0.92, { line: 0.6 }).box(0.02, 0.075, 0.12, '#bcd4e2', 0.94, 1.08, s * 0.92, { line: 0.4 });
    for (const wx of [-1.25, 1.25]) K.cyl(0.37, 0.37, 0.03, '#17191e', wx, 0.37, s * 0.825, { rx: Math.PI / 2, s: 18, line: 0.5 }); }
  K.box(1.42, 0.08, 1.44, '#33363e', 0.30, 0.52, 0, { line: 0.5 });
  for (const s of [-1, 1]) { K.box(0.48, 0.13, 0.52, '#a83e4e', 0.34, 0.66, s * 0.38, { sh: '#7e2f3c' }).box(0.13, 0.52, 0.52, '#a83e4e', 0.10, 0.92, s * 0.38, { rz: -0.14, sh: '#7e2f3c' }).box(0.50, 0.04, 0.44, '#e8ddc2', 0.34, 0.735, s * 0.38, { line: 0.4 }); }
  K.box(0.55, 0.14, 1.40, '#a83e4e', -0.66, 0.66, 0, { sh: '#7e2f3c' }).box(0.14, 0.50, 1.40, '#a83e4e', -0.92, 0.90, 0, { rz: -0.14, sh: '#7e2f3c' });
  K.box(0.26, 0.14, 1.42, '#3a3236', 0.92, 0.90, 0, { sh: '#2b2529' }).ball(0.03, 0.03, 0.03, '#e8c85e', 0.80, 0.98, -0.38, { s: 8, s2: 6, line: 0.4 });
  K.box(0.18, 0.05, 0.05, dark(col, 0.8), 1.86, 0.42, 0, { line: 0.6 }).box(0.18, 0.05, 0.05, dark(col, 0.8), -1.86, 0.42, 0, { line: 0.6 });
  K.box(0.03, 0.13, 0.44, '#f2eee2', 1.94, 0.62, 0, { line: 0.5 }).box(0.03, 0.13, 0.44, '#f2eee2', -1.94, 0.62, 0, { line: 0.5 });
  for (const s of [-1, 1]) K.box(0.04, 0.09, 0.20, '#b8322c', -1.95, 0.74, s * 0.58, { line: 0.5 });
  K.build(root);
  const wheelG = [];
  for (const s of [-1, 1]) for (const wx of [-1.25, 1.25]) { const g = wheel(wx, 0.33, s * 0.80, 0.33, 0.17); root.add(g); wheelG.push({ g, front: wx > 0 }); }
  root.add(shapedPane([[-1.046, 0.96], [0.80, 0.96], [0.715, 1.18], [-0.94, 1.18]], 0.72, 0.40, 1.06)).add(shapedPane([[-1.046, 0.96], [0.80, 0.96], [0.715, 1.18], [-0.94, 1.18]], -0.72, 0.40, 1.06));
  { const ws = pane(1.26, 0.37, 0.80, 1.15, 0, { ry: Math.PI / 2 }); ws.rotation.set(0, Math.PI / 2, 0); ws.rotateOnWorldAxis(new THREE.Vector3(0, 0, 1), 0.38); root.add(ws);
    const rw = pane(1.26, 0.39, -1.02, 1.16, 0, { ry: Math.PI / 2 }); rw.rotation.set(0, Math.PI / 2, 0); rw.rotateOnWorldAxis(new THREE.Vector3(0, 0, 1), -0.45); root.add(rw); }
  { const sw = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.022, 6, 18), mat('#26282e', { fig: 1, rim: 0 })); sw.position.set(0.72, 0.96, 0.38); sw.rotation.y = Math.PI / 2; sw.rotation.x = 0.4; sw.castShadow = true; root.add(sw); steeringHub(root, [0.72, 0.96, 0.38], sw.quaternion.clone()); }
  const setLamps = lampPair(root, 1.93, 0.72, [-0.55, 0.55], 0.10, o.lamps === true);
  const roll = a => { for (const w of wheelG) w.g.rotation.z = -(+a || 0); };
  const steer = a => { for (const w of wheelG) if (w.front) w.g.rotation.y = +a || 0; };
  roll(o.roll || 0); steer(o.steer || 0);
  return { root, grip: [-0.20, 0.84, 0.88], roll, steer, lamps: setLamps, setLamps };
}
// van: an ice cream van 4.4 m, tall, serving hatch with a striped awning and a big cone on the roof; open(k) lifts the hatch flap
export function van(o = {}) { const root = group(), K = kit({ line: 0.9 }), cream = '#f2ead8', pink = '#e88aa8', psh = dark(pink, 0.76);
  K.box(4.15, 0.55, 1.78, pink, -0.08, 0.62, 0, { sh: psh }).box(4.15, 0.10, 1.82, cream, -0.08, 0.94, 0, { line: 0.6 });
  K.box(2.95, 1.58, 1.82, cream, -0.62, 1.78, 0, { sh: '#c9bfa4' }).box(3.00, 0.12, 1.88, pink, -0.62, 2.62, 0, { sh: psh });
  K.shape([[0.85, 0.92], [1.35, 0.92], [1.85, 0.82], [2.08, 0.62], [2.10, 0.30], [0.85, 0.30]], 1.76, pink, 0, 0, 0, { sh: psh });
  K.box(0.95, 0.45, 1.58, pink, 1.30, 1.12, 0, { sh: psh, line: 0.6 }).box(1.05, 0.09, 1.66, cream, 1.28, 1.96, 0, { line: 0.6 }).box(0.08, 0.64, 1.58, pink, 0.90, 1.65, 0, { sh: psh, line: 0.5 });
  for (const s of [-1, 1]) { K.box(0.08, 0.62, 0.08, pink, 1.70, 1.64, s * 0.75, { rz: 0.25, sh: psh }).box(0.08, 0.62, 0.08, pink, 0.94, 1.64, s * 0.75, { sh: psh });
    K.box(0.42, 0.10, 0.50, '#7a4a56', 1.18, 1.08, s * 0.38, { sh: '#5e3842' }).box(0.16, 0.72, 0.50, '#5e3842', 1.05, 1.42, s * 0.38, { rz: -0.12, sh: '#46303a' }); }
  K.box(0.24, 0.14, 1.42, '#3a3236', 1.64, 1.30, 0, { sh: '#2b2529' });
  K.add(new THREE.TorusGeometry(0.16, 0.02, 6, 16), '#26282e', 1.48, 1.44, 0.38, { ry: Math.PI / 2, rx: 0.4 });
  for (const s of [-1, 1]) { K.box(0.95, 0.72, 0.03, dark(pink, 0.9), 1.30, 0.62, s * 0.905, { line: 0.6 }).box(0.15, 0.03, 0.04, '#26282e', 0.92, 0.86, s * 0.93, { line: 0.5 });
    for (const wx of [-1.55, 1.55]) K.cyl(0.40, 0.40, 0.03, '#17191e', wx, 0.40, s * 0.90, { rx: Math.PI / 2, s: 18, line: 0.5 }); }
  K.box(2.30, 0.95, 0.06, '#4a3428', -0.75, 1.62, 0.86, { line: 0.6 });
  K.box(2.20, 0.85, 0.03, '#6e4f3a', -0.75, 1.62, 0.78, { line: 0.4 });
  K.box(2.45, 0.06, 0.42, '#e8e2d4', -0.75, 1.10, 1.02, { sh: '#b8b2a4' });
  for (let i = 0; i < 3; i++) K.cyl(0.09, 0.07, 0.16, ['#a8d8e8', '#f2c8d8', '#e8f0c8'][i], -1.55 + i * 0.55, 1.21, 1.00, { s: 10, line: 0.5 });
  K.box(0.55, 0.75, 0.03, '#f7f3e8', -1.85, 1.55, 0.93, { line: 0.5 });
  for (let i = 0; i < 4; i++) K.box(0.42 - (i % 2) * 0.12, 0.025, 0.012, ['#e88aa8', '#8aa0b8', '#c9b088', '#8aa0b8'][i], -1.85, 1.78 - i * 0.16, 0.95, { line: 0 });
  K.ball(0.055, 0.055, 0.055, '#f2d38a', -1.55, 1.34, 1.00, { s: 8, s2: 6 }).ball(0.045, 0.045, 0.045, '#e88aa8', -0.95, 1.33, 1.00, { s: 8, s2: 6 });
  K.box(0.20, 0.05, 0.05, '#8a8474', 2.08, 0.42, 0, { line: 0.6 }).box(0.20, 0.05, 0.05, '#8a8474', -2.08, 0.42, 0, { line: 0.6 });
  K.cyl(0.34, 0.36, 0.06, '#a8743c', -0.85, 2.70, 0, { s: 16, line: 0.6 });
  K.add(new THREE.CylinderGeometry(0.06, 0.31, 0.52, 14), '#d9a05e', -0.85, 3.00, 0, { rz: 0.12, sh: '#a8743c' });
  K.ball(0.29, 0.25, 0.29, '#f2a8c0', -0.88, 3.32, 0, { sh: '#c47f9a' }).ball(0.19, 0.16, 0.19, '#f7f0e0', -0.82, 3.54, 0, { sh: '#cfc3a8' }).ball(0.055, 0.055, 0.055, '#c0392b', -0.82, 3.68, 0, { s: 8, s2: 6, line: 0.5 });
  K.box(0.03, 0.55, 1.20, '#35506e', -2.10, 1.98, 0, { line: 0.5 }).box(0.03, 1.45, 0.035, dark(pink, 0.85), -2.10, 1.75, -0.48, { line: 0.4 }).box(0.03, 1.45, 0.035, dark(pink, 0.85), -2.10, 1.75, 0.48, { line: 0.4 });
  for (const s of [-1, 1]) K.box(0.04, 0.16, 0.22, '#b8322c', -2.11, 0.78, s * 0.62, { line: 0.5 });
  K.box(0.03, 0.14, 0.44, '#f2eee2', -2.11, 1.02, 0, { line: 0.5 });
  K.build(root);
  const hatchG = group(-0.75, 2.12, 0.93); root.add(hatchG); const H = kit({ line: 0.9 });
  H.box(2.34, 0.98, 0.045, pink, 0, -0.49, 0.02, { sh: psh }).box(2.10, 0.10, 0.02, cream, 0, -0.88, 0.05, { line: 0.5 }).ball(0.05, 0.05, 0.05, '#f2ead8', -0.85, -0.30, 0.07, { s: 8, s2: 6 }).ball(0.05, 0.05, 0.05, '#8ec8e8', 0.85, -0.30, 0.07, { s: 8, s2: 6 });
  for (let i = 0; i < 5; i++) H.box(0.36, 0.16, 0.015, i % 2 ? cream : pink, -0.72 + i * 0.36, -0.72, 0.05, { line: 0.4 });
  H.build(hatchG);
  const A = kit(); for (let i = 0; i < 8; i++) { const c = i % 2 ? '#f7f0e0' : '#d94f70'; A.box(0.30, 0.035, 0.62, c, -1.68 + i * 0.30, 2.30, 1.18, { rx: 0.55, line: 0.6 }); A.ball(0.045, 0.045, 0.045, c, -1.68 + i * 0.30, 2.16, 1.42, { s: 7, s2: 5, line: 0.4 }); } A.build(root);
  for (const s of [-1, 1]) for (const wx of [-1.55, 1.55]) { const g = wheel(wx, 0.36, s * 0.88, 0.36, 0.18); root.add(g); }
  root.add(shapedPane([[0.96, 1.365], [1.71, 1.365], [1.57, 1.895], [0.96, 1.895]], 0.77, 1.32, 1.63, 0.34)).add(shapedPane([[0.96, 1.365], [1.71, 1.365], [1.57, 1.895], [0.96, 1.895]], -0.77, 1.32, 1.63, 0.34));
  { const ws = pane(1.30, 0.50, 1.74, 1.62, 0, { ry: Math.PI / 2 }); ws.rotation.set(0, Math.PI / 2, 0); ws.rotateOnWorldAxis(new THREE.Vector3(0, 0, 1), 0.25); root.add(ws); }
  steeringHub(root, [1.48, 1.44, 0.38], new THREE.Quaternion().setFromEuler(new THREE.Euler(0.4, Math.PI / 2, 0, 'YXZ')));
  const setLamps = lampPair(root, 2.13, 0.78, [-0.62, 0.62], 0.11, o.lamps === true);
  const open = k => { hatchG.rotation.x = -1.12 * clamp01(k === true ? 1 : k); };
  open(o.open === undefined ? 1 : o.open);
  return { root, grip: [-1.40, 1.13, 1.16], open, lamps: setLamps, setLamps };
}
// motorbike: 2.1 m, a seat at 0.82 m (the number seat), handlebar for two hands
export function motorbike(o = {}) { const root = group(), K = kit({ line: 0.9 }), col = o.col || '#b8322c', sh = dark(col, 0.72), seat = 0.82;
  for (const wx of [-0.71, 0.71]) { K.add(new THREE.TorusGeometry(0.265, 0.058, 8, 22), '#1e2126', wx, 0.32, 0, { sh: '#0f1114' }).add(new THREE.TorusGeometry(0.205, 0.018, 6, 20), '#c9ccd2', wx, 0.32, 0, { line: 0.5 });
    K.cyl(0.045, 0.045, 0.10, '#8a9096', wx, 0.32, 0, { rx: Math.PI / 2, s: 10 });
    for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; K.rod([wx, 0.32, 0], [wx + Math.cos(a) * 0.20, 0.32 + Math.sin(a) * 0.20, 0], 0.007, '#b9bec4', { s: 4, line: 0.3 }); } }
  K.add(new THREE.TorusGeometry(0.34, 0.030, 6, 14, Math.PI * 0.95), '#2b2e33', -0.71, 0.32, 0, { rz: 0.10 });
  K.add(new THREE.TorusGeometry(0.34, 0.030, 6, 14, Math.PI * 0.9), col, 0.71, 0.32, 0, { rz: 0.25, sh });
  K.rod([0.71, 0.32, -0.055], [0.52, 0.98, -0.04], 0.022, '#b9bec4', { s: 8 }).rod([0.71, 0.32, 0.055], [0.52, 0.98, 0.04], 0.022, '#b9bec4', { s: 8 });
  K.rod([0.52, 0.96, 0], [0.10, 0.78, 0], 0.030, col, { s: 8 }).rod([0.10, 0.78, 0], [-0.35, 0.80, 0], 0.028, col, { s: 8 });
  K.rod([0.05, 0.74, 0], [-0.10, 0.34, 0], 0.026, col, { s: 8 }).rod([-0.10, 0.34, 0], [-0.71, 0.32, 0], 0.018, '#565b62', { s: 7 }).rod([-0.18, 0.42, 0], [-0.68, 0.80, 0], 0.018, col, { s: 7 });
  K.ball(0.24, 0.105, 0.135, col, 0.22, 0.82, 0, { sh, s: 20, s2: 12 }).cyl(0.028, 0.028, 0.025, '#2b2d33', 0.26, 0.93, 0, { s: 10, line: 0.5 }).box(0.26, 0.05, 0.20, dark(col, 0.85), 0.14, 0.74, 0, { line: 0.5 });
  K.ball(0.21, 0.065, 0.095, '#2b211c', -0.32, seat + 0.01, 0, { sh: '#171210', s: 18, s2: 10 }).box(0.30, 0.045, 0.15, '#2b211c', -0.42, seat - 0.025, 0, { rz: 0.10, line: 0.6 });
  K.box(0.34, 0.16, 0.17, dark(col, 0.8), 0.05, 0.66, 0, { sh: dark(col, 0.65), line: 0.6 });
  K.box(0.28, 0.26, 0.20, '#3a3f46', -0.02, 0.48, 0, { sh: '#26292f' }).cyl(0.08, 0.08, 0.24, '#8a9096', -0.02, 0.48, 0, { rz: Math.PI / 2, s: 12 });
  K.rod([-0.16, 0.38, 0.08], [-0.36, 0.27, 0.12], 0.020, '#c9ccd2', { s: 8 }).cyl(0.045, 0.038, 0.30, '#c9ccd2', -0.50, 0.25, 0.13, { rz: Math.PI / 2, s: 10, sh: '#8a9096' });
  K.rod([0.51, 1.04, -0.32], [0.51, 1.06, 0.32], 0.018, '#3a3d42', { s: 8 }).rod([0.51, 1.06, -0.32], [0.45, 1.08, -0.38], 0.016, '#26282e', { s: 7 }).rod([0.51, 1.06, 0.32], [0.45, 1.08, 0.38], 0.016, '#26282e', { s: 7 });
  K.cyl(0.019, 0.019, 0.14, '#1c1c20', 0.46, 1.07, -0.345, { rx: Math.PI / 2, s: 8 }).cyl(0.019, 0.019, 0.14, '#1c1c20', 0.46, 1.07, 0.345, { rx: Math.PI / 2, s: 8 });
  K.rod([0.52, 0.98, 0], [0.51, 1.04, 0], 0.02, '#3a3d42', { s: 7 });
  K.rod([0.57, 0.82, 0], [0.63, 0.82, 0], 0.016, '#3a3d42', { s: 7 }).cyl(0.080, 0.090, 0.09, '#e8e2c8', 0.62, 0.82, 0, { rz: Math.PI / 2, s: 14, line: 0.6 }).cyl(0.095, 0.06, 0.07, '#26282e', 0.57, 0.82, 0, { rz: Math.PI / 2, s: 14 });
  K.box(0.16, 0.20, 0.03, '#f2eee2', -0.78, 0.62, 0, { rz: 0.35, line: 0.5 }).box(0.05, 0.13, 0.04, '#b8322c', -0.88, 0.78, 0, { rz: 0.35, line: 0.5 });
  K.rod([-0.34, 0.38, 0.06], [-0.46, 0.02, 0.24], 0.013, '#565b62', { s: 6 }).box(0.09, 0.02, 0.07, '#2b2d33', -0.48, 0.015, 0.26, { line: 0.5 });
  K.build(root);
  return { root, grip: [0.46, 1.07, 0.345], seat, seatAt: [-0.34, seat + 0.04, 0] };
}
// bicycle: 1.7 m, a saddle at 0.98 m (the number seat), handlebar for two hands
export function bicycle(o = {}) { const root = group(), K = kit({ line: 0.7 }), col = o.col || '#2e6e5e', sh = dark(col, 0.72), seat = 0.98;
  for (const wx of [-0.51, 0.51]) { K.add(new THREE.TorusGeometry(0.315, 0.026, 6, 24), '#23262c', wx, 0.34, 0); K.add(new THREE.TorusGeometry(0.285, 0.010, 5, 24), '#c9ccd2', wx, 0.34, 0, { line: 0.4 });
    K.cyl(0.035, 0.035, 0.07, '#8a9096', wx, 0.34, 0, { rx: Math.PI / 2, s: 10 });
    for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; K.rod([wx, 0.34, 0], [wx + Math.cos(a) * 0.28, 0.34 + Math.sin(a) * 0.28, 0], 0.004, '#b9bec4', { s: 4, line: 0.3 }); }
    K.add(new THREE.TorusGeometry(0.345, 0.012, 5, 16, Math.PI * 0.85), '#3a3d42', wx, 0.34, 0, { rz: 0.18, line: 0.5 }); }
  K.rod([-0.28, 0.92, 0], [-0.08, 0.40, 0], 0.020, col, { s: 8 }).rod([-0.08, 0.40, 0], [0.42, 0.88, 0], 0.020, col, { s: 8 }).rod([0.42, 0.88, 0], [-0.26, 0.90, 0], 0.020, col, { s: 8 }).rod([-0.26, 0.90, 0], [-0.28, 0.92, 0], 0.014, col, { s: 7 });
  K.rod([-0.08, 0.40, 0], [0.51, 0.34, 0], 0.014, col, { s: 7 }).rod([-0.08, 0.40, -0.03], [-0.51, 0.34, -0.03], 0.012, col, { s: 7 }).rod([-0.08, 0.40, 0.03], [-0.51, 0.34, 0.03], 0.012, col, { s: 7 });
  K.rod([0.44, 0.86, 0], [0.51, 0.34, 0], 0.016, '#8a9096', { s: 7 }).rod([-0.28, 0.90, 0], [-0.28, 0.98, 0], 0.014, '#8a9096', { s: 7 });
  K.ball(0.13, 0.035, 0.075, '#6e4a30', -0.30, seat + 0.01, 0, { sh: '#4c3020' }).box(0.16, 0.025, 0.09, '#6e4a30', -0.38, seat - 0.015, 0, { rz: 0.12, line: 0.5 });
  K.rod([0.44, 0.90, 0], [0.48, 1.00, 0], 0.016, '#8a9096', { s: 7 }).rod([0.48, 1.00, -0.22], [0.48, 1.015, 0.22], 0.013, '#3a3d42', { s: 7 }).rod([0.48, 1.01, -0.22], [0.42, 1.03, -0.27], 0.013, '#26282e', { s: 6 }).rod([0.48, 1.01, 0.22], [0.42, 1.03, 0.27], 0.013, '#26282e', { s: 6 });
  K.cyl(0.018, 0.018, 0.09, '#1c1c20', 0.425, 1.025, -0.25, { rx: Math.PI / 2, s: 8 }).cyl(0.018, 0.018, 0.09, '#1c1c20', 0.425, 1.025, 0.25, { rx: Math.PI / 2, s: 8 });
  K.cyl(0.085, 0.085, 0.02, '#565b62', -0.08, 0.40, 0.02, { rx: Math.PI / 2, s: 16 }).rod([-0.08, 0.40, 0.05], [0.02, 0.30, 0.10], 0.012, '#3a3d42', { s: 6 }).rod([-0.08, 0.40, 0.05], [-0.18, 0.52, 0.10], 0.012, '#3a3d42', { s: 6 }).box(0.09, 0.02, 0.07, '#26282e', 0.04, 0.28, 0.11, { line: 0.5 }).box(0.09, 0.02, 0.07, '#26282e', -0.20, 0.54, 0.11, { line: 0.5 });
  K.box(0.22, 0.015, 0.10, '#8a6a48', -0.58, 0.68, 0, { rz: 0.05, line: 0.5 }).rod([-0.51, 0.34, 0], [-0.56, 0.64, 0], 0.010, '#6e747c', { s: 6 });
  K.rod([-0.16, 0.38, 0.06], [-0.02, 0.02, 0.22], 0.011, '#565b62', { s: 6 }).box(0.08, 0.018, 0.06, '#2b2d33', 0, 0.015, 0.235, { line: 0.5 });
  K.build(root);
  return { root, grip: [0.425, 1.025, 0.25], seat, seatAt: [-0.30, seat + 0.03, 0] };
}
// piano: an upright piano 1.5 m wide, keys showing, its lid open; open(k) folds the lid back shut at 0
export function piano(o = {}) { const root = group(), K = kit({ line: 0.9 }), col = o.col || '#6b4230', sh = dark(col, 0.72);
  K.box(1.50, 1.22, 0.56, col, 0, 0.68, -0.04, { sh }).box(1.54, 0.07, 0.60, dark(col, 0.86), 0, 1.32, -0.04, { sh: dark(col, 0.7) });
  K.box(1.34, 0.58, 0.04, '#5a4034', 0, 0.38, 0.26, { sh: '#3e2c24', line: 0.7 }).box(1.20, 0.42, 0.02, '#43302a', 0, 0.38, 0.285, { line: 0.5 });
  K.box(1.30, 0.66, 0.03, '#8a6a4c', 0, 0.98, 0.245, { sh: '#6e5240', line: 0.6 });
  for (const x of [-0.28, 0, 0.28]) K.box(0.05, 0.62, 0.02, '#c9a24a', x, 0.98, 0.265, { line: 0.4 });
  K.box(1.36, 0.10, 0.05, col, 0, 0.12, 0.28, { line: 0.6 });
  for (const s of [-1, 1]) { K.box(0.14, 0.10, 0.50, col, s * 0.68, 0.08, 0, { sh }).cyl(0.035, 0.035, 0.05, '#26282e', s * 0.68, 0.035, 0.18, { rx: Math.PI / 2, s: 10 }).cyl(0.035, 0.035, 0.05, '#26282e', s * 0.68, 0.035, -0.22, { rx: Math.PI / 2, s: 10 }); }
  for (let i = 0; i < 3; i++) K.box(0.07, 0.025, 0.10, '#c9a24a', -0.10 + i * 0.10, 0.10, 0.32, { line: 0.5 });
  K.box(1.36, 0.12, 0.30, col, 0, 0.68, 0.30, { sh }); K.box(1.28, 0.045, 0.34, '#f7f2e4', 0, 0.745, 0.32, { line: 0.6 });
  for (let i = 0; i < 28; i++) K.box(0.038, 0.008, 0.10, '#f7f2e4', -0.60 + i * 0.0445, 0.770, 0.42, { line: 0.4 });
  for (const [gx, n] of [[-0.52, 2], [-0.30, 3], [-0.06, 2], [0.16, 3], [0.40, 2], [0.58, 2]]) for (let i = 0; i < n; i++) K.box(0.026, 0.030, 0.065, '#1c1a1c', gx + i * 0.045, 0.782, 0.35, { line: 0.4 });
  for (const s of [-1, 1]) K.box(0.12, 0.14, 0.36, col, s * 0.69, 0.72, 0.32, { sh });
  K.box(0.56, 0.23, 0.02, '#f7f2e4', -0.10, 1.00, 0.33, { rx: -0.30, line: 0.5 });
  for (let i = 0; i < 3; i++) K.box(0.44, 0.014, 0.01, '#6e7a88', -0.10, 0.95 + i * 0.06, 0.345, { rx: -0.30, line: 0 });
  K.build(root);
  const lidG = group(0, 1.28, 0.26); root.add(lidG); const L = kit({ line: 0.9 });
  L.box(1.44, 0.54, 0.045, col, 0, -0.27, 0, { sh }).box(1.28, 0.38, 0.015, dark(col, 0.88), 0, -0.27, 0.03, { line: 0.5 });
  for (const x of [-0.45, 0, 0.45]) L.box(0.035, 0.36, 0.012, '#c9a24a', x, -0.27, 0.040, { line: 0.4 });
  L.build(lidG);
  const open = k => { lidG.rotation.x = -2.15 * clamp01(k === true ? 1 : k); };
  open(o.open === undefined ? 1 : o.open);
  return { root, grip: [0.69, 0.74, 0.42], open };
}
function tvScreen(K, w, h, col, x, y, z) { K.box(w * 0.86, h * 0.82, 0.014, col, x, y, z, { line: 0.5 }).box(w * 0.20, h * 0.055, 0.004, '#b8ccd8', x - w * 0.14, y + h * 0.16, z + 0.010, { rz: 0.45, line: 0 }); }
// televisions: three flat sets stacked, screens out, each standing in its cardboard box; grip on the side handhold of the middle box
export function televisions(o = {}) { const root = group(), K = kit({ line: 0.9 }), card = '#b98d5f', csh = '#8a683f';
  const units = [[0.98, 0.36, 0.07, 0.02], [0.92, 0.38, 0.45, -0.02], [0.86, 0.40, 0.83, 0.015]];
  for (const [w, h, base, off] of units) { const cy = base + h / 2;
    K.box(w, h, 0.050, '#262a31', off, cy, 0, { sh: '#14171c' });
    tvScreen(K, w, h, '#35506e', off, cy + 0.03, 0.030);
    K.box(w + 0.05, 0.15, 0.085, card, off, base + 0.055, 0.01, { sh: csh }).box(w + 0.05, 0.03, 0.10, '#cdaa78', off, base + 0.135, 0.01, { line: 0.5 });
    K.box(0.03, 0.15, 0.24, card, off - w / 2 - 0.015, base + 0.19, 0, { rz: 0.35, line: 0.5 }).box(0.03, 0.15, 0.24, card, off + w / 2 + 0.015, base + 0.19, 0, { rz: -0.35, line: 0.5 });
    K.box(0.10, 0.025, 0.012, '#14171c', off + w * 0.28, cy - h * 0.40, 0.032, { line: 0.4 }).cyl(0.012, 0.012, 0.01, '#b8322c', off - w * 0.34, cy - h * 0.40, 0.034, { rx: Math.PI / 2, s: 8, line: 0.4 }); }
  K.box(0.98, 0.05, 0.34, card, 0.02, 0.025, 0, { sh: csh }).box(0.03, 0.055, 0.16, '#3a2d1e', 0.47, 0.51, 0.01, { line: 0.5 });
  K.box(0.28, 0.05, 0.012, '#8a683f', -0.18, 0.13, 0.058, { rz: 0.15, line: 0 }).box(0.20, 0.04, 0.012, '#f0e6ce', 0.18, 0.51, 0.058, { rz: -0.2, line: 0.4 });
  K.build(root);
  return { root, grip: [0.49, 0.51, 0.01] };
}
// television: one flat set on a stand; o.show is a colour or a canvas texture for its picture area, show(x) changes it
export function television(o = {}) { const root = group(), K = kit({ line: 0.9 });
  K.box(1.06, 0.62, 0.055, '#262a31', 0, 0.66, 0, { sh: '#14171c' }).box(0.18, 0.36, 0.10, '#2e333b', 0, 0.20, -0.02, { line: 0.6 });
  for (const s of [-1, 1]) K.box(0.44, 0.035, 0.075, '#2e333b', s * 0.30, 0.018, 0.05, { ry: -s * 0.22, sh: '#1c1f24', line: 0.6 });
  K.box(1.06, 0.055, 0.058, '#171a1f', 0, 0.37, 0.001, { line: 0.5 });
  for (let i = 0; i < 4; i++) K.box(0.045, 0.018, 0.012, '#565d66', 0.22 + i * 0.07, 0.37, 0.032, { line: 0.4 });
  K.cyl(0.011, 0.011, 0.012, '#b8322c', -0.42, 0.37, 0.032, { rx: Math.PI / 2, s: 8, line: 0.4 });
  K.build(root);
  const scr = new THREE.Mesh(new THREE.PlaneGeometry(0.94, 0.50), mat('#2e4a66', { fig: 1, rim: 0 }));
  scr.position.set(0, 0.69, 0.030); root.add(scr);
  const show = v => { if (v && typeof v === 'object') { scr.material.uniforms.uMap.value = v; scr.material.uniforms.uMapMode.value = 1; scr.material.uniforms.uColor.value.set('#ffffff'); } else if (typeof v === 'string' && v) { scr.material.uniforms.uMapMode.value = 0; scr.material.uniforms.uColor.value.set(v); } };
  if (o.show !== undefined) show(o.show);
  return { root, grip: [0.53, 0.66, 0.02], show, picture: show };
}
// pram: 1 m of bassinet on four wheels, a hood over the head end, a faceless bundle inside, push handle for the grip
export function pram(o = {}) { const root = group(), K = kit({ line: 0.9 }), col = o.col || '#8fb8c9', sh = dark(col, 0.74);
  K.ball(0.44, 0.20, 0.26, col, 0, 0.60, 0, { sh });
  { const g = new THREE.CylinderGeometry(0.30, 0.30, 0.025, 20); g.scale(1.42, 1, 0.88); K.add(g, '#2e3d46', 0, 0.76, 0, { line: 0.5 }); }
  { const g = new THREE.TorusGeometry(0.30, 0.024, 6, 22); g.rotateX(Math.PI / 2); g.scale(1.42, 1, 0.88); K.add(g, dark(col, 0.86), 0, 0.78, 0); }
  const hoodG = group(-0.26, 0.76, 0); root.add(hoodG); const H = kit({ line: 0.9 });
  { const g = new THREE.SphereGeometry(0.285, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2); g.scale(1.12, 1.0, 0.92); H.add(g, dark(col, 0.9), 0, 0.02, 0, { sh: dark(col, 0.68) }); }
  for (const zz of [-0.16, 0, 0.16]) { const sc = Math.sqrt(Math.max(0.05, 1 - (zz / 0.262) * (zz / 0.262))), pts = [-0.85, -0.45, 0, 0.45, 0.85].map(t => [t * 0.319 * sc, 0.02 + 0.285 * sc * Math.sqrt(1 - t * t), zz]);
    for (let i = 0; i < pts.length - 1; i++) H.rod(pts[i], pts[i + 1], 0.008, '#3a3d42', { s: 5 }); }
  H.build(hoodG); hoodG.rotation.z = 0.16;
  K.ball(0.17, 0.085, 0.115, '#f7f0e0', 0.08, 0.80, 0, { sh: '#d8cbb2' }).ball(0.075, 0.055, 0.075, '#fbf6ea', -0.04, 0.855, 0, { sh: '#e2d4b8' });
  K.box(0.07, 0.10, 0.21, '#e8a8b8', 0.14, 0.81, 0, { rz: 0.08, line: 0.5 }).box(0.05, 0.05, 0.06, '#e8a8b8', -0.04, 0.90, 0, { rz: 0.4, line: 0.4 });
  K.rod([-0.30, 0.52, -0.12], [-0.34, 0.30, -0.20], 0.014, '#8a9096', { s: 7 }).rod([-0.30, 0.52, 0.12], [-0.34, 0.30, 0.20], 0.014, '#8a9096', { s: 7 }).rod([0.30, 0.52, -0.12], [0.32, 0.28, -0.18], 0.014, '#8a9096', { s: 7 }).rod([0.30, 0.52, 0.12], [0.32, 0.28, 0.18], 0.014, '#8a9096', { s: 7 });
  K.rod([-0.48, 0.62, -0.14], [-0.52, 1.00, -0.20], 0.016, '#8a9096', { s: 8 }).rod([-0.48, 0.62, 0.14], [-0.52, 1.00, 0.20], 0.016, '#8a9096', { s: 8 }).rod([-0.52, 1.00, -0.24], [-0.52, 1.02, 0.24], 0.018, '#3a2e26', { s: 8 });
  K.build(root);
  for (const s of [-1, 1]) { root.add(wheel(-0.30, 0.185, s * 0.25, 0.185, 0.045)); root.add(wheel(0.32, 0.135, s * 0.24, 0.135, 0.04)); }
  return { root, grip: [-0.52, 1.01, 0.16] };
}
// ladder: 4 m of rails and rungs with its feet on the floor, top leaning back by o.lean radians; grip on a rung at hand height
export function ladder(o = {}) { const root = group(), K = kit({ line: 0.8 }), lean0 = o.lean === undefined ? 0.16 : +o.lean || 0;
  for (const s of [-1, 1]) K.box(0.11, 0.035, 0.20, '#3a3d42', s * 0.23, 0.018, 0.30, { line: 0.6 });
  K.build(root);
  const lg = group(0, 0.03, 0.30); root.add(lg); const L = kit({ line: 0.8 });
  for (const s of [-1, 1]) L.box(0.055, 4.0, 0.032, '#b4b8bc', s * 0.23, 2.0, 0, { sh: '#7e848a' });
  for (let i = 0; i < 13; i++) { const y = 0.30 + i * 0.28; L.cyl(0.017, 0.017, 0.46, '#8a9096', 0, y, 0, { rz: Math.PI / 2, s: 8, sh: '#5e646a' }); }
  L.box(0.52, 0.05, 0.04, '#3a3d42', 0, 3.97, 0, { line: 0.6 }).box(0.52, 0.04, 0.04, '#3a3d42', 0, 0.06, 0, { line: 0.6 });
  for (const s of [-1, 1]) L.box(0.075, 0.14, 0.045, '#26282e', s * 0.23, 3.94, 0.01, { line: 0.5 });
  L.build(lg);
  const grip = [0.12, 1.15, -0.18];
  const lean = a => { const q = +a || 0; lg.rotation.x = -q; const d = 1.14; grip[0] = 0.12; grip[1] = 0.03 + d * Math.cos(q); grip[2] = 0.30 - d * Math.sin(q); };
  lean(lean0);
  return { root, grip, lean, open: k => lean(lean0 * clamp01(k === true ? 1 : k)) };
}
// suitcase: 0.7 m rolling case with its pull-out handle up and two wheels; grip on the handle bar. open(k) slides the handle
export function suitcase(o = {}) { const root = group(), K = kit({ line: 0.8 }), col = o.col || '#4d5e6e', sh = dark(col, 0.76);
  K.box(0.40, 0.50, 0.19, col, 0, 0.34, 0, { sh }).box(0.36, 0.44, 0.015, dark(col, 0.9), 0, 0.34, 0.10, { line: 0.6 });
  K.box(0.405, 0.035, 0.195, dark(col, 0.78), 0, 0.34, 0, { line: 0.5 }).box(0.36, 0.03, 0.02, '#2e2a26', 0, 0.605, -0.055, { line: 0.5 });
  for (const x of [-0.11, 0.11]) K.box(0.028, 0.50, 0.20, '#2e2a26', x, 0.34, 0, { line: 0.5 });
  K.box(0.07, 0.11, 0.012, '#f0e8e0', 0.11, 0.46, 0.105, { rz: 0.35, line: 0.4 }).box(0.045, 0.008, 0.014, '#8aa0b8', 0.11, 0.48, 0.106, { rz: 0.35, line: 0 }).cyl(0.016, 0.016, 0.012, '#e8c85e', -0.10, 0.24, 0.105, { rx: Math.PI / 2, s: 10, line: 0.4 });
  for (const s of [-1, 1]) { K.cyl(0.065, 0.065, 0.045, '#1c1c20', s * 0.17, 0.065, -0.085, { rz: Math.PI / 2, s: 12 }).cyl(0.022, 0.022, 0.05, '#9aa0a6', s * 0.17, 0.065, -0.085, { rz: Math.PI / 2, s: 10 }); K.box(0.04, 0.09, 0.07, '#26282e', s * 0.09, 0.045, 0.05, { line: 0.5 }); }
  K.build(root);
  const hg = group(0, 0.46, -0.055); root.add(hg); const H = kit({ line: 0.6 });
  H.rod([-0.065, -0.10, 0], [-0.065, 0.20, 0], 0.008, '#c9ccd2', { s: 6 }).rod([0.065, -0.10, 0], [0.065, 0.20, 0], 0.008, '#c9ccd2', { s: 6 }).box(0.18, 0.020, 0.026, '#26282e', 0, 0.225, 0, { line: 0.6 });
  H.build(hg);
  const grip = [0, 0.685, -0.055];
  const open = k => { const q = k === true ? 1 : k === undefined ? 1 : clamp01(k); hg.position.y = 0.36 + 0.10 * q; grip[1] = hg.position.y + 0.225; };
  open(o.open === undefined ? 1 : o.open);
  return { root, grip, open, extend: open };
}
export const ALL_STREET = { car, van, motorbike, bicycle, piano, televisions, television, pram, ladder, suitcase };
