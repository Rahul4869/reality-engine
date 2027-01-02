// SDF: shapes as distance functions, and the mesher that turns them into one closed skin (surface nets) with normals, hollow-darkness and bone weights.
export const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * 0.25; };
export const smax = (a, b, k) => -smin(-a, -b, k);
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const mixn = (a, b, k) => a + (b - a) * k;
export const sst = (a, b, x) => { const k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k); };
export const ell = (x, y, z, a, b, c) => { const k0 = Math.hypot(x / a, y / b, z / c), k1 = Math.hypot(x / (a * a), y / (b * b), z / (c * c)); return k1 < 1e-9 ? -Math.min(a, b, c) : k0 * (k0 - 1) / k1; };
export const box = (x, y, z, a, b, c, r = 0) => { const X = Math.abs(x) - a + r, Y = Math.abs(y) - b + r, Z = Math.abs(z) - c + r; return Math.hypot(Math.max(X, 0), Math.max(Y, 0), Math.max(Z, 0)) + Math.min(Math.max(X, Y, Z), 0) - r; };
// a limb: radius ra at a, rb at b; returns the distance; T.h holds how far along (0..1)
export const T = { h: 0 };
export const limb = (x, y, z, a, b, ra, rb) => { const bx = b[0] - a[0], by = b[1] - a[1], bz = b[2] - a[2], px = x - a[0], py = y - a[1], pz = z - a[2], h = clamp((px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz)); T.h = h; return Math.hypot(px - bx * h, py - by * h, pz - bz * h) - (ra + (rb - ra) * h); };
// table rows [y, ...values], straight between smooth
export const tab = rows => { const n = rows[0].length - 1, out = new Array(n); return y => { let i = 1; while (i < rows.length - 1 && rows[i][0] < y) i++; const A = rows[i - 1], B = rows[i], k = clamp((y - A[0]) / (B[0] - A[0])), s = k * k * (3 - 2 * k) * 0.5 + k * 0.5; for (let j = 0; j < n; j++) out[j] = A[j + 1] + (B[j + 1] - A[j + 1]) * s; return out; }; };
// signed distance to a polygon in 2D
export const poly = (x, y, P) => { let d = 1e9, s = 1; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const ex = P[j][0] - P[i][0], ey = P[j][1] - P[i][1], wx = x - P[i][0], wy = y - P[i][1], h = clamp((wx * ex + wy * ey) / (ex * ex + ey * ey)), bx = wx - ex * h, by = wy - ey * h; d = Math.min(d, bx * bx + by * by); const c1 = y >= P[i][1], c2 = y < P[j][1], c3 = ex * wy > ey * wx; if ((c1 && c2 && c3) || (!c1 && !c2 && !c3)) s = -s; } return s * Math.sqrt(d); };
export const rng = s => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

