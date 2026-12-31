// PROPS: the things a film asks for by name (things.js hands them out) and two the places share: a city bus seen from outside and a doorway into a lit room.
// Each returns {root, grip} like every thing of things.js; metres, standing on y = 0, front towards +z. open(k) where something opens. Words only when a paper gives them ({text}).
import * as THREE from 'three';
import { mat } from './ink.js'; import { drawTex } from './shapes.js'; import { Kit, group, dark } from './stock.js';
const own = (o = {}) => new Kit({ fig: 1, rim: 0, line: 0.8, nosolid: true, ...o });
// a rounded rectangle as points; r = [bottom left, bottom right, top right, top left]
export function rounded(x0, y0, x1, y1, r, n = 5) {
  const R = Array.isArray(r) ? r : [r, r, r, r], P = [];
  for (const [cx, cy, a, q] of [[x0, y0, Math.PI, R[0]], [x1, y0, Math.PI * 1.5, R[1]], [x1, y1, 0, R[2]], [x0, y1, Math.PI / 2, R[3]]]) { if (!q) { P.push([cx, cy]); continue; } const ox = cx + (cx === x0 ? q : -q), oy = cy + (cy === y0 ? q : -q); for (let i = 0; i <= n; i++) { const t = a + i / n * Math.PI / 2; P.push([ox + q * Math.cos(t), oy + q * Math.sin(t)]); } }
  return P;
}
const label = (w, h, text, bg, fg) => drawTex(w, h, (g, W, H) => { g.fillStyle = bg; g.fillRect(0, 0, W, H); g.fillStyle = fg; if (text) { let px = H * 0.62; g.font = `900 ${px}px "Arial Black", Impact, sans-serif`; const m = Math.max(g.measureText(text).width, 1); g.textAlign = 'center'; g.textBaseline = 'middle'; g.save(); g.translate(W / 2, H / 2 + 2); g.scale(Math.min(W * 0.9 / m, 1), 1); g.fillText(text, 0, 0); g.restore(); }
  else { g.fillRect(W * 0.36, H * 0.26, W * 0.28, H * 0.48); g.fillStyle = bg; g.fillRect(W * 0.55, H * 0.26, W * 0.015, H * 0.48); for (let i = 0; i < 3; i++) g.fillRect(W * 0.39, H * (0.36 + i * 0.12), W * 0.13, H * 0.05); } });
