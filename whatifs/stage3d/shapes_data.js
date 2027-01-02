// SHAPES for pieces that come as data: every form has the bevel that catches the light, small unevenness, wear, and one way for the ink line to stand out.
// A shape lies in its own room, the middle of its underside at 0,0,0. P point, N light way, K ink way, E edge (0..1), U metres across, I corners.
import * as THREE from 'three';
import { rng, clamp } from './sdf.js';
import { vn, PI } from './forms.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export class Sh {
  constructor() { this.P = []; this.N = []; this.K = []; this.E = []; this.U = []; this.C = []; this.I = []; }
  v(p, n, k = n, e = 0, u = [0, 0], c = null) { this.P.push(p); this.N.push(n); this.K.push(k); this.E.push(e); this.U.push(u); this.C.push(c); return this.P.length - 1; }
  tri(a, b, c) { const P = this.P, N = this.N, x = P[a], y = P[b], z = P[c], u = [y[0] - x[0], y[1] - x[1], y[2] - x[2]], w = [z[0] - x[0], z[1] - x[1], z[2] - x[2]];
    const n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
    if (Math.hypot(...n) < 1e-12) return; const d = [0, 1, 2].reduce((s, i) => s + n[i] * (N[a][i] + N[b][i] + N[c][i]), 0); d >= 0 ? this.I.push(a, b, c) : this.I.push(a, c, b); }
  quad(a, b, c, d) { this.tri(a, b, c); this.tri(a, c, d); }
  add(s, M) { const base = this.P.length, nm = M && new THREE.Matrix3().getNormalMatrix(M), flip = M && M.determinant() < 0, q = V();
    for (let i = 0; i < s.P.length; i++) { const p = M ? q.fromArray(s.P[i]).applyMatrix4(M).toArray() : s.P[i], n = M ? q.fromArray(s.N[i]).applyMatrix3(nm).normalize().toArray() : s.N[i], k = M ? q.fromArray(s.K[i]).applyMatrix3(nm).normalize().toArray() : s.K[i]; this.v(p, n, k, s.E[i], s.U[i], s.C[i]); }
    for (let i = 0; i < s.I.length; i += 3) flip ? this.I.push(base + s.I[i], base + s.I[i + 2], base + s.I[i + 1]) : this.I.push(base + s.I[i], base + s.I[i + 1], base + s.I[i + 2]); return this; }
  box3() { const a = [1e9, 1e9, 1e9], b = [-1e9, -1e9, -1e9]; for (const p of this.P) for (let i = 0; i < 3; i++) { a[i] = Math.min(a[i], p[i]); b[i] = Math.max(b[i], p[i]); } return [a, b]; }
}
const norm = a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); };
// hand-made unevenness: the same place always moves the same way, so nothing tears open
export const uneven = (s, amp, seed = 0) => { if (!amp) return s; for (const p of s.P) { const x = p[0], y = p[1], z = p[2], f = 5.3; p[0] = x + (vn(x * f + seed, y * f, z * f) - 0.5) * amp * 2; p[1] = y + (y < 1e-4 ? 0 : (vn(x * f, y * f + seed + 7, z * f) - 0.5) * amp); p[2] = z + (vn(x * f, y * f, z * f + seed + 13) - 0.5) * amp * 2; } return s; };
// a box with rounded edges (bevel r): faces cut in strips so that shade, wear and unevenness have places to sit
export function rbox(w, h, d, r = 0.012, cut = 0.34) {
  const s = new Sh(), H = [w / 2, h / 2, d / 2]; r = clamp(r, 0.0015, Math.min(...H) * 0.9); const big = Math.max(w, h, d);
  const ax = a => { const q = H[a], inner = q - r, n = big < 0.09 ? 0 : Math.min(a === 1 ? 5 : 6, Math.floor(inner * 2 / cut)); const o = [-q]; if (r > 0.028) o.push(-q + r * 0.45); o.push(-inner); for (let i = 1; i <= n; i++) o.push(-inner + i / (n + 1) * inner * 2); o.push(inner); if (r > 0.028) o.push(q - r * 0.45); o.push(q); return o; };
  const A = [ax(0), ax(1), ax(2)];
  for (let f = 0; f < 3; f++) for (const side of [-1, 1]) { const u = f === 0 ? 2 : 0, v = f === 1 ? 2 : 1, U = A[u], W = A[v], at = [];
    for (let j = 0; j < W.length; j++) for (let i = 0; i < U.length; i++) { const p = [0, 0, 0]; p[f] = side * H[f]; p[u] = U[i]; p[v] = W[j]; const c = p.map((x, k) => clamp(x, -(H[k] - r), H[k] - r)); let n = p.map((x, k) => x - c[k]); n = Math.hypot(...n) < 1e-9 ? [0, 0, 0].map((_, k) => k === f ? side : 0) : norm(n);
      const q = c.map((x, k) => x + n[k] * r), e = Math.max(...n.map(Math.abs)) < 0.999 ? 1 : 0; q[1] += H[1]; at.push(s.v(q, n, n, e, [u === 2 ? q[2] : q[0], v === 2 ? q[2] : q[1]])); }
    for (let j = 0; j < W.length - 1; j++) for (let i = 0; i < U.length - 1; i++) { const k = j * U.length + i; s.quad(at[k], at[k + 1], at[k + U.length + 1], at[k + U.length]); } }
  return s;
}
// turned round the upright: profile [[radius, height]..] from bottom to top; wall = hollow and open
export function lathe(profile, wall = 0, segs = 0) {
  const s = new Sh(), o = profile.map(p => [Math.max(0, +p[0] || 0), +p[1] || 0]); if (o.length < 2) o.push([o[0]?.[0] || 0.05, (o[0]?.[1] || 0) + 0.05]);
  let path; if (wall > 0) { const inner = o.map(([r, y], i) => [Math.max(0, r - wall), i === 0 ? y + wall : y]); path = [[0, o[0][1]], ...o, ...inner.slice().reverse(), [0, o[0][1] + wall]]; }
  else path = [[0, o[0][1]], ...o, [0, o[o.length - 1][1]]];
  path = path.filter((p, i) => !i || Math.hypot(p[0] - path[i - 1][0], p[1] - path[i - 1][1]) > 1e-5);
  const N = path.slice(1).map((p, i) => { const q = path[i], dr = p[0] - q[0], dy = p[1] - q[1], l = Math.hypot(dr, dy); return [dy / l, -dr / l]; });
  const avg = j => { const a = N[j - 1] || N[j], b = N[j] || N[j - 1], x = a[0] + b[0], y = a[1] + b[1], l = Math.hypot(x, y) || 1; return [x / l, y / l]; }, sharp = j => j > 0 && j < N.length && N[j - 1][0] * N[j][0] + N[j - 1][1] * N[j][1] < 0.77;
  const R = Math.max(...path.map(p => p[0])), n = segs || (R < 0.03 ? 10 : R < 0.09 ? 16 : R < 0.4 ? 22 : 30); let along = 0;
  for (let i = 0; i < N.length; i++) { const a = path[i], b = path[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]); if (a[0] < 1e-5 && b[0] < 1e-5) continue;
    const ring = (p, j, v) => { const nr = sharp(j) || j === 0 || j === N.length ? N[i] : avg(j), k = j === 0 || j === N.length ? N[i] : avg(j), out = []; for (let t = 0; t <= n; t++) { const w = t / n * 2 * PI, c = Math.cos(w), q = Math.sin(w); out.push(s.v([p[0] * q, p[1], p[0] * c], [nr[0] * q, nr[1], nr[0] * c], [k[0] * q, k[1], k[0] * c], sharp(j) ? 1 : 0, [w * Math.max(p[0], 0.05), v])); } return out; };
    const A = ring(a, i, along), B = ring(b, i + 1, along += len); for (let t = 0; t < n; t++) s.quad(A[t], A[t + 1], B[t + 1], B[t]); }
  return s;
}
// a round bar along a way of points; corners are rounded off, ends closed
export function tube(path, r0, r1 = r0, { rough = 0, seed = 0, segs = 0 } = {}) {
  const s = new Sh(), pts = []; let P = path.map(p => V(...p)).filter((p, i, a) => !i || p.distanceTo(a[i - 1]) > 1e-4); if (P.length < 2) P = [V(), V(0, 0.1, 0)];
  for (let i = 0; i < P.length; i++) { if (!i || i === P.length - 1) { pts.push(P[i]); continue; } const a = P[i - 1], b = P[i], c = P[i + 1], rad = Math.min(a.distanceTo(b), c.distanceTo(b)) * 0.38, q1 = b.clone().lerp(a, rad / a.distanceTo(b)), q2 = b.clone().lerp(c, rad / c.distanceTo(b)); for (const t of [0, 0.25, 0.5, 0.75, 1]) pts.push(q1.clone().multiplyScalar((1 - t) ** 2).addScaledVector(b, 2 * t * (1 - t)).addScaledVector(q2, t * t)); }
  const Q = [pts[0]]; for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], m = Math.min(12, Math.floor(a.distanceTo(b) / (rough ? 0.18 : 0.4))); for (let k = 1; k <= m; k++) Q.push(a.clone().lerp(b, k / (m + 1))); Q.push(b); }
  const L = [0]; for (let i = 1; i < Q.length; i++) L.push(L[i - 1] + Q[i].distanceTo(Q[i - 1])); const len = L[L.length - 1] || 1, Rm = Math.max(r0, r1), n = segs || (Rm < 0.012 ? 6 : Rm < 0.035 ? 9 : Rm < 0.12 ? 12 : 16);
  let side = null; const rings = [];
  const ring = (c, dir, r, v, lean = 0) => { const out = []; for (let t = 0; t <= n; t++) { const w = t / n * 2 * PI, q = side.u.clone().multiplyScalar(Math.cos(w)).addScaledVector(side.v, Math.sin(w)), j = rough ? 1 + (vn(w * 2.2 + seed, v * 7, t === n ? 0 : 0.5) - 0.5) * rough : 1, nn = q.clone().multiplyScalar(1 - Math.abs(lean)).addScaledVector(dir, lean).normalize(); out.push(s.v(c.clone().addScaledVector(q, r * j).toArray(), nn.toArray(), nn.toArray(), 0, [w * Math.max(r, 0.03), v])); } return out; };
  for (let i = 0; i < Q.length; i++) { const dir = (i === 0 ? Q[1].clone().sub(Q[0]) : i === Q.length - 1 ? Q[i].clone().sub(Q[i - 1]) : Q[i + 1].clone().sub(Q[i - 1])).normalize(); const up = Math.abs(dir.y) > 0.9 ? V(1, 0, 0) : V(0, 1, 0); const u = side ? side.u.clone().addScaledVector(dir, -side.u.dot(dir)).normalize() : up.cross(dir).normalize(); side = { u, v: dir.clone().cross(u) };
    const r = r0 + (r1 - r0) * L[i] / len; if (i === 0) { rings.push(ring(Q[0].clone().addScaledVector(dir, -r * 0.35), dir, r * 0.02, 0, -0.98), ring(Q[0].clone().addScaledVector(dir, -r * 0.22), dir, r * 0.72, 0, -0.6)); }
    rings.push(ring(Q[i], dir, r, L[i])); if (i === Q.length - 1) rings.push(ring(Q[i].clone().addScaledVector(dir, r * 0.22), dir, r * 0.72, len, 0.6), ring(Q[i].clone().addScaledVector(dir, r * 0.35), dir, r * 0.02, len, 0.98)); }
  for (let i = 0; i < rings.length - 1; i++) for (let t = 0; t < n; t++) s.quad(rings[i][t], rings[i][t + 1], rings[i + 1][t + 1], rings[i + 1][t]);
  return s;
}
// a flat shape cut out (outline [[x,y]..]) and given a depth, its rim beveled
export function extrude(outline, depth, bevel = 0.008) {
  const s = new Sh(); let o = outline.map(p => [+p[0] || 0, +p[1] || 0]); if (o.length < 3) o = [[-0.05, 0], [0.05, 0], [0, 0.1]];
  let A = 0; for (let i = 0; i < o.length; i++) { const a = o[i], b = o[(i + 1) % o.length]; A += a[0] * b[1] - b[0] * a[1]; } if (A < 0) o.reverse();
  const n = o.length, b = Math.min(bevel, depth * 0.35), out = i => { const a = o[(i + n - 1) % n], p = o[i], c = o[(i + 1) % n], e1 = norm([p[0] - a[0], p[1] - a[1]]), e2 = norm([c[0] - p[0], c[1] - p[1]]), n1 = [e1[1], -e1[0]], n2 = [e2[1], -e2[0]], k = Math.max(0.35, 1 + n1[0] * n2[0] + n1[1] * n2[1]); return [(n1[0] + n2[0]) / k, (n1[1] + n2[1]) / k]; };
  const M = o.map((_, i) => out(i)), inset = o.map((p, i) => [p[0] - M[i][0] * b, p[1] - M[i][1] * b]), h = depth / 2, F = THREE.ShapeUtils.triangulateShape(inset.map(p => new THREE.Vector2(...p)), []);
  for (const z of [h, -h]) { const sg = Math.sign(z), ix = inset.map((p, i) => s.v([p[0], p[1], z], [0, 0, sg], norm([M[i][0], M[i][1], sg]), 0, [p[0], p[1]])); for (const t of F) s.tri(ix[t[0]], ix[t[1]], ix[t[2]]); }
  for (let i = 0; i < n; i++) { const j = (i + 1) % n, e = norm([o[j][0] - o[i][0], o[j][1] - o[i][1]]), fn = [e[1], -e[0]]; const vert = (k, q, z, nz) => { const nn = norm([fn[0], fn[1], nz]); return s.v([q[0], q[1], z], nn, norm([M[k][0], M[k][1], Math.sign(z) * 0.7]), nz ? 1 : 0, [k === i ? 0 : Math.hypot(o[j][0] - o[i][0], o[j][1] - o[i][1]), z]); };
    s.quad(vert(i, o[i], h - b, 0), vert(j, o[j], h - b, 0), vert(j, o[j], -h + b, 0), vert(i, o[i], -h + b, 0));
    for (const sg of [1, -1]) s.quad(vert(i, o[i], sg * (h - b), sg * 0.9), vert(j, o[j], sg * (h - b), sg * 0.9), vert(j, inset[j], sg * h, sg * 0.9), vert(i, inset[i], sg * h, sg * 0.9)); }
  return s;
}
export function ball(w, h, d) { const s = new Sh(), big = Math.max(w, h, d), nu = big < 0.02 ? 8 : big < 0.04 ? 14 : 28, nv = big < 0.02 ? 5 : big < 0.04 ? 9 : 18, at = [];
  for (let j = 0; j <= nv; j++) { const a = -PI / 2 + j / nv * PI; for (let i = 0; i <= nu; i++) { const b = i / nu * 2 * PI, x = Math.cos(a) * Math.sin(b), y = Math.sin(a), z = Math.cos(a) * Math.cos(b), n = norm([x / w, y / h, z / d]); at.push(s.v([x * w / 2, y * h / 2 + h / 2, z * d / 2], n, n, 0, [b * w / 2, a * h / 2])); } }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const k = j * (nu + 1) + i; s.quad(at[k], at[k + 1], at[k + nu + 2], at[k + nu + 1]); } return s; }
