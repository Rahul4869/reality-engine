// SHAPES: bodies are lofts (rings along a spine) rebuilt every frame, so limbs bend without joints showing.
import * as THREE from 'three';
import { inked, mat } from './ink.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

// rings: [{c,u,v, pts:[[a,b],...]}]  every ring the same number of points, closed
export class Loft {
  constructor(material, o = {}) { this.mat = material; this.o = o; this.obj = null; }
  build(R, S) {
    this.R = R; this.S = S; const g = this.geo = new THREE.BufferGeometry(), n = R * (S + 1);
    this.pos = new THREE.BufferAttribute(new Float32Array(n * 3), 3); this.nor = new THREE.BufferAttribute(new Float32Array(n * 3), 3);
    const uv = new Float32Array(n * 2); for (let i = 0; i < R; i++) for (let j = 0; j <= S; j++) uv.set([j / S, i / (R - 1)], (i * (S + 1) + j) * 2);
    g.setAttribute('position', this.pos); g.setAttribute('normal', this.nor); g.setAttribute('onormal', this.nor); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    this.obj = inked(g, this.mat, this.o); if (this.parent) this.parent.add(this.obj);
  }
  index(sign) {
    const { R, S } = this, id = []; for (let i = 0; i < R - 1; i++) for (let j = 0; j < S; j++) {
      const a = i * (S + 1) + j, b = a + 1, c = a + S + 2, d = a + S + 1; sign > 0 ? id.push(a, b, c, a, c, d) : id.push(a, c, b, a, d, c); }
    this.geo.setIndex(id);
  }
  set(rings) {
    const R = rings.length, S = rings[0].pts.length; if (!this.obj) this.build(R, S);
    const P = this.pos.array, N = this.nor.array, W = S + 1;
    for (let i = 0; i < R; i++) { const { c, u, v, pts, p3 } = rings[i];
      for (let j = 0; j <= S; j++) { if (p3) { const q = p3[j % S], k = (i * W + j) * 3; P[k] = q.x; P[k + 1] = q.y; P[k + 2] = q.z; continue; } const [a, b] = pts[j % S], k = (i * W + j) * 3; P[k] = c.x + u.x * a + v.x * b; P[k + 1] = c.y + u.y * a + v.y * b; P[k + 2] = c.z + u.z * a + v.z * b; } }
    if (!this.sign) { const m = R >> 1, r = rings[m]; const w = rings[Math.min(m + 1, R - 1)].c.clone().sub(rings[m - 1].c); let ar = 0; r.pts.forEach(([a, b], i) => { const q = r.pts[(i + 1) % S]; ar += a * q[1] - q[0] * b; }); this.sign = V().crossVectors(r.u, r.v).dot(w) * ar >= 0 ? 1 : -1; this.index(this.sign); }
    const s = this.sign;
    for (let i = 0; i < R; i++) { const i0 = Math.max(i - 1, 0) * W, i1 = Math.min(i + 1, R - 1) * W;
      for (let j = 0; j <= S; j++) { const jm = (j - 1 + S) % S, jp = (j + 1) % S, k = i * W, a = (k + jp) * 3, b = (k + jm) * 3, c = (i1 + j) * 3, d = (i0 + j) * 3;
        const tx = P[a] - P[b], ty = P[a + 1] - P[b + 1], tz = P[a + 2] - P[b + 2], wx = P[c] - P[d], wy = P[c + 1] - P[d + 1], wz = P[c + 2] - P[d + 2];
        let nx = (ty * wz - tz * wy) * s, ny = (tz * wx - tx * wz) * s, nz = (tx * wy - ty * wx) * s, l = Math.hypot(nx, ny, nz);
        if (l < 1e-9 || Math.hypot(tx, ty, tz) < 6e-4) { const e = i < R / 2 ? -1 : 1, q = i < R / 2 ? 0 : (R - 2) * W, r2 = (q + W) * 3, q3 = q * 3;
          const ca = rings[i < R / 2 ? 0 : R - 1].c, cb = rings[i < R / 2 ? 1 : R - 2].c; nx = ca.x - cb.x; ny = ca.y - cb.y; nz = ca.z - cb.z; l = Math.hypot(nx, ny, nz) || 1; }
        const m = (k + j) * 3; N[m] = nx / l; N[m + 1] = ny / l; N[m + 2] = nz / l; } }
    this.pos.needsUpdate = this.nor.needsUpdate = true; return this;
  }
  addTo(p) { this.parent = p; if (this.obj) p.add(this.obj); return this; }
}
const cache = {};
export function oval(a, bf, bb = bf, n = 2, S = 18) { // superellipse; +v half-depth bf, -v half-depth bb
  const k = 'c' + S; const T = cache[k] ||= Array.from({ length: S }, (_, i) => [Math.cos(i / S * 2 * Math.PI), Math.sin(i / S * 2 * Math.PI)]);
  return T.map(([c, s]) => [Math.sign(c) * Math.abs(c) ** (2 / n) * a, Math.sign(s) * Math.abs(s) ** (2 / n) * (s > 0 ? bf : bb)]);
}
// smooth path through joints with round corners; returns [{c,t}], n samples
export function path(j, n, round = 0.4) {
  const seg = [], P = j; let out = [];
  if (P.length === 2) { for (let i = 0; i < n; i++) out.push(P[0].clone().lerp(P[1], i / (n - 1))); }
  else { const pts = [P[0].clone()]; for (let k = 1; k < P.length - 1; k++) { const a = P[k].clone().lerp(P[k - 1], round), b = P[k].clone().lerp(P[k + 1], round); for (let i = 0; i <= 6; i++) { const t = i / 6; pts.push(a.clone().multiplyScalar((1 - t) ** 2).addScaledVector(P[k], 2 * t * (1 - t)).addScaledVector(b, t * t)); } } pts.push(P[P.length - 1].clone());
    let L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + pts[i].distanceTo(pts[i - 1])); const T = L[L.length - 1];
    let k = 0; for (let i = 0; i < n; i++) { const s = i / (n - 1) * T; while (k < pts.length - 2 && L[k + 1] < s) k++; const f = (s - L[k]) / Math.max(L[k + 1] - L[k], 1e-6); out.push(pts[k].clone().lerp(pts[k + 1], Math.min(Math.max(f, 0), 1))); } }
  return out.map((c, i) => ({ c, t: out[Math.min(i + 1, n - 1)].clone().sub(out[Math.max(i - 1, 0)]).normalize() }));
}
// tube along joints; rad(s) s 0..1 -> radius or [a,b]; hint = direction of the v axis; round ends
export function tube(loft, joints, rad, hint, { n = 16, S = 14, round = 0.4, cap = [1, 1], e = 2 } = {}) {
  const p = path(joints, n, round), rings = []; let v = hint.clone();
  const R = s => { const r = rad(s); return Array.isArray(r) ? r.length > 2 ? r : [r[0], r[1], r[1]] : [r, r, r]; }; // radius, [half width, half depth] or [half width, depth on the hint's side, depth on the other]
  const mk = (c, t, a, b, b2 = b) => { v = v.clone().addScaledVector(t, -v.dot(t)); if (v.lengthSq() < 1e-8) v.set(0.3, 1, 0.2).addScaledVector(t, -t.y); v.normalize(); return { c, u: V().crossVectors(v, t), v: v.clone(), pts: oval(a, b, b2, e, S) }; };
  const [a0, b0] = R(0), [a1, b1] = R(1), z = p[0], y = p[n - 1], m0 = Math.min(a0, b0) * cap[0], m1 = Math.min(a1, b1) * cap[1];
  for (const [d, k] of [[1, 0.02], [0.87, 0.5], [0.5, 0.87]]) rings.push(mk(z.c.clone().addScaledVector(z.t, -m0 * d), z.t, a0 * k, b0 * k));
  p.forEach((q, i) => { const [a, b, b2] = R(i / (n - 1)); rings.push(mk(q.c, q.t, a, b, b2)); });
  for (const [d, k] of [[0.5, 0.87], [0.87, 0.5], [1, 0.02]]) rings.push(mk(y.c.clone().addScaledVector(y.t, m1 * d), y.t, a1 * k, b1 * k));
  return loft.set(rings);
}
export const table = (t, s) => { // rows [s, ...values], smooth interpolation
  let i = 0; while (i < t.length - 2 && t[i + 1][0] < s) i++; const a = t[i], b = t[i + 1]; let k = Math.min(Math.max((s - a[0]) / (b[0] - a[0]), 0), 1); k = k * k * (3 - 2 * k) * 0.5 + k * 0.5; return a.slice(1).map((v, q) => v + (b[q + 1] - v) * k); };
