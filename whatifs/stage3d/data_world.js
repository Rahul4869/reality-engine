// THE WORLD AROUND: floor, walls, the far horizon, what lies about. So that no place stands on an empty plate or ends at a bare line.
import * as THREE from 'three';
import { mats, geo, hex } from './paint.js';
import { part as mesh, vn, mixc, dim, PI } from './forms.js';
import { rng, clamp, sst } from './sdf.js';
import { Sh, rbox, lathe, tube, ball, lump, blade } from './shapes_data.js';
import { bake, paintOf, col, num } from './data_parts.js';
const group = (...m) => { const g = new THREE.Group(); for (const x of m) if (x) g.add(x); return g; };
const flatMesh = list => list.length ? mesh(geo(list), mats({}, {}, { noink: true, nosh: true })) : null, solidMesh = list => list.length ? mesh(geo(list), mats()) : null;
// a painted surface between corners, cut into squares so that shade and colour can change across it
function sheet(a, du, dv, nu, nv, n, colf, uvm = 1) {
  const s = new Sh(), at = [], lu = Math.hypot(...du), lv = Math.hypot(...dv);
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = i / nu, v = j / nv, p = [0, 1, 2].map(k => a[k] + du[k] * u + dv[k] * v); at.push(s.v(p, n, n, 0, [u * lu * uvm, v * lv * uvm], colf(p, u, v))); }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const q = j * (nu + 1) + i; s.quad(at[q], at[q + 1], at[q + nu + 2], at[q + nu + 1]); }
  return s;
}
const noisy = (c, amp = 0.16, f = 1.3) => p => dim(c, 1 + (vn(p[0] * f, p[1] * f, p[2] * f) - 0.5) * amp * 2 + (vn(p[0] * f * 4, p[1] * f * 4, p[2] * f * 4) - 0.5) * amp);
const UP = [0, 1, 0];
function floorPieces(out, paint, c2, W, D, ao, seed) {
  const r = rng(seed + 101), name = paint.name, c = paint.c, G = { c, kind: paint.kind, edge: 0 }, quad = (x0, z0, x1, z1, cc, y = 0, cut = 0.5) => { const nu = Math.max(1, Math.ceil((x1 - x0) / cut)), nv = Math.max(1, Math.ceil((z1 - z0) / cut)); out.push(bake(sheet([x0, y, z0], [x1 - x0, 0, 0], [0, 0, z1 - z0], nu, nv, UP, noisy(cc, 0.05, 2.4)), G, { line: 0.5, ao })); };
  const x0 = -W / 2, z0 = -D / 2, x1 = W / 2, z1 = D / 2;
  if (!['wood', 'stone', 'tiles', 'metal', 'brick', 'plaster', 'rock'].includes(name)) return false;
  out.push(bake(sheet([x0, -0.006, z0], [W, 0, 0], [0, 0, D], Math.ceil(W), Math.ceil(D), UP, () => dim(c, name === 'wood' ? 0.42 : 0.55)), { c, kind: 5, edge: 0 }, { ao }));
  if (name === 'wood') { for (let x = x0; x < x1 - 0.02;) { const w = 0.16 + r() * 0.07, xe = Math.min(x1, x + w); for (let z = z0 - r() * 1.6; z < z1;) { const l = 1.1 + r() * 1.5, a = Math.max(z0, z), b = Math.min(z1, z + l - 0.006); if (b - a > 0.05) quad(x + 0.003, a, xe - 0.003, b, dim(c, 0.8 + r() * 0.34), 0, 0.6); z += l; } x = xe; } }
  else if (name === 'tiles' || name === 'metal') { const t = name === 'metal' ? 1.1 : 0.42, g = name === 'metal' ? 0.012 : 0.007; let j = 0; for (let z = z0; z < z1 - 0.02; z += t, j++) { let i = 0; for (let x = x0; x < x1 - 0.02; x += t, i++) { const cc = name === 'tiles' && (i + j) % 2 ? c2 : c; quad(x + g / 2, z + g / 2, Math.min(x1, x + t) - g / 2, Math.min(z1, z + t) - g / 2, dim(cc, 0.92 + r() * 0.16), 0, 0.4);
        if (name === 'metal') for (const [dx, dz] of [[0.07, 0.07], [t - 0.07, 0.07], [0.07, t - 0.07], [t - 0.07, t - 0.07]]) if (x + dx < x1 && z + dz < z1) out.push(bake(new Sh().add(lathe([[0.018, 0], [0.012, 0.006]], 0, 8), new THREE.Matrix4().makeTranslation(x + dx, 0.001, z + dz)), { c: dim(c, 0.7), kind: 3, edge: 0 }, { line: 0.3, ao })); } } }
  else { let z = z0; while (z < z1 - 0.02) { const dz = 0.5 + r() * 0.4, ze = Math.min(z1, z + dz); let x = x0 - r() * 0.5; while (x < x1) { const dx = 0.55 + r() * 0.6, a = Math.max(x0, x), b = Math.min(x1, x + dx); if (b - a > 0.06) { const g = 0.012 + r() * 0.01, cc = dim(c, 0.84 + r() * 0.3), s = sheet([a + g, 0, z + g], [b - a - g * 2, 0, 0], [0, 0, ze - z - g * 2], 2, 2, UP, noisy(cc, 0.08, 3)); for (const p of s.P) if (p[0] <= a + g + 1e-4 || p[0] >= b - g - 1e-4) p[2] += (r() - 0.5) * 0.02; out.push(bake(s, G, { line: 0.5, ao })); } x += dx; } z = ze; } }
  return true;
}
export function ground(def, inside, W, D, ao, far) {
  const g = def.ground || {}, paint = paintOf(g.paint || (inside ? 'wood' : 'earth'), g.tint), c2 = col(g.tint2, mixc(paint.c, [0.12, 0.1, 0.1], 0.5)), out = [], rough = num(g.rough, 0.3, 0, 1);
  if (inside) { const DF = D + 7; /* the floor runs on past the open front, so no eye there looks into nothing */ if (!floorPieces(out, paint, c2, W, DF, ao, 1)) { const carpet = paint.name === 'carpet'; out.push(bake(sheet([-W / 2, 0, -DF / 2], [W, 0, 0], [0, 0, DF], Math.ceil(W / 0.3), Math.ceil(DF / 0.3), UP, noisy(paint.c, carpet ? 0.05 : 0.14, carpet ? 3 : 1.1)), { c: paint.c, kind: paint.kind, edge: 0 }, { ao })); } return flatMesh(out); }
  // outside: one surface out to the horizon, fine under our feet; patches of another colour, bare spots, humps far off
  const laid = floorPieces(out, paint, c2, W, D, ao, 1), under = laid ? paintOf(paint.name === 'wood' ? 'water' : 'earth') : paint, base = under.c;
  const tone = { grass: hex('#8a7a45'), earth: hex('#4f4030'), snow: hex('#c4d2e4'), sand: hex('#b08f5c'), water: hex('#3c5a70') }[under.name] || dim(base, 0.75), hi = { grass: hex('#7f9a45'), snow: hex('#f2f6fa'), sand: hex('#dcc391') }[under.name] || mixc(base, [1, 0.95, 0.85], 0.2);
  const radii = [0]; for (let r = 0.45; r < 420; r = r < 11 ? r + 0.45 : r * 1.13) radii.push(r); radii.push(420);
  const S = new Sh(), n = 96, hump = (x, z, r) => under.name === 'water' ? 0 : sst(9, 22, r) * (vn(x * 0.07, 0, z * 0.07) - 0.42) * rough * 3 * (1 - sst(140, 200, r)), at = [];
  radii.forEach((r, j) => { const row = []; for (let i = 0; i < n; i++) { const a = i / n * 2 * PI, x = Math.sin(a) * r, z = Math.cos(a) * r, y = (laid ? -0.03 : 0) + hump(x, z, r) + (r < 9 && !laid && under.name !== 'water' ? (vn(x * 2.3, 1, z * 2.3) - 0.62) * rough * 0.035 : 0); const p1 = vn(x * 0.42 + 3, 0, z * 0.42), p2 = vn(x * 1.5, 7, z * 1.5); let c = mixc(base, tone, sst(0.52, 0.72, p1)); c = mixc(c, hi, sst(0.6, 0.8, p2) * 0.8); c = dim(c, 1 + (vn(x * 4, 2, z * 4) - 0.5) * 0.14);
        const e = [hump(x + 0.5, z, r) - hump(x - 0.5, z, r), hump(x, z + 0.5, r) - hump(x, z - 0.5, r)], l = Math.hypot(e[0], 1, e[1]); row.push(S.v([x, Math.min(0, y) + Math.max(0, y) * sst(11, 14, r), z], [-e[0] / l, 1 / l, -e[1] / l], [0, 1, 0], 0, [x, z], c)); } at.push(row); });
  for (let j = 0; j < radii.length - 1; j++) for (let i = 0; i < n; i++) { const k = (i + 1) % n; if (j === 0) S.tri(at[0][i], at[1][i], at[1][k]); else S.quad(at[j][i], at[j + 1][i], at[j + 1][k], at[j][k]); }
  out.push(bake(S, { c: base, kind: under.kind === 7 || under.kind === 6 ? 10 : under.kind, edge: 0 }, { ao: laid ? undefined : ao }));
  return flatMesh(out);
}
export function walls(def, W, D, H) {
  const w = def.walls || {}, paint = paintOf(w.paint || 'plaster', w.tint), name = paint.name, out = [], solid = [], r = rng(29), c = paint.c, trim = paintOf(name === 'metal' ? 'metal' : name === 'stone' || name === 'brick' ? 'stone' : 'wood', w.trim || (name === 'plaster' ? '#5d4632' : undefined));
  const sides = [{ a: [-W / 2, 0, -D / 2], u: [W, 0, 0], n: [0, 0, 1], len: W }, { a: [-W / 2, 0, D / 2], u: [0, 0, -D], n: [1, 0, 0], len: D }, { a: [W / 2, 0, -D / 2], u: [0, 0, D], n: [-1, 0, 0], len: D }, { a: [W / 2, 0, D / 2], u: [-W, 0, 0], n: [0, 0, -1], len: W }];
  for (const s of sides) { const front = s.n[2] === -1, nu = Math.ceil(s.len / 0.3), along = p => (p[0] - s.a[0]) * s.u[0] / s.len + (p[2] - s.a[2]) * s.u[2] / s.len;
    const aoW = p => { const q = along(p), e = Math.min(q, s.len - q); return Math.min(0.5 + 0.5 * clamp(p[1] / 0.7), 0.55 + 0.45 * clamp(e / 0.8), 1 - 0.55 * sst(H * 0.75, H + 1.6, p[1])); };
    const colf = p => { let cc = noisy(c, name === 'plaster' ? 0.07 : 0.12, 0.9)(p); if (p[1] > H + 0.05) cc = dim(cc, clamp(1 - (p[1] - H) * 0.28, 0.3, 1)); if (name === 'plaster' && vn(p[0] * 2.5, p[1] * 2.5, p[2] * 2.5 + 5) > 0.72) cc = dim(cc, 0.93); return cc; };
    out.push(bake(sheet(s.a, s.u, [0, H + 2.4, 0], nu, Math.ceil((H + 2.4) / 0.3), s.n, colf), { c, kind: paint.kind, edge: 0 }, { ao: aoW }));
    // the side walls run on past the open front, or a wide picture looks out of the room beside them into nothing
    if (s.n[0]) { const E = Math.max(5, D * 0.8), a = s.n[0] > 0 ? [-W / 2, 0, D / 2 + E] : [W / 2, 0, D / 2]; out.push(bake(sheet(a, [0, 0, s.n[0] > 0 ? -E : E], [0, H + 2.4, 0], Math.ceil(E / 0.3), Math.ceil((H + 2.4) / 0.3), s.n, colf), { c, kind: paint.kind, edge: 0 }, { ao: p => Math.min(0.5 + 0.5 * clamp(p[1] / 0.7), 1 - 0.55 * sst(H * 0.75, H + 1.6, p[1])) })); }
    // the front wall is seen only from inside: nothing solid stands on it, or it would hang before an eye outside the room
    if (front) { if (name === 'plaster' || name === 'paper') out.push(bake(sheet([s.a[0], 0, s.a[2] - 0.004], s.u, [0, 0.96, 0], nu, 4, s.n, p => dim(mixc(trim.c, c, 0.25), 0.9 + 0.2 * vn(p[0] * 3, p[1] * 3, 1))), { c: trim.c, kind: trim.kind, edge: 0 }, { ao: aoW })); continue; }
    const T = new THREE.Matrix4(), yaw = Math.atan2(s.n[0], s.n[2]), mid = [s.a[0] + s.u[0] / 2 + s.n[0] * 0.03, 0, s.a[2] + s.u[2] / 2 + s.n[2] * 0.03], strip = (y, h, t, p, x = 0, len = s.len) => { const m = new THREE.Matrix4().makeTranslation(mid[0] + s.u[0] / s.len * x, y, mid[2] + s.u[2] / s.len * x).multiply(T.makeRotationY(yaw)); solid.push(bake(new Sh().add(rbox(len, h, t, Math.min(0.012, t / 3), 0.8), m), p, { wear: 0.4, line: 0.7, ao: aoW })); };
    strip(0, 0.14, 0.04, trim); strip(H - 0.12, 0.14, 0.09, trim); strip(H + 0.02, 0.05, 0.13, trim);
    if (name === 'metal') { const n = Math.max(2, Math.round(s.len / 1.3)); for (let i = 1; i < n; i++) strip(0.14, H - 0.26, 0.03, { ...trim, c: dim(c, 0.8) }, -s.len / 2 + i * s.len / n, 0.05); strip(H * 0.34, 0.05, 0.035, { ...trim, c: dim(c, 0.72) }); for (let i = 0; i < n; i++) strip(H * 0.08, H * 0.18, 0.012, { ...trim, c: dim(c, 0.9) }, -s.len / 2 + (i + 0.5) * s.len / n, s.len / n - 0.22); }
    else if (name === 'wood') { for (let x = -s.len / 2 + 0.11; x < s.len / 2 - 0.08; x += 0.21) strip(0.14, H - 0.26, 0.014, { ...paint, c: dim(c, 0.82 + r() * 0.34) }, x, 0.2); }
    else if (name === 'plaster' || name === 'paper') { strip(0.94, 0.06, 0.035, trim); for (let x = -s.len / 2 + 0.25; x < s.len / 2 - 0.2; x += 0.5) strip(0.14, 0.8, 0.016, { ...trim, c: mixc(trim.c, c, 0.25) }, x, 0.4); }
    else if (name === 'stone' || name === 'brick') { for (let i = 0; i < s.len * 2.2; i++) strip(0.15 + r() * (H - 0.5), name === 'stone' ? 0.16 + r() * 0.18 : 0.08, 0.012 + r() * 0.02, { ...paint, c: dim(c, 0.85 + r() * 0.28) }, (r() - 0.5) * (s.len - 0.8), name === 'stone' ? 0.25 + r() * 0.4 : 0.24); }
  }
  return group(flatMesh(out), solidMesh(solid));
}
// what stands on the horizon, by the words the writer used
export function horizon(far, time, W) {
  const r = rng(47), out = [], lit = [], night = time === 'night', has = re => re.test(far), R0 = Math.max(14, W * 0.75);
  const ridge = (rad, h0, h1, freq, c, jag, cap) => { const n = 180, S = new Sh(), at = []; for (let i = 0; i <= n; i++) { const a = i / n * 2 * PI, x = Math.sin(a) * rad, z = Math.cos(a) * rad, k = vn(x * freq, jag, z * freq), f = vn(x * freq * 4.3 + 9, jag, z * freq * 4.3), h = h0 + (h1 - h0) * clamp(k * 1.35 - 0.15 + (f - 0.5) * 0.35), nn = [-Math.sin(a), 0.25, -Math.cos(a)], capY = cap ? h * (0.62 + f * 0.16) : h; const row = [[-2, dim(c, 0.9)], [h * 0.45, c], [capY, cap && h > h0 + (h1 - h0) * 0.45 ? mixc(c, cap, 0.25) : mixc(c, [1, 1, 1], 0.06)], [h, cap && h > h0 + (h1 - h0) * 0.45 ? cap : mixc(c, [1, 1, 1], 0.1)]].map(([y, cc]) => S.v([x * (1 + y / rad * 0.25), y, z * (1 + y / rad * 0.25)], nn, nn, 0, [a * rad, y], cc)); at.push(row); }
    for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) S.quad(at[i][j], at[i + 1][j], at[i + 1][j + 1], at[i][j + 1]); out.push(bake(S, { c, kind: 10, edge: 0 })); };
  const put = (sh, p, paint, o) => out.push(bake(new Sh().add(sh, new THREE.Matrix4().makeTranslation(...p)), paint, o));
  const trees = (count, r0, r1, jungle, dark) => { for (let i = 0; i < count; i++) { const a = r() * 2 * PI, d = r0 + r() * (r1 - r0), x = Math.sin(a) * d, z = Math.cos(a) * d, h = (jungle ? 5 : 4) + r() * (jungle ? 6 : 4), w = 2 + r() * 2.6, g = [hex('#2f5a34'), hex('#3f6e38'), hex('#557f3a'), hex('#27493a')][r() * 4 | 0];
        const pine = !jungle && /pine|fir|snow|winter/.test(far); put(tube([[0, 0, 0], [(r() - 0.5) * 0.6, h * 0.55, (r() - 0.5) * 0.6]], w * 0.07, w * 0.04, { segs: 5 }), [x, 0, z], paintOf('bark'), { line: 0.5 });
        if (pine) for (let k = 0; k < 4; k++) put(lathe([[w * 0.55 * (1 - k * 0.2), 0], [0.05, h * 0.26]], 0, 9), [x, h * (0.25 + k * 0.17), z], { c: dim(g, dark), kind: 10, edge: 0 }, { line: 0.7 });
        else for (let k = 0; k < 3; k++) put(lump(w * (1 - k * 0.18), w * 0.75 * (1 - k * 0.1), w * (1 - k * 0.18), i * 3 + k, { rough: 0.8, detail: 1 }), [x + (r() - 0.5) * w * 0.5, h * (0.42 + k * 0.18), z + (r() - 0.5) * w * 0.5], { c: dim(g, dark * (0.85 + k * 0.17)), kind: 10, edge: 0 }, { line: 0.8 });
        if (jungle && r() < 0.5) for (let k = 0; k < 6; k++) { const q = k / 6 * 2 * PI + r(); put(blade([[0, h * 0.9, 0], [Math.sin(q) * w * 0.5, h, Math.cos(q) * w * 0.5], [Math.sin(q) * w, h * 0.78, Math.cos(q) * w]], [0.1, w * 0.22, 0.02]), [x, 0, z], { c: dim(hex('#4d7d33'), dark), kind: 10, edge: 0 }, { line: 0.6 }); } } };
  if (has(/city|town|skyline|street|roof/)) { for (let ring = 0; ring < 2; ring++) for (let i = 0; i < 70; i++) { const a = (i + r() * 0.7) / 70 * 2 * PI, d = (ring ? 90 : 48) + r() * 14, w = 4 + r() * 8, h = (ring ? 10 : 4) + r() * r() * (ring ? 30 : 14), c = dim([hex('#6d6a78'), hex('#7c6a62'), hex('#5c6678'), hex('#857a6c')][r() * 4 | 0], night ? 0.45 : 1), M = new THREE.Matrix4().makeTranslation(Math.sin(a) * d, 0, Math.cos(a) * d).multiply(new THREE.Matrix4().makeRotationY(a + PI));
        out.push(bake(new Sh().add(rbox(w, h, 4, 0.15, 9), M), { c, kind: 5, edge: 0.2 }, { line: 0.8 })); out.push(bake(new Sh().add(rbox(w * 0.4, 1 + r() * 2, 2, 0.1, 9), new THREE.Matrix4().copy(M).multiply(new THREE.Matrix4().makeTranslation((r() - 0.5) * w * 0.4, h, 0))), { c: dim(c, 0.8), kind: 5, edge: 0 }, { line: 0.6 }));
        if (!ring) for (let y = 1.2; y < h - 1; y += 1.5) for (let x = -w / 2 + 0.8; x < w / 2 - 0.5; x += 1.3) { const on = r() < (night ? 0.3 : 1); if (!on) continue; lit.push(bake(new Sh().add(rbox(0.6, 0.8, 0.05, 0.005, 9), new THREE.Matrix4().copy(M).multiply(new THREE.Matrix4().makeTranslation(x, y, 2.02))), { c: night ? hex('#ffcf78') : dim(c, 0.62), kind: night ? 14 : 5, edge: 0 })); } } }
  const jungle = has(/jungle|rainforest|swamp/), forest = jungle || has(/forest|wood|tree|pine|park/);
  if (forest) { trees(jungle ? 46 : 34, R0, R0 + 12, jungle, 1); trees(60, R0 + 12, R0 + 34, jungle, 0.9); ridge(R0 + 40, 4, 11, 0.16, dim(hex('#2c4a38'), night ? 0.6 : 1), 3); }
  if (has(/mountain|peak|alp|cliff|canyon/)) { ridge(230, 14, 74, 0.017, dim(hex('#6d7488'), night ? 0.55 : 1), 11, dim(hex('#eef3fa'), night ? 0.6 : 1)); ridge(150, 5, 30, 0.028, dim(hex('#5a5f6c'), night ? 0.55 : 1), 5); }
  if (has(/desert|dune/)) { ridge(70, 0.5, 5, 0.04, dim(hex('#c49f68'), night ? 0.5 : 1), 7); ridge(160, 3, 16, 0.022, dim(hex('#b08a60'), night ? 0.5 : 1), 13); }
  if (has(/ruin|temple|column|ancient/)) for (let i = 0; i < 26; i++) { const a = r() * 2 * PI, d = R0 + r() * 22, h = 1 + r() * 4, x = Math.sin(a) * d, z = Math.cos(a) * d, st = paintOf('stone'); put(lathe([[0.62, 0], [0.62, 0.3], [0.42, 0.4], [0.36, h], [0.3, h + 0.08 + r() * 0.3]], 0, 12), [x, 0, z], st, { wear: 0.8 }); if (r() < 0.5) put(lump(1.2, 0.7, 1.1, i, { flat: 0.9, detail: 1 }), [x + 1, 0, z + 0.5], st, { wear: 0.8 }); }
  if (has(/hill|field|meadow|farm|village|country|valley/) || (!forest && !has(/mountain|desert|dune|city|town|skyline|sea|ocean|space|none|roof|street/))) { ridge(75, 1, 7.5, 0.035, dim(hex('#6b7a52'), night ? 0.5 : 1), 7); ridge(170, 6, 24, 0.018, dim(hex('#6a7a8a'), night ? 0.55 : 1), 13); if (!has(/none|snow/)) trees(18, 30, 60, 0, 0.95); }
  if (has(/village|farm/)) for (let i = 0; i < 12; i++) { const a = r() * 2 * PI, d = 26 + r() * 20, w = 3 + r() * 2, x = Math.sin(a) * d, z = Math.cos(a) * d; put(rbox(w, 2.4, 3, 0.1, 9), [x, 0, z], paintOf('plaster', '#c9b699')); put(lathe([[w * 0.75, 0], [0.05, 1.7]], 0, 4), [x, 2.4, z], paintOf('wood', '#8a4a36')); }
  if (has(/sea|ocean|coast|harbour|island|lake/)) { const S = new Sh(), n = 96, at = []; for (let i = 0; i <= n; i++) { const a = PI * 0.45 + i / n * PI * 1.1; at.push([R0 + 6, 60, 415].map(d => S.v([Math.sin(a) * d, 0.04, Math.cos(a) * d], [0, 1, 0], [0, 1, 0], 0, [a * d, d], dim(hex('#3f7090'), night ? 0.5 : 1)))); } for (let i = 0; i < n; i++) for (let j = 0; j < 2; j++) S.quad(at[i][j], at[i][j + 1], at[i + 1][j + 1], at[i + 1][j]); out.push(bake(S, { c: hex('#3f7090'), kind: 9, edge: 0 })); }
  if (night || has(/space|star/)) { for (let i = 0; i < 520; i++) { const a = r() * 2 * PI, e = 0.04 + r() * 1.4, d = 400, s = 0.28 + r() * r() * r() * 1.1; lit.push(bake(new Sh().add(ball(s, s, s), new THREE.Matrix4().makeTranslation(Math.sin(a) * Math.cos(e) * d, Math.sin(e) * d, Math.cos(a) * Math.cos(e) * d)), { c: r() < 0.15 ? hex('#ffe2b0') : hex('#e4ecff'), kind: 14, edge: 0 })); }
    lit.push(bake(new Sh().add(ball(16, 16, 2), new THREE.Matrix4().makeTranslation(-130, 150, -300)), { c: hex('#eef0dc'), kind: 14, edge: 0 })); }
  return group(out.length ? mesh(geo(out), mats({}, {}, { nosh: true })) : null, flatMesh(lit));
}
// small things on the ground, so that it is never a clean plate
export function litter(def, W, D, floors) {
  const name = def.ground?.paint || 'earth', r = rng(67), solid = [], soft = [], R = Math.max(W, D) * 0.75, free = (x, z) => !floors.some(f => x > f[0] - 0.2 && x < f[2] + 0.2 && z > f[1] - 0.2 && z < f[3] + 0.2), at = () => { for (;;) { const a = r() * 2 * PI, d = Math.sqrt(r()) * R, x = Math.sin(a) * d, z = Math.cos(a) * d; if (free(x, z)) return [x, z]; } };
  if (['water', 'metal', 'tiles', 'wood'].includes(name)) return group();
  const stones = name === 'snow' ? 18 : 110, c = paintOf(name === 'snow' ? 'snow' : name === 'sand' ? 'sand' : 'stone', def.ground?.tint);
  for (let i = 0; i < stones; i++) { const [x, z] = at(), s = 0.03 + r() * r() * 0.14; solid.push(bake(new Sh().add(lump(s, s * 0.6, s * (0.7 + r() * 0.6), i, { detail: 1, flat: 0.8 }), new THREE.Matrix4().makeTranslation(x, -s * 0.15, z)), { c: dim(c.c, name === 'sand' || name === 'snow' ? 0.93 : 0.8 + r() * 0.35), kind: c.kind, edge: 0 }, { line: 0.4 })); }
  const tufts = name === 'grass' ? 520 : name === 'earth' ? 90 : name === 'sand' ? 30 : 0, green = name === 'grass' ? col(def.ground?.tint, hex('#6a8a3e')) : hex('#8a7c48');
  for (let i = 0; i < tufts; i++) { const [x, z] = at(), h = 0.06 + r() * (name === 'grass' ? 0.16 : 0.12); for (let k = 0; k < 3; k++) { const a = r() * 2 * PI; soft.push(bake(blade([[x, 0, z], [x + Math.sin(a) * h * 0.3, h * 0.75, z + Math.cos(a) * h * 0.3], [x + Math.sin(a) * h * 0.8, h * (0.8 + r() * 0.3), z + Math.cos(a) * h * 0.8]], [0.02, 0.014, 0.001]), { c: mixc(dim(green, 0.75 + r() * 0.45), hex('#b0a458'), r() * 0.35), kind: 10, edge: 0 }, { line: 0.3 })); } }
  return group(solidMesh(solid), soft.length ? mesh(geo(soft), mats({}, {}, { noink: true })) : null);
}
