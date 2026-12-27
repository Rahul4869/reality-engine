// STOCK: what several places share, each once, as a function with options. Built from a Kit: many small solids of many colours
// joined into ONE mesh and ONE ink hull (the colour rides on the vertices), so a whole table is two draw calls, not twenty.
// Every stock function returns {root, ...}: root is a THREE.Group, metres, standing on y = 0, its front towards +z unless said.
// root.userData.solids lists the boxes a person may not stand in (check.mjs reads them). open(k) 0..1 where something opens.
import * as THREE from 'three';
import { U, mat, inkMat } from './ink.js'; import { drawTex } from './shapes.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
const C = h => new THREE.Color(h);
export const dark = (h, k = 0.74) => { const c = C(h); const s = { r: c.r * k, g: c.g * k, b: Math.min(c.b * k * 1.08 + 0.02, 1) }; return '#' + new THREE.Color(s.r, s.g, s.b).getHexString(); };
// a material that takes its colour and its shade colour from the vertices: the ink.js shader with two lines changed
export function vcMat(o = {}) {
  const m = mat('#ffffff', o);
  m.vertexShader = m.vertexShader.replace('varying vec3 vN;', 'attribute vec3 aCol; attribute vec3 aSh; varying vec3 vCol; varying vec3 vSh;\nvarying vec3 vN;').replace('vUv2 = uv;', 'vUv2 = uv; vCol = aCol; vSh = aSh;');
  m.fragmentShader = m.fragmentShader.replace('varying vec3 vN;', 'varying vec3 vCol; varying vec3 vSh;\nvarying vec3 vN;').replace('vec3 base=uColor; vec3 shc = uHasShade>0.5 ? uShade : uColor;', 'vec3 base=vCol; vec3 shc=vSh;').replace('c=mix(c,uColor*1.0,uGlow);', 'c=mix(c,vCol,uGlow);');
  return m;
}
function smooth(g) { // ink hull normals: the mean of the normals that meet in one point, so a box keeps its outline at the corners
  const p = g.getAttribute('position'), n = g.getAttribute('normal'), map = new Map(), out = new Float32Array(p.count * 3), key = i => Math.round(p.getX(i) * 1e4) + ',' + Math.round(p.getY(i) * 1e4) + ',' + Math.round(p.getZ(i) * 1e4);
  for (let i = 0; i < p.count; i++) { const k = key(i), a = map.get(k) || [0, 0, 0]; a[0] += n.getX(i); a[1] += n.getY(i); a[2] += n.getZ(i); map.set(k, a); }
  for (let i = 0; i < p.count; i++) { const a = map.get(key(i)), l = Math.hypot(...a) || 1; out[i * 3] = a[0] / l; out[i * 3 + 1] = a[1] / l; out[i * 3 + 2] = a[2] / l; }
  return new THREE.BufferAttribute(out, 3);
}
// PAINT: a colour written as '$name' is a role: its colour comes from the Kit's o.pal and a light state may repaint it (law.js paint)
export const ROLES = [''];
export const role = n => { let i = ROLES.indexOf(n); if (i < 0) i = ROLES.push(n) - 1; return i; };
export class Kit { // o: {line, glow, flat, cast, pal}
  constructor(o = {}) { this.o = o; this.parts = []; this.solids = []; }   // a part with {lit: true} keeps its lit tone and casts nothing
  add(geo, col, x, y, z, o = {}) {
    let g = geo.index ? geo.toNonIndexed() : geo; g.deleteAttribute('uv'); g.setAttribute('onormal', o.hard ? g.getAttribute('normal').clone() : smooth(g));
    const M = new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(o.rx || 0, o.ry || 0, o.rz || 0, o.order || 'YXZ')), new THREE.Vector3(1, 1, 1));
    if (o.m) M.premultiply(o.m); g.applyMatrix4(M); const on = g.getAttribute('onormal'), nm = new THREE.Matrix3().getNormalMatrix(M), v = new THREE.Vector3();
    for (let i = 0; i < on.count; i++) { v.fromBufferAttribute(on, i).applyMatrix3(nm).normalize(); on.setXYZ(i, v.x, v.y, v.z); }
    let r = 0; if (col[0] === '$') { r = role(col.slice(1)); col = this.o.pal?.[col.slice(1)] || '#808080'; }
    const n = g.getAttribute('position').count, a = new Float32Array(n * 3), s = new Float32Array(n * 3), c1 = C(col), c2 = C(o.sh || dark(col)); g.setAttribute('aRole', new THREE.BufferAttribute(new Float32Array(n).fill(r), 1)); for (let i = 0; i < n; i++) { a.set([c1.r, c1.g, c1.b], i * 3); s.set([c2.r, c2.g, c2.b], i * 3); }
    g.setAttribute('aCol', new THREE.BufferAttribute(a, 3)); g.setAttribute('aSh', new THREE.BufferAttribute(s, 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
    const L = o.line ?? this.o.line ?? 1; this.parts.push({ g, L: o.lit ? L + '|lit' : L }); if (o.solid !== false && !this.o.nosolid) { g.computeBoundingBox(); this.solids.push(g.boundingBox.clone()); } return this;
  }
  box(w, h, d, col, x, y, z, o = {}) { return this.add(new THREE.BoxGeometry(w, h, d), col, x, y, z, o); }
  cyl(r0, r1, h, col, x, y, z, o = {}) { return this.add(new THREE.CylinderGeometry(r0, r1, h, o.s ?? 10, 1), col, x, y, z, o); }
  ball(rx, ry, rz, col, x, y, z, o = {}) { const g = new THREE.SphereGeometry(1, o.s ?? 10, o.s2 ?? 7); g.scale(rx, ry, rz); return this.add(g, col, x, y, z, o); }
  lathe(pts, col, x, y, z, o = {}) { return this.add(new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(...p)), o.s ?? 12), col, x, y, z, { ...o, hard: true }); }
  shape(pts, depth, col, x, y, z, o = {}) { const s = new THREE.Shape(pts.map(p => new THREE.Vector2(...p))); const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: false, curveSegments: 4 }); g.translate(0, 0, -depth / 2); return this.add(g, col, x, y, z, o); }
  rod(a, b, r, col, o = {}) { const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), g = new THREE.CylinderGeometry(r, r, d.length(), o.s ?? 6, 1); g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize())); const m = A.add(B).multiplyScalar(0.5); return this.add(g, col, m.x, m.y, m.z, o); }
  build(parent) { // one mesh and one hull for each line width
    const g = new THREE.Group(), by = {}; for (const p of this.parts) (by[p.L] ||= []).push(p.g);
    for (const [L, gs] of Object.entries(by)) { const geo = mergeGeometries(gs, false); const flat_ = L.endsWith('|lit'), m = new THREE.Mesh(geo, vcMat(flat_ ? { ...this.o, flat: 1 } : this.o)); m.castShadow = !flat_ && (this.o.cast ?? true); m.receiveShadow = true; m.frustumCulled = false; g.add(m); if (parseFloat(L) > 0) { const h = new THREE.Mesh(geo, inkMat({ px: parseFloat(L) })); h.frustumCulled = false; g.add(h); } }
    g.userData.solids = this.solids; if (parent) parent.add(g); return g;
  }
}
export const group = (x = 0, y = 0, z = 0, ry = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); g.rotation.y = ry; return g; };
// a flat picture (sign, poster, far houses, rain): one draw call, no ink, takes no shadow from itself
export function flat(w, h, tex, x, y, z, o = {}) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat('#ffffff', { map: tex, flat: o.flat ?? 1, glow: o.glow ?? 0, transparent: !!o.transparent, side: o.side })); m.position.set(x, y, z); m.rotation.set(o.rx || 0, o.ry || 0, 0); m.receiveShadow = !o.glow; m.renderOrder = o.order || 0; if (o.transparent) m.material.depthWrite = false; m.userData.nosolid = true; return m; }
// ---- what is seen through a window: sky, the houses across, their lit windows; redrawn for each light and weather
export function viewTex(kind = 'street', w = 512, h = 384, day = ['#f0c890', '#6aa8d0']) {   // day: the houses by day and their windows; a room whose bed stands before the window takes calmer ones
  const t = drawTex(w, h, () => {}); t.set = (n = 'day', wet = false) => t.redraw((g) => {
    if (kind === 'room') { // a far room behind a house window: glass by day, a lamp or a dark room after
      const lit = n === 'room_lit', q0 = g.createLinearGradient(0, 0, w, h); q0.addColorStop(0, n === 'day' ? '#7f929c' : lit ? '#c9a56e' : '#232838'); q0.addColorStop(1, n === 'day' ? '#55646e' : lit ? '#8a6a4c' : '#151a28'); g.fillStyle = q0; g.fillRect(0, 0, w, h);
      if (n === 'day') { g.fillStyle = 'rgba(255,255,255,0.22)'; g.beginPath(); g.moveTo(w * 0.1, h); g.lineTo(w * 0.55, 0); g.lineTo(w * 0.75, 0); g.lineTo(w * 0.3, h); g.fill(); }
      if (lit) { g.fillStyle = '#5a4434'; g.fillRect(0, h * 0.62, w, h); g.fillStyle = '#e9cf98'; g.beginPath(); g.arc(w * 0.62, h * 0.3, h * 0.08, 0, 7); g.fill(); }
      g.fillStyle = n === 'day' ? '#b8b2a4' : lit ? '#d9c8a8' : '#2a2f40'; g.fillRect(0, 0, w * 0.16, h); g.fillRect(w * 0.84, 0, w * 0.16, h); return; }
    const sky = { day: ['#6cbcec', '#c8ecff'], evening: ['#56577e', '#d89a78'], night: ['#121833', '#273356'] }[n], q = g.createLinearGradient(0, 0, 0, h);
    const low = kind === 'sky' && n === 'night'; q.addColorStop(0, wet ? '#7d8790' : low ? '#41599a' : sky[0]); q.addColorStop(1, wet ? '#a3aaae' : low ? '#5470ac' : sky[1]); g.fillStyle = q; g.fillRect(0, 0, w, h);
    if (kind === 'sky' && n === 'night') { g.fillStyle = '#e8e4cc'; for (let i = 0; i < 60; i++) g.fillRect((i * 137.5) % w, (i * 71.3) % (h * 0.75), 1 + i % 2, 1 + i % 2); g.beginPath(); g.arc(w * 0.72, h * 0.24, h * 0.07, 0, 7); g.fill(); }
    if (kind === 'field') { const gy = h * 0.62; g.fillStyle = n === 'day' ? '#8a948a' : n === 'evening' ? '#4e5054' : '#1c2028'; g.fillRect(0, gy, w, h); g.fillStyle = n === 'day' ? '#6d7476' : '#2c3036'; g.fillRect(0, gy + h * 0.12, w, h * 0.1); g.fillStyle = n === 'day' ? '#d8d4c4' : '#e0c27a'; for (let i = 0; i < 16; i++) g.fillRect(i * w / 16 + 8, gy + h * 0.165, w / 40, n === 'day' ? 2 : 3);
      g.fillStyle = n === 'day' ? '#8e98a0' : '#2a3040'; g.fillRect(w * 0.05, gy - h * 0.1, w * 0.35, h * 0.1); g.fillRect(w * 0.6, gy - h * 0.06, w * 0.3, h * 0.06);
      g.save(); g.translate(w * 0.58, gy + h * 0.04); g.fillStyle = n === 'day' ? '#e4e4e0' : '#8a90a0'; g.beginPath(); g.moveTo(-w * 0.16, 0); g.lineTo(w * 0.14, -6); g.quadraticCurveTo(w * 0.17, 0, w * 0.14, 8); g.lineTo(-w * 0.16, 6); g.closePath(); g.fill(); g.beginPath(); g.moveTo(-w * 0.02, 2); g.lineTo(-w * 0.09, 22); g.lineTo(-w * 0.05, 22); g.lineTo(w * 0.04, 2); g.fill(); g.beginPath(); g.moveTo(-w * 0.15, 0); g.lineTo(-w * 0.165, -h * 0.09); g.lineTo(-w * 0.13, -h * 0.09); g.lineTo(-w * 0.1, -2); g.fill(); g.restore(); return; }
    const far = kind === 'town' ? 0.55 : kind === 'sky' ? 0.8 : 0.28, rows = kind === 'town' ? 18 : 6, wall = { day: day[0], evening: '#5d5160', night: '#1d2135' }[n], lit = n === 'day' ? null : n === 'evening' ? '#e7c27a' : '#e9b85c';
    for (let i = 0; i < rows; i++) { const bw = w / rows * (kind === 'town' ? 1.1 : 1.0), x = i * w / rows, top = h * far + ((i * 53) % 7) * h * (kind === 'town' ? 0.035 : 0.05); g.fillStyle = i % 2 ? wall : dark(wall, 0.88); g.fillRect(x, top, bw + 1, h); if (kind !== 'town') { g.fillStyle = dark(wall, 0.7); g.fillRect(x, top - 6, bw + 1, 8); }
      const ww = kind === 'town' ? 4 : 18, wh = kind === 'town' ? 5 : 26, gx = kind === 'town' ? 8 : 34, gy = kind === 'town' ? 10 : 46;
      for (let yy = top + gy * 0.5; yy < h - wh; yy += gy) for (let xx = x + gx * 0.35; xx < x + bw - ww; xx += gx) { const on = lit && ((xx * 7 + yy * 3 + i) % 5 < 2); g.fillStyle = on ? lit : n === 'day' ? day[1] : dark(wall, 0.6); g.fillRect(xx, yy, ww, wh); } }
    if (wet) { g.strokeStyle = 'rgba(220,228,235,0.55)'; g.lineWidth = 1.2; for (let i = 0; i < 140; i++) { const x = (i * 97.13) % w, y = (i * 53.7) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 5, y + 22); g.stroke(); } }
  }); t.set(); return t;
}
// ---- door in a frame; hinge on the left as seen from the front; open(k) swings it inwards (-z); o.gap = strip of light under it
export function door(o = {}) {
  const { w = 0.86, h = 2.04, col = '#8a7a66', frame = '#d9d2c0' } = o, root = group(), F = new Kit(), L = new Kit({ line: 1 }); root.userData.dive = { kind: 'door', at: [0, h / 2, 0.03], w, h };      // dive: what a camera may fly into (dive.js)
  F.box(0.07, h + 0.07, 0.12, frame, -w / 2 - 0.035, (h + 0.07) / 2, 0, { solid: false }).box(0.07, h + 0.07, 0.12, frame, w / 2 + 0.035, (h + 0.07) / 2, 0, { solid: false }).box(w + 0.14, 0.07, 0.12, frame, 0, h + 0.035, 0, { solid: false }); F.build(root);
  const leaf = group(-w / 2, 0, 0); L.box(w - 0.01, h - 0.01, 0.045, col, w / 2, h / 2, 0); L.box(w * 0.7, h * 0.36, 0.01, dark(col, 0.9), w / 2, h * 0.7, 0.026, { line: 0.5, solid: false }).box(w * 0.7, h * 0.3, 0.01, dark(col, 0.9), w / 2, h * 0.27, 0.026, { line: 0.5, solid: false });
  L.ball(0.03, 0.03, 0.03, '#b9a98a', w - 0.09, 1.0, 0.05, { s: 8, s2: 6, solid: false }).box(0.05, 0.12, 0.012, '#8f8470', w - 0.09, 1.0, 0.03, { solid: false }); L.build(leaf); root.add(leaf);
  if (o.gap) { const s = new THREE.Mesh(new THREE.PlaneGeometry(w - 0.06, 0.03), mat('#ffd890', { flat: 1, glow: 1 })); s.position.set(0, 0.012, -0.03); root.add(s); const p = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.9, 0.35), mat('#ffe2a8', { flat: 1, glow: 1, transparent: true })); p.material.uniforms.uColor.value.set('#c9a66a'); p.rotation.x = -Math.PI / 2; p.position.set(0, 0.004, 0.17); p.material.opacity = 0.5; root.add(p); }
  return { root, leaf, open: k => { leaf.rotation.y = 1.45 * k; }, at: [w / 2 - 0.09, 1.0, 0.06] };
}
// ---- window: a frame, two panes; the view behind it follows light(n); open(k) swings the right pane in
export function window(o = {}) {
  const { w = 1.3, h = 1.25, frame = '#e4ddcc', kind = 'street', sill = true } = o, root = group(), F = new Kit({ line: 0.8 }), tex = viewTex(kind); root.userData.dive = { kind: 'window', at: [0, 0, 0.06], w, h };
  root.add(flat(w, h, tex, 0, 0, -0.04)); const T = 0.06; F.box(w + 2 * T, T, 0.1, frame, 0, h / 2 + T / 2, 0, { solid: false }).box(w + 2 * T, T, 0.1, frame, 0, -h / 2 - T / 2, 0, { solid: false }).box(T, h, 0.1, frame, -w / 2 - T / 2, 0, 0, { solid: false }).box(T, h, 0.1, frame, w / 2 + T / 2, 0, 0, { solid: false });
  if (sill) F.box(w + 0.24, 0.04, 0.2, frame, 0, -h / 2 - 0.07, 0.06, { solid: false }); F.box(0.04, h, 0.05, frame, 0, 0, 0.01, { solid: false }); F.build(root);
  const pane = group(w / 2, 0, 0.02), P = new Kit({ line: 0.7 }); P.box(0.035, h, 0.04, frame, -0.0175, 0, 0, { solid: false }).box(w / 2, 0.035, 0.04, frame, -w / 4, h / 2 - 0.0175, 0, { solid: false }).box(w / 2, 0.035, 0.04, frame, -w / 4, -h / 2 + 0.0175, 0, { solid: false }).box(w / 2, 0.03, 0.03, frame, -w / 4, h * 0.1, 0, { solid: false }); P.build(pane); root.add(pane);
  return { root, tex, set: (n, wet) => tex.set(n, wet), open: k => { pane.rotation.y = -1.2 * k; }, at: [w / 2 - 0.1, 0, 0.05] };
}
export function table(o = {}) { const { w = 1.0, d = 0.7, h = 0.74, col = '#8c6d52', leg = '#5e4a3c', round = false } = o, root = group(), K = new Kit();
  if (round) { K.cyl(w / 2, w / 2, 0.04, col, 0, h - 0.02, 0, { s: 18 }); K.cyl(0.04, 0.05, h - 0.04, leg, 0, (h - 0.04) / 2, 0); K.cyl(0.22, 0.24, 0.03, leg, 0, 0.015, 0, { s: 12 }); }
  else { K.box(w, 0.04, d, col, 0, h - 0.02, 0); for (const [x, z] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) K.box(0.045, h - 0.04, 0.045, leg, x * (w / 2 - 0.06), (h - 0.04) / 2, z * (d / 2 - 0.06)); K.box(w - 0.1, 0.07, 0.02, leg, 0, h - 0.075, d / 2 - 0.06, { solid: false }); }
  K.build(root); return { root, top: h }; }