export function box(w, h, d, color, x, y, z, o = {}) { const g = inked(new RoundedBoxGeometry(w, h, d, o.seg ?? 3, Math.min(o.r ?? 0.015, w / 2.01, h / 2.01, d / 2.01)), mat(color, o), o); g.position.set(x, y, z); return g; }
export function ball(rx, ry, rz, color, x, y, z, o = {}) { const geo = new THREE.SphereGeometry(1, o.s ?? 24, o.s2 ?? 16); geo.scale(rx, ry, rz); geo.computeVertexNormals(); const g = inked(geo, mat(color, o), o); g.position.set(x, y, z); return g; }
export function cyl(r0, r1, h, color, x, y, z, o = {}) { const g = inked(new THREE.CylinderGeometry(r0, r1, h, o.s ?? 28, 1), mat(color, o), { smooth: true, ...o }); g.position.set(x, y, z); return g; }
export function lathe(pts, color, x, y, z, o = {}) { const g = inked(new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(...p)), 36), mat(color, { side: THREE.DoubleSide, ...o }), o); g.position.set(x, y, z); return g; }
export function sheet(w, h, tex, x, y, z, o = {}) { const g = new THREE.PlaneGeometry(w, h, o.nx ?? 1, o.ny ?? 1); const m = new THREE.Mesh(g, mat('#ffffff', { map: tex, ...o })); m.receiveShadow = true; m.position.set(x, y, z); return m; }
export function drawTex(w, h, fn, o = {}) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); fn(g, w, h); const t = new THREE.CanvasTexture(c); t.anisotropy = 8; t.colorSpace = THREE.NoColorSpace; if (o.repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.redraw = f => { g.clearRect(0, 0, w, h); f(g, w, h); t.needsUpdate = true; }; return t; }
