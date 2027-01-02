import * as THREE from 'three';

// ---------- shared helpers ----------
const PI = Math.PI, TAU = PI * 2;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const clamp = x => Math.min(1, Math.max(0, x));
const frac = x => x - Math.floor(x);
const arg = (s, i, d) => (s && Number.isFinite(s[i]) ? clamp(s[i]) : d);
const rnd = seed => () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; };
const soft = (color, o) => new THREE.MeshLambertMaterial({ color, ...o });
const lam = (color, o) => soft(color, { flatShading: true, ...o });
const metal = (color, o) => new THREE.MeshStandardMaterial({ color, metalness: 0.45, roughness: 0.38, ...o });
const painted = o => new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true, ...o });
const glass = () => new THREE.MeshStandardMaterial({ color: 0xcfe6ee, transparent: true, opacity: 0.2, roughness: 0.15, metalness: 0, depthWrite: false, side: THREE.DoubleSide });
const gleam = () => soft(0xffffff, { emissive: 0x667077, transparent: true, opacity: 0.4, depthWrite: false, side: THREE.DoubleSide });
function add(parent, geo, mat, x = 0, y = 0, z = 0) { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); parent.add(m); return m; }
const box = (w, h, d, sd = 1) => new THREE.BoxGeometry(w, h, d, 1, 1, sd);
const cyl = (top, bottom, h, n = 12) => new THREE.CylinderGeometry(top, bottom, h, n);
const ball = (r, w = 10, h = 7) => new THREE.SphereGeometry(r, w, h);
const lathe = (pts, n = 24, from, len) => new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(p[0], p[1])), n, from, len);
const ring = (r, thick, n = 24, m = 6) => new THREE.TorusGeometry(r, thick, m, n).rotateX(PI / 2);
const tube = (pts, r, n = 16, m = 6) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => V(...p))), n, r, m);
function rod(parent, a, b, r, mat, n = 8) {
  const A = V(...a), d = V(...b).sub(A), m = add(parent, cyl(r, r, d.length(), n), mat);
  m.position.copy(A).addScaledVector(d, 0.5); m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); return m;
}
// triangle collector: col is a THREE.Color (or nothing)
function pen() {
  const p = [], c = [];
  const tri = (a, b, d, col) => { p.push(...a, ...b, ...d); if (col) for (let i = 0; i < 3; i++) c.push(col.r, col.g, col.b); };
  return { p, c, tri, quad: (a, b, d, e, col) => { tri(a, b, d, col); tri(a, d, e, col); } };
}
function solid({ p, c }) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  if (c.length) g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3));
  g.computeVertexNormals(); return g;
}
function refresh(g) {
  g.attributes.position.needsUpdate = true; if (g.attributes.color) g.attributes.color.needsUpdate = true;
  g.computeVertexNormals(); g.computeBoundingBox(); g.computeBoundingSphere();
}
const rewrite = (g, { p, c }) => { g.attributes.position.array.set(p); if (c.length) g.attributes.color.array.set(c); refresh(g); };
const flameShape = (n = 6) => lathe([[0, 0], [1, 0.27], [0.55, 0.63], [0, 1]], n);

// ---------- 1. hourglass, 25 cm ----------
// state = [turned over 0..1, sand left in the upper bulb 0..1]; rest [0, 0.7]. Origin: middle of the underside.
function hourglass() {
  const g = new THREE.Group(), spin = new THREE.Group(), sand = new THREE.Group(); g.add(spin); spin.add(sand);
  const wood = lam(0x6b3f24), brass = metal(0xc09040), grain = soft(0xdcaa50, { emissive: 0x2a1c05 });
  const prof = [[0, 0.006], [0.01, 0.009], [0.022, 0.022], [0.037, 0.037], [0.055, 0.044], [0.075, 0.044], [0.09, 0.038], [0.105, 0.028]]; // [from neck, radius]
  const rad = h => { for (let i = 1; i < prof.length; i++) if (h <= prof[i][0]) { const a = prof[i - 1], b = prof[i]; return a[1] + (b[1] - a[1]) * (h - a[0]) / (b[0] - a[0]); } return 0.028; };
  const inner = h => Math.max(0.002, rad(h) - 0.0015);
  add(spin, lathe([...prof.map(([h, r]) => [r, -h]).reverse(), ...prof.slice(1).map(([h, r]) => [r, h])], 20), glass());
  for (const s of [-1, 1]) {
    add(spin, cyl(0.066, 0.066, 0.02, 24), wood, 0, s * 0.115, 0);
    add(spin, ring(0.0305, 0.003, 20, 5), brass, 0, s * 0.104, 0);
  }
  for (const a of [PI / 3, PI, -PI / 3]) {
    const x = 0.056 * Math.sin(a), z = 0.056 * Math.cos(a);
    add(spin, cyl(0.0042, 0.0042, 0.212, 8), wood, x, 0, z);
    for (const y of [-0.065, 0, 0.065]) add(spin, ball(y ? 0.0068 : 0.0085, 8, 5), wood, x, y, z);
  }
  add(spin, ring(0.0085, 0.0028, 16, 5), brass);
  add(spin, lathe([0.035, 0.055, 0.075, 0.09].map(h => [rad(h) + 0.0008, h]), 2, -0.95, 0.24), gleam());
  const N = 12, SEG = 16;
  const heap = () => {
    const geo = new THREE.BufferGeometry(), idx = [];
    for (let i = 0; i < SEG; i++) for (let j = 0; j < N - 1; j++) { const a = i * N + j, b = a + N; idx.push(a, b, b + 1, a, b + 1, a + 1); }
    geo.setIndex(idx); geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array((SEG + 1) * N * 3), 3));
    return add(sand, geo, grain);
  };
  const shapeHeap = (m, pts) => {
    const p = m.geometry.attributes.position;
    for (let i = 0; i <= SEG; i++) pts.forEach(([r, y], j) => p.setXYZ(i * N + j, r * Math.sin(i / SEG * TAU), y, r * Math.cos(i / SEG * TAU)));
    refresh(m.geometry);
  };
  const level = (vol, at) => { let l = 0; while (l < 0.104) { const dv = PI * at(l + 0.0005) ** 2 * 0.001; if (dv >= vol) return l + 0.001 * vol / dv; vol -= dv; l += 0.001; } return l; };
  let full = 0; for (let h = 0.0005; h < 0.062; h += 0.001) full += PI * inner(h) ** 2 * 0.001;
  const upper = heap(), lower = heap(), stream = add(sand, cyl(0.0017, 0.0017, 1, 6), grain);
  const drops = [0, 1, 2, 3, 4].map(() => add(sand, new THREE.OctahedronGeometry(0.0028), grain));
  const set = (t = 0, s) => {
    const turn = arg(s, 0, 0), f = arg(s, 1, 0.7);
    spin.rotation.z = PI * turn; spin.position.y = 0.125 + 0.05 * Math.sin(PI * turn);
    sand.rotation.z = turn < 0.5 ? 0 : -PI;
    const H = level(f * full, inner), dip = Math.min(0.012, H * 0.5), up = [[0, 0]];
    for (let k = 0; k <= 8; k++) up.push([inner(H * k / 8), H * k / 8]);
    up.push([inner(H) * 0.55, H - dip * 0.6], [0, H - dip]); shapeHeap(upper, up);
    const vol = (1 - f) * full, small = Math.cbrt(6 * vol / PI), lo = [[0, -0.105]]; let peak;
    if (small < 0.026) {
      for (let k = 0; k <= 8; k++) lo.push([small, -0.105]);
      lo.push([small * 0.5, -0.105 + small * 0.25], [0, -0.105 + small * 0.5]); peak = -0.105 + small * 0.5;
    } else {
      const L = level(vol, l => inner(0.105 - l)), cone = 0.4 * inner(0.105 - L), base = Math.max(0.001, L - cone / 3);
      for (let k = 0; k <= 8; k++) lo.push([inner(0.105 - base * k / 8), -0.105 + base * k / 8]);
      peak = -0.105 + base + cone; lo.push([inner(0.105 - base) * 0.5, peak - cone * 0.45], [0, peak]);
    }
    shapeHeap(lower, lo);
    upper.visible = f > 0.004; lower.visible = f < 0.996;
    const run = upper.visible && lower.visible && (turn < 0.02 || turn > 0.98), len = 0.002 - peak;
    stream.visible = run; stream.scale.y = len; stream.position.y = peak + len / 2;
    drops.forEach((d, k) => { d.visible = run; d.position.set(0.0012 * Math.sin(k * 4), -len * frac(t * 2.3 + k / 5), 0.0012 * Math.cos(k * 4)); });
  };
  set();
  return { group: g, set };
}