export function chair(o = {}) { const { col = '#7d6650', seat = col, h = 0.45, worn = false } = o, root = group(), K = new Kit();
  K.box(0.44, 0.04, 0.42, seat, 0, h, 0); for (const [x, z] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) K.box(0.035, h, 0.035, col, x * 0.19, h / 2, z * 0.18); K.box(0.035, 0.48, 0.035, col, -0.19, h + 0.24, -0.18).box(0.035, 0.48, 0.035, col, 0.19, h + 0.24, -0.18).box(0.42, 0.11, 0.025, col, 0, h + 0.38, -0.185).box(0.42, 0.04, 0.025, col, 0, h + 0.2, -0.185);
  if (worn) K.box(0.16, 0.012, 0.12, dark(seat, 0.82), 0.07, h + 0.022, 0.05, { line: 0, solid: false }); K.build(root); return { root, seat: h }; }
export function bed(o = {}) { const { w = 1.5, l = 2.05, col = '#6e6a7c', sheet = '#d8d2c4', cover = '#5f7389' } = o, root = group(), K = new Kit();
  K.box(w, 0.32, l, col, 0, 0.16, l / 2).box(w + 0.06, 0.95, 0.07, col, 0, 0.475, 0.035).box(w - 0.06, 0.18, l - 0.12, sheet, 0, 0.41, l / 2 + 0.03);
  K.box(w * 0.38, 0.12, 0.38, '#e6e0d2', -w * 0.22, 0.56, 0.3, { solid: false }).box(w * 0.38, 0.12, 0.38, '#e6e0d2', w * 0.22, 0.555, 0.3, { solid: false, rz: 0.06 }); K.box(w - 0.02, 0.1, l * 0.6, cover, 0, 0.53, l * 0.66, { solid: false }); K.box(w * 0.5, 0.09, 0.25, dark(cover, 0.85), w * 0.18, 0.6, l * 0.42, { ry: 0.3, solid: false }); K.build(root); return { root }; }
