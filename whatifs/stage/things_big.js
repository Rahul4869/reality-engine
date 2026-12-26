// THINGS_BIG: the large things that stand on the floor (or float where they belong). Each returns {root, grip} in the thing's own metres, like things.js, and is entered in things.js ALL the same way. Lit like the figures. See docs/CURRENT/SYSTEM.md.
import * as THREE from 'three';
import { mat } from './ink.js'; import { drawTex } from './shapes.js'; import { Kit, group, dark } from './stock.js';
const kit = (o = {}) => new Kit({ fig: 1, rim: 0, line: 0.8, nosolid: true, ...o });
const S = { s: 10, s2: 6 };
const oct = (r, n = 8) => Array.from({ length: n }, (_, i) => { const a = (i + 0.5) / n * Math.PI * 2; return [Math.cos(a) * r, Math.sin(a) * r]; });
// ---- canoe: an open white hull 3.6 m long (outer and inner shells joined at the rim, so one looks into it), brass caps at both ends,
// two benches, ribs and floor slats inside with room for one who sits between them; loop(point) draws the red rope loop tight to that point at the nose, open(k) lifts it
export function canoe(o = {}) {
  const root = group(), K = kit({ line: 0.9 }), col = o.col || '#f4f1e8', N = 14, hw = t => Math.max(0.018, 0.46 * Math.pow(Math.sin(Math.PI * Math.min(0.985, Math.max(0.015, t))), 0.65)), topY = t => 0.34 + 0.15 * Math.pow(Math.abs(t * 2 - 1), 3), botY = t => 0.02 + 0.17 * Math.pow(Math.abs(t * 2 - 1), 2.5);
  const outer = t => { const w = hw(t), tp = topY(t), bt = botY(t), md = (tp + bt) / 2; return [[-w, tp], [-w * 0.96, md], [-w * 0.62, bt + 0.03], [0, bt], [w * 0.62, bt + 0.03], [w * 0.96, md], [w, tp]]; };
  const inner = t => { const w = Math.max(0.012, hw(t) - 0.045), tp = topY(t) - 0.015, bt = botY(t) + 0.045, md = (tp + bt) / 2; return [[-w, tp], [-w * 0.96, md + 0.01], [-w * 0.62, bt + 0.01], [0, bt], [w * 0.62, bt + 0.01], [w * 0.96, md + 0.01], [w, tp]]; };
  const shell = (fn, flip) => { const pos = [], idx = [], M = 7; for (let i = 0; i <= N; i++) { const t = i / N, x = -1.8 + 3.6 * t; for (const p of fn(t)) pos.push(x, p[1], p[0]); } for (let i = 0; i < N; i++) for (let j = 0; j < M - 1; j++) { const a = i * M + j, b = a + 1, c = (i + 1) * M + j, d = c + 1; flip ? idx.push(a, b, c, b, d, c) : idx.push(a, c, b, b, c, d); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g; };
  K.add(shell(outer, false), col, 0, 0, 0, { sh: '#cfc8b4', hard: true });
  K.add(shell(inner, true), '#d8cbb2', 0, 0, 0, { sh: '#a89474', hard: true });
  const RK = kit({ line: 0.9, side: THREE.DoubleSide });
  for (const s of [-1, 1]) { const pos = [], idx = []; for (let i = 0; i <= N; i++) { const t = i / N, x = -1.8 + 3.6 * t, a = outer(t)[s < 0 ? 0 : 6], b = inner(t)[s < 0 ? 0 : 6]; pos.push(x, a[1], a[0], x, b[1], b[0]); } for (let i = 0; i < N; i++) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); RK.add(g, '#c9b18c', 0, 0, 0, { sh: '#9a8464', hard: true }); }
  RK.build(root);
  for (const s of [-1, 1]) { for (let i = 0; i < N; i++) { const t0 = i / N, t1 = (i + 1) / N, x0 = -1.8 + 3.6 * t0, x1 = -1.8 + 3.6 * t1; K.rod([x0, topY(t0) + 0.005, s * hw(t0)], [x1, topY(t1) + 0.005, s * hw(t1)], 0.02, '#7a5a44', { s: 6 }); K.rod([x0, (topY(t0) + botY(t0)) / 2, s * hw(t0) * 0.97], [x1, (topY(t1) + botY(t1)) / 2, s * hw(t1) * 0.97], 0.007, '#b8402f', { s: 5, line: 0.4 }); } }
  for (let i = 1; i < N; i++) { const t0 = i / N, t1 = (i + 1) / N, tm = (t0 + t1) / 2, x0 = -1.8 + 3.6 * t0, x1 = -1.8 + 3.6 * t1, wdt = Math.min(0.34, 1.2 * Math.max(0.02, hw(tm) - 0.045)); K.box(x1 - x0 + 0.04, 0.016, wdt, '#a67c52', (x0 + x1) / 2, botY(tm) + 0.052, 0, { rz: Math.atan2(botY(t1) - botY(t0), x1 - x0), sh: '#7d5c38' }); }
  for (const rx of [-1.15, 0, 1.15]) { const pts = inner((rx + 1.8) / 3.6); for (let j = 0; j < pts.length - 1; j++) K.rod([rx, pts[j][1] + 0.016, pts[j][0] * 0.97], [rx, pts[j + 1][1] + 0.016, pts[j + 1][0] * 0.97], 0.016, '#8a6844', { s: 6 }); }
  for (const bx of [-0.75, 0.75]) { const t = (bx + 1.8) / 3.6, wi = Math.max(0.012, hw(t) - 0.045), y = topY(t) - 0.075; K.box(0.3, 0.028, 2 * wi + 0.05, '#b08256', bx, y, 0, { sh: '#86603c' }); for (const s of [-1, 1]) K.box(0.05, 0.16, 0.045, '#8a6844', bx, y - 0.09, s * (wi - 0.02), { solid: false }); }
  for (const s of [-1, 1]) { const cap = new THREE.CylinderGeometry(0.004, 0.07, 0.34, 10); cap.scale(1, 1, 0.6); K.add(cap, '#c9a24a', s * 1.83, 0.46, 0, { rz: s > 0 ? -Math.PI / 2 : Math.PI / 2, sh: '#8f6e2c' }); }
  { const t1 = 0.75, t2 = 0.31; K.box(0.16, 0.02, 0.003, '#9a958a', -1.8 + 3.6 * t1, (topY(t1) + botY(t1)) / 2 + 0.02, hw(t1) * 0.97, { rz: 0.15, line: 0 }).box(0.1, 0.014, 0.003, '#8a857a', -1.8 + 3.6 * t2, (topY(t2) + botY(t2)) / 2 + 0.02, -hw(t2) * 0.97, { rz: -0.2, line: 0 }); }
  K.build(root);
  const rg = group(); root.add(rg);
  const loop = point => { for (let i = rg.children.length - 1; i >= 0; i--) rg.remove(rg.children[i]); const A = new THREE.Vector3(1.55, 0.46, 0), B = point ? new THREE.Vector3(+point[0] || 0, +point[1] || 0, +point[2] || 0) : new THREE.Vector3(2.08, 0.52, 0);
    const m1 = A.clone().lerp(B, 0.45).add(new THREE.Vector3(0.05, 0.21, 0.22)), m2 = A.clone().lerp(B, 0.45).add(new THREE.Vector3(0.05, 0.21, -0.22));
    const curve = new THREE.CatmullRomCurve3([A, m1, B, m2, A.clone()], true); const m = new THREE.Mesh(new THREE.TubeGeometry(curve, 24, 0.017, 6, true), mat('#c0392b', { fig: 1, rim: 0 })); m.castShadow = true; rg.add(m); };
  const open = k => { const q = Math.min(1, Math.max(0, +k || 0)); loop([2.08, 0.52 + 0.38 * q, 0]); };
  loop(o.loopPoint); return { root, grip: [0, 0.38, 0.46], loop, open, set: p => loop(p) };
}
// foldingchair: a tube-frame folding chair; fold(k) folds the legs under and the back down flat
export function foldingchair(o = {}) { const root = group(), K = kit(), metal = '#8a929c', fabric = o.col || '#b8523e', fsh = dark(fabric, 0.8);
  K.box(0.42, 0.024, 0.4, fsh, 0, 0.448, 0).box(0.42, 0.012, 0.4, fabric, 0, 0.466, 0);
  for (const s of [-1, 1]) { K.cyl(0.014, 0.014, 0.018, '#3a3d42', s * 0.19, 0.44, 0.19, { rz: Math.PI / 2, s: 8 }).cyl(0.014, 0.014, 0.018, '#3a3d42', s * 0.19, 0.44, -0.19, { rz: Math.PI / 2, s: 8 }); }
  K.build(root);
  const frontG = group(0, 0.45, 0.19), F = kit(); for (const s of [-1, 1]) { F.rod([s * 0.19, 0, 0], [s * 0.19, -0.44, 0.02], 0.013, metal, { s: 8 }).cyl(0.02, 0.022, 0.014, '#2b2d33', s * 0.19, -0.445, 0.02, { rx: Math.PI / 2, s: 8 }); } F.rod([-0.19, -0.3, 0.012], [0.19, -0.3, 0.012], 0.009, metal, { s: 6 }); F.build(frontG); root.add(frontG);
  const backG = group(0, 0.45, -0.19), Bk = kit(); for (const s of [-1, 1]) { Bk.rod([s * 0.19, 0, 0], [s * 0.19, 0.46, -0.05], 0.013, metal, { s: 8 }); }
  const rearG = group(0, 0.45, -0.19), Rk = kit(); for (const s of [-1, 1]) { Rk.rod([s * 0.19, 0, 0], [s * 0.19, -0.44, -0.03], 0.013, metal, { s: 8 }).cyl(0.02, 0.022, 0.014, '#2b2d33', s * 0.19, -0.445, -0.03, { rx: Math.PI / 2, s: 8 }); } Rk.rod([-0.19, -0.3, -0.018], [0.19, -0.3, -0.018], 0.009, metal, { s: 6 }); Rk.build(rearG); root.add(rearG);
  Bk.box(0.4, 0.36, 0.02, fabric, 0, 0.34, -0.045, { sh: fsh, rx: -0.1 }).box(0.4, 0.055, 0.016, fsh, 0, 0.14, -0.028, { rx: -0.1 }).box(0.12, 0.09, 0.004, '#d8c8a8', 0.06, 0.3, -0.032, { rz: 0.2, rx: -0.1, line: 0.4 }); Bk.build(backG); root.add(backG);
  const fold = k => { const q = Math.min(1, Math.max(0, +k || 0)); frontG.rotation.x = 1.45 * q; backG.rotation.x = 1.5 * q; rearG.rotation.x = -1.45 * q; }; fold(o.fold || 0);
  return { root, grip: [0.19, 0.92, -0.26], fold, open: k => fold(1 - Math.min(1, Math.max(0, +k || 0))) };
}
// photocamera: a camera on a three-legged stand with a pop-up flash, and a small printer beside it; flash(k) pops the flash up lit
export function photocamera(o = {}) { const root = group(), K = kit(), darkm = '#3a3f46';
  const feet = [[0, 0.62], [-0.54, -0.31], [0.54, -0.31]]; for (const [fx, fz] of feet) { K.rod([0, 1.3, 0], [fx, 0.06, fz], 0.019, '#454a52', { s: 8 }).box(0.09, 0.025, 0.09, '#26282e', fx, 0.02, fz, { ry: Math.atan2(fx, fz) }).box(0.045, 0.05, 0.045, '#c9a24a', fx * 0.45, 0.72, fz * 0.45, { line: 0.5 }); }
  K.cyl(0.026, 0.026, 0.24, '#6a7078', 0, 1.28, 0, { s: 10 }).box(0.16, 0.07, 0.16, darkm, 0, 1.4, 0); K.box(0.05, 0.03, 0.05, '#d8c8a8', 0, 0.72, 0.29, { rx: -0.47, line: 0.4 });
  K.box(0.36, 0.23, 0.17, darkm, 0, 1.55, 0, { sh: '#26292f' }).box(0.05, 0.18, 0.19, '#26292f', 0.2, 1.53, 0).box(0.3, 0.03, 0.19, '#565d66', 0, 1.67, 0, { line: 0.5 });
  K.cyl(0.082, 0.09, 0.15, '#1f2228', 0, 1.55, 0.15, { rx: Math.PI / 2, s: 14 }).cyl(0.062, 0.062, 0.02, '#9aa0ac', 0, 1.55, 0.225, { rx: Math.PI / 2, s: 14 }).cyl(0.045, 0.045, 0.012, '#7fb8d8', 0, 1.55, 0.238, { rx: Math.PI / 2, s: 12, line: 0.4 });
  K.cyl(0.028, 0.028, 0.03, '#c9ccd0', -0.13, 1.7, 0, { s: 10 }).cyl(0.02, 0.02, 0.025, '#c9ccd0', 0.09, 1.7, 0.03, { s: 10 }).box(0.09, 0.035, 0.006, '#b8402f', 0.1, 1.62, 0.088, { line: 0 });
  K.build(root);
  const flashG = group(0, 1.685, 0.045), Fk = kit(); Fk.box(0.18, 0.026, 0.12, '#2b2e34', 0, 0, -0.055); Fk.build(flashG); root.add(flashG);
  const fres = new THREE.Mesh(new THREE.PlaneGeometry(0.13, 0.075), new THREE.MeshBasicMaterial({ color: '#fff3c8', transparent: true, opacity: 0.35 })); fres.rotation.x = -Math.PI / 2; fres.position.set(0, 0.014, -0.055); fres.renderOrder = 2; flashG.add(fres);
  const flash = k => { const q = Math.min(1, Math.max(0, +k || 0)); flashG.rotation.x = 1.35 * q; fres.material.opacity = 0.3 + 0.7 * q; fres.scale.setScalar(0.6 + 0.4 * q); }; flash(o.flash || 0);
  const P = kit(); P.box(0.44, 0.17, 0.34, '#e8e4da', 0.68, 0.1, 0.18, { sh: '#b8b2a4' }).box(0.4, 0.03, 0.3, '#c9c4b4', 0.68, 0.2, 0.18).box(0.3, 0.018, 0.012, '#3a3d42', 0.68, 0.16, 0.355, { line: 0.5 }).cyl(0.014, 0.014, 0.012, '#b8402f', 0.56, 0.215, 0.28, { s: 8 }).cyl(0.014, 0.014, 0.012, '#7fa86e', 0.62, 0.215, 0.28, { s: 8 }).box(0.06, 0.01, 0.03, '#d8c8a8', 0.85, 0.03, 0.33, { rz: 0.3, line: 0 });
  P.build(root); const sheet = group(0.68, 0.17, 0.35), Sk = kit({ line: 0.5 }); Sk.box(0.24, 0.002, 0.26, '#f7f3e8', 0, 0, 0.13); for (let i = 0; i < 3; i++) Sk.box(0.18, 0.001, 0.008, '#9aa4ae', -0.01, 0.0015, 0.06 + i * 0.05, { line: 0 }); Sk.build(sheet); sheet.rotation.x = 0.35; root.add(sheet);
  return { root, grip: [0.22, 1.52, 0.05], flash };
}
// stopsign: an octagon sign on a bendy segmented pole; bend(k) bends the pole over
export function stopsign(o = {}) { const root = group(), K0 = kit(); K0.cyl(0.07, 0.13, 0.1, '#4a4d52', 0, 0.05, 0, { s: 12 }).box(0.5, 0.03, 0.09, '#33363c', 0, 0.015, 0).box(0.09, 0.03, 0.5, '#33363c', 0, 0.015, 0); K0.build(root);
  const segs = []; let parent = group(0, 0.09, 0); root.add(parent);
  for (let i = 0; i < 3; i++) { const g = group(0, i ? 0.72 : 0, 0); parent.add(g); const K = kit(); K.cyl(0.026, 0.03, 0.72, '#9aa0a6', 0, 0.36, 0, { s: 10, sh: '#6e747c' }).cyl(0.038, 0.038, 0.05, '#565b62', 0, 0.7, 0, { s: 10 }); if (i === 1) K.box(0.02, 0.035, 0.005, '#d9a441', 0.03, 0.3, 0.01, { rz: 0.3, line: 0.4 }); K.build(g); segs.push(g); parent = g; }
  const sg = group(0, 0.66, 0.035), SK = kit({ line: 0.9 }); SK.shape(oct(0.35), 0.018, '#f4f1e8', 0, 0, 0); SK.shape(oct(0.305), 0.014, '#c22e28', 0, 0, 0.012, { sh: '#8f1f1a' }); SK.build(sg); parent.add(sg);
  if (o.text) { const tex = drawTex(512, 192, (g, W, H) => { g.clearRect(0, 0, W, H); g.fillStyle = '#ffffff'; g.font = '900 120px "Arial Black", Impact, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; const m = Math.max(g.measureText(o.text).width, 1); g.save(); g.translate(W / 2, H / 2); g.scale(Math.min(W * 0.8 / m, 1), 1); g.fillText(o.text, 0, 0); g.restore(); }); const p = new THREE.Mesh(new THREE.PlaneGeometry(0.44, 0.165), mat('#ffffff', { map: tex, fig: 1, rim: 0, transparent: true })); p.position.set(0, 0, 0.021); sg.add(p); }
  else { const bar = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.05, 0.002), mat('#f4f1e8', { fig: 1, rim: 0 })); bar.position.set(0, 0, 0.021); sg.add(bar); }
  const bend = k => { const q = Math.min(1, Math.max(0, +k || 0)); segs.forEach(g => { g.rotation.z = 0.34 * q; g.rotation.x = 0.09 * q; }); }; bend(o.bend || 0);
  return { root, grip: [0, 1.2, 0], bend, open: k => bend(k) };
}
// sheetline: a sheet pegged on a washing line between two T-poles; wave(t) ripples the sheet
export function sheetline(o = {}) { const root = group(), K = kit();
  for (const s of [-1, 1]) { K.cyl(0.024, 0.028, 1.9, '#8a9096', s * 1.35, 0.95, 0, { s: 10 }).cyl(0.018, 0.018, 0.56, '#6e747c', s * 1.35, 1.84, 0, { rz: Math.PI / 2, s: 8 }).box(0.34, 0.03, 0.08, '#565b62', s * 1.35, 0.02, 0).box(0.08, 0.03, 0.34, '#565b62', s * 1.35, 0.02, 0).box(0.02, 0.04, 0.003, '#d9a441', s * 1.35 + 0.026, 1.2, 0.01, { rz: 0.3, line: 0 }); }
  const lineY = x => 1.83 - 0.13 * Math.cos(x / 1.35 * Math.PI / 2); for (let i = 0; i < 10; i++) { const x0 = -1.35 + i * 0.27, x1 = x0 + 0.27; K.rod([x0, lineY(x0), 0], [x1, lineY(x1), 0], 0.005, '#4a4438', { s: 5, line: 0.4 }); }
  K.build(root);
  const tex = drawTex(512, 384, (g, W, H) => { g.fillStyle = '#f6f2e6'; g.fillRect(0, 0, W, H); g.fillStyle = '#8fb8d8'; g.fillRect(0, H * 0.82, W, H * 0.07); g.fillStyle = '#e8b8a8'; g.fillRect(W * 0.68, H * 0.55, 74, 62); g.strokeStyle = '#b88a7a'; g.lineWidth = 4; g.setLineDash([9, 7]); g.strokeRect(W * 0.68, H * 0.55, 74, 62); g.setLineDash([]); g.fillStyle = 'rgba(180,160,110,0.35)'; g.beginPath(); g.arc(W * 0.3, H * 0.35, 42, 0, 7); g.fill(); });
  const geo = new THREE.PlaneGeometry(1.7, 1.16, 14, 8); const sheet = new THREE.Mesh(geo, mat('#ffffff', { map: tex, fig: 1, rim: 0, side: THREE.DoubleSide })); sheet.position.set(0, 1.14, 0.015); sheet.castShadow = true; sheet.receiveShadow = true; root.add(sheet);
  const base = geo.getAttribute('position').array.slice();
  const wave = t => { const p = geo.getAttribute('position'), tt = +t || 0; for (let i = 0; i < p.count; i++) { const x = base[i * 3], y = base[i * 3 + 1], free = 0.35 + (0.58 - y) / 1.16; p.setZ(i, (Math.sin(x * 4 + tt * 3.2) * 0.05 + Math.sin(x * 9 - tt * 5 + y * 4) * 0.018) * free); } p.needsUpdate = true; geo.computeVertexNormals(); }; wave(o.t === undefined ? 0.8 : o.t);
  const P = kit(); for (const x of [-0.72, 0, 0.72]) P.box(0.035, 0.09, 0.02, '#c9a878', x, 1.74, 0.01, { line: 0.5 }); P.build(root);
  return { root, grip: [1.35, 1.84, 0], wave };
}
// kettle: a steel kettle whose side carries a bright bent mirror streak; open(k) hinges its lid up at the back
export function kettle(o = {}) { const root = group(), K = kit({ line: 0.7 });
  K.lathe([[0.001, 0], [0.085, 0], [0.105, 0.015], [0.11, 0.07], [0.1, 0.15], [0.078, 0.195], [0.056, 0.21], [0.053, 0.224], [0.001, 0.23]], '#b9bfc4', 0, 0.012, 0, { s: 16, sh: '#83898f' });
  K.cyl(0.088, 0.092, 0.016, '#4a4d52', 0, 0.008, 0, { s: 16 });
  K.add(new THREE.CylinderGeometry(0.015, 0.029, 0.115, 12), '#aab0b5', -0.115, 0.165, 0, { rz: 0.85, sh: '#7d838a' }).cyl(0.015, 0.015, 0.004, '#33363c', -0.152, 0.2, 0, { rz: 0.85 + Math.PI / 2, s: 10, line: 0 });
  K.add(new THREE.TorusGeometry(0.088, 0.011, 6, 14, Math.PI), '#2b2d33', 0, 0.19, 0);
  for (const [sy, sr, tilt] of [[0.045, 0.108, 0.12], [0.1, 0.105, 0.04], [0.15, 0.094, -0.06]]) K.box(0.017, 0.072, 0.002, '#f8fcfe', 0.032, sy + 0.012, Math.sqrt(Math.max(0.001, sr * sr - 0.001)) + 0.001, { ry: 0.3, rz: tilt, line: 0 });
  K.box(0.026, 0.066, 0.003, '#5e7a8a', 0.058, 0.1, 0.09, { ry: 0.58, rz: -0.22, line: 0.4 });
  K.ball(0.014, 0.01, 0.004, '#8a9096', -0.07, 0.08, 0.075, { rz: 0.5, line: 0 }); K.build(root);
  const lidG = group(0, 0.228, -0.052); root.add(lidG); const L = kit({ line: 0.7 });
  L.lathe([[0.001, 0.012], [0.04, 0.01], [0.055, 0.002], [0.055, -0.004], [0.001, -0.004]], '#c6ccd1', 0, 0, 0.052, { s: 16, sh: '#8f959c' }).cyl(0.018, 0.022, 0.018, '#2b2d33', 0, 0.021, 0.052, { s: 10 }).ball(0.016, 0.013, 0.016, '#26282e', 0, 0.034, 0.052, S);
  L.build(lidG);
  const open = k => { lidG.rotation.x = -1.15 * Math.min(1, Math.max(0, +k || 0)); }; open(o.open || 0);
  return { root, grip: [0, 0.278, 0], open };
}
const out = (K, grip, more = {}) => { const root = group(); K.build(root); return { root, grip, ...more }; };
// fridge: 1.75 m tall on small wheels, its door opens to shelves; a magnet and a paper ride on the door
export function fridge(o = {}) { const root = group(), K = kit(), col = o.col || '#ded8c8';
  K.box(0.72, 1.68, 0.05, col, 0, 0.95, -0.285, { sh: '#a89f8a' }).box(0.74, 0.04, 0.64, dark(col, 0.92), 0, 1.81, 0);
  for (const s of [-1, 1]) K.box(0.05, 1.68, 0.62, col, s * 0.335, 0.95, 0, { sh: '#a89f8a' });
  K.box(0.72, 0.05, 0.62, col, 0, 1.765, 0).box(0.72, 0.06, 0.62, col, 0, 0.14, 0).box(0.62, 1.6, 0.015, '#cfe0da', 0, 0.95, -0.252, { line: 0.4, sh: '#9db8b0' });
  for (const y of [0.55, 0.95, 1.35]) K.box(0.6, 0.014, 0.42, '#e8eef0', 0, y, 0.0, { line: 0.4 });
  K.cyl(0.035, 0.035, 0.09, '#c96a4a', -0.15, 1.44, 0.0, { s: 10 }).box(0.07, 0.11, 0.07, '#7fa86e', 0.08, 1.42, 0.0).cyl(0.028, 0.028, 0.13, '#d9a441', 0.16, 0.64, 0.0, { s: 10 }).box(0.09, 0.14, 0.09, '#e8e4da', -0.12, 1.04, 0.0).cyl(0.03, 0.03, 0.08, '#8fb8d8', 0.14, 1.03, 0.0, { s: 10 });
  for (const x of [-0.28, 0.28]) for (const z of [-0.24, 0.24]) { K.box(0.034, 0.07, 0.034, '#565b62', x, 0.085, z).cyl(0.055, 0.055, 0.032, '#2b2d33', x, 0.055, z, { rz: Math.PI / 2, s: 10 }); }
  K.box(0.003, 0.1, 0.07, '#b0a890', 0.363, 0.7, 0.1, { rz: 0.2, line: 0 }).box(0.003, 0.16, 0.008, '#8a8474', 0.363, 0.18, -0.15, { line: 0 });
  K.build(root);
  const pull = kit({ line: 0.6 }); pull.rod([0.36, 1.58, 0.14], [0.5, 1.58, 0.14], 0.012, '#565b62').rod([0.5, 1.58, 0.14], [0.5, 1.42, 0.14], 0.012, '#565b62').rod([0.5, 1.42, 0.14], [0.36, 1.42, 0.14], 0.012, '#565b62'); pull.build(root);
  const doorG = group(-0.36, 0, 0.31), D = kit();
  D.box(0.72, 1.68, 0.045, '#e6e0d0', 0.36, 0.95, 0.022, { sh: '#b0a890' }).box(0.72, 0.008, 0.047, '#a89f8a', 0.36, 1.48, 0.022, { line: 0.4 }).box(0.65, 0.12, 0.003, '#c9c2ae', 0.36, 0.16, 0.047, { line: 0 });
  D.cyl(0.011, 0.011, 0.34, '#c9ccd0', 0.65, 1.08, 0.07, { s: 8 });
  D.cyl(0.026, 0.026, 0.01, '#c0392b', 0.5, 1.38, 0.05, { rx: Math.PI / 2, s: 12, line: 0.5 }).cyl(0.02, 0.02, 0.01, '#d9a441', 0.44, 0.98, 0.05, { rx: Math.PI / 2, s: 12, line: 0.5 });
  D.box(0.24, 0.3, 0.002, '#f7f3e8', 0.42, 1.18, 0.048, { rz: 0.06, line: 0.5, sh: '#c9c2ae' }); for (let i = 0; i < 4; i++) D.box(0.17 - (i % 2) * 0.04, 0.004, 0.001, '#9aa4ae', 0.415, 1.27 - i * 0.05, 0.05, { rz: 0.06, line: 0 });
  D.box(0.1, 0.006, 0.002, '#9a9584', 0.5, 0.24, 0.05, { rz: -0.15, line: 0 });
  D.box(0.52, 0.1, 0.07, '#d8e2e0', 0.36, 0.66, -0.03, { line: 0.4 }).box(0.52, 0.09, 0.07, '#d8e2e0', 0.36, 1.22, -0.03, { line: 0.4 }).cyl(0.028, 0.028, 0.07, '#d9a441', 0.24, 0.75, -0.03, { s: 10 });
  D.build(doorG); root.add(doorG);
  const open = k => { doorG.rotation.y = -1.85 * Math.min(1, Math.max(0, +k || 0)); }; open(o.open || 0);
  return { root, grip: [0.29, 1.08, 0.38], open };
}
// ticketdesk: a counter with a desk lamp and a round sign; striped:true bands its sides red and white
export function ticketdesk(o = {}) { const root = group(), K = kit(), wood = '#8c6d52';
  K.box(1.9, 0.08, 0.66, '#4a3f34', 0, 0.04, 0).box(1.9, 0.96, 0.6, wood, 0, 0.56, 0, { sh: '#66503c' }).box(2.04, 0.05, 0.72, '#e6dcc4', 0, 1.065, 0).box(1.7, 0.7, 0.015, dark(wood, 0.88), 0, 0.55, 0.305, { line: 0.5 });
  for (let i = 0; i < 7; i++) K.box(0.008, 0.66, 0.004, dark(wood, 0.7), -0.72 + i * 0.24, 0.55, 0.315, { line: 0 });
  K.box(0.5, 0.012, 0.004, '#c8bfa4', -0.4, 0.12, 0.315, { line: 0 }).box(0.06, 0.02, 0.01, '#66503c', 0.98, 1.06, 0.3, { rz: 0.4 });
  if (o.striped) for (const s of [-1, 1]) for (let i = 0; i < 6; i++) K.box(0.012, 0.92, 0.095, i % 2 ? '#f4f1e8' : '#c0392b', s * 0.957, 0.56, -0.26 + i * 0.104, { line: 0.4 });
  K.build(root);
  const L = kit(); L.cyl(0.07, 0.09, 0.025, '#3a3d42', -0.72, 1.1, 0.12, { s: 12 }).rod([-0.72, 1.11, 0.12], [-0.62, 1.42, 0.1], 0.012, '#3a3d42').rod([-0.62, 1.42, 0.1], [-0.44, 1.5, 0.16], 0.012, '#3a3d42');
  L.lathe([[0.02, 0], [0.09, -0.03], [0.13, -0.14], [0.12, -0.15], [0.05, -0.05]], '#4d8a6a', -0.42, 1.63, 0.17, { s: 12, sh: '#35604a' }).ball(0.035, 0.035, 0.035, '#fff1c2', -0.42, 1.52, 0.17, { s: 8, line: 0 });
  L.lathe([[0.001, 0], [0.035, 0.005], [0.04, 0.03], [0.018, 0.05], [0.001, 0.055]], '#c9a24a', 0.72, 1.09, 0.14, { s: 12, sh: '#8f6e2c' });
  for (let i = 0; i < 4; i++) L.box(0.16, 0.003, 0.07, i % 2 ? '#f7f3e8' : '#efe8d8', -0.15 + i * 0.008, 1.095 + i * 0.0035, 0.12, { ry: -0.2 + i * 0.12, line: 0.4 });
  L.build(root);
  const SK = kit(); SK.rod([0.02, 1.09, -0.08], [0.02, 1.68, -0.08], 0.014, '#565b62').rod([0.48, 1.09, -0.08], [0.48, 1.68, -0.08], 0.014, '#565b62').cyl(0.27, 0.27, 0.03, '#8a2c22', 0.25, 1.86, -0.08, { rx: Math.PI / 2, s: 20 }); SK.build(root);
  const tex = drawTex(256, 256, (g, W, H) => { g.clearRect(0, 0, W, H); g.fillStyle = '#f4ecd8'; g.beginPath(); g.arc(128, 128, 118, 0, 7); g.fill(); g.strokeStyle = '#c0392b'; g.lineWidth = 14; g.beginPath(); g.arc(128, 128, 104, 0, 7); g.stroke(); g.fillStyle = '#c0392b'; g.fillRect(58, 94, 140, 62); g.strokeStyle = '#f4ecd8'; g.lineWidth = 6; g.setLineDash([10, 9]); g.beginPath(); g.moveTo(150, 94); g.lineTo(150, 156); g.stroke(); g.setLineDash([]); if (o.text) { g.fillStyle = '#8a2c22'; g.font = '900 44px "Arial Black", Impact, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; const m = Math.max(g.measureText(o.text).width, 1); g.save(); g.translate(128, 196); g.scale(Math.min(190 / m, 1), 1); g.fillText(o.text, 0, 0); g.restore(); } });
  const sign = new THREE.Mesh(new THREE.CircleGeometry(0.265, 20), mat('#ffffff', { map: tex, fig: 1, rim: 0, transparent: true })); sign.position.set(0.25, 1.86, -0.062); root.add(sign);
  return { root, grip: [0, 1.09, 0.34] };
}
// moving_box: a cardboard box with its four flaps open; open(k) folds them shut at 0
export function moving_box(o = {}) { const root = group(), K = kit(), card = '#b98d5f';
  K.box(0.62, 0.52, 0.5, card, 0, 0.26, 0, { sh: '#8a683f' }).box(0.54, 0.02, 0.42, '#6e5638', 0, 0.515, 0, { line: 0.4 }).box(0.09, 0.52, 0.004, '#cdaa78', 0, 0.26, 0.252, { line: 0.4 })
  for (const s of [-1, 1]) K.box(0.004, 0.035, 0.16, '#6e5638', s * 0.312, 0.38, 0, { line: 0.4 });
  K.ball(0.11, 0.07, 0.1, '#e8ddc2', -0.12, 0.53, 0.02, S).ball(0.09, 0.06, 0.09, '#f0e6ce', 0.1, 0.535, -0.03, S).ball(0.07, 0.05, 0.07, '#dccdaa', 0.02, 0.55, 0.08, S);
  for (let i = 0; i < 3; i++) K.box(0.14 - i * 0.03, 0.005, 0.002, '#6e5638', -0.12, 0.3 - i * 0.035, 0.252, { rz: 0.06 * (i - 1), line: 0 });
  K.box(0.09, 0.03, 0.002, '#e8e0cc', 0.24, 0.48, 0.255, { rz: 0.5, line: 0.4 }).box(0.05, 0.04, 0.004, '#9a7a50', -0.29, 0.03, 0.24, { line: 0 });
  K.build(root);
  const mkFlap = (px, pz, ry, wdt, len, off) => { const g = group(px, 0.52, pz, ry), F = kit(); F.box(wdt, 0.014, len, card, off[0], 0, off[1], { sh: '#8a683f' }); F.build(g); root.add(g); return g; };
  const fF = mkFlap(0, 0.25, 0, 0.62, 0.25, [0, -0.125]), fB = mkFlap(0, -0.25, 0, 0.62, 0.25, [0, 0.125]), fL = mkFlap(-0.31, 0, Math.PI / 2, 0.5, 0.28, [0, 0.14]), fR = mkFlap(0.31, 0, Math.PI / 2, 0.5, 0.28, [0, -0.14]);
  const open = k => { const q = Math.min(1, Math.max(0, +k || 0)); fF.rotation.x = 2.5 * q; fB.rotation.x = -2.5 * q; for (const [g, s] of [[fL, -1], [fR, 1]]) { g.quaternion.setFromEuler(new THREE.Euler(0, Math.PI / 2, 0, 'YXZ')); g.rotateX(s * 2.5 * q); } }; open(o.open === undefined ? 1 : o.open);
  return { root, grip: [-0.31, 0.52, 0], open };
}
// washing_basket: a plastic laundry basket heaped with clothes, a towel over its rim
export function washing_basket(o = {}) { const K = kit(), col = o.col || '#aebfd0';
  K.lathe([[0.15, 0.02], [0.23, 0.03], [0.26, 0.24], [0.285, 0.42], [0.27, 0.43], [0.255, 0.3], [0.215, 0.09], [0.15, 0.07], [0.001, 0.07]], col, 0, 0, 0, { s: 14, sh: '#7e93a8' });
  const rim = new THREE.TorusGeometry(0.285, 0.015, 6, 18); rim.rotateX(Math.PI / 2); K.add(rim, dark(col, 0.88), 0, 0.435, 0);
  for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2; if (Math.abs(Math.sin(a)) < 0.25 && Math.cos(a) > 0) continue; K.box(0.045, 0.016, 0.003, '#5e748c', Math.sin(a) * 0.283, 0.33, Math.cos(a) * 0.283, { ry: a, line: 0 }); }
  for (const s of [-1, 1]) K.add(new THREE.TorusGeometry(0.055, 0.011, 5, 10, Math.PI), dark(col, 0.85), s * 0.29, 0.4, 0, { rz: s > 0 ? -Math.PI / 2 : Math.PI / 2, ry: Math.PI / 2 });
  K.ball(0.13, 0.11, 0.12, '#e8a0a8', -0.06, 0.5, 0.03, S).ball(0.11, 0.09, 0.1, '#f2d38a', 0.1, 0.51, -0.04, S).ball(0.09, 0.08, 0.09, '#8fc98f', 0.02, 0.55, 0.06, S).ball(0.08, 0.07, 0.08, '#f0e6ce', -0.12, 0.47, -0.08, S)
  K.box(0.16, 0.2, 0.008, '#f2ead8', 0.05, 0.38, 0.29, { rx: 0.12, sh: '#c9bfa4' }).box(0.16, 0.03, 0.009, '#8fb8d8', 0.05, 0.3, 0.298, { rx: 0.12, line: 0 });
  K.box(0.008, 0.09, 0.002, '#5e748c', -0.2, 0.2, 0.19, { ry: -0.72, rz: 0.1, line: 0 }); return out(K, [0.29, 0.44, 0]);
}
// trolley_caserow: three cases standing in a row on a luggage trolley with its frame and pull handle up
export function trolley_caserow(o = {}) { const root = group(), K = kit(), metal = '#8a9096';
  K.box(1.3, 0.035, 0.56, '#4a4d52', 0, 0.17, 0).box(1.3, 0.03, 0.03, metal, 0, 0.2, 0.27);
  for (const s of [-1, 1]) { K.rod([s * 0.56, 0.18, -0.24], [s * 0.56, 1.28, -0.3], 0.016, metal, { s: 8 }).cyl(0.14, 0.14, 0.035, '#2b2d33', -0.58, 0.14, s * 0.26, { rx: Math.PI / 2, s: 14 }).cyl(0.05, 0.05, 0.03, '#9aa0a6', -0.58, 0.14, s * 0.26, { rx: Math.PI / 2, s: 10 }); }
  K.rod([-0.56, 1.28, -0.3], [0.56, 1.28, -0.3], 0.016, metal, { s: 8 });
  for (const s of [-1, 1]) { K.box(0.035, 0.09, 0.035, '#565b62', 0.58, 0.115, s * 0.22); K.cyl(0.052, 0.052, 0.03, '#2b2d33', 0.58, 0.052, s * 0.22, { rx: Math.PI / 2, s: 10 }); }
  K.build(root);
  const cases = [[-0.43, 0.38, 0.62, '#b8523e'], [0, 0.43, 0.74, '#4d6e8a'], [0.43, 0.36, 0.55, '#c9a24a']];
  cases.forEach(([cx, w, h, col], ci) => { const g = group(cx, 0.19, 0.02); g.rotation.x = -0.07; const Ck = kit({ line: 0.7 });
    Ck.box(w, h, 0.21, col, 0, h / 2, 0, { sh: dark(col, 0.78) }).box(w * 0.92, h * 0.9, 0.014, dark(col, 0.9), 0, h / 2, 0.108);
    for (const fx of [-w * 0.3, w * 0.3]) Ck.box(0.03, h * 0.9, 0.012, '#2e2a26', fx, h / 2, 0.112, { line: 0.5 });
    Ck.box(0.13, 0.022, 0.03, '#2e2a26', 0, h + 0.012, 0).box(0.055, 0.04, 0.003, ci === 1 ? '#e8c85e' : '#f0e8e0', -w * 0.22, h * 0.68, 0.116, { rz: 0.3 * (ci - 1), line: 0.4 }).cyl(0.018, 0.018, 0.003, '#f0e8e0', w * 0.24, h * 0.3, 0.116, { rx: Math.PI / 2, s: 10, line: 0.4 }).box(0.07, 0.008, 0.002, '#e8dcc8', w * 0.1, 0.05, 0.11, { rz: -0.2, line: 0 });
    for (const s of [-1, 1]) Ck.cyl(0.018, 0.018, 0.014, '#26282e', s * w * 0.32, 0.018, -0.07, { rz: Math.PI / 2, s: 8 });
    if (ci === 1) { Ck.rod([-0.05, h, -0.08], [-0.05, h + 0.42, -0.13], 0.008, metal, { s: 6 }).rod([0.05, h, -0.08], [0.05, h + 0.42, -0.13], 0.008, metal, { s: 6 }).box(0.14, 0.022, 0.025, '#2e2a26', 0, h + 0.43, -0.13); }
    Ck.build(g); root.add(g); });
  const handleG = group(0, 1.28, -0.3); root.add(handleG); const Hk = kit();
  Hk.rod([-0.56, 0, 0], [-0.62, 0.24, -0.12], 0.014, metal, { s: 8 }).rod([0.56, 0, 0], [0.62, 0.24, -0.12], 0.014, metal, { s: 8 }).box(1.3, 0.035, 0.04, '#3a3d42', 0, 0.24, -0.12); Hk.build(handleG);
  const open = k => { handleG.rotation.x = -1.85 * Math.min(1, Math.max(0, +k || 0)); }; open(o.open || 0);
  return { root, grip: [0, 1.52, -0.42], open };
}
export const ALL_BIG = { canoe, foldingchair, photocamera, stopsign, sheetline, kettle, fridge, ticketdesk, moving_box, washing_basket, trolley_caserow };