// ---------- 2. scythe, 1.9 m shaft ----------
// state = [] (nothing moves). Held: origin at the lower grip, shaft along +z, blade out to -x.
function scythe() {
  const g = new THREE.Group(), wood = lam(0x80562f), dark = lam(0x38271c), iron = metal(0x4d545b);
  const steel = metal(0xc6d0d8, { flatShading: true, side: THREE.DoubleSide, emissive: 0x20262a });
  add(g, tube([[0, 0.015, -0.55], [0, 0, -0.1], [0, 0, 0.1], [0, -0.04, 0.55], [0, -0.02, 0.95], [0, 0.02, 1.34]], 0.019, 32, 8), wood);
  add(g, ball(0.022), wood, 0, 0.015, -0.55);
  add(g, cyl(0.023, 0.023, 0.13, 10).rotateX(PI / 2), dark);
  rod(g, [0, -0.04, 0.55], [0, 0.09, 0.55], 0.012, wood); add(g, ball(0.019), dark, 0, 0.095, 0.55);
  add(g, cyl(0.028, 0.028, 0.1, 10).rotateX(PI / 2), iron, 0, 0.018, 1.31);
  const Y = 0.02, back = u => [-0.8 * u, Y, 1.355 - 0.34 * u * u];
  const section = u => {
    const [x, y, z] = back(u), n = Math.hypot(0.68 * u, 0.8), w = 0.125 * (1 - u * u) * (1 - 0.2 * u), h = 0.007 * (1 - 0.7 * u);
    return [[x, y + h, z], [x, y - h, z], [x + 0.68 * u / n * w, y, z - 0.8 / n * w]];
  };
  const b = pen(), N = 24;
  for (let i = 0; i < N; i++) {
    const [t0, u0, e0] = section(i / N), [t1, u1, e1] = section((i + 1) / N);
    b.quad(t0, t1, e1, e0); b.quad(u0, e0, e1, u1); b.quad(t0, u0, u1, t1);
  }
  b.tri(...section(0));
  add(g, solid(b), steel);
  add(g, tube([0, 0.2, 0.4, 0.6, 0.8, 0.93].map(back), 0.0075, 24, 6), iron);
  return { group: g, set: () => {}, held: 1 };
}