export function wardrobe(o = {}) { const { w = 1.0, h = 2.0, d = 0.58, col = '#9a8a74' } = o, root = group(), K = new Kit(); K.box(w, h, d, col, 0, h / 2, d / 2).box(w + 0.04, 0.05, d + 0.03, dark(col, 0.9), 0, h + 0.025, d / 2); K.box(w - 0.04, h - 0.08, 0.02, dark(col, 0.55), 0, h / 2, d + 0.005, { line: 0, solid: false }); K.build(root);
  const doors = [-1, 1].map(s => { const g = group(s * w / 2, 0.04, d + 0.02), D = new Kit(); D.box(w / 2 - 0.01, h - 0.09, 0.025, col, -s * (w / 4), (h - 0.09) / 2, 0, { solid: false }); D.box(0.02, 0.22, 0.025, '#c9c0ac', -s * (w / 2 - 0.06), h * 0.52, 0.025, { solid: false }); D.build(g); root.add(g); return { g, s }; });
  return { root, open: k => doors.forEach(({ g, s }) => g.rotation.y = s * 1.5 * k), at: [0.06, 1.05, d + 0.06] }; }
export function shelf(o = {}) { const { w = 1.0, rows = 2, col = '#8a7360', items = true } = o, root = group(), K = new Kit(), pal = ['#8b6a5a', '#5f6f7c', '#a89a78', '#6f7a5c', '#7c5f6a'];
  for (let r = 0; r < rows; r++) { const y = r * 0.36; K.box(w, 0.03, 0.24, col, 0, y, 0.12, { solid: false }); if (items) for (let i = 0; i < 7; i++) { const hh = 0.18 + 0.05 * ((i * 3 + r) % 3); if ((i + r) % 4 === 3) continue; K.box(0.04 + 0.01 * (i % 2), hh, 0.17, pal[(i + r * 2) % 5], -w / 2 + 0.1 + i * (w - 0.18) / 7, y + 0.015 + hh / 2, 0.12, { rz: i === 5 ? 0.25 : 0, solid: false, line: 0.7 }); } }
  K.box(0.03, 0.12, 0.03, col, -w / 2 + 0.06, -0.06, 0.015, { solid: false }).box(0.03, 0.12, 0.03, col, w / 2 - 0.06, -0.06, 0.015, { solid: false }); K.build(root); return { root }; }