const card = (w, h, tex, o = {}) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat('#ffffff', { map: tex, fig: o.fig ?? 1, rim: 0, flat: o.flat || 0, glow: o.glow || 0, side: THREE.DoubleSide })); m.userData.nosolid = true; return m; };
// ---- the city bus from outside: 10.4 x 2.48 x 3.15 m, cream over red, round corners, its nose at +x, its door on the +z side near the front
export function cityBus(o = {}) {
  const { cream = '#f3e5cb', red = '#b63b32', glass = '#224257', text = '' } = o, L = 10.4, W = 2.48, root = group(), K = new Kit({ line: 1.1 }), G = new Kit({ glow: 1, line: 0, cast: false, nosolid: true });
  K.shape(rounded(-L / 2, 0.36, L / 2, 1.34, [0.28, 0.28, 0, 0]), W, red, 0, 0, 0); K.shape(rounded(-L / 2, 1.34, L / 2, 3.15, [0, 0, 0.28, 0.28]), W, cream, 0, 0, 0);
  for (const s of [-1, 1]) { const z = s * (W / 2 + 0.008);
    for (const x of s > 0 ? [-4.3, -3.0, -1.7, -0.4, 0.9, 2.2] : [-4.3, -3.0, -1.7, -0.4, 0.9, 2.2, 3.5]) K.shape(rounded(-0.56, -0.425, 0.56, 0.425, 0.12), 0.016, glass, x, 2.06, z, { line: 0.6, solid: false });
    K.box(L - 0.5, 0.08, 0.02, '#d9a441', 0, 1.34, z, { line: 0, solid: false });
    for (const x of [-3.3, 3.1]) { const zz = s * (W / 2 - 0.12); K.cyl(0.6, 0.6, 0.04, '#2a1c1e', x, 0.5, s * (W / 2 + 0.004), { rx: Math.PI / 2, s: 20, line: 0, solid: false }); K.cyl(0.49, 0.49, 0.3, '#23252c', x, 0.49, zz + s * 0.02, { rx: Math.PI / 2, s: 20, solid: false }); K.cyl(0.24, 0.24, 0.32, '#b7b6ae', x, 0.49, zz + s * 0.035, { rx: Math.PI / 2, s: 14, solid: false }); K.cyl(0.07, 0.07, 0.34, '#6f7078', x, 0.49, zz + s * 0.045, { rx: Math.PI / 2, s: 8, solid: false }); } }
  K.box(0.04, 1.15, W - 0.34, glass, L / 2 + 0.01, 2.05, 0, { line: 0.6, solid: false }); K.box(0.05, 1.15, 0.06, cream, L / 2 + 0.02, 2.05, 0, { line: 0, solid: false }); K.box(0.04, 0.85, W - 0.5, glass, -L / 2 - 0.01, 2.1, 0, { line: 0.6, solid: false });
  K.box(0.08, 0.2, W - 0.2, '#3a3d46', L / 2, 0.5, 0, { solid: false }).box(0.08, 0.2, W - 0.2, '#3a3d46', -L / 2, 0.5, 0, { solid: false });
  for (const z of [-0.82, 0.82]) { K.cyl(0.15, 0.15, 0.06, '#8c8a86', L / 2 + 0.02, 0.86, z, { rz: Math.PI / 2, s: 14, solid: false }); G.cyl(0.115, 0.115, 0.07, '#fff1c4', L / 2 + 0.03, 0.86, z, { rz: Math.PI / 2, s: 14, solid: false }); K.box(0.05, 0.3, 0.16, '#8a2f2a', -L / 2 - 0.02, 0.9, z, { solid: false }); K.rod([L / 2 - 0.1, 2.6, z * 1.5], [L / 2 + 0.3, 2.45, z * 1.75], 0.025, '#3a3d46', { solid: false }); K.box(0.07, 0.34, 0.16, '#3a3d46', L / 2 + 0.32, 2.3, z * 1.75, { solid: false }); }
  K.box(L - 0.9, 0.09, W - 0.5, dark(cream, 0.9), 0, 3.18, 0, { solid: false });
  const dx = 4.15, dw = 0.85, top = 2.5; K.box(dw + 0.16, top - 0.34, 0.02, '#3a3d46', dx, (top + 0.34) / 2, W / 2 + 0.004, { line: 0.6, solid: false }); G.box(dw, top - 0.46, 0.012, '#f2c673', dx, (top + 0.4) / 2, W / 2 + 0.018, { solid: false }); G.box(0.05, top - 0.6, 0.014, '#b0683a', dx + 0.12, (top + 0.4) / 2, W / 2 + 0.02, { solid: false }); K.box(dw, 0.1, 0.16, '#6a6c74', dx, 0.42, W / 2 + 0.03, { solid: false });
  K.build(root); G.build(root);
  const leaves = [-1, 1].map(s => { const g = group(dx + s * dw / 2, 0, W / 2 + 0.035), D = new Kit({ line: 0.8, nosolid: true }); D.box(dw / 2 - 0.012, top - 0.42, 0.03, red, -s * dw / 4, (top + 0.42) / 2, 0); D.box(dw / 2 - 0.1, 1.25, 0.012, glass, -s * dw / 4, 1.62, 0.018, { line: 0.4 }); D.build(g); root.add(g); return { g, s }; });
  const panel = (w, h, x, y, z, ry) => { const m = card(w, h, label(512, 128, text, '#225a9d', '#fff4dc'), { fig: 0, flat: 1 }); m.position.set(x, y, z); m.rotation.y = ry; root.add(m); };
  panel(1.5, 0.3, L / 2 + 0.035, 2.86, 0, Math.PI / 2); panel(1.6, 0.32, 1.55, 2.82, W / 2 + 0.022, 0); panel(1.6, 0.32, -1.55, 2.82, -W / 2 - 0.022, Math.PI);
  const open = k => leaves.forEach(({ g, s }) => { g.rotation.y = s * 1.75 * k; }); open(0);
  return { root, grip: [dx, 1.1, W / 2], open, at: [dx, 1.2, W / 2 + 0.05], size: { L, W, H: 3.15, door: dx }, walls: { side: { x: -1.7, y: 0.85, z: W / 2 + 0.02, yaw: 0 } } };
}
// ---- a doorway one can see through into a lit room. real: a room 1.5 m deep behind the plane z = 0 (the wall there must be open); else the room is painted in the frame.
export function doorway(o = {}) {
  const { w = 0.95, h = 2.14, frame = '#f1dfbd', leafCol = '#8a4636', real = false, wall = '#ffe09a', side = '#d98c37', floor = '#8a5a36', things = true } = o, root = group(), F = new Kit({ line: 1, nosolid: true });
  F.box(0.09, h + 0.09, 0.12, frame, -w / 2 - 0.045, (h + 0.09) / 2, 0.01).box(0.09, h + 0.09, 0.12, frame, w / 2 + 0.045, (h + 0.09) / 2, 0.01).box(w + 0.18, 0.09, 0.12, frame, 0, h + 0.045, 0.01).box(w + 0.18, 0.05, 0.22, dark(frame, 0.82), 0, 0.025, 0.06); F.build(root);
  if (real) {
    const G = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }), I = new Kit({ glow: 0.9, line: 0.8, cast: false, nosolid: true }), D = 1.5, rw = w + 0.9;
    G.box(rw, 2.6, 0.04, wall, 0, 1.3, -D).box(0.04, 2.6, D, side, -rw / 2, 1.3, -D / 2).box(0.04, 2.6, D, side, rw / 2, 1.3, -D / 2).box(rw, 0.02, D, floor, 0, 0.0, -D / 2).box(rw, 0.04, D, dark(side, 0.9), 0, 2.45, -D / 2);
    G.box(0.34, 0.42, 0.02, '#fff0c4', 0.28, 1.6, -D + 0.03).box(0.26, 0.3, 0.02, side, 0.28, 1.6, -D + 0.045);
    if (things) { I.box(0.66, 0.05, 0.5, '#c9823a', -0.08, 0.76, -0.85); for (const x of [-0.36, 0.2]) I.box(0.05, 0.74, 0.05, '#8a5530', x, 0.37, -0.68); I.cyl(0.14, 0.14, 0.02, '#f7ecd4', -0.14, 0.8, -0.8, { s: 16 }).cyl(0.11, 0.11, 0.09, '#683a26', -0.14, 0.855, -0.8, { s: 16 }).cyl(0.115, 0.115, 0.025, '#f7e5c9', -0.14, 0.91, -0.8, { s: 16 }); I.box(0.12, 0.012, 0.085, '#8d2c3a', 0.14, 0.795, -0.72, { ry: 0.3 });
      I.box(0.04, 0.9, 0.04, '#8a4a2a', 0.52, 0.45, -0.95).box(0.34, 0.05, 0.36, '#aa7543', 0.36, 0.46, -0.95).box(0.04, 0.34, 0.34, '#aa7543', 0.52, 0.72, -0.95); }
    G.build(root); I.build(root);
  } else {
    const t = drawTex(256, 576, (g, W, H) => { const poly = (c, p) => { g.fillStyle = c; g.beginPath(); p.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](x * W, y * H)); g.closePath(); g.fill(); };
      poly(side, [[0, 0], [1, 0], [1, 1], [0, 1]]); poly(wall, [[0.2, 0.16], [0.82, 0.16], [0.82, 0.72], [0.2, 0.72]]); poly(floor, [[0.2, 0.72], [0.82, 0.72], [1, 1], [0, 1]]); poly(dark(side, 0.8), [[0, 0], [1, 0], [0.82, 0.16], [0.2, 0.16]]); poly('#fff6d6', [[0.56, 0.24], [0.74, 0.24], [0.74, 0.42], [0.56, 0.42]]); poly(side, [[0.59, 0.27], [0.71, 0.27], [0.71, 0.39], [0.59, 0.39]]);
      if (things) { poly('#c9823a', [[0.24, 0.62], [0.68, 0.62], [0.72, 0.66], [0.2, 0.66]]); poly('#8a5530', [[0.26, 0.66], [0.3, 0.66], [0.3, 0.84], [0.26, 0.84]]); poly('#8a5530', [[0.62, 0.66], [0.66, 0.66], [0.66, 0.84], [0.62, 0.84]]); poly('#683a26', [[0.34, 0.565], [0.52, 0.565], [0.52, 0.62], [0.34, 0.62]]); poly('#f7e5c9', [[0.34, 0.55], [0.52, 0.55], [0.52, 0.575], [0.34, 0.575]]); } });
    const m = card(w, h, t, { fig: 0, flat: 1 }); m.position.set(0, h / 2, 0.008); root.add(m);
  }
  const leaf = group(-w / 2, 0, 0.07), P = new Kit({ line: 0.9, nosolid: true }); P.box(w - 0.02, h - 0.02, 0.045, leafCol, w / 2, h / 2, 0); P.box(w * 0.68, h * 0.34, 0.012, dark(leafCol, 0.88), w / 2, h * 0.7, 0.028, { line: 0.5 }).box(w * 0.68, h * 0.3, 0.012, dark(leafCol, 0.88), w / 2, h * 0.27, 0.028, { line: 0.5 }).ball(0.035, 0.035, 0.035, '#d5b56a', w - 0.1, 1.02, 0.05); P.build(leaf); root.add(leaf);
  const open = k => { leaf.rotation.y = -2.55 * k; }; open(1);
  return { root, leaf, grip: [w / 2 - 0.1, 1.0, 0.1], open, at: [w / 2 - 0.09, 1.0, 0.1] };
}
// ---- an ordinary chair: 44 x 46 x 91 cm, four splayed legs, two slats in the back
export function chair(o = {}) {
  const { wood = '#aa7543', hi = '#d99a58', sh = '#80502f' } = o, root = group(), K = own(), t = 0.07;
  for (const [x, z] of [[-1, 1], [1, 1], [-1, -1], [1, -1]]) K.box(0.036, 0.45, 0.036, wood, x * 0.188, 0.222, z * 0.196, { rz: x * t, rx: -z * t, sh }); K.box(0.44, 0.04, 0.46, hi, 0, 0.45, 0, { sh: wood }); K.box(0.4, 0.04, 0.42, wood, 0, 0.415, 0, { sh, line: 0.4 });
  for (const x of [-0.19, 0.19]) K.box(0.036, 0.47, 0.036, wood, x, 0.69, -0.225, { rx: -0.07, sh }); for (const y of [0.72, 0.87]) K.box(0.36, 0.075, 0.022, hi, 0, y, -0.225 - (y - 0.69) * 0.07, { sh: wood });
  K.build(root); return { root, grip: [0, 0.9, -0.24] };
}
export function officechair(o = {}) {
  const { col = '#b9523d' } = o, root = group(), K = own();
  for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2, x = Math.sin(a) * 0.3, z = Math.cos(a) * 0.3; K.rod([0, 0.11, 0], [x, 0.075, z], 0.022, '#2e3340'); K.cyl(0.034, 0.034, 0.045, '#20222c', x, 0.036, z, { rz: Math.PI / 2, ry: a }); }
  K.cyl(0.03, 0.035, 0.34, '#9aa0ac', 0, 0.28, 0); K.shape(rounded(-0.24, -0.23, 0.24, 0.23, 0.09), 0.08, col, 0, 0.49, 0, { rx: Math.PI / 2 }); K.box(0.06, 0.34, 0.035, '#2e3340', 0, 0.63, -0.24); K.shape(rounded(-0.21, -0.24, 0.21, 0.24, 0.13), 0.065, col, 0, 0.95, -0.25, { rx: -0.08 });
  for (const s of [-1, 1]) { K.box(0.03, 0.19, 0.03, '#2e3340', s * 0.265, 0.6, -0.02); K.box(0.055, 0.035, 0.26, '#2e3340', s * 0.265, 0.71, -0.02); }
  K.build(root); return { root, grip: [0, 1.15, -0.27] };
}
// ---- a whole iced cake on its plate, one slice of 45 degrees its own: open(k) draws the slice out. {text} = icing letters on top
export function cake(o = {}) {
  const { text = '' } = o, root = group(), R = 0.11, K = own({ line: 0.7 }); K.lathe([[0, 0.004], [0.1, 0], [0.11, 0.003], [0.14, 0.018], [0.138, 0.023], [0.11, 0.011], [0, 0.011]], '#f4ecd8', 0, 0, 0, { s: 28 }); K.build(root);
  const layers = [[0.011, 0.04, '#683a26', 1], [0.051, 0.012, '#f7e5c9', 1.01], [0.063, 0.038, '#683a26', 1], [0.101, 0.015, '#f7e5c9', 1.04]];
  const wedge = (from, len) => { const g = group(), P = own({ line: 0.7 }); for (const [y, h, c, k] of layers) { P.add(new THREE.CylinderGeometry(R * k, R * k, h, Math.max(3, Math.round(len * 5)), 1, false, from, len), c, 0, y + h / 2, 0, { hard: true }); for (const a of [from, from + len]) P.box(0.003, h, R * k, dark(c, 0.92), Math.sin(a) * R * k / 2, y + h / 2, Math.cos(a) * R * k / 2, { ry: a, line: 0 }); }
    for (let i = 0; i < len * 3; i++) { const a = from + (i + 0.5) / 3; if (a > from + len - 0.1) break; P.ball(0.008, 0.012 + 0.006 * (i % 2), 0.008, '#f7e5c9', Math.sin(a) * R * 1.03, 0.1, Math.cos(a) * R * 1.03, { line: 0 }); } P.build(g); root.add(g); return g; };
  wedge(Math.PI / 8, Math.PI * 1.75); const slice = wedge(-Math.PI / 8, Math.PI / 4);
  const top = drawTex(512, 512, (g, W, H) => { g.clearRect(0, 0, W, H); g.fillStyle = '#af3936'; if (text) { const L = String(text).split(/\s*(?:[;\n]|,(?!\d{3}(?!\d)))\s*/).slice(0, 3); g.textAlign = 'center'; g.textBaseline = 'middle'; L.forEach((l, i) => { g.font = '900 96px "Arial Black", Impact, sans-serif'; const m = Math.max(g.measureText(l).width, 1); g.save(); g.translate(W / 2, H / 2 + (i - (L.length - 1) / 2) * 112); g.scale(Math.min(W * 0.7 / m, 1), 1); g.fillText(l, 0, 0); g.restore(); }); }
    for (let i = 0; i < 18; i++) { const a = i / 18 * Math.PI * 2; g.beginPath(); g.arc(W / 2 + Math.cos(a) * W * 0.42, H / 2 + Math.sin(a) * H * 0.42, 17, 0, 7); g.fill(); } });
  const d = new THREE.Mesh(new THREE.CircleGeometry(R, 32), mat('#ffffff', { map: top, fig: 1, rim: 0, transparent: true })); d.rotation.x = -Math.PI / 2; d.position.y = 0.1175; d.userData.nosolid = true; root.add(d);
  return { root, grip: [0.13, 0.012, 0], slice, open: k => { slice.position.z = 0.1 * k; } };
}
// ---- a passport, 125 x 88 mm, lying on its back cover; its red corner is made to be seen from under a plate
export function passport(o = {}) {
  const root = group(), K = own({ line: 0.6 }), w = 0.088, l = 0.125; K.shape(rounded(-w / 2, -l / 2, w / 2, l / 2, 0.006, 3), 0.004, '#792935', 0, 0.002, 0, { rx: Math.PI / 2 }); K.box(w - 0.006, 0.0022, l - 0.006, '#f0e8d8', 0.001, 0.0052, 0, { line: 0 }); K.shape(rounded(-w / 2, -l / 2, w / 2, l / 2, 0.006, 3), 0.002, '#792935', 0, 0.0072, 0, { rx: Math.PI / 2 });
  K.add(new THREE.TorusGeometry(0.018, 0.0022, 5, 16), '#d5b56a', 0, 0.0086, -0.012, { rx: Math.PI / 2 }); { const oval_ = new THREE.TorusGeometry(0.018, 0.0018, 5, 16); oval_.scale(0.45, 1, 1); K.add(oval_, '#d5b56a', 0, 0.0086, -0.012, { rx: Math.PI / 2 }); } K.box(0.036, 0.001, 0.0022, '#d5b56a', 0, 0.0086, -0.012, { line: 0 }).box(0.044, 0.001, 0.006, '#d5b56a', 0, 0.0086, 0.026, { line: 0 }).box(0.03, 0.001, 0.004, '#d5b56a', 0, 0.0086, 0.04, { line: 0 });
  K.build(root); return { root, grip: [-w / 2 + 0.01, 0.004, l / 2 - 0.02] };
}
// ---- a small red metal aeroplane, its middle of weight at the origin, nose towards +z; {text} = letters along a wing
export function plane(o = {}) {
  const { text = '' } = o, root = group(), K = own({ line: 0.8 }), red = '#d94035', sh = '#8f2220', bare = '#9bacb5';
  K.cyl(0.009, 0.009, 0.075, red, 0, 0, 0.004, { rx: Math.PI / 2, s: 12, sh }); K.ball(0.009, 0.009, 0.013, red, 0, 0, 0.042, { sh }); K.add(new THREE.CylinderGeometry(0.009, 0.003, 0.028, 12), red, 0, 0, -0.047, { rx: Math.PI / 2, sh });
  K.shape(rounded(-0.0575, -0.012, 0.0575, 0.012, 0.011, 4), 0.0022, red, 0, -0.001, 0.008, { rx: Math.PI / 2, sh }); K.shape(rounded(-0.026, -0.008, 0.026, 0.008, 0.007, 3), 0.002, red, 0, 0.002, -0.054, { rx: Math.PI / 2, sh }); K.shape([[-0.013, 0], [0.004, 0], [-0.004, 0.022], [-0.013, 0.022]], 0.002, red, 0, 0.004, -0.053, { ry: -Math.PI / 2, sh });
  K.ball(0.006, 0.005, 0.01, '#2b4a5e', 0, 0.009, 0.014); K.box(0.045, 0.004, 0.002, bare, 0, 0, 0.058); K.ball(0.004, 0.004, 0.004, bare, 0, 0, 0.056); for (const [x, z] of [[0.046, 0.016], [-0.05, 0.0], [0.014, -0.05]]) K.box(0.006, 0.0028, 0.004, bare, x, 0.0005, z, { ry: 0.6, line: 0 });
  K.add(new THREE.TorusGeometry(0.0055, 0.0014, 4, 12), bare, 0, 0, -0.065, { ry: Math.PI / 2 }); K.build(root);
  if (text) { const t = drawTex(256, 64, (g, W, H) => { g.clearRect(0, 0, W, H); g.fillStyle = '#f7ddad'; g.font = '900 52px "Arial Black", Impact, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, W / 2, H / 2, W * 0.95); }); const m = new THREE.Mesh(new THREE.PlaneGeometry(0.046, 0.0125), mat('#ffffff', { map: t, fig: 1, rim: 0, transparent: true })); m.rotation.x = -Math.PI / 2; m.position.set(-0.028, 0.0016, 0.008); root.add(m); }
  return { root, grip: [0, -0.006, 0] };
}
// ---- a boarding pass, 203 x 83 mm (a little larger than life so it reads), lying flat; {old: true} yellowed, creased, with a small photo clipped on; {text} = the stamp
export function boardingpass(o = {}) {
  const { text = '', old = false } = o, root = group(), w = 0.203, h = 0.083;
  const t = drawTex(812, 332, (g, W, H) => { g.fillStyle = old ? '#e9d9b5' : '#f9f5e9'; g.fillRect(0, 0, W, H); g.fillStyle = '#225a9d'; g.fillRect(0, 0, W, 78); g.fillStyle = '#f9f5e9'; g.save(); g.translate(60, 40); g.rotate(-0.3); g.fillRect(-30, -5, 60, 10); g.fillRect(-6, -26, 12, 52); g.restore(); g.fillStyle = '#2a2630'; for (const [x, y, ww] of [[40, 116, 190], [40, 186, 260], [330, 116, 150], [40, 250, 120], [650, 116, 120], [650, 186, 90]]) g.fillRect(x, y, ww, 22); for (let x = 200, i = 0; x < 560; x += 9 + (i * 5) % 9, i++) g.fillRect(x, 250, 4 + i % 3 * 2, 56);
    g.strokeStyle = '#8f8676'; g.lineWidth = 5; g.setLineDash([14, 12]); g.beginPath(); g.moveTo(620, 0); g.lineTo(620, H); g.stroke(); g.setLineDash([]);
    if (text) { g.save(); g.translate(420, 200); g.rotate(-0.16); g.strokeStyle = g.fillStyle = '#c0322c'; g.lineWidth = 9; g.strokeRect(-150, -52, 300, 104); g.font = '900 74px "Arial Black", Impact, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 0, 4, 270); g.restore(); }
    if (old) { g.strokeStyle = 'rgba(120,90,50,0.5)'; g.lineWidth = 7; g.beginPath(); g.moveTo(260, 0); g.lineTo(520, H); g.stroke(); g.fillStyle = '#c9b48a'; for (const [x, y, dx, dy] of [[W, 0, -60, 52], [0, H, 66, -48]]) { g.beginPath(); g.moveTo(x, y); g.lineTo(x + dx, y); g.lineTo(x, y + dy); g.fill(); } } });
  const m = card(w, h, t); m.rotation.x = -Math.PI / 2; m.position.y = 0.002; m.castShadow = true; root.add(m); const K = own({ line: 0.6 }); K.box(w, 0.001, h, old ? '#c9b48a' : '#cfc8b4', 0, 0.0008, 0);
  if (old) { K.box(0.04, 0.0015, 0.05, '#f4efe2', -0.075, 0.0035, -0.018, { ry: 0.12 }); K.box(0.032, 0.001, 0.038, '#5e8fb0', -0.075, 0.005, -0.015, { ry: 0.12, line: 0 }); K.ball(0.008, 0.001, 0.009, '#e2a06c', -0.076, 0.0062, -0.022, { line: 0 }); K.ball(0.013, 0.001, 0.009, '#7a3a44', -0.074, 0.0062, -0.005, { line: 0 }); K.add(new THREE.TorusGeometry(0.008, 0.0009, 4, 12), '#8f949c', -0.07, 0.007, -0.043, { rx: Math.PI / 2 }); }
  K.build(root); return { root, grip: [-w / 2 + 0.015, 0.002, 0] };
}