// ---------- 3. frying pan with an egg, over a flame ----------
// state = [flame 0..1, egg cooked 0..1]; rest [1, 0.8]. Origin: middle of the underside of the burner.
function frying_pan_egg() {
  const g = new THREE.Group(), iron = metal(0x50555c, { flatShading: true }), black = lam(0x26272c), wood = lam(0x74482a);
  add(g, cyl(0.11, 0.115, 0.018, 24), black, 0, 0.009, 0);
  add(g, cyl(0.05, 0.055, 0.026, 20), iron, 0, 0.031, 0);
  add(g, cyl(0.034, 0.04, 0.01, 20), black, 0, 0.049, 0);
  for (let k = 0; k < 4; k++) {
    const a = PI / 4 + k * PI / 2, x = Math.sin(a), z = Math.cos(a);
    rod(g, [x * 0.1, 0.015, z * 0.1], [x * 0.1, 0.103, z * 0.1], 0.006, black);
    rod(g, [x * 0.104, 0.099, z * 0.104], [x * 0.055, 0.099, z * 0.055], 0.006, black);
  }
  add(g, lathe([[0, 0.105], [0.118, 0.105], [0.14, 0.137], [0.146, 0.142], [0.137, 0.144], [0.115, 0.114], [0, 0.114]], 32), iron);
  add(g, new THREE.CircleGeometry(0.115, 32).rotateX(-PI / 2), lam(0x363a41), 0, 0.1142, 0);
  rod(g, [0.139, 0.137, 0], [0.22, 0.152, 0], 0.009, iron);
  rod(g, [0.21, 0.15, 0], [0.355, 0.166, 0], 0.014, wood);
  add(g, ball(0.0145), wood, 0.355, 0.166, 0);
  const outer = soft(0xff6a14, { emissive: 0xb83a00, transparent: true, opacity: 0.82, depthWrite: false });
  const core = soft(0xffd84a, { emissive: 0xd89000 }), tongue = flameShape();
  const flames = [];
  for (let k = 0; k < 14; k++) {
    const a = k / 14 * TAU, at = new THREE.Group(), f = new THREE.Group();
    at.position.set(Math.sin(a) * 0.052, 0.034, Math.cos(a) * 0.052); at.rotation.y = a; f.rotation.x = 0.55;
    add(f, tongue, core).scale.set(0.0055, 0.033, 0.0055);
    add(f, tongue, outer).scale.set(0.01, 0.056, 0.01);
    at.add(f); g.add(at); flames.push(f);
  }
  const eggGeo = lathe([[0.068, 0], [0.062, 0.0055], [0.032, 0.0075], [0, 0.008]], 28), p = eggGeo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const a = Math.atan2(p.getX(i), p.getZ(i)), k = 1 + 0.16 * Math.sin(3 * a + 0.5) + 0.09 * Math.sin(5 * a + 2);
    p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k);
  }
  eggGeo.computeVertexNormals();
  const white = soft(0xf6f2e6, { transparent: true }), crisp = soft(0xb0752c), yolk = soft(0xffa514, { emissive: 0x3a1c00 });
  const lace = add(g, eggGeo, crisp, -0.004, 0.1143, 0);
  add(g, eggGeo, white, -0.004, 0.1147, 0);
  add(g, ball(0.025, 14, 9), yolk, 0.008, 0.123, 0.006).scale.y = 0.62;
  const pops = [[-0.045, 0.01], [-0.02, -0.035], [0.035, -0.025], [-0.03, 0.035], [0.045, 0.025], [0.012, 0.045]]
    .map(([x, z]) => add(g, new THREE.IcosahedronGeometry(0.0045, 0), white, x, 0.12, z));
  const raw = new THREE.Color(0xd9e0c8), done = new THREE.Color(0xfaf7ee), y0 = new THREE.Color(0xffb01e), y1 = new THREE.Color(0xf08406);
  const set = (t = 0, s) => {
    const fire = arg(s, 0, 1), cook = arg(s, 1, 0.8);
    flames.forEach((f, k) => {
      const w = 1 + 0.16 * Math.sin(t * 17 + k * 2.4) + 0.1 * Math.sin(t * 29 + k * 5.1);
      f.visible = fire > 0.01; f.scale.set(0.5 + 0.5 * fire, fire * w, 0.5 + 0.5 * fire);
    });
    white.color.lerpColors(raw, done, cook); white.opacity = 0.5 + 0.5 * cook; yolk.color.lerpColors(y0, y1, cook);
    const k = clamp((cook - 0.5) * 2); lace.visible = k > 0.01; lace.scale.set(1 + 0.06 * k, 0.6, 1 + 0.06 * k);
    pops.forEach((b, i) => { const q = fire * Math.max(0, Math.sin(t * 7 + i * 2.1)); b.visible = q > 0.05; b.scale.setScalar(q); });
  };
  set();
  return { group: g, set };
}

// ---------- 4. plate (24 cm) with a toasted sandwich cut in two ----------
// state = [bitten away 0..1]; 0 whole, 0.5 one half eaten, 1 only crumbs; rest [0]. Origin: middle of the underside.
function plate_sandwich() {
  const g = new THREE.Group(), paint = painted(), C = h => new THREE.Color(h);
  add(g, lathe([[0, 0.003], [0.066, 0.003], [0.069, 0], [0.079, 0], [0.12, 0.018], [0.119, 0.022], [0.113, 0.021], [0.092, 0.009], [0, 0.009]], 32), soft(0xe8e5da));
  add(g, ring(0.106, 0.0018, 32, 5), soft(0x3c5c8c), 0, 0.017, 0);
  const toast = C(0xc88a3c), mark = C(0x86501f), crust = C(0x935922), crumb = C(0xebcd90);
  const leaf = C(0x6f9c38), leafSide = C(0x55802a), red = C(0xbc3826), redSide = C(0xa02c1e), cheese = C(0xeab62e), cheeseSide = C(0xd29c1c);
  // [thickness, top, side, bitten face, outline growth, grill marks]
  const layers = [[0.012, toast, crust, crumb, 0, false], [0.005, leaf, leafSide, leaf, 0.004, false], [0.006, red, redSide, red, 0.001, false],
    [0.004, cheese, cheeseSide, cheese, 0.003, false], [0.012, toast, crust, crumb, 0, true]];
  const H = 0.081, W = 0.081, N = 22, BITE = 0.032, DEEP = 0.014;
  const build = eaten => {
    const b = pen(); let y = 0.009;
    for (const [th, top, side, cut, grow, marked] of layers) {
      const cols = [];
      for (let i = 0; i <= N; i++) {
        const v = H * i / N, ext = grow * (1 + 0.7 * Math.sin(i * 2.3)), w = W * (1 - i / N) + ext;
        const q = 2 * frac(v / BITE + 0.3) - 1, front = W + DEEP - eaten * (2 * W + DEEP) - DEEP * Math.sqrt(1 - q * q);
        const a = -w, z = Math.max(a, Math.min(w, front + ext));
        cols.push([v, a, z, z < w - 1e-4]);
      }
      const y1 = y + th;
      for (let i = 0; i < N; i++) {
        const c0 = cols[i], c1 = cols[i + 1], none = c0[2] - c0[1] < 1e-5 && c1[2] - c1[1] < 1e-5;
        const at = (c, j, h) => (none ? [c0[1], y, c0[0]] : [c[1 + j], h, c[0]]);
        b.quad(at(c0, 0, y1), at(c1, 0, y1), at(c1, 1, y1), at(c0, 1, y1), marked && i % 6 === 3 ? mark : top);
        b.quad(at(c0, 0, y), at(c0, 1, y), at(c1, 1, y), at(c1, 0, y), side);
        b.quad(at(c1, 1, y), at(c0, 1, y), at(c0, 1, y1), at(c1, 1, y1), c0[3] || c1[3] ? cut : side);
        b.quad(at(c0, 0, y), at(c1, 0, y), at(c1, 0, y1), at(c0, 0, y1), side);
      }
      const [v, a, z] = cols[0], [ve, ae, ze] = cols[N];
      b.quad([z, y, v], [a, y, v], [a, y1, v], [z, y1, v], cut);
      b.quad([ae, y, ve], [ze, y, ve], [ze, y1, ve], [ae, y1, ve], side);
      y = y1;
    }
    return b;
  };
  const food = new THREE.Group(); food.rotation.y = 0.55; g.add(food);
  const halves = [0, 1].map(k => { const m = add(food, solid(build(0)), paint, k ? -0.006 : 0.006, 0, k ? -0.011 : 0.011); m.rotation.y = k * PI; return m; });
  const r = rnd(7), crumbs = [];
  for (let i = 0; i < 14; i++) {
    const a = r() * TAU, d = 0.015 + r() * 0.065, m = add(g, new THREE.TetrahedronGeometry(0.0045), soft(0xc99850), Math.sin(a) * d, 0.0112, Math.cos(a) * d);
    m.rotation.y = r() * TAU; crumbs.push(m);
  }
  const set = (t = 0, s) => {
    const gone = arg(s, 0, 0);
    halves.forEach((m, k) => { const e = clamp(gone * 2 - k); rewrite(m.geometry, build(e)); m.visible = e < 0.999; });
    crumbs.forEach(m => { m.visible = gone > 0.01; });
  };
  set();
  return { group: g, set };
}