export function counter(o = {}) { const { w = 2.0, h = 0.92, d = 0.62, col = '#8c8578', top = '#cfc6b2' } = o, root = group(), K = new Kit(); K.box(w, h - 0.04, d - 0.03, col, 0, (h - 0.04) / 2, d / 2 - 0.015).box(w + 0.03, 0.04, d + 0.03, top, 0, h - 0.02, d / 2);
  for (let i = 0; i < Math.round(w / 0.6); i++) K.box(0.004, h * 0.7, 0.004, dark(col, 0.6), -w / 2 + (i + 1) * w / Math.round(w / 0.6), h * 0.45, d - 0.028, { line: 0.6, solid: false }); K.build(root); return { root, top: h }; }
export function lamp(o = {}) { const { kind = 'hang', shade = '#c9b48a', len = 0.6 } = o, root = group(), K = new Kit(), B = new Kit({ glow: 1, line: 0, cast: false });
  if (kind === 'hang') { K.rod([0, 0, 0], [0, -len, 0], 0.006, '#2a2a33', { solid: false }); K.lathe([[0.03, -len], [0.06, -len - 0.02], [0.2, -len - 0.17], [0.19, -len - 0.175], [0.05, -len - 0.04]], shade, 0, 0, 0, { solid: false }); B.ball(0.05, 0.05, 0.05, '#fff1c2', 0, -len - 0.14, 0, { solid: false }); }
  else if (kind === 'stand') { K.cyl(0.15, 0.17, 0.03, '#3a3a40', 0, 0.015, 0); K.rod([0, 0, 0], [0, 1.45, 0], 0.012, '#3a3a40', { solid: false }); K.lathe([[0.12, 1.32], [0.2, 1.32], [0.15, 1.6], [0.1, 1.6]], shade, 0, 0, 0, { solid: false }); B.ball(0.05, 0.05, 0.05, '#fff1c2', 0, 1.4, 0, { solid: false }); }
  else { K.lathe([[0, 0], [0.07, 0], [0.06, 0.03], [0.015, 0.05], [0.015, 0.28], [0, 0.28]], '#4a4a52', 0, 0, 0); K.lathe([[0.06, 0.26], [0.13, 0.26], [0.09, 0.44], [0.05, 0.44]], shade, 0, 0, 0, { solid: false }); B.ball(0.035, 0.035, 0.035, '#fff1c2', 0, 0.31, 0, { solid: false }); }
  K.build(root); B.build(root); return { root }; }
// ---- wall clock, its face towards +z; set(h, m, s) puts the hands; o.second: a thin red second hand
export function clock(o = {}) { const { r = 0.17, rim = '#3b3a40', face = '#ece6d6' } = o, root = group(), K = new Kit({ line: 0.8 }); root.userData.dive = { kind: 'clock', at: [0, 0, 0.03], w: 2 * r, h: 2 * r }; K.cyl(r, r, 0.04, rim, 0, 0, 0, { rx: Math.PI / 2, s: 20 }); K.cyl(r * 0.88, r * 0.88, 0.01, face, 0, 0, 0.021, { rx: Math.PI / 2, s: 20, line: 0 });
  for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; K.box(i % 3 ? 0.008 : 0.014, r * (i % 3 ? 0.1 : 0.16), 0.004, '#2a2830', Math.sin(a) * r * 0.74, Math.cos(a) * r * 0.74, 0.028, { rz: -a, line: 0, solid: false }); } K.build(root);
  const hand = (len, wd, col, z) => { const g = group(0, 0, z), H = new Kit({ line: 0, cast: false }); H.box(wd, len, 0.005, col, 0, len / 2 - len * 0.12, 0, { solid: false }); H.build(g); root.add(g); return g; };
  const hh = hand(r * 0.5, 0.016, '#1f1d24', 0.032), mm = hand(r * 0.74, 0.011, '#1f1d24', 0.036), ss = o.second ? hand(r * 0.8, 0.004, '#b8322c', 0.04) : null;
  const set = (h = 10, m = 10, s = 0) => { hh.rotation.z = -((h % 12) + m / 60) / 12 * Math.PI * 2; mm.rotation.z = -(m + s / 60) / 60 * Math.PI * 2; if (ss) ss.rotation.z = -s / 60 * Math.PI * 2; }; set(o.h ?? 10, o.m ?? 10); return { root, set, second: ss }; }