// f(x,y,z) -> distance. bb = [x0,y0,z0,x1,y1,z1]. h = grid step. o: col (rgb 0..1 or function), kind, weights(x,y,z) -> [[bone,weight],...], line (ink width factor), ao (reach in m), proj (steps onto the surface)
// how fine bodies are cut: k times rougher, big pieces at least b, small ones at least s (crowds)
export const QUAL = { k: 1, b: 0, s: 0, fast: 0 }; // fast: the surface is found with half the questions (people from words; the older figures keep the slow way, so they stay the same to the last number)
export function mesh(f, bb, h, o = {}) {
  if (QUAL.k !== 1 && o.thin) { const g = Math.max(h * QUAL.k, QUAL.s) * 0.42, f0 = f; f = (x, y, z) => f0(x, y, z) - g; } // a thin shell in a rough body is made thick enough to stay whole
  if (QUAL.k !== 1) { const big = h > .009; h = Math.max(h * QUAL.k, big ? QUAL.b : QUAL.s); bb = bb.map((v, i) => v + (i < 3 ? -h : h)); }
  const nx = Math.ceil((bb[3] - bb[0]) / h) + 1, ny = Math.ceil((bb[4] - bb[1]) / h) + 1, nz = Math.ceil((bb[5] - bb[2]) / h) + 1, S = 5, G = new Float32Array(nx * ny * nz).fill(1), id = (i, j, k) => i + nx * (j + ny * k), live = [];
  const R = S * h * 0.5 * 1.7321 * 1.5 + h;
  for (let k = 0; k < nz; k += S) for (let j = 0; j < ny; j += S) for (let i = 0; i < nx; i += S) {
    const c = f(bb[0] + (i + S / 2) * h, bb[1] + (j + S / 2) * h, bb[2] + (k + S / 2) * h), near = Math.abs(c) < R; if (near) live.push([i, j, k]);
    if (QUAL.fast && near) { const e1 = Math.min(i + S, nx); for (let c3 = k; c3 < Math.min(k + S, nz); c3++) for (let c2 = j; c2 < Math.min(j + S, ny); c2++) { let v = 0, sk = 0; for (let c1 = i; c1 < e1; c1++) { if (sk > 0) sk--; else { v = f(bb[0] + c1 * h, bb[1] + c2 * h, bb[2] + c3 * h); sk = Math.floor(Math.abs(v) / (h * 1.4)) - 1; } G[id(c1, c2, c3)] = v; } } continue; } // what is far from the surface is not asked again
    for (let c3 = k; c3 < Math.min(k + S, nz); c3++) for (let c2 = j; c2 < Math.min(j + S, ny); c2++) for (let c1 = i; c1 < Math.min(i + S, nx); c1++) G[id(c1, c2, c3)] = near ? f(bb[0] + c1 * h, bb[1] + c2 * h, bb[2] + c3 * h) : c;
  }
  const V = new Int32Array(nx * ny * nz).fill(-1), P = [], I = [];
  const cells = []; for (const [i0, j0, k0] of live) for (let k = Math.max(k0 - 1, 0); k < Math.min(k0 + S, nz - 1); k++) for (let j = Math.max(j0 - 1, 0); j < Math.min(j0 + S, ny - 1); j++) for (let i = Math.max(i0 - 1, 0); i < Math.min(i0 + S, nx - 1); i++) {
    const q = id(i, j, k); if (V[q] !== -1) continue; let s = 0; const g = [G[q], G[q + 1], G[q + nx], G[q + nx + 1], G[q + nx * ny], G[q + nx * ny + 1], G[q + nx * ny + nx], G[q + nx * ny + nx + 1]]; for (let a = 0; a < 8; a++) if (g[a] < 0) s |= 1 << a; if (s === 0 || s === 255) { V[q] = -2; continue; }
    let x = 0, y = 0, z = 0, n = 0; for (let a = 0; a < 8; a++) for (const b of [1, 2, 4]) if (!(a & b)) { const c = a | b; if ((g[a] < 0) !== (g[c] < 0)) { const t = g[a] / (g[a] - g[c]); x += (a & 1) + (b === 1 ? t : 0); y += ((a >> 1) & 1) + (b === 2 ? t : 0); z += ((a >> 2) & 1) + (b === 4 ? t : 0); n++; } }
    V[q] = P.length / 3; P.push(bb[0] + (i + x / n) * h, bb[1] + (j + y / n) * h, bb[2] + (k + z / n) * h); cells.push(q);
  }
  const quad = (a, b, c, d, fl) => { if (a < 0 || b < 0 || c < 0 || d < 0) return; fl ? I.push(a, c, b, a, d, c) : I.push(a, b, c, a, c, d); };
  for (const q of cells) { const a = G[q] < 0; // the three edges that leave the cell's first corner
    if (q - nx - nx * ny >= 0 && a !== G[q + 1] < 0) quad(V[q - nx - nx * ny], V[q - nx * ny], V[q], V[q - nx], !a);
    if (q - 1 - nx * ny >= 0 && a !== G[q + nx] < 0) quad(V[q - 1 - nx * ny], V[q - 1], V[q], V[q - nx * ny], !a);
    if (q - 1 - nx >= 0 && a !== G[q + nx * ny] < 0) quad(V[q - 1 - nx], V[q - nx], V[q], V[q - 1], !a); }
  if (o.whole) { const U = Array.from({ length: P.length / 3 }, (_, i) => i), top = i => { while (U[i] !== i) i = U[i] = U[U[i]]; return i; }; for (let i = 0; i < I.length; i += 3) { const a = top(I[i]); U[top(I[i + 1])] = a; U[top(I[i + 2])] = a; } const c = new Map(); for (let i = 0; i < U.length; i++) { const r = top(i); c.set(r, (c.get(r) || 0) + 1); } const max = Math.max(...c.values()), keep = I.filter((_, i) => c.get(top(I[i - i % 3])) > max * 0.1); if (keep.length < I.length) { (globalThis.LOOSE ||= []).push({ of: 'the snow', pieces: [...c.values()].filter(x => x <= max * 0.1).length, at: bb.slice(0, 3).map(x => +x.toFixed(1)) }); I.length = 0; for (const x of keep) I.push(x); } } // crumbs that hang free belong to nothing
  const n = P.length / 3, N = new Float32Array(n * 3), C = new Float32Array(n * 4), e = h * 0.35, W = o.weights ? new Float32Array(n * 4) : null, B = o.weights ? new Float32Array(n * 4) : null, ar = o.ao ?? 0.05, fast = QUAL.fast, pj = o.proj ?? (fast ? 1 : 2), colf = typeof o.col === 'function' ? o.col : null;
  for (let v = 0; v < n; v++) { let x = P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2], gx, gy, gz, L; for (let s = 0; s <= pj; s++) { const d = s < pj ? f(x, y, z) : 0; if (fast) { const a = f(x + e, y - e, z - e), b = f(x - e, y - e, z + e), c = f(x - e, y + e, z - e), g = f(x + e, y + e, z + e); gx = (a - b - c + g) / 2; gy = (c - a - b + g) / 2; gz = (b - a - c + g) / 2; } else { gx = f(x + e, y, z) - f(x - e, y, z); gy = f(x, y + e, z) - f(x, y - e, z); gz = f(x, y, z + e) - f(x, y, z - e); } L = Math.hypot(gx, gy, gz) || 1; gx /= L; gy /= L; gz /= L; if (s < pj) { const k = clamp(d / Math.max(L / (2 * e), 0.5), -h * 0.6, h * 0.6); x -= gx * k; y -= gy * k; z -= gz * k; } }
    P[v * 3] = x; P[v * 3 + 1] = y; P[v * 3 + 2] = z; N[v * 3] = gx; N[v * 3 + 1] = gy; N[v * 3 + 2] = gz;
    let ao = 0, w = 0.5; const af = o.aof || f; for (let s = fast ? 2 : 1; s <= 4; s += fast ? 2 : 1) { const q = ar * s / 4; if (fast) w = s === 2 ? 0.9 : 0.58; ao += w * Math.max(0, q - af(x + gx * q, y + gy * q, z + gz * q)) / q; w *= 0.8; } const c = colf ? colf(x, y, z) : o.col || [0.5, 0.5, 0.5]; C[v * 4] = c[0]; C[v * 4 + 1] = c[1]; C[v * 4 + 2] = c[2]; C[v * 4 + 3] = clamp(1 - ao * 1.15);
    if (W) { const ws = o.weights(x, y, z).sort((a, b) => b[1] - a[1]).slice(0, 4), t = ws.reduce((a, b) => a + b[1], 0) || 1; ws.forEach(([b, k], i) => { B[v * 4 + i] = b; W[v * 4 + i] = k / t; }); } }
  return { P: new Float32Array(P), N, C, I, W, B, kind: o.kind || 0, line: o.line ?? 1, tag: o.tag || 0, slot: o.slot || 0 };
}
// boxes, slabs and other hard things: pieces made by hand, same form as mesh()
export class Hard { constructor() { this.P = []; this.N = []; this.C = []; this.I = []; this.K = []; this.U = []; }
  quad(a, b, c, d, col, kind = 5, uv = null, ao = 1, ink = null, line = 1) { const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [d[0] - a[0], d[1] - a[1], d[2] - a[2]]; let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; const l = Math.hypot(...n) || 1; n = n.map(x => x / l); const i = this.P.length / 3, Q = [a, b, c, d]; const lu = Math.hypot(...u), lv = Math.hypot(...v), UV = uv || [[0, 0], [lu, 0], [lu, lv], [0, lv]];
    Q.forEach((p, j) => { this.P.push(...p); this.N.push(...n); this.C.push(...col, Array.isArray(ao) ? ao[j] : ao); this.K.push(...(ink ? ink[j] : n), line); this.U.push(...UV[j], kind); }); this.I.push(i, i + 1, i + 2, i, i + 2, i + 3); return this; }
  // box: centre, half sizes, turn round y; jit = corner jitter. uv in metres, sideways along the longer way
  box(cx, cy, cz, a, b, c, col, kind = 5, { yaw = 0, rx = 0, rz = 0, jit = 0, r = Math.random, line = 1, ao0 = 1, skip = '' } = {}) { const cs = Math.cos(yaw), sn = Math.sin(yaw), v = [], k = []; for (let i = 0; i < 8; i++) { const s = [i & 1 ? 1 : -1, i & 2 ? 1 : -1, i & 4 ? 1 : -1]; let x = s[0] * a + (r() - 0.5) * jit, y = s[1] * b + (r() - 0.5) * jit, z = s[2] * c + (r() - 0.5) * jit, nx = s[0], ny = s[1], nz = s[2]; const tw = (X, Y, Z) => { let y1 = Y * Math.cos(rx) - Z * Math.sin(rx), z1 = Y * Math.sin(rx) + Z * Math.cos(rx), x1 = X * Math.cos(rz) - y1 * Math.sin(rz); y1 = X * Math.sin(rz) + y1 * Math.cos(rz); return [x1 * cs + z1 * sn, y1, -x1 * sn + z1 * cs]; }; const p = tw(x, y, z), q = tw(nx, ny, nz), l = Math.hypot(...q); v.push([p[0] + cx, p[1] + cy, p[2] + cz]); k.push(q.map(t => t / l)); }
    const F = { f: [4, 5, 7, 6], b: [1, 0, 2, 3], r: [5, 1, 3, 7], l: [0, 4, 6, 2], t: [6, 7, 3, 2], d: [0, 1, 5, 4] }; for (const n in F) if (!skip.includes(n)) { const q = F[n]; this.quad(v[q[0]], v[q[1]], v[q[2]], v[q[3]], col, kind, null, n === 't' || n === 'd' ? 1 : [ao0, ao0, 1, 1], q.map(i => k[i]), line); } return this; }
  done() { return { P: new Float32Array(this.P), N: new Float32Array(this.N), C: new Float32Array(this.C), K: new Float32Array(this.K), U: new Float32Array(this.U), I: this.I }; } }