// ---------- 5. cake stand with glass cover, 30 cm ----------
// state = [cover lifted 0..1, share of the cake taken 0..1]; rest [0, 0]. Origin: middle of the underside.
function cake_stand_glass() {
  const g = new THREE.Group(), china = soft(0xe7e0d2), gold = metal(0xc8a048), paint = painted(), C = h => new THREE.Color(h);
  add(g, lathe([[0, 0], [0.086, 0], [0.083, 0.012], [0.034, 0.028], [0.02, 0.058], [0.03, 0.084], [0.062, 0.098], [0, 0.102]], 28), china);
  add(g, lathe([[0, 0.097], [0.138, 0.1], [0.15, 0.108], [0.149, 0.117], [0.139, 0.112], [0, 0.112]], 32), china);
  add(g, ring(0.1485, 0.0022, 32, 4), gold, 0, 0.115, 0);
  const icing = C(0xf0dcc8), sponge = C(0xd59a4e), jam = C(0x9c2c34);
  const bands = [[0.112, 0.14, sponge], [0.14, 0.147, jam], [0.147, 0.173, sponge], [0.173, 0.181, icing]], R = 0.095;
  const berry = soft(0xa81e30, { emissive: 0x200004 }), wedges = [];
  for (let k = 0; k < 8; k++) {
    const b = pen(), a0 = k / 8 * TAU, a1 = (k + 1) / 8 * TAU, P = (a, y) => [R * Math.sin(a), y, R * Math.cos(a)];
    for (const [y0, y1, col] of bands) {
      for (let i = 0; i < 4; i++) { const u = a0 + (a1 - a0) * i / 4, v = a0 + (a1 - a0) * (i + 1) / 4; b.quad(P(u, y0), P(v, y0), P(v, y1), P(u, y1), icing); }
      b.quad([0, y0, 0], P(a0, y0), P(a0, y1), [0, y1, 0], col);
      b.quad(P(a1, y0), [0, y0, 0], [0, y1, 0], P(a1, y1), col);
    }
    for (let i = 0; i < 4; i++) {
      const u = a0 + (a1 - a0) * i / 4, v = a0 + (a1 - a0) * (i + 1) / 4;
      b.tri([0, 0.181, 0], P(u, 0.181), P(v, 0.181), icing); b.tri([0, 0.112, 0], P(v, 0.112), P(u, 0.112), sponge);
    }
    const w = new THREE.Group(); add(w, solid(b), paint);
    add(w, new THREE.IcosahedronGeometry(0.0095, 1), berry, 0.072 * Math.sin((a0 + a1) / 2), 0.189, 0.072 * Math.cos((a0 + a1) / 2));
    g.add(w); wedges.push(w);
  }
  const cover = new THREE.Group(); g.add(cover);
  const dome = [[0.132, 0.002], [0.132, 0.065], [0.126, 0.095], [0.109, 0.122], [0.08, 0.143], [0.042, 0.155], [0, 0.159]];
  add(cover, lathe(dome, 32), glass());
  add(cover, ring(0.132, 0.0032, 32, 5), soft(0xbcd8e0), 0, 0.0032, 0);
  const shine = dome.slice(0, 5).map(([r, y]) => [r + 0.0008, y + 0.012]);
  add(cover, lathe(shine, 2, -0.8, 0.13), gleam()); add(cover, lathe(shine, 1, 0.95, 0.05), gleam());
  add(cover, cyl(0.007, 0.011, 0.012, 12), gold, 0, 0.163, 0);
  add(cover, ball(0.0145, 10, 7), gold, 0, 0.178, 0);
  const set = (t = 0, s) => {
    const up = arg(s, 0, 0), n = Math.round(arg(s, 1, 0) * 8);
    cover.position.y = 0.112 + 0.22 * up; cover.rotation.z = -0.3 * up;
    wedges.forEach((w, k) => { w.visible = k >= n; });
  };
  set();
  return { group: g, set };
}