export function mirror(o = {}) { const { w = 0.5, h = 0.8, frame = '#8a7a5e' } = o, root = group(), K = new Kit({ line: 0.8 }); K.box(w + 0.06, h + 0.06, 0.03, frame, 0, 0, 0, { solid: false }); K.build(root); root.userData.dive = { kind: 'mirror', at: [0, 0, 0.017], w, h };
  const t = drawTex(128, 256, (g, W, H) => { const q = g.createLinearGradient(0, 0, W, H); q.addColorStop(0, '#9eadb5'); q.addColorStop(0.5, '#c8d2d4'); q.addColorStop(1, '#8796a0'); g.fillStyle = q; g.fillRect(0, 0, W, H); g.fillStyle = 'rgba(255,255,255,0.35)'; g.beginPath(); g.moveTo(W * 0.15, H * 0.6); g.lineTo(W * 0.45, H * 0.25); g.lineTo(W * 0.55, H * 0.25); g.lineTo(W * 0.25, H * 0.6); g.fill(); });
  root.add(flat(w, h, t, 0, 0, 0.017, { glow: 0.3 })); return { root }; }
// ---- stairs going down from y = 0 towards -z (o.down) or up (default), with a rail on the right
export function stairs(o = {}) { const { w = 1.0, n = 8, rise = 0.18, run = 0.27, col = '#8a7b6a', down = false } = o, root = group(), K = new Kit(); const s = down ? -1 : 1;
  for (let i = 0; i < n; i++) { const y = s * (i + (down ? 1 : 0.5)) * rise; K.box(w, rise, run + 0.02, i % 2 ? col : dark(col, 0.92), 0, down ? -(i + 0.5) * rise - 0.001 : (i + 0.5) * rise, -i * run - run / 2, { solid: !down }); K.box(w + 0.02, 0.025, 0.04, dark(col, 0.75), 0, down ? -i * rise : (i + 1) * rise, -i * run - 0.02, { line: 0.6, solid: false }); }
  K.rod([w / 2 - 0.04, 0.95, 0.1], [w / 2 - 0.04, 0.95 + s * n * rise, -n * run], 0.025, '#5b4a3c', { solid: false }); for (let i = 0; i <= n; i += 2) K.rod([w / 2 - 0.04, s * i * rise, -i * run], [w / 2 - 0.04, 0.95 + s * i * rise, -i * run], 0.012, '#5b4a3c', { solid: false });
  K.build(root); return { root }; }
export function plant(o = {}) { const { h = 0.9, pot = '#9a6b52', leaf = '#55734a' } = o, root = group(), K = new Kit({ line: 0.7 }); K.lathe([[0, 0], [0.13, 0], [0.16, h * 0.32], [0.17, h * 0.35], [0, h * 0.35]], pot, 0, 0, 0);
  for (let i = 0; i < 9; i++) { const a = i * 2.4, r = 0.08 + 0.05 * (i % 3), y = h * 0.4 + (i % 4) * h * 0.14; K.ball(0.07, 0.025, 0.17, i % 2 ? leaf : dark(leaf, 0.85), Math.sin(a) * r, y, Math.cos(a) * r, { ry: a, rx: -0.5 - 0.2 * (i % 2), solid: false, s: 7, s2: 5 }); K.rod([0, h * 0.33, 0], [Math.sin(a) * r * 0.6, y - 0.02, Math.cos(a) * r * 0.6], 0.008, dark(leaf, 0.7), { solid: false, line: 0 }); }
  K.build(root); return { root }; }
export function radiator(o = {}) { const { w = 0.9, h = 0.6, col = '#d8d2c4' } = o, root = group(), K = new Kit({ line: 0.6 }); const n = Math.round(w / 0.07); for (let i = 0; i < n; i++) K.box(0.05, h, 0.08, col, -w / 2 + (i + 0.5) * w / n, h / 2, 0.06, { solid: false }); K.box(w, 0.03, 0.03, dark(col, 0.85), 0, 0.06, 0.06, { solid: false }).box(w, 0.03, 0.03, dark(col, 0.85), 0, h - 0.06, 0.06, { solid: false }); K.build(root); return { root }; }
// ---- outside
export function lampPost(o = {}) { const { h = 3.6, col = '#3c4148' } = o, root = group(), K = new Kit(), B = new Kit({ glow: 1, line: 0, cast: false }); K.cyl(0.09, 0.11, 0.3, col, 0, 0.15, 0); K.cyl(0.045, 0.06, h, col, 0, h / 2, 0); K.rod([0, h - 0.05, 0], [0.45, h + 0.1, 0], 0.03, col, { solid: false }); K.lathe([[0.02, 0], [0.16, -0.05], [0.18, -0.12], [0, -0.12]], col, 0.5, h + 0.12, 0, { solid: false });
  const bulb = new THREE.Group(); B.ball(0.1, 0.05, 0.1, '#fbe3a6', 0.5, h, 0, { solid: false }); B.build(bulb); root.add(bulb); K.build(root); return { root, bulb, set: n => { bulb.visible = n !== 'day'; } }; }
export function tree(o = {}) { const { h = 4.2, col = '#56704a', trunk = '#6a5444' } = o, root = group(), K = new Kit({ line: 0.9 }); K.cyl(0.12, 0.17, h * 0.5, trunk, 0, h * 0.25, 0); K.rod([0, h * 0.42, 0], [0.5, h * 0.66, 0.1], 0.06, trunk, { solid: false }); K.rod([0, h * 0.45, 0], [-0.4, h * 0.7, -0.1], 0.05, trunk, { solid: false });
  for (const [x, y, z, r, c] of [[0, 0.75, 0, 0.32, 0], [0.42, 0.68, 0.2, 0.24, 1], [-0.38, 0.7, -0.1, 0.25, 1], [0.1, 0.9, -0.15, 0.24, 0], [-0.15, 0.62, 0.3, 0.2, 1]]) K.ball(h * r, h * r * 0.82, h * r, c ? dark(col, 0.86) : col, x * h * 0.5, y * h, z * h * 0.5, { solid: false, s: 9, s2: 7 });
  K.build(root); return { root }; }
export function bench(o = {}) { const { w = 1.6, col = '#7a6550', iron = '#33363c' } = o, root = group(), K = new Kit(); for (let i = 0; i < 3; i++) K.box(w, 0.035, 0.11, col, 0, 0.44, -0.15 + i * 0.13); for (let i = 0; i < 2; i++) K.box(w, 0.1, 0.03, col, 0, 0.62 + i * 0.14, -0.27, { rx: -0.2 });
  for (const s of [-1, 1]) { K.box(0.05, 0.44, 0.05, iron, s * (w / 2 - 0.12), 0.22, 0.12); K.box(0.05, 0.44, 0.05, iron, s * (w / 2 - 0.12), 0.22, -0.2); K.box(0.05, 0.5, 0.05, iron, s * (w / 2 - 0.12), 0.68, -0.3, { rx: -0.2, solid: false }); K.box(0.04, 0.04, 0.42, iron, s * (w / 2 - 0.12), 0.62, -0.05, { solid: false }); }
  K.build(root); return { root, seat: 0.46 }; }