// a lump: a ball pushed about, its faces partly flat, so that it reads as stone, clod or leaf mass
export function lump(w, h, d, seed = 0, { detail = 2, rough = 0.5, flat = 0.55 } = {}) {
  const g = new THREE.IcosahedronGeometry(1, detail), p = g.attributes.position, s = new Sh(), pts = [], key = new Map(), sum = [], f = i => { const v = V(p.getX(i), p.getY(i), p.getZ(i)).normalize(), k = 1 + (vn(v.x * 1.7 + seed, v.y * 1.7, v.z * 1.7) - 0.5) * rough * 1.6 + (vn(v.x * 4 + seed, v.y * 4, v.z * 4) - 0.5) * rough * 0.5; return [v.x * k * w / 2, Math.max(0, v.y * k * h / 2 + h * 0.42), v.z * k * d / 2]; };
  for (let i = 0; i < p.count; i++) pts.push(f(i));
  const fn = []; for (let t = 0; t < p.count; t += 3) { const a = V(...pts[t]), n = V(...pts[t + 1]).sub(a).cross(V(...pts[t + 2]).sub(a)).normalize(); const c = V(...pts[t]).add(V(...pts[t + 1])).add(V(...pts[t + 2])).multiplyScalar(1 / 3).sub(V(0, h * 0.4, 0)); if (n.dot(c) < 0) n.negate(); fn.push(n); for (let k = 0; k < 3; k++) { const q = pts[t + k].map(v => v.toFixed(4)).join(); if (!key.has(q)) { key.set(q, sum.length); sum.push(V()); } sum[key.get(q)].add(n); } }
  for (let t = 0; t < p.count; t += 3) { const ix = []; for (let k = 0; k < 3; k++) { const smooth = sum[key.get(pts[t + k].map(v => v.toFixed(4)).join())].clone().normalize(), n = smooth.clone().lerp(fn[t / 3], flat).normalize(); ix.push(s.v(pts[t + k].slice(), n.toArray(), smooth.toArray(), 0, [pts[t + k][0] + pts[t + k][2], pts[t + k][1]])); } s.tri(...ix); }
  g.dispose(); return s;
}
// a thin thing with two sides (leaf, blade, cloth): a row of cross points; the ink stands out to the sides, not to the front
export function blade(spine, widths, up = [0, 1, 0], fold = 0) {
  const s = new Sh(), n = spine.length, F = [], B = [];
  for (let i = 0; i < n; i++) { const p = V(...spine[i]), t = V(...spine[Math.min(i + 1, n - 1)]).sub(V(...spine[Math.max(i - 1, 0)])).normalize(), side = t.clone().cross(V(...up)).normalize(); if (side.lengthSq() < 0.5) side.set(1, 0, 0); const nn = side.clone().cross(t).normalize(); if (nn.y < 0) nn.negate(); const w = widths[i] / 2;
    const row = [-1, 0, 1].map(k => p.clone().addScaledVector(side, k * w).addScaledVector(nn, Math.abs(k) * fold * w)), ink = k => (k ? side.clone().multiplyScalar(k) : (i === 0 ? t.clone().negate() : i === n - 1 ? t.clone() : nn.clone().multiplyScalar(0.01))).normalize();
    F.push(row.map((q, j) => s.v(q.toArray(), nn.clone().addScaledVector(side, (j - 1) * fold).normalize().toArray(), ink(j - 1).toArray(), 0, [j * w, i * 0.1]))); B.push(row.map((q, j) => s.v(q.clone().addScaledVector(nn, -0.0008).toArray(), nn.clone().negate().toArray(), ink(j - 1).toArray(), 0, [j * w, i * 0.1]))); }
  for (let i = 0; i < n - 1; i++) for (let j = 0; j < 2; j++) for (const R of [F, B]) s.quad(R[i][j], R[i][j + 1], R[i + 1][j + 1], R[i + 1][j]);
  return s;
}
// cloth hanging in folds (w wide, h high); two sides
export function drape(w, h, folds = 4, seed = 0) {
  const s = new Sh(), nx = Math.max(10, folds * 7), ny = Math.max(4, Math.round(h / 0.22)), amp = Math.min(0.075, w / Math.max(1, folds) * 0.24);
  const Z = (u, v) => amp * Math.sin(u * folds * 2 * PI + seed + Math.sin(v * 2 + seed) * 0.5) * (0.35 + 0.65 * (1 - v)) + (vn(u * 5 + seed, v * 3, 0) - 0.5) * amp * 0.5;
  for (const side of [1, -1]) { const at = []; for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const u = i / nx, v = j / ny, x = (u - 0.5) * w * (1 - 0.04 * v), y = v * h + (j === 0 ? Math.sin(u * folds * 2 * PI + seed) * 0.012 : 0), z = Z(u, v), dx = (Z(u + 0.01, v) - z) / (0.01 * w), n = norm([-dx * side, 0, side]), edge = i === 0 || i === nx || j === 0 || j === ny, k = edge ? norm([i === 0 ? -1 : i === nx ? 1 : 0, j === 0 ? -1 : j === ny ? 1 : 0, 0]) : n; at.push(s.v([x, y, z + side * 0.004], n, k, 0, [u * w, y])); }
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const q = j * (nx + 1) + i; s.quad(at[q], at[q + 1], at[q + nx + 2], at[q + nx + 1]); } }
  return s;
}
// something flat that lies (rug, table cloth, pool): y is its height over 'at'; hang = how far the rim falls down
export function flat(w, d, { wrinkle = 0.004, hang = 0, cell = 0.14, seed = 0, y0 = 0.006 } = {}) {
  const s = new Sh(), nx = Math.min(36, Math.max(4, Math.ceil(w / cell))), nz = Math.min(36, Math.max(4, Math.ceil(d / cell))), at = [];
  for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { const u = i / nx, v = j / nz, edge = i === 0 || i === nx || j === 0 || j === nz, k = edge ? norm([i === 0 ? -1 : i === nx ? 1 : 0, 0.25, j === 0 ? -1 : j === nz ? 1 : 0]) : [0, 1, 0]; at.push(s.v([(u - 0.5) * w, y0 + (vn(u * 9 + seed, v * 9, 1) - 0.4) * wrinkle * 2 - (edge ? hang : 0), (v - 0.5) * d], [0, 1, 0], k, edge ? 1 : 0, [u * w, v * d])); }
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const q = j * (nx + 1) + i; s.quad(at[q], at[q + 1], at[q + nx + 2], at[q + nx + 1]); }
  return s;
}
export function puddle(w, d, seed = 0) { const s = new Sh(), r = rng(seed + 3), n = 30, c = s.v([0, 0.005, 0], [0, 1, 0]), rim = []; for (let i = 0; i < n; i++) { const a = i / n * 2 * PI, k = 0.72 + vn(Math.cos(a) * 2 + seed, Math.sin(a) * 2, 0) * 0.56; rim.push(s.v([Math.sin(a) * w / 2 * k, 0.004, Math.cos(a) * d / 2 * k], [0, 1, 0], [0, 1, 0], 1)); } for (let i = 0; i < n; i++) s.tri(c, rim[i], rim[(i + 1) % n]); return s; }