// ---------- 6. small blue turning world, 25 cm (also good at 40 m) ----------
// state = [extra turn 0..1]; it also turns with t; rest [0]. Origin: middle of the underside.
function noise3(x, y, z) {
  const ix = Math.floor(x), iy = Math.floor(y), iz = Math.floor(z), f = v => v * v * (3 - 2 * v);
  const h = (a, b, c) => { let n = Math.imul(a, 374761393) + Math.imul(b, 668265263) + Math.imul(c, 1440662683) + 91; n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
  const u = f(x - ix), v = f(y - iy), w = f(z - iz), m = (a, b, k) => a + (b - a) * k;
  const row = (j, k) => m(h(ix, iy + j, iz + k), h(ix + 1, iy + j, iz + k), u);
  return m(m(row(0, 0), row(1, 0), v), m(row(0, 1), row(1, 1), v), w);
}
const fbm = (p, f, o) => { let s = 0, a = 0.5; for (let i = 0; i < o; i++, f *= 2.1, a *= 0.5) s += a * noise3(p.x * f + 5, p.y * f + 9, p.z * f + 2); return s; };
function small_globe() {
  const g = new THREE.Group(), tilt = new THREE.Group(), spin = new THREE.Group(), air = new THREE.Group(), R = 0.125;
  tilt.position.y = R; tilt.rotation.z = 0.41; g.add(tilt); tilt.add(spin, air);
  // triangles of a sphere, cut cleanly along contour lines of a field
  const faces = detail => {
    const src = new THREE.IcosahedronGeometry(1, detail), p = src.attributes.position, out = [];
    for (let i = 0; i < p.count; i += 3) out.push([0, 1, 2].map(k => V(p.getX(i + k), p.getY(i + k), p.getZ(i + k)).normalize()));
    return out;
  };
  const clip = (poly, field, level) => {
    const lo = [], hi = [];
    poly.forEach((a, i) => {
      const b = poly[(i + 1) % poly.length], x = field(a) - level, y = field(b) - level;
      (x < 0 ? lo : hi).push(a);
      if ((x < 0) !== (y < 0)) { const m = a.clone().lerp(b, x / (x - y)).normalize(); lo.push(m); hi.push(m); }
    });
    return [lo, hi];
  };
  const memo = fn => { const seen = new Map(); return v => { let x = seen.get(v); if (x === undefined) { x = fn(v); seen.set(v, x); } return x; }; };
  const fill = (b, poly, r, col) => { for (let i = 1; i + 1 < poly.length; i++) b.tri(...[poly[0], poly[i], poly[i + 1]].map(v => [v.x * r, v.y * r, v.z * r]), col); };
  const smoothNormals = b => {
    const geo = solid(b), p = geo.attributes.position, n = geo.attributes.normal;
    for (let i = 0; i < p.count; i++) { const v = V(p.getX(i), p.getY(i), p.getZ(i)).normalize(); n.setXYZ(i, v.x, v.y, v.z); }
    return geo;
  };
  const land = memo(v => fbm(v, 1.7, 4)), ice = memo(v => Math.abs(v.y) + 0.14 * (noise3(v.x * 6, v.y * 6, v.z * 6) - 0.5));
  const tris = faces(6), all = tris.flat().map(land).sort((a, b) => a - b), q = k => all[Math.floor(all.length * k)];
  const cuts = [q(0.53), q(0.61), q(0.9)], cols = [0x1f5fae, 0x3a8fd0, 0x5c9150, 0xa89a62].map(h => new THREE.Color(h)), snow = new THREE.Color(0xeef4f8);
  const b = pen();
  for (const t of tris) {
    let rest = t;
    for (let i = 0; i < 4; i++) {
      let part = rest;
      if (i < 3) [part, rest] = clip(rest, land, cuts[i]);
      if (part.length < 3) continue;
      const [warm, cold] = clip(part, ice, 0.9);
      fill(b, warm, R, cols[i]); fill(b, cold, R, snow);
    }
  }
  add(spin, smoothNormals(b), new THREE.MeshLambertMaterial({ vertexColors: true }));
  const cloud = memo(v => fbm(V(v.x, v.y * 2.4, v.z), 1.6, 2)), c = pen();
  for (const t of faces(4)) fill(c, clip(t, cloud, 0.6)[1], R * 1.006, null);
  add(air, smoothNormals(c), soft(0xffffff, { emissive: 0x222a33 }));
  const set = (t = 0, s) => { const a = arg(s, 0, 0) * TAU; spin.rotation.y = a + t * 0.35; air.rotation.y = a + t * 0.45; };
  set();
  return { group: g, set };
}

// ---------- 7. crown of small burning towers, 25 cm, for a head 22 cm wide ----------
// state = [fire 0..1]; flames flicker with t; rest [1]. Worn: modelled round the head of the standing man.
function crown_burning_city() {
  const g = new THREE.Group(), Y = 1.735;
  const bronze = metal(0xb8893a), stone = lam(0x9a8a78), pale = lam(0xb5a58c), roof = lam(0x7c3326), dark = lam(0x2a1a14);
  const lit = soft(0xffa030, { emissive: 0xd05800 });
  const red = soft(0xf4521a, { emissive: 0xa82400, transparent: true, opacity: 0.86, depthWrite: false });
  const gold = soft(0xffd040, { emissive: 0xd08800 }), tongue = flameShape(), flames = [];
  add(g, lathe([[0.108, Y], [0.121, Y], [0.121, Y + 0.032], [0.108, Y + 0.032], [0.108, Y]], 32), bronze);
  add(g, ring(0.1215, 0.0035, 24, 4), bronze, 0, Y + 0.004, 0);
  const flame = (x, y, z, r, h) => {
    const f = new THREE.Group(); f.position.set(x, y, z);
    add(f, tongue, gold).scale.set(r * 0.55, h * 0.62, r * 0.55);
    add(f, tongue, red).scale.set(r, h, r);
    g.add(f); flames.push(f);
  };
  const heights = [0.125, 0.07, 0.108, 0.075, 0.112, 0.09, 0.08, 0.115, 0.065];
  heights.forEach((h, k) => {
    const a = k / 9 * TAU, t = new THREE.Group(), R = 0.123; t.position.set(Math.sin(a) * R, Y + 0.012, Math.cos(a) * R); t.rotation.y = a; g.add(t);
    const wall = k % 2 ? pale : stone;
    if (k % 3 === 1) add(t, box(0.027, h, 0.024), wall, 0, h / 2, 0); else add(t, cyl(0.013, 0.016, h, 7), wall, 0, h / 2, 0);
    add(t, cyl(0.018, 0.015, 0.01, 7), wall, 0, h, 0);
    for (let j = 0; j < 4; j++) { const u = j * PI / 2 + PI / 4; add(t, box(0.008, 0.012, 0.008), wall, Math.sin(u) * 0.013, h + 0.01, Math.cos(u) * 0.013); }
    add(t, box(0.007, 0.012, 0.003), lit, 0, h * 0.72, 0.0145);
    add(t, box(0.006, 0.01, 0.003), dark, 0, h * 0.4, 0.015);
    flame(Math.sin(a) * R, Y + 0.012 + h + 0.004, Math.cos(a) * R, 0.017, k ? 0.05 + 0.25 * h : 0.102);
    // house and wall between this tower and the next
    const m = a + PI / 9, house = new THREE.Group(), hh = 0.026 + 0.012 * (k % 3);
    house.position.set(Math.sin(m) * 0.12, Y + 0.028, Math.cos(m) * 0.12); house.rotation.y = m; g.add(house);
    add(house, box(0.04, hh, 0.018), k % 2 ? stone : pale, 0, hh / 2, 0);
    add(house, cyl(0, 0.019, 0.022, 4).rotateY(PI / 4).scale(1.5, 1, 0.75), roof, 0, hh + 0.01, 0);
    add(house, box(0.007, 0.01, 0.003), lit, 0.007, hh * 0.55, 0.009);
    if (k % 2 === 0) flame(Math.sin(m) * 0.121, Y + 0.028 + hh + 0.012, Math.cos(m) * 0.121, 0.012, 0.045);
  });
  const set = (t = 0, s) => {
    const fire = arg(s, 0, 1);
    flames.forEach((f, k) => {
      const w = 1 + 0.16 * Math.sin(t * 11 + k * 2.4) + 0.1 * Math.sin(t * 23 + k * 5.1), n = 1 - 0.1 * Math.sin(t * 17 + k);
      f.visible = fire > 0.01; f.scale.set(fire * n, fire * w, fire * n);
      f.rotation.set(0.12 * Math.sin(t * 9 + k), 0, 0.14 * Math.sin(t * 7 + k * 1.7));
    });
    lit.emissive.setHex(0xd05800).multiplyScalar(0.15 + 0.85 * fire);
  };
  set();
  return { group: g, set, wear: 'head' };
}

// ---------- 8. apron, knee long ----------
// state = [skirt swing 0..1]; it swings with t; rest [0]. Worn: modelled round the standing man.
function apron() {
  const g = new THREE.Group(), side = THREE.DoubleSide;
  const cloth = lam(0xd8ceb6, { side }), trim = lam(0x8a7458, { side }), pocket = lam(0xcabd9f, { side });
  // [y, half width, front z, how far the edges wrap back]
  const K = [[0.5, 0.26, 0.135, 0.05], [0.75, 0.25, 0.137, 0.065], [0.92, 0.235, 0.142, 0.09], [1.05, 0.2, 0.138, 0.09],
    [1.12, 0.152, 0.14, 0.04], [1.25, 0.135, 0.148, 0.03], [1.38, 0.115, 0.136, 0.022]];
  const P = (u, y, off) => {
    let i = 1; while (i < K.length - 1 && y > K[i][0]) i++;
    const a = K[i - 1], b = K[i], f = (y - a[0]) / (b[0] - a[0]), m = j => a[j] + (b[j] - a[j]) * f;
    const fold = 0.006 * Math.sin(u * 10) * clamp((1.0 - y) / 0.3);
    return [m(1) * u, y, m(2) - m(3) * u * u + fold + off];
  };
  const parts = [];
  const panel = (mat, ys, u0, u1, n, off) => {
    const uv = [];
    for (let j = 0; j + 1 < ys.length; j++) for (let i = 0; i < n; i++) {
      const a = u0 + (u1 - u0) * i / n, b = u0 + (u1 - u0) * (i + 1) / n, c = [a, ys[j]], d = [b, ys[j]], e = [b, ys[j + 1]], f = [a, ys[j + 1]];
      uv.push(c, d, e, c, e, f);
    }
    const geo = solid({ p: uv.flatMap(([u, y]) => P(u, y, off)), c: [] });
    add(g, geo, mat); parts.push([geo, uv, off]);
  };
  panel(cloth, [0.5, 0.58, 0.66, 0.75, 0.83, 0.92, 0.98, 1.05, 1.085, 1.12, 1.185, 1.25, 1.31, 1.38], -1, 1, 14, 0);
  panel(trim, [0.5, 0.532], -1, 1, 14, 0.002);
  panel(trim, [1.032, 1.05, 1.075], -1, 1, 14, 0.003);
  panel(trim, [1.352, 1.38], -1, 1, 14, 0.002);
  panel(pocket, [0.75, 0.83, 0.92], -4 / 7, 4 / 7, 8, 0.0025);
  panel(trim, [0.902, 0.92], -4 / 7, 4 / 7, 8, 0.0045);
  panel(trim, [0.75, 0.83, 0.902], -1 / 70, 1 / 70, 1, 0.0045);
  const strap = [[0.108, 1.372, 0.115], [0.1, 1.455, 0.112], [0.082, 1.525, 0.062], [0.072, 1.548, -0.01], [0.045, 1.548, -0.062], [0, 1.545, -0.078]];
  add(g, tube([...strap, ...strap.slice(0, -1).reverse().map(([x, y, z]) => [-x, y, z])], 0.008, 40, 6), trim);
  const tie = [[0.196, 1.054, 0.046], [0.192, 1.054, -0.05], [0.135, 1.054, -0.125], [0, 1.054, -0.138]];
  add(g, tube([...tie, ...tie.slice(0, -1).reverse().map(([x, y, z]) => [-x, y, z])], 0.01, 40, 5), trim);
  add(g, ball(0.019, 8, 6), trim, 0, 1.054, -0.14);
  for (const s of [-1, 1]) {
    add(g, new THREE.TorusGeometry(0.028, 0.007, 5, 14).scale(1.25, 0.7, 1), trim, s * 0.04, 1.058, -0.143).rotation.z = s * 0.3;
    rod(g, [s * 0.006, 1.05, -0.14], [s * 0.05, 0.93, -0.142], 0.008, trim, 5);
  }
  const set = (t = 0, s) => {
    const sw = arg(s, 0, 0);
    for (const [geo, uv, off] of parts) {
      const p = geo.attributes.position;
      uv.forEach(([u, y], i) => {
        const q = P(u, y, off), k = clamp((1.03 - y) / 0.53);
        p.setXYZ(i, q[0], q[1], q[2] + sw * 0.09 * k * k * (0.55 + 0.45 * Math.sin(t * 4 + u * 1.6)));
      });
      refresh(geo);
    }
  };
  set();
  return { group: g, set, wear: 'chest' };
}

// ---------- 9. football, 22 cm ----------
// state = [turn of the roll 0..1, heading of the roll 0..1 (0 = +z, 0.25 = +x)]; rest [0, 0]. Origin: underside.
function football() {
  const R = 0.11, g = new THREE.Group(), skin = new THREE.Group(); skin.position.y = R; g.add(skin);
  const src = new THREE.IcosahedronGeometry(1, 0).attributes.position, verts = [], faces = [], ids = new Map();
  for (let i = 0; i < src.count; i++) {
    const v = V(src.getX(i), src.getY(i), src.getZ(i)), key = v.toArray().map(x => x.toFixed(3)).join();
    if (!ids.has(key)) { ids.set(key, verts.length); verts.push(v); }
    if (i % 3 === 0) faces.push([]);
    faces[faces.length - 1].push(ids.get(key));
  }
  const cut = (a, b) => verts[a].clone().lerp(verts[b], 1 / 3), b = pen();
  const white = new THREE.Color(0xf1efe8), black = new THREE.Color(0x202227), seam = new THREE.Color(0x77756f), dseam = new THREE.Color(0x101114);
  const panel = (corners, col, line) => {
    const C = corners.reduce((s, v) => s.add(v), V(0, 0, 0)).divideScalar(corners.length), n = corners.length;
    const at = (p, k) => C.clone().lerp(p, k).normalize().multiplyScalar(k === 1 ? R * 0.982 : R).toArray();
    corners.forEach((p, i) => {
      const q = corners[(i + 1) % n], mid = p.clone().lerp(q, 0.5);
      for (const [x, y] of [[p, mid], [mid, q]]) {
        b.quad(at(x, 1), at(y, 1), at(y, 0.9), at(x, 0.9), line);
        b.quad(at(x, 0.9), at(y, 0.9), at(y, 0.55), at(x, 0.55), col);
        b.tri(at(x, 0.55), at(y, 0.55), at(x, 0), col);
      }
    });
  };
  for (const [i, j, k] of faces) panel([cut(i, j), cut(j, i), cut(j, k), cut(k, j), cut(k, i), cut(i, k)], white, seam);
  verts.forEach((v, i) => {
    const near = new Set(); for (const f of faces) if (f.includes(i)) for (const j of f) if (j !== i) near.add(j);
    const e1 = cut(i, [...near][0]).sub(v).projectOnPlane(v.clone().normalize()).normalize(), e2 = v.clone().normalize().cross(e1);
    const around = p => { const d = p.clone().sub(v); return Math.atan2(d.dot(e2), d.dot(e1)); };
    panel([...near].map(j => cut(i, j)).sort((p, q) => around(p) - around(q)), black, dseam);
  });
  add(skin, solid(b), new THREE.MeshLambertMaterial({ vertexColors: true }));
  const set = (t = 0, s) => { const h = arg(s, 1, 0) * TAU; skin.quaternion.setFromAxisAngle(V(Math.cos(h), 0, -Math.sin(h)), arg(s, 0, 0) * TAU); };
  set();
  // a = { to: [x, z], from: [x, z] (default [0, 0]), len: seconds (optional) }
  const roll = a => {
    const from = (a && a.from) || [0, 0], to = (a && a.to) || [0, 2], dx = to[0] - from[0], dz = to[1] - from[1];
    const d = Math.hypot(dx, dz), len = a && a.len > 0 ? a.len : Math.max(0.4, Math.sqrt(2 * d / 1.4)), head = frac(Math.atan2(dx, dz) / TAU);
    return { len, at: t => {
      const u = clamp(t / len), e = u * (2 - u);
      return { p: [from[0] + dx * e, 0, from[1] + dz * e], q: [0, 0, 0, 1], state: [frac(d * e / (TAU * R)), head] };
    } };
  };
  return { group: g, set, DO: { roll } };
}

// ---------- 10. goal, 7.32 x 2.44 m, with net ----------
// state = [net torn 0..1]; rest [0]. Origin: on the floor at the middle of the goal line; the mouth faces +z.
function goal_posts() {
  const g = new THREE.Group(), post = soft(0xf2f2ee), frame = soft(0x8d949a), X = 3.69, TOP = 2.47, MID = -0.9, END = -1.9, F = 0.025;
  for (const s of [-1, 1]) {
    add(g, cyl(0.06, 0.06, TOP + 0.06, 14), post, s * X, (TOP + 0.06) / 2, 0);
    rod(g, [s * X, TOP, 0], [s * X, TOP, MID], F, frame);
    rod(g, [s * X, TOP, MID], [s * X, F, END], F, frame);
    rod(g, [s * X, F, 0], [s * X, F, END], F, frame);
  }
  rod(g, [-X - 0.06, TOP, 0], [X + 0.06, TOP, 0], 0.06, post, 14);
  rod(g, [-X, TOP, MID], [X, TOP, MID], F, frame);
  rod(g, [-X, F, END], [X, F, END], F, frame);
  const segs = [];
  // a sheet of strands: P(u, v) gives a point, nu x nv cells, each strand cut into short pieces
  const sheet = (P, nu, nv, su, sv, torn) => {
    const normal = P(1, 0).sub(P(0, 0)).cross(P(0, 1).sub(P(0, 0))).normalize();
    const strand = (A, B, n) => {
      for (let i = 0; i < n; i++) {
        const a = A.clone().lerp(B, i / n), b = A.clone().lerp(B, (i + 1) / n);
        segs.push({ a, b, w: b.clone().sub(a).cross(normal).normalize().multiplyScalar(0.007), torn });
      }
    };
    for (let i = 0; i <= nu; i++) for (let j = 0; j < sv; j++) strand(P(i / nu, j / sv), P(i / nu, (j + 1) / sv), 1);
    for (let j = 0; j <= nv; j++) for (let i = 0; i < su; i++) strand(P(i / su, j / nv), P((i + 1) / su, j / nv), 1);
  };
  sheet((u, v) => V(-X + 2 * X * u, F + (TOP - F) * v, END + (MID - END) * v), 30, 11, 30, 13, true);
  sheet((u, v) => V(-X + 2 * X * u, TOP, MID * v), 30, 4, 30, 4, false);
  for (const s of [-1, 1]) sheet((u, v) => V(s * X, F + (TOP - F) * v, (END + (MID - END) * v) * u), 7, 11, 7, 11, false);
  const geo = solid({ p: new Array(segs.length * 18).fill(0), c: [] });
  const net = add(g, geo, soft(0xe4e6e8, { side: THREE.DoubleSide, emissive: 0x333333 }));
  const set = (t = 0, s) => {
    const torn = arg(s, 0, 0), p = net.geometry.attributes.position.array;
    const dist = v => {
      const dx = v.x - 0.9, dy = v.y - 1.15, a = Math.atan2(dy, dx);
      return Math.hypot(dx, dy) - 1.05 * torn * (1 + 0.24 * Math.sin(3 * a + 1) + 0.14 * Math.sin(7 * a + 2));
    };
    const blown = v => {
      const q = v.clone(), k = torn * Math.exp(-Math.max(0, dist(v)) / 0.28);
      q.z -= k * (0.5 + 0.05 * Math.sin(t * 5 + v.x * 9 + v.y * 7)); q.y = Math.max(F, q.y - 0.22 * k);
      return q;
    };
    let n = 0;
    for (const e of segs) {
      let a = e.a, b = e.b, w = e.w;
      if (e.torn && torn > 0.01) {
        if (dist(a.clone().lerp(b, 0.5)) < 0) { b = a = V(0.9 - 2, F, END); w = V(0, 0, 0); } else { a = blown(a); b = blown(b); }
      }
      const q = [a.clone().sub(w), b.clone().sub(w), b.clone().add(w), a.clone().add(w)];
      for (const i of [0, 1, 2, 0, 2, 3]) { p[n++] = q[i].x; p[n++] = q[i].y; p[n++] = q[i].z; }
    }
    refresh(net.geometry);
  };
  set();
  return { group: g, set };
}

// ---------- 11. trophy cup, 45 cm, two handles ----------
// state = [] (nothing moves). Origin: middle of the underside.
function cup_trophy() {
  const g = new THREE.Group(), gold = metal(0xe0b040, { metalness: 0.55, roughness: 0.3, emissive: 0x2c1c00 });
  const wood = lam(0x3a2218), plate = metal(0xf0cc70, { emissive: 0x302000 });
  add(g, box(0.17, 0.035, 0.17), wood, 0, 0.0175, 0);
  add(g, box(0.135, 0.06, 0.135), wood, 0, 0.065, 0);
  add(g, box(0.085, 0.032, 0.004), plate, 0, 0.065, 0.0685);
  add(g, lathe([[0, 0.094], [0.06, 0.094], [0.056, 0.108], [0.024, 0.124], [0.014, 0.15], [0.013, 0.172], [0.027, 0.187], [0.013, 0.202], [0.018, 0.218],
    [0.052, 0.232], [0.08, 0.265], [0.092, 0.32], [0.096, 0.384], [0.105, 0.406], [0.096, 0.408], [0.087, 0.388], [0.08, 0.31], [0.055, 0.262], [0, 0.245]], 28), gold);
  add(g, ring(0.096, 0.0042, 28, 5), gold, 0, 0.375, 0);
  add(g, ring(0.0905, 0.003, 28, 4), gold, 0, 0.31, 0);
  add(g, lathe([[0.098, 0.404], [0.094, 0.413], [0.068, 0.424], [0.026, 0.433], [0.012, 0.437], [0, 0.437]], 28), gold);
  add(g, ball(0.012, 12, 8), gold, 0, 0.447, 0);
  for (const s of [-1, 1])
    add(g, tube([[s * 0.094, 0.386, 0], [s * 0.132, 0.4, 0], [s * 0.16, 0.37, 0], [s * 0.15, 0.315, 0], [s * 0.112, 0.276, 0], [s * 0.07, 0.258, 0]], 0.0085, 20, 7), gold);
  return { group: g, set: () => {} };
}

// ---------- 12. steel beam, 6 m, H section, carried on a shoulder ----------
// state = [how much the long ends sag and bounce 0..1]; rest [0]. Held: origin under the middle, length along +z.
function steel_beam_column() {
  const g = new THREE.Group(), steel = metal(0x6d7a88, { flatShading: true, metalness: 0.35, roughness: 0.55 }), head = metal(0x3c434c, { flatShading: true });
  const rust = lam(0x86513a), parts = [];
  const piece = (geo, mat, x, y, z) => { geo.translate(x, y, z); add(g, geo, mat); parts.push([geo, geo.attributes.position.array.slice()]); };
  for (const y of [0.009, 0.191]) piece(box(0.16, 0.018, 6, 30), steel, 0, y, 0);
  piece(box(0.014, 0.166, 6, 30), steel, 0, 0.1, 0);
  for (const s of [-1, 1]) {
    for (const z of [2.65, 1.4]) piece(box(0.15, 0.166, 0.012), rust, 0, 0.1, s * z);
    for (const x of [-1, 1]) {
      piece(box(0.006, 0.12, 0.28), rust, x * 0.009, 0.1, s * 2.84);
      for (const z of [2.75, 2.84, 2.93]) for (const y of [0.068, 0.132]) piece(cyl(0.012, 0.012, 0.01, 6).rotateZ(PI / 2), head, x * 0.016, y, s * z);
    }
  }
  const set = (t = 0, s) => {
    const sag = arg(s, 0, 0) * 0.14 * (1 + 0.25 * Math.sin(t * 5));
    for (const [geo, rest] of parts) {
      const p = geo.attributes.position;
      for (let i = 0; i < p.count; i++) p.setY(i, rest[i * 3 + 1] - sag * (rest[i * 3 + 2] / 3) ** 2);
      refresh(geo);
    }
  };
  set();
  return { group: g, set, held: 1 };
}

export const THINGS = {
  hourglass, scythe, frying_pan_egg, plate_sandwich, cake_stand_glass, small_globe,
  crown_burning_city, apron, football, goal_posts, cup_trophy, steel_beam_column
};