export function bin(o = {}) { const { col = '#4c5a52' } = o, root = group(), K = new Kit(); K.cyl(0.22, 0.2, 0.75, col, 0, 0.375, 0, { s: 12 }); K.cyl(0.235, 0.235, 0.05, dark(col, 0.85), 0, 0.76, 0, { s: 12 }); if (o.post) K.cyl(0.035, 0.035, 0.9, '#3a3d42', 0, 0.45, -0.26); K.build(root); return { root }; }
export function fence(o = {}) { const { l = 4, h = 1.1, col = '#6f7378', wire = false } = o, root = group(), K = new Kit({ line: 0.7 }); const n = Math.max(2, Math.round(l / (wire ? 2.5 : 0.18)));
  for (let i = 0; i <= n; i++) { const x = -l / 2 + i * l / n; K.box(wire ? 0.07 : 0.05, h, wire ? 0.07 : 0.025, col, x, h / 2, 0, { line: wire ? 0.8 : 0.5 }); } if (wire) for (const y of [0.3, 0.6, 0.9]) K.box(l, 0.008, 0.008, '#555a60', 0, y * h, 0.03, { line: 0.4, solid: false }); else { K.box(l, 0.06, 0.03, col, 0, h * 0.25, 0.02); K.box(l, 0.06, 0.03, col, 0, h * 0.8, 0.02); }
  K.build(root); return { root }; }
// ---- house front, facing +z: n windows a floor, floors, one balcony. The glass of most windows is part of the wall (one mesh, a
// lit set for evening and night); o.real windows are real ones that open (open(k)). set(n, wet) follows the light.
export function houseFront(o = {}) { const { w = 6, floors = 3, col = '#a89584', trim = '#d8cfbd', glass = '#3a4250', n = 3, roof = '#5e4e4a', door: hasDoor = true, balcony = 1, real = [[0, 0]], seed = 0, doorCol = ['#4f5e52', '#6e4440', '#4a5264', '#6a5a44'][seed % 4] } = o, root = group(), K = new Kit(), Gd = new Kit({ line: 0, cast: false, nosolid: true }), Gl = new Kit({ line: 0, cast: false, glow: 1, nosolid: true }), fh = 3.0, H = floors * fh + 0.4;
  K.box(w, H, 0.3, col, 0, H / 2, -0.15); K.box(w + 0.2, 0.3, 0.45, roof, 0, H + 0.15, -0.1); for (let f = 1; f < floors; f++) K.box(w + 0.04, 0.12, 0.34, trim, 0, f * fh, -0.13, { solid: false, line: 0.7 }); K.box(w + 0.02, 0.5, 0.32, dark(col, 0.85), 0, 0.25, -0.14, { solid: false });
  const wins = []; let k = 0; for (let f = 0; f < floors; f++) for (let i = 0; i < n; i++) { const x = -w / 2 + (i + 0.5) * w / n, y = f * fh + 1.55;
    if (hasDoor && f === 0 && i === Math.floor(n / 2)) { K.box(1.1, 2.3, 0.06, trim, x, 1.15, 0.03, { solid: false }); K.box(0.95, 2.15, 0.05, doorCol, x, 1.1, 0.05, { solid: false }); K.ball(0.03, 0.03, 0.03, '#c9b07a', x + 0.32, 1.05, 0.09, { solid: false, s: 8, s2: 6 }); K.box(1.3, 0.1, 0.3, trim, x, 2.35, 0.12, { solid: false }); K.box(1.2, 0.16, 0.4, dark(trim, 0.85), x, 0.08, 0.2); continue; }
    if (real.some(([F, I]) => F === f && I === i)) { const W = window({ w: 0.9, h: 1.3, kind: 'room', frame: trim }); W.root.position.set(x, y, 0.03); root.add(W.root); wins.push(W); }
    else { for (const [ww, hh, xx, yy] of [[1.02, 0.06, 0, 0.68], [1.02, 0.06, 0, -0.68], [0.06, 1.3, -0.48, 0], [0.06, 1.3, 0.48, 0], [0.04, 1.3, 0, 0]]) K.box(ww, hh, 0.08, trim, x + xx, y + yy, 0.02, { solid: false, line: 0.7 }); K.box(1.14, 0.05, 0.18, trim, x, y - 0.73, 0.07, { solid: false, line: 0.7 });
      const lit = ((k * 7 + seed * 3) % 5) < 2; (lit ? Gl : Gd).box(0.9, 1.3, 0.01, lit ? '#e4bf7a' : glass, x, y, lit ? 0.008 : 0.0, { solid: false }); if (lit) Gd.box(0.9, 1.3, 0.01, '#5d6b76', x, y, 0.0, { solid: false }); k++; }
    if (f === balcony && i === n - 1) { K.box(1.6, 0.1, 0.8, trim, x, f * fh + 0.85, 0.4, { solid: false }); for (let j = 0; j <= 8; j++) K.box(0.025, 0.85, 0.025, '#3f4247', x - 0.78 + j * 0.195, f * fh + 1.3, 0.78, { line: 0.5, solid: false }); K.box(1.6, 0.04, 0.04, '#3f4247', x, f * fh + 1.73, 0.78, { solid: false }); K.box(0.3, 0.25, 0.3, '#8a6a52', x + 0.5, f * fh + 1.03, 0.55, { solid: false }); } }
  K.build(root); const gd = Gd.build(root), gl = Gl.build(root);
  return { root, wins, set: (n, wet) => { gl.visible = n !== 'day'; wins.forEach((W, i) => W.tex.set(n === 'day' ? 'day' : i % 2 ? 'room_dark' : 'room_lit', wet)); }, open: k => wins.forEach(W => W.open(k)) }; }
// ---- car facing +x; o.col one of three
export const CAR_COLS = ['#7d8c92', '#8c5a50', '#56606e'];
export function car(o = {}) { const { col = CAR_COLS[0] } = o, root = group(), K = new Kit(), G = '#2b3340';
  K.box(4.0, 0.62, 1.7, col, 0, 0.6, 0, {}); K.shape([[-1.1, 0], [-0.55, 0.55], [0.75, 0.55], [1.25, 0]], 1.5, col, 0, 0.9, 0, {}); K.shape([[-0.98, 0.04], [-0.53, 0.5], [0.7, 0.5], [1.12, 0.04]], 1.52, G, 0, 0.9, 0, { line: 0.5, solid: false });
  K.box(0.04, 0.5, 1.53, col, 0.15, 1.15, 0, { solid: false, line: 0 }); for (const x of [-1.3, 1.3]) for (const z of [-0.78, 0.78]) K.cyl(0.33, 0.33, 0.22, '#1f2228', x, 0.33, z, { rx: Math.PI / 2, s: 12, solid: false }); for (const z of [-0.6, 0.6]) { K.box(0.04, 0.12, 0.25, '#e9e2c8', 2.0, 0.72, z, { solid: false }); K.box(0.04, 0.1, 0.22, '#8a3a34', -2.0, 0.75, z, { solid: false }); }
  K.box(4.05, 0.1, 1.74, dark(col, 0.7), 0, 0.33, 0, { solid: false, line: 0.6 }); K.build(root); return { root }; }
// ---- bus: ONE thing in two parts, along x, its nose at +x, its doors on the +z side. bus(o) = {root, outside, inside, open, walls, size}
// outside: thin walls with real holes for the windscreen, the side and back windows, the two doorways; folding doors; flat free
// places for a note on the side and the back. inside: driver's seat, wheel, mirror, rows of seats with an aisle, back row, steps, lamps.
export const BUS = { L: 11.5, W: 2.5, H: 3.0, floor: 0.42, win: [1.2, 2.3], doors: [4.1, 0.2], dw: 1.15 };
export function bus(o = {}) {
  const { col = '#a3ad9c', band = '#56635a', seat = '#5e6a7c', inner = '#c9c4b4' } = o, { L, W, H, floor, win, doors, dw } = BUS, root = group(), out = new THREE.Group(), ins = new THREE.Group(), K = new Kit(), t = 0.07; root.add(out, ins);
  const gaps = doors.map(x => [x - dw / 2, x + dw / 2]), runs = (a, b) => { let r = [[a, b]]; for (const [g0, g1] of gaps) r = r.flatMap(([p, q]) => g1 <= p || g0 >= q ? [[p, q]] : [[p, g0], [g1, q]].filter(([u, v]) => v - u > 0.01)); return r; };
  K.box(L, 0.1, W, dark(col, 0.6), 0, floor - 0.05, 0, { solid: false }); K.box(L, 0.08, W, col, 0, H - 0.04, 0); // floor plate, roof
  for (const s of [-1, 1]) { const segs = s > 0 ? runs(-L / 2, L / 2) : [[-L / 2, L / 2]]; for (const [a, b] of segs) K.box(b - a, win[0] - 0.3, t, col, (a + b) / 2, 0.3 + (win[0] - 0.3) / 2, s * (W / 2 - t / 2), { lit: o.lit });
    K.box(L, H - win[1], t, col, 0, (win[1] + H) / 2, s * (W / 2 - t / 2), { lit: o.lit }); K.box(L + 0.02, 0.14, t + 0.02, band, 0, 0.62, s * (W / 2 - t / 2), { solid: false });
    for (const x of [-5.45, -4.2, -2.95, -1.7, -0.45, 1.05, 2.3, 3.4, 5.35]) if (s < 0 || !gaps.some(([g0, g1]) => x > g0 - 0.06 && x < g1 + 0.06)) K.box(0.12, win[1] - win[0], t + 0.01, col, x, (win[0] + win[1]) / 2, s * (W / 2 - t / 2), { solid: false, lit: o.lit }); }
  K.box(t, win[0] - 0.3, W, col, -L / 2 + t / 2, 0.3 + (win[0] - 0.3) / 2, 0).box(t, H - win[1], W, col, -L / 2 + t / 2, (win[1] + H) / 2, 0).box(t, win[1] - win[0], 0.5, col, -L / 2 + t / 2, (win[0] + win[1]) / 2, 0, { solid: false }); // back, its window in two
  K.box(t, 0.95 - 0.3, W, col, L / 2 - t / 2, 0.3 + 0.65 / 2, 0).box(t, 0.4, W, col, L / 2 - t / 2, H - 0.2, 0); // nose: the windscreen is the hole from 0.95 to 2.6
  for (const x of [-3.7, 3.5]) for (const z of [-1, 1]) K.cyl(0.5, 0.5, 0.3, '#24262b', x, 0.5, z * (W / 2 - 0.12), { rx: Math.PI / 2, s: 14, solid: false });
  K.box(0.04, 0.16, 0.5, '#dcd6c0', L / 2 + 0.01, 0.72, 0.8, { solid: false }).box(0.04, 0.16, 0.5, '#dcd6c0', L / 2 + 0.01, 0.72, -0.8, { solid: false }).box(0.04, 0.24, 0.24, '#7d3a34', -L / 2 - 0.01, 0.8, 0.95, { solid: false }).box(0.04, 0.24, 0.24, '#7d3a34', -L / 2 - 0.01, 0.8, -0.95, { solid: false });
  K.box(0.03, 0.34, 1.3, '#2c3036', L / 2 + 0.005, 2.78, 0, { solid: false, line: 0.6 }); K.box(0.6, 0.04, 0.06, '#2c3036', L / 2 - 0.1, 2.55, W / 2 + 0.25, { solid: false }); // blank number board, mirror arm
  K.build(out);
  const leaves = doors.map(x => [-1, 1].map(s => { const g = group(x + s * dw / 2, 0, W / 2 - 0.01), D = new Kit({ line: 0.8 }); D.box(dw / 2 - 0.02, H - 0.75, 0.04, col, -s * (dw / 4), floor + (H - 0.75) / 2 - 0.1, 0, { solid: false }); D.box(dw / 2 - 0.14, 1.05, 0.015, o.glass || '#2a323c', -s * (dw / 4), 1.75, 0.022, { solid: false, line: 0.4 }); D.build(g); out.add(g); return { g, s }; })).flat();
  // inside
  const I = new Kit(), Gl = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); I.box(L - 0.2, 0.02, W - 0.2, o.floorCol || '#5e544a', 0, floor + 0.01, 0, { solid: false, line: 0.4 }); I.box(L - 0.2, 0.02, W - 0.2, o.ceil || inner, 0, H - 0.1, 0, { solid: false, lit: o.lit });
  for (const s of [-1, 1]) I.box(L - 0.3, win[0] - floor - 0.05, 0.03, inner, 0, (floor + win[0]) / 2, s * (W / 2 - t - 0.02), { solid: false, lit: o.lit });
  const row = o.row ? (x, z, w) => o.row(I, x, z, w) : (x, z, w = 0.9) => { I.box(w, 0.1, 0.44, seat, x, floor + 0.44, z); I.box(w, 0.6, 0.08, seat, x - 0.24, floor + 0.78, z, { rz: -0.12 }); I.box(w * 0.9, 0.04, 0.06, '#c9c4b4', x - 0.28, floor + 1.12, z, { solid: false }); I.box(0.06, 0.4, 0.06, '#3a3d44', x, floor + 0.2, z); };
  const sx = [2.7, 1.85, 1.0, -0.65, -1.5, -2.35, -3.2, -4.05]; for (const x of sx) { row(x, -0.73, 0.88); if (!gaps.some(([g0, g1]) => x > g0 - 0.3 && x < g1 + 0.3)) row(x, 0.73, 0.88); }
  I.box(0.5, 0.1, W - 0.25, seat, -5.0, floor + 0.44, 0); I.box(0.1, 0.65, W - 0.25, seat, -5.27, floor + 0.8, 0); I.box(0.5, 0.4, W - 0.3, '#3a3d44', -5.0, floor + 0.2, 0);
  for (const s of [-1, 1]) I.rod([-5.4, H - 0.32, s * 0.55], [5.0, H - 0.32, s * 0.55], 0.018, '#b9b6aa', { solid: false, s: 6 }); for (const x of [2.3, -0.2, -2.8]) I.rod([x, floor, 0.33], [x, H - 0.1, 0.33], 0.02, '#c8a24a', { solid: false, s: 6 });
  I.box(0.9, 0.5, 0.6, '#3a3d44', 4.6, floor + 0.25, -0.75); I.box(0.55, 0.1, 0.5, '#4a4f58', 4.6, floor + 0.55, -0.75); I.box(0.08, 0.6, 0.5, '#4a4f58', 4.36, floor + 0.88, -0.75); // driver's seat
  I.box(0.7, 0.55, W - 0.2, '#353940', 5.45, floor + 0.28 + 0.25, 0, { solid: false }); I.cyl(0.22, 0.22, 0.04, '#26282d', 5.05, floor + 1.0, -0.75, { rz: 1.1, s: 14, solid: false }); I.rod([5.3, floor + 0.7, -0.75], [5.12, floor + 0.95, -0.75], 0.03, '#26282d', { solid: false }); // dash, wheel
  I.box(0.04, 0.12, 0.42, '#2a2d33', 5.4, H - 0.4, 0, { solid: false }); I.box(0.02, 0.09, 0.38, '#9fb0b8', 5.37, H - 0.4, 0, { solid: false, line: 0 }); // mirror
  for (const x of doors) for (let i = 0; i < 2; i++) I.box(dw - 0.1, 0.03, 0.3, '#4a4d52', x, 0.22 + i * 0.2 - 0.02, W / 2 - 0.25 - i * 0.28, { solid: false }); // steps
  for (const x of [-4.4, -2.0, 0.8, 3.2]) Gl.box(1.2, 0.02, 0.18, '#f3ead0', x, H - 0.13, 0, { solid: false });
  I.build(ins); Gl.build(ins); ins.visible = !!o.inside;
  return { root, outside: out, inside: ins, size: BUS, open: k => leaves.forEach(({ g, s }) => { g.rotation.y = -s * 1.4 * k; }), at: [doors[0], 1.2, W / 2 + 0.05],
    walls: { side: { x: -2.6, y: 0.78, z: W / 2 + 0.005, yaw: 0 }, back: { x: -L / 2 - 0.005, y: 0.8, z: 0, yaw: -Math.PI / 2 } } };
}
// ---- small helpers places use for their walls and floors
export function planks(c1, c2, line = '#00000033', n = 8) { return drawTex(256, 256, (g, w, h) => { for (let i = 0; i < n; i++) { g.fillStyle = i % 2 ? c1 : c2; g.fillRect(0, i * h / n, w, h / n); g.fillStyle = line; g.fillRect(0, i * h / n, w, 2); g.fillRect(((i * 97) % 200) + 20, i * h / n, 2, h / n); } }, { repeat: 1 }); }
export function tiles(c1, c2, grout = '#00000040', n = 2) { return drawTex(256, 256, (g, w, h) => { const s = w / n; for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { g.fillStyle = (i + j) % 2 ? c1 : c2; g.fillRect(i * s, j * s, s, s); } g.fillStyle = grout; for (let i = 0; i <= n; i++) { g.fillRect(i * s - 2, 0, 4, h); g.fillRect(0, i * s - 2, w, 4); } }, { repeat: 1 }); }
export function floorSheet(w, d, tex, x, z, tile) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), mat('#ffffff', { map: tex, tile: new THREE.Vector2(tile[0], tile[1]) })); m.rotation.x = -Math.PI / 2; m.position.set(x, 0, z); m.receiveShadow = true; m.userData.nosolid = true; return m; }
// a stain, a mark, a scuff: a soft dark patch laid on a surface
export function stain(w, h, col, x, y, z, o = {}) { const t = drawTex(64, 64, (g) => { const q = g.createRadialGradient(32, 32, 4, 32, 32, 31); q.addColorStop(0, 'rgba(255,255,255,0.55)'); q.addColorStop(0.7, 'rgba(255,255,255,0.25)'); q.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = q; g.fillRect(0, 0, 64, 64); });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat(col, { map: t, transparent: true })); m.material.depthWrite = false; m.position.set(x, y, z); m.rotation.set(o.rx || 0, o.ry || 0, o.rz || 0); m.renderOrder = 1; m.userData.nosolid = true; return m; }
// a cable hanging between two points (a little slack)
export function cable(kit, a, b, sag = 0.12, col = '#24242a') { const n = 6; let p = a; for (let i = 1; i <= n; i++) { const k = i / n, q = [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k - sag * Math.sin(Math.PI * k), a[2] + (b[2] - a[2]) * k]; kit.rod(p, q, 0.006, col, { solid: false, line: 0.4, s: 4 }); p = q; } }
// the standard lights of a place: key and shade colours for the room, the figures' stay as the kitchen set them
export function lights(n, o = {}) {
  U.uMoonOn.value = 0; U.uFrOn.value = 0; U.uFrAng.value = 0; U.uRimOn.value = n === 'night' ? 1 : 0; U.uLampOn.value = o.lamp && n !== 'day' ? 1 : 0; if (o.lamp) U.uLamp.value.set(...o.lamp);
  U.uKeyRoom.value.copy(C(n === 'evening' ? '#f4dcc0' : n === 'night' ? '#c9cde0' : '#ffffff')); U.uShRoom.value.copy(C(n === 'day' ? '#aab0c4' : n === 'evening' ? '#8a86a8' : '#6c7398'));
  U.uKeyFig.value.copy(C(n === 'night' ? '#e8e6ee' : '#fff6e6')); U.uShFig.value.copy(C('#b3a6c4'));
  return { key: o.key?.[n] || (n === 'evening' ? [0.75, 0.45, 0.5] : n === 'night' ? [0.3, 0.85, 0.45] : [-0.35, 0.8, 0.55]), back: o.back?.[n] || (n === 'day' ? '#a9bcc6' : n === 'evening' ? '#4f4a66' : '#161c33') };
}
// a room's shell: floor, back wall, two side walls, all hideable for the views; returns {root, back, left, right, front}
export function shell(o = {}) { const { w = 7, d = 5, h = 2.9, wall = '#a39a8c', side = dark(wall, 0.92), floor, ftile = [w, d], skirt = '#6e655a', x0 = 0 } = o, root = new THREE.Group(), S = {};
  if (floor) root.add(floorSheet(w + 0.4, d + 0.4, floor, x0, d / 2, ftile)); const k = (c, a) => { const K = new Kit({ line: 0.8 }); a(K); const g = K.build(root); return g; };
  S.back = k(wall, K => { K.box(w, h, 0.1, wall, x0, h / 2, -0.05, { sh: dark(wall, 0.8) }); K.box(w, 0.1, 0.03, skirt, x0, 0.05, 0.015, { solid: false }); });
  S.left = k(side, K => { K.box(0.1, h, d, side, x0 - w / 2 - 0.05, h / 2, d / 2); K.box(0.03, 0.1, d, skirt, x0 - w / 2 + 0.015, 0.05, d / 2, { solid: false }); });
  S.right = k(side, K => { K.box(0.1, h, d, side, x0 + w / 2 + 0.05, h / 2, d / 2); K.box(0.03, 0.1, d, skirt, x0 + w / 2 - 0.015, 0.05, d / 2, { solid: false }); });
  S.root = root; return S; }
