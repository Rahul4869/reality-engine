// PEOPLE_CROWD: people for the background, cheap. Same heads, ink line and two tones as the actors (people.js), true human proportions.
// All the people of one crowd are ONE mesh with the colour on the vertices, ONE ink hull and ONE shadow pass: three draw calls for 30 people.
// Each person is a set of rigid parts on 22 bones, moved on the processor every frame (the same t gives the same picture; no Math.random, no clock).
// crowd({place: K, n, seed, where, deed, from, to, ...}) -> {root, at(t), people, ...}. scene=people_crowd draws the stills of DUET/job86_stills.
import * as THREE from 'three';
import { inkMat, tone, U } from './ink.js';
import { vcMat, dark } from './stock.js';
import { passersHidden, personBox, pointBox, crowdShare, crowdDepth, CROWD_CAST_FACTOR, CROWD_NO_CAST_TALLEST, CROWD_ABSOLUTE_TALLEST } from './shot.js';
const PI = Math.PI, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), C = h => new THREE.Color(h);
export const clamp = (x, a = 0, b = 1) => Math.min(Math.max(x, a), b), ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };

// ---- numbers from a seed -------------------------------------------------------------------------------------------------------------------
export function rng(seed) { let a = (Math.floor(seed * 7919) ^ 0x9e3779b9) >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const hash = (...n) => { let h = 2166136261; for (const x of n) { h ^= Math.floor(x * 1000003) | 0; h = Math.imul(h, 16777619) >>> 0; h ^= h >>> 13; } return (h >>> 0) / 4294967296; };
// blinks: one every 0.5 to 2.3 s, its own rhythm for each seed; 0 open .. 1 shut, 0.12 s a blink
export function blinkAt(t, seed) { let s = hash(seed, 1) * 1.8; for (let k = 0; s < t + 0.2 && k < 4000; k++) { const d = t - s; if (d >= 0 && d < 0.12) return 1 - Math.abs(d / 0.06 - 1); s += 0.5 + 1.8 * hash(seed, k + 2); } return 0; }
export function blinkTimes(seed, T) { const out = []; let s = hash(seed, 1) * 1.8; for (let k = 0; s < T; k++) { out.push(s); s += 0.5 + 1.8 * hash(seed, k + 2); } return out; }

// ---- a rig: rigid parts on bones, all joined into one mesh ---------------------------------------------------------------------------------
const tmpV = V(), tmpN = V(), tmpM3 = new THREE.Matrix3();
export class Rig { // NB bones; add(geo, bone, colour, shade, {m: local matrix, hull: in the ink hull})
  constructor(NB) { this.NB = NB; this.P = []; this.N = []; this.O = []; this.C = []; this.S = []; this.B = []; this.I = []; this.H = []; this.SP = []; this.SB = []; this.SI = []; }
  add(geo, bone, col, sh, o = {}) {
    const g = geo.index ? geo : geo.clone(); if (!g.index) { const n = g.getAttribute('position').count; g.setIndex(Array.from({ length: n }, (_, i) => i)); }
    if (o.m) g.applyMatrix4(o.m); if (!g.getAttribute('normal')) g.computeVertexNormals();
    const p = g.getAttribute('position'), nn = g.getAttribute('normal'), base = this.P.length / 3, c1 = C(col), c2 = typeof sh === 'object' ? sh : C(sh || dark(col));
    const key = i => Math.round(p.getX(i) * 2e3) + ',' + Math.round(p.getY(i) * 2e3) + ',' + Math.round(p.getZ(i) * 2e3), sm = new Map();
    for (let i = 0; i < p.count; i++) { const k = key(i), a = sm.get(k) || [0, 0, 0]; a[0] += nn.getX(i); a[1] += nn.getY(i); a[2] += nn.getZ(i); sm.set(k, a); }
    for (let i = 0; i < p.count; i++) { let y = p.getY(i); if (o.floor !== undefined) y = Math.max(y, o.floor); this.P.push(p.getX(i), y, p.getZ(i)); this.N.push(nn.getX(i), nn.getY(i), nn.getZ(i)); const a = sm.get(key(i)), l = Math.hypot(...a) || 1; this.O.push(a[0] / l, a[1] / l, a[2] / l); this.C.push(c1.r, c1.g, c1.b); this.S.push(c2.r, c2.g, c2.b); this.B.push(bone); }
    const ix = g.index.array; for (let i = 0; i < ix.length; i++) { this.I.push(ix[i] + base); if (o.hull !== false) this.H.push(ix[i] + base); }
    return this;
  }
  shadow(w, h, d, bone, x, y, z) { // a box of the shadow pass only
    const g = new THREE.BoxGeometry(w, h, d).toNonIndexed(), p = g.getAttribute('position'), base = this.SP.length / 3; for (let i = 0; i < p.count; i++) { this.SP.push(p.getX(i) + x, p.getY(i) + y, p.getZ(i) + z); this.SB.push(bone); this.SI.push(base + i); } return this; }
  get tris() { return this.I.length / 3; }
}
// many rigs in one mesh; pose(k, mats) sets body k's bones (Float32Array NB*16, null = hidden), commit() moves the vertices
export class Skin {
  constructor(rigs, o = {}) {
    this.rigs = rigs; const cat = (f, T) => { const n = rigs.reduce((s, r) => s + r[f].length, 0), a = new T(n); let k = 0; for (const r of rigs) { a.set(r[f], k); k += r[f].length; } return a; };
    this.vb = []; this.sb = []; let v = 0, s = 0; for (const r of rigs) { this.vb.push(v); this.sb.push(s); v += r.P.length / 3; s += r.SP.length / 3; } this.vb.push(v); this.sb.push(s);
    this.bindP = cat('P', Float32Array); this.bindN = cat('N', Float32Array); this.bindO = cat('O', Float32Array); this.bone = cat('B', Uint8Array); this.sbindP = cat('SP', Float32Array); this.sbone = cat('SB', Uint8Array);
    const off = (f, base) => { const out = []; rigs.forEach((r, k) => { for (const i of r[f]) out.push(i + base[k]); }); return out; };
    const g = this.geo = new THREE.BufferGeometry(); this.pos = new THREE.BufferAttribute(new Float32Array(this.bindP.length), 3); this.nor = new THREE.BufferAttribute(new Float32Array(this.bindN.length), 3); this.onor = new THREE.BufferAttribute(new Float32Array(this.bindO.length), 3);
    g.setAttribute('position', this.pos); g.setAttribute('normal', this.nor); g.setAttribute('onormal', this.onor); g.setAttribute('aCol', new THREE.BufferAttribute(cat('C', Float32Array), 3)); g.setAttribute('aSh', new THREE.BufferAttribute(cat('S', Float32Array), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(v * 2), 2));
    g.setIndex(off('I', this.vb)); const h = this.hgeo = new THREE.BufferGeometry(); h.setAttribute('position', this.pos); h.setAttribute('normal', this.nor); h.setAttribute('onormal', this.onor); h.setIndex(off('H', this.vb));
    const sg = this.sgeo = new THREE.BufferGeometry(); this.spos = new THREE.BufferAttribute(new Float32Array(this.sbindP.length), 3); sg.setAttribute('position', this.spos); sg.setIndex(off('SI', this.sb)); sg.setDrawRange(0, 0);
    const root = this.root = new THREE.Group(); root.name = o.name || 'crowd';
    const m = this.mesh = new THREE.Mesh(g, vcMat({ fig: 1, keep: 0 })); m.castShadow = false; m.receiveShadow = true; m.frustumCulled = false;   // passers-by step back with the room when the subject leads
    const hl = this.hull = new THREE.Mesh(h, inkMat({ px: o.line ?? 0.7, fig: 1 })); hl.frustumCulled = false;
    const sm = this.shad = new THREE.Mesh(sg, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); sm.castShadow = true; sm.frustumCulled = false; sm.userData.nosolid = true; m.userData.nosolid = hl.userData.nosolid = true;
    sm.onBeforeShadow = () => sg.setDrawRange(0, Infinity); sm.onAfterShadow = () => sg.setDrawRange(0, 0);      // drawn in the shadow pass only: the main pass skips a range of nothing
    root.add(m, hl, sm); this.mats = rigs.map(r => new Float32Array(r.NB * 16));
  }
  commit() {
    const P = this.pos.array, N = this.nor.array, O = this.onor.array, bp = this.bindP, bn = this.bindN, bo = this.bindO, SP = this.spos.array, sp = this.sbindP;
    for (let k = 0; k < this.rigs.length; k++) { const M = this.mats[k];
      for (let i = this.vb[k]; i < this.vb[k + 1]; i++) { const e = this.bone[i] * 16, j = i * 3, x = bp[j], y = bp[j + 1], z = bp[j + 2];
        P[j] = M[e] * x + M[e + 4] * y + M[e + 8] * z + M[e + 12]; P[j + 1] = M[e + 1] * x + M[e + 5] * y + M[e + 9] * z + M[e + 13]; P[j + 2] = M[e + 2] * x + M[e + 6] * y + M[e + 10] * z + M[e + 14];
        for (const [A, B] of [[bn, N], [bo, O]]) { const a = A[j], b = A[j + 1], c = A[j + 2]; let u = M[e] * a + M[e + 4] * b + M[e + 8] * c, v = M[e + 1] * a + M[e + 5] * b + M[e + 9] * c, w = M[e + 2] * a + M[e + 6] * b + M[e + 10] * c; const l = Math.hypot(u, v, w) || 1; B[j] = u / l; B[j + 1] = v / l; B[j + 2] = w / l; } }
      for (let i = this.sb[k]; i < this.sb[k + 1]; i++) { const e = this.sbone[i] * 16, j = i * 3, x = sp[j], y = sp[j + 1], z = sp[j + 2]; SP[j] = M[e] * x + M[e + 4] * y + M[e + 8] * z + M[e + 12]; SP[j + 1] = M[e + 1] * x + M[e + 5] * y + M[e + 9] * z + M[e + 13]; SP[j + 2] = M[e + 2] * x + M[e + 6] * y + M[e + 10] * z + M[e + 14]; } }
    this.pos.needsUpdate = this.nor.needsUpdate = this.onor.needsUpdate = this.spos.needsUpdate = true;
  }
  world(k, i) { const P = this.pos.array, j = (this.vb[k] + i) * 3; return V(P[j], P[j + 1], P[j + 2]); }
  get tris() { return { fill: this.geo.index.count / 3, hull: this.hgeo.index.count / 3, shadow: this.sgeo.index.count / 3 }; }
}
// a bone matrix from a point and three axes; a limb hanging from A towards B (its parts are built along -y), fwd = where its front faces
const MZ = new Float32Array(16);
export function frame(out, o, x, y, z, s = 1) { out.set([x.x * s, x.y * s, x.z * s, 0, y.x * s, y.y * s, y.z * s, 0, z.x * s, z.y * s, z.z * s, 0, o.x, o.y, o.z, 1]); return out; }
export function limb(out, A, B, fwd, sy = 1) { const y = A.clone().sub(B); const L = y.length() || 1; y.divideScalar(L); let z = fwd.clone().addScaledVector(y, -fwd.dot(y)); if (z.lengthSq() < 1e-6) z = V(0, 0, 1).addScaledVector(y, -y.z); z.normalize(); const x = V().crossVectors(y, z); out.set([x.x, x.y, x.z, 0, y.x * sy, y.y * sy, y.z * sy, 0, z.x, z.y, z.z, 0, A.x, A.y, A.z, 1]); return L; }
export function fromQ(out, p, q, sx = 1, sy = 1, sz = 1) { const m = new THREE.Matrix4().compose(p, q, V(sx, sy, sz)); out.set(m.elements); return out; }
export const hide = out => out.set(MZ);
// two bones from A to T, the middle joint bent towards pole
export function ik(A, T, l1, l2, pole) { const d = T.clone().sub(A), L0 = d.length() || 1e-6, L = clamp(L0, Math.abs(l1 - l2) + 1e-3, (l1 + l2) * 0.9995); d.divideScalar(L0); const ca = clamp((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), sa = Math.sqrt(1 - ca * ca); let p = pole.clone().addScaledVector(d, -pole.dot(d)); if (p.lengthSq() < 1e-8) p = V(0, 0, 1).addScaledVector(d, -d.z); p.normalize(); return { mid: A.clone().addScaledVector(d, l1 * ca).addScaledVector(p, l1 * sa), end: A.clone().addScaledVector(d, L), short: L0 - L }; }
// shapes, built along -y from 0 (a limb) or round a centre
// a turned shape from a profile [[radius, y], ...] going up; an end of radius 0 is a tip, closed by a fan (no thin triangles at the poles)
export function lathe(prof, s = 6) { const pos = [], idx = [], rows = [];
  prof.forEach(([r, y]) => { if (r < 1e-3) { rows.push([pos.length / 3]); pos.push(0, y, 0); } else { const row = []; for (let j = 0; j < s; j++) { const a = j / s * 2 * PI; row.push(pos.length / 3); pos.push(Math.sin(a) * r, y, Math.cos(a) * r); } rows.push(row); } });
  for (let i = 0; i < rows.length - 1; i++) { const A = rows[i], Bq = rows[i + 1]; for (let j = 0; j < s; j++) { const a0 = A[j % A.length], a1 = A[(j + 1) % A.length], b0 = Bq[j % Bq.length], b1 = Bq[(j + 1) % Bq.length]; if (A.length > 1) idx.push(a0, a1, b1); if (Bq.length > 1) idx.push(a0, b1, b0); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g; }
// a limb with round ends: tip, ring, the body of the limb, ring, tip (fans at the tips: no thin triangles wasted at the poles)
export function rod(r0, r1, len, s = 6, e0 = 0.6, e1 = 0.6) {
  const rings = [[r1 * 0.72, -len - r1 * e1 * 0.62], [r1, -len], [r0, 0], [r0 * 0.72, r0 * e0 * 0.62]], pos = [0, -len - r1 * e1, 0], idx = [];
  for (const [r, y] of rings) for (let j = 0; j < s; j++) { const a = j / s * 2 * PI; pos.push(Math.sin(a) * r, y, Math.cos(a) * r); }
  pos.push(0, r0 * e0, 0); const top = pos.length / 3 - 1, at = (i, j) => 1 + i * s + (j % s);
  for (let j = 0; j < s; j++) { idx.push(0, at(0, j + 1), at(0, j)); idx.push(top, at(3, j), at(3, j + 1)); for (let i = 0; i < 3; i++) idx.push(at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i, j), at(i + 1, j + 1), at(i + 1, j)); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g; }
export const ell = (rx, ry, rz, w = 8, h = 6, t0 = 0, tl = PI, p0 = 0, pl = 2 * PI) => { const g = new THREE.SphereGeometry(1, w, h, p0, pl, t0, tl); g.scale(rx, ry, rz); return g; };
export const disc = (rx, ry, n = 8) => { const g = new THREE.CircleGeometry(1, n); g.scale(rx, ry, 1); return g; };
export const M4 = (x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, s = [1, 1, 1]) => new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')), V(...s));

// ---- who: fourteen people out of parts -----------------------------------------------------------------------------------------------------
const SKIN = { warm: '#ea965b', pale: '#f3b98f', rose: '#eda184', brown: '#a8663e', deep: '#7b4a33' };
// clothes one step quieter than the actors' (their green jacket and mustard coat are theirs alone: no green, no mustard here), clear and warm, never grey (27 Dec 2026)
export const TOPS = [['#d98a68', '#b85f45'], ['#6fa8c8', '#4f7f9c'], ['#4f9a94', '#38736e'], ['#b0503e', '#843a2e'], ['#d9905f', '#b06f42'], ['#e8d9b8', '#bfae8a'], ['#5a7aa8', '#425e84'], ['#d98a7e', '#b0665c'], ['#46587a', '#333f5c'], ['#a85f3a', '#7e4630'], ['#e0a0a8', '#b57d88'], ['#7d9bbd', '#5e7c9c'], ['#e0a07f', '#bd8266'], ['#c06a4e', '#97523c']];
export const TOPS_PLUM = [['#9a6a94', '#714a6a'], ['#7a557f', '#5a3f62']];      // plum: night or indoors only (by day nothing purple)
export const LEGS = [['#4f6d96', '#3a587c'], ['#3c587c', '#2b4462'], ['#b08a5e', '#8a6a48'], ['#d9c8a4', '#b3a37f'], ['#8a5f44', '#684630'], ['#497a76', '#38605c'], ['#3d4c68', '#2c3850'], ['#6b5040', '#4f3a30']];
export const HAIR = [['#2e211a', '#1a120e'], ['#4a2e20', '#321e16'], ['#6b4630', '#4a2e20'], ['#96683c', '#6f4c2c'], ['#c98a4e', '#9a683c'], ['#b9bcc6', '#8a8e9c'], ['#d9d9de', '#a8a8b2']];
export const SHOE = [['#4a3428', '#33241c'], ['#7a4c30', '#5a3822'], ['#a04a38', '#7a382a'], ['#e0d3b5', '#baa98a'], ['#54707e', '#3e5562'], ['#3a4a68', '#2a3850'], ['#8a5a3c', '#68422c']];
export const PATTERNS = ['stripes', 'scarf', 'hat', 'bag', 'apron'];      // one on every third person (crowd()): reads at a glance
const PAT_COLS = [['#e07856', '#b85a40'], ['#7fb2d9', '#5989ad'], ['#4fafa4', '#388078'], ['#c85a44', '#98422f'], ['#e8d9b8', '#bfae8a']];
// age: 0 young .. 1 old; build: k height, w girth; hair: crop long bun bob bald afro tail cap; top: jacket coat sweater suit tee dress hood
export const KINDS = [
  { name: 'young man', sex: 'm', age: 0.2, k: 1.03, w: 0.95, hair: ['crop', 'crop'], top: 'jacket', skins: ['pale', 'warm', 'brown'] },
  { name: 'woman in a coat', sex: 'f', age: 0.3, k: 0.96, w: 0.9, hair: ['long', 'bob'], top: 'coat', skins: ['rose', 'pale', 'deep'] },
  { name: 'heavy man', sex: 'm', age: 0.55, k: 1.0, w: 1.32, hair: ['bald', 'crop'], top: 'jacket', skins: ['rose', 'warm', 'brown'] },
  { name: 'woman with a child on the arm', sex: 'f', age: 0.35, k: 0.97, w: 1.0, hair: ['tail', 'bun'], top: 'sweater', child: 1, skins: ['warm', 'brown', 'pale'] },
  { name: 'old lady with a stick', sex: 'f', age: 1, k: 0.9, w: 1.0, hair: ['bun', 'bun'], top: 'coat', stick: 1, stoop: 0.22, skins: ['pale', 'rose', 'warm'], hairCol: [5, 6] },
  { name: 'man in a suit', sex: 'm', age: 0.45, k: 1.04, w: 1.02, hair: ['crop', 'crop'], top: 'suit', skins: ['pale', 'deep', 'warm'], fixTop: [8, 6, 1] },
  { name: 'young man with headphones', sex: 'm', age: 0.15, k: 1.0, w: 0.92, hair: ['afro', 'crop'], top: 'hood', phones: 1, skins: ['deep', 'brown', 'pale'] },
  { name: 'tall thin man', sex: 'm', age: 0.4, k: 1.09, w: 0.84, hair: ['crop', 'cap'], top: 'coat', beard: 1, skins: ['pale', 'warm', 'rose'] },
  { name: 'woman with a bob', sex: 'f', age: 0.4, k: 0.95, w: 0.95, hair: ['bob', 'bob'], top: 'jacket', skins: ['warm', 'deep', 'pale'] },
  { name: 'old man in a cap', sex: 'm', age: 0.9, k: 0.97, w: 1.08, hair: ['cap', 'bald'], top: 'sweater', skins: ['rose', 'pale', 'brown'], hairCol: [5, 6] },
  { name: 'woman in a dress', sex: 'f', age: 0.25, k: 0.98, w: 0.9, hair: ['tail', 'long'], top: 'dress', skins: ['brown', 'pale', 'rose'] },
  { name: 'young woman', sex: 'f', age: 0.15, k: 0.94, w: 0.88, hair: ['afro', 'bun'], top: 'tee', skins: ['deep', 'brown', 'warm'] },
  { name: 'stout woman', sex: 'f', age: 0.6, k: 0.93, w: 1.28, hair: ['bun', 'bob'], top: 'coat', skins: ['warm', 'pale', 'deep'] },
  { name: 'bearded man', sex: 'm', age: 0.35, k: 1.01, w: 1.08, hair: ['long', 'crop'], top: 'tee', beard: 1, skins: ['warm', 'brown', 'pale'] },
];
// the look of one person: kind and seed; the same pair gives the same person
export function lookOf(kind, seed, o = {}) {
  const K = KINDS[kind % KINDS.length], r = rng(seed * 13 + kind * 101 + 7), pick = a => a[Math.floor(r() * a.length) % a.length], pool = o.plum ? TOPS.concat(TOPS_PLUM) : TOPS;
  const skin = pick(K.skins), hairI = K.hairCol ? pick(K.hairCol) : K.age > 0.7 ? 5 : (skin === 'brown' || skin === 'deep' ? pick([0, 0, 1]) : Math.floor(r() * 5)), top = K.fixTop ? pool[pick(K.fixTop)] : pool[Math.floor(r() * pool.length)];
  const kScale = 0.97 + 0.06 * r(), hairKind = pick(K.hair), legs = pick(LEGS), shoe = pick(SHOE);      // the same draws in the same order as before: the same seed gives the same people
  return { kind, seed, name: K.name, sex: K.sex, age: K.age, k: K.k * kScale, w: K.w, skin: SKIN[skin], skinName: skin, hair: HAIR[hairI], hairI, hairKind, top: K.top, col: top, topI: pool.indexOf(top), legs, legsI: LEGS.indexOf(legs), shoe, shoeI: SHOE.indexOf(shoe), child: !!K.child, stick: !!K.stick, phones: !!K.phones, beard: !!K.beard, stoop: K.stoop || 0, bag: r() < 0.25 && !K.child && !K.stick, pattern: null, patCol: null, carryBox: false };
}
export const sign = L => [L.kind, L.skinName, L.hairI, L.hairKind, L.topI].join('|');

// ---- the body: 20 bones ----------------------------------------------------------------------------------------------------------------------
export const B = { pelvis: 0, chest: 1, head: 2, eyes: 3, mouth: 4, uaL: 5, faL: 6, haL: 7, uaR: 8, faR: 9, haR: 10, thL: 11, shL: 12, ftL: 13, thR: 14, shR: 15, ftR: 16, phone: 17, child: 18, stick: 19, bag: 20, brow: 21 };
// dims of a person 1.72 m tall (k = 1): legs, arms, where the joints sit
export const dimsOf = L => { const k = L.k, w = L.w; return { k, w, ank: 0.075 * k, shin: 0.40 * k, thigh: 0.41 * k, hipW: 0.085 * k * Math.sqrt(w), waist: 0.10 * k, shY: 0.385 * k, neck: 0.43 * k, shW: 0.165 * k * (0.85 + 0.15 * w), up: 0.285 * k, fore: 0.25 * k, eye: 0.175 * k }; };
const HEAD = { rx: 0.094, ry: 0.127, rz: 0.106 };
// ---- hair seen from behind must read as hair, never as a cap: each kind cuts its shell along a hairline (in units of PI from the crown: fr at the brow,
// ear over the ear, nape at the back), its lower edge broken into locks (jag, alternate columns) and its outline uneven (lock, n bumps round the head)
export const EAR = { mid: -0.006, top: 0.024, low: -0.036 };      // the ear, metres from the eye line (k = 1)
export const HAIRS = { crop: { fr: 0.3, ear: 0.41, nape: 0.7, grow: 1.05, jag: 0.025, lock: 0.02, n: 9 }, long: { fr: 0.33, ear: 0.42, nape: 0.84, grow: 1.09, jag: 0.05, lock: 0.035, n: 7 },
  bob: { fr: 0.31, ear: 0.43, nape: 0.77, grow: 1.1, jag: 0.06, lock: 0.04, n: 8 }, tail: { fr: 0.27, ear: 0.4, nape: 0.72, grow: 1.05, jag: 0.02, lock: 0.015, n: 10 }, bun: { fr: 0.27, ear: 0.4, nape: 0.73, grow: 1.05, jag: 0.03, lock: 0.02, n: 6 } };
export function hairRule(H = HAIRS, hb = HEAD) { // the reasons a hair table would read as a cap from behind (empty = good); checked when this file loads
  const bad = [], y = (t, g) => Math.cos(t * PI) * hb.ry * g; for (const [n, h] of Object.entries(H)) {
    if (y(h.nape, h.grow) > EAR.low - 0.01) bad.push(`${n}: the hairline at the neck is not lower than the ears`); if (y(h.ear, h.grow) < EAR.top + 0.005) bad.push(`${n}: the hair covers the ears`);
    if (h.jag < 0.015 && h.lock < 0.015) bad.push(`${n}: a smooth edge and outline, a cap`); }
  if (new Set(Object.values(H).map(h => [h.nape, h.jag, h.n].join())).size + 2 < 5) bad.push('fewer than five different backs of heads'); return bad; }   // + afro and bald
{ const bad = hairRule(); if (bad.length) throw new Error('hair from behind: ' + bad.join('; ')); }
export function hairShell(h, k) { const g = new THREE.SphereGeometry(1, 10, 6), P = g.getAttribute('position'), cols = 10;
  for (let i = 0; i < P.count; i++) { const x = P.getX(i), yy = P.getY(i), z = P.getZ(i), rho = Math.hypot(x, z); if (rho < 1e-4) { P.setXYZ(i, 0, HEAD.ry * k * h.grow, 0); continue; }
    const a = Math.atan2(z, x), back = -z / rho, col = ((Math.round((a + PI) / (2 * PI) * cols) % cols) + cols) % cols, earM = Math.max(0, 1 - Math.abs(back) / 0.45);
    let tm = h.fr + (h.nape - h.fr) * ((back + 1) / 2) ** 1.3; tm = tm * (1 - earM) + Math.min(tm, h.ear) * earM; tm += h.jag * (col % 2 ? 1 : -1) * Math.max(back, 0);
    const th = Math.min(Math.acos(Math.max(-1, Math.min(1, yy))), tm * PI), r = 1 + h.lock * Math.cos(a * h.n) * (th > 0.3 * PI ? 1 : 0.4);
    P.setXYZ(i, Math.sin(th) * x / rho * r * HEAD.rx * k * h.grow, Math.cos(th) * HEAD.ry * k * h.grow, Math.sin(th) * z / rho * r * HEAD.rz * k * h.grow); }
  g.computeVertexNormals(); return g; }
const bumpy = g => { const P = g.getAttribute('position'); for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i), f = 1 + 0.07 * Math.cos(5 * Math.atan2(z, x)) * Math.sin(3 * Math.acos(Math.max(-1, Math.min(1, y / 0.1)))); P.setXYZ(i, x * f, y, z * f); } g.computeVertexNormals(); return g; };   // the afro's outline in curls
export function buildPerson(L) {
  const R = new Rig(22), D = dimsOf(L), k = L.k, w = L.w, skin = L.skin, skSh = tone(skin, 'main'), [col, colSh] = L.col, [lg, lgSh] = L.legs, [hc, hcSh] = L.hair, [sc, scSh] = L.shoe, hb = HEAD, pat = (L.pattern || L.carryBox) ? (L.patCol || PAT_COLS[0]) : null;
  const long = L.top === 'coat' || L.top === 'dress', sleeve = L.top === 'tee' ? skin : col, sleeveSh = L.top === 'tee' ? skSh : colSh;
  // pelvis: trousers (or the coat's lower half); chest: the top
  R.add(lathe([[0, -0.10 * k], [0.10 * w * k, -0.085 * k], [0.145 * w * k, -0.01 * k], [0.142 * w * k, 0.09 * k], [0, 0.11 * k]], 8).scale(1, 1, 0.72), B.pelvis, long ? col : lg, long ? colSh : lgSh);
  if (long) R.add(lathe([[0.0, (L.top === 'dress' ? -0.53 : -0.61) * k], [(L.top === 'dress' ? 0.21 : 0.2) * w * k, (L.top === 'dress' ? -0.52 : -0.6) * k], [0.185 * w * k, -0.22 * k], [0.15 * w * k, 0.0], [0, 0.02 * k]], 9).scale(1, 1, 0.78), B.pelvis, col, colSh);
  const tw = 0.15 * w * k, belly = (w > 1.15 ? 1.12 : 1) * tw;
  R.add(lathe([[0, -0.09 * k], [tw * 0.96, -0.07 * k], [belly, 0.10 * k], [tw * 1.06, 0.25 * k], [tw * 1.12, 0.34 * k], [tw * 0.86, 0.405 * k], [0.05 * k, 0.44 * k], [0, 0.445 * k]], 8).scale(1, 1, 0.66 * (w > 1.15 ? 1.1 : 1)), B.chest, col, colSh);
  if (L.top === 'suit') { R.add(disc(0.042 * k, 0.12 * k, 3), B.chest, '#f2ebdc', '#cfc3ae', { m: M4(0, 0.35 * k, tw * 0.69 + 0.004, 0, 0, PI, [1, 1, 1]), hull: false }); R.add(new THREE.BoxGeometry(0.022 * k, 0.17 * k, 0.006), B.chest, '#6a2a34', '#4a1c24', { m: M4(0, 0.31 * k, tw * 0.7 + 0.008, -0.08), hull: false }); }
  if (L.top === 'hood') R.add(ell(0.11 * k, 0.05 * k, 0.07 * k, 8, 4), B.chest, col, colSh, { m: M4(0, 0.43 * k, -0.045 * k, 0.3) });
  if (pat && L.pattern === 'stripes') for (const [ry, rr] of [[0.17, 0.162], [0.28, 0.172]]) R.add(lathe([[rr * w * k, -0.02 * k], [rr * w * k, 0.02 * k]], 6).scale(1, 1, 0.66 * (w > 1.15 ? 1.1 : 1)), B.chest, pat[0], pat[1], { m: M4(0, ry * k, 0), hull: false });      // flush bands on the chest: no ink hull of their own
  if (pat && L.pattern === 'scarf') { R.add(lathe([[0.112 * k, -0.034 * k], [0.112 * k, 0.034 * k]], 6).scale(1, 1, 0.78), B.chest, pat[0], pat[1], { m: M4(0, 0.405 * k, 0.005 * k, 0.3), hull: false }); R.add(new THREE.PlaneGeometry(0.07 * k, 0.17 * k), B.chest, pat[0], pat[1], { m: M4(0.05 * k, 0.26 * k, tw * 0.72, 0.12), hull: false }); }
  if (pat && L.pattern === 'apron') R.add(new THREE.PlaneGeometry(0.19 * k * Math.sqrt(w), 0.36 * k), B.chest, pat[0], pat[1], { m: M4(0, 0.13 * k, tw * 0.7 + 0.004, -0.05), hull: false });
  // head: neck, skull with a jaw, nose, eyes, brows, mouth; then the hair
  R.add(new THREE.CylinderGeometry(0.042 * k, 0.045 * k, 0.1 * k, 6, 1, true), B.head, skin, skSh, { m: M4(0, 0.03 * k, 0) });
  const skull = ell(hb.rx * k, hb.ry * k, hb.rz * k, 8, 6), sp = skull.getAttribute('position'); for (let i = 0; i < sp.count; i++) { const y = sp.getY(i) / (hb.ry * k); if (y < 0) { const f = 1 - 0.22 * (-y) ** 1.4; sp.setX(i, sp.getX(i) * f); sp.setZ(i, sp.getZ(i) * (1 - 0.08 * (-y))); } } skull.computeVertexNormals();
  const hc0 = V(0, D.eye, 0.008 * k), fz = (x, y) => hc0.z + hb.rz * k * Math.sqrt(Math.max(1 - (x / (hb.rx * k)) ** 2 - (y / (hb.ry * k)) ** 2, 0.02));
  R.add(skull, B.head, skin, skSh, { m: M4(hc0.x, hc0.y, hc0.z) });
  R.add(ell(0.012 * k, 0.019 * k, 0.014 * k, 4, 3), B.head, skin, skSh, { m: M4(0, hc0.y - 0.012 * k, fz(0, -0.012 * k) - 0.002), hull: false });
  for (const s of [-1, 1]) { const ex = s * 0.033 * k, ey = hc0.y + 0.006 * k, ez = fz(ex, 0.006 * k) + 0.0015; // eyes on bone 'eyes' (they blink), brows on the head
    R.add(disc(0.0155 * k, 0.0125 * k, 8), B.eyes, '#fff4dd', '#e8d8bf', { m: M4(ex, ey, ez, 0, s * 0.32, 0), hull: false }); R.add(disc(0.0085 * k, 0.0095 * k, 6), B.eyes, '#170f1c', '#170f1c', { m: M4(ex + s * 0.001, ey - 0.001, ez + 0.0012, 0, s * 0.32, 0), hull: false });
    R.add(disc(0.016 * k, 0.0032 * k, 4), B.brow, hcSh, hcSh, { m: M4(ex, ey + 0.026 * k, fz(ex, 0.03 * k) + 0.002, 0, s * 0.3, -s * (0.08 + 0.1 * L.age)), hull: false }); }
  R.add(disc(0.017 * k, 0.0045 * k, 6), B.mouth, '#4a1420', '#4a1420', { m: M4(0, hc0.y - 0.052 * k, fz(0, -0.052 * k) + 0.001, -0.25), hull: false });
  if (L.beard) R.add(ell(hb.rx * 1.04 * k, hb.ry * 1.02 * k, hb.rz * 1.05 * k, 8, 3, PI * 0.68, PI * 0.32, 0, PI), B.head, hc, hcSh, { m: M4(hc0.x, hc0.y, hc0.z) });
  const cap = (t, tilt, grow = 1.08, wide = 1) => ell(hb.rx * k * (grow + 0.04) * wide, hb.ry * k * (grow + 0.05), hb.rz * k * (grow + 0.04), 9, 4, 0, t).applyMatrix4(M4(hc0.x, hc0.y, hc0.z, -tilt));
  const hk = L.hairKind, HC = [hc, hcSh];
  // ears: free of the hair for everyone but the afro and the cap; the hair: a shell cut along a hairline (high at the brow, above the ears, low at the nape)
  if (hk !== 'afro') for (const s of [-1, 1]) R.add(ell(0.013 * k, 0.03 * k, 0.021 * k, 4, 3), B.head, skin, skSh, { m: M4(s * hb.rx * k * 0.97, hc0.y + EAR.mid * k, hc0.z - 0.012 * k, 0, s * 0.35, 0), hull: false });
  if (HAIRS[hk]) { R.add(hairShell(HAIRS[hk], k).applyMatrix4(M4(hc0.x, hc0.y, hc0.z)), B.head, ...HC);
    if (hk === 'long' || hk === 'bob') R.add(disc(0.006 * k, 0.07 * k, 4), B.head, hcSh, hcSh, { m: M4(0.022 * k, hc0.y + hb.ry * k * HAIRS[hk].grow + 0.001, hc0.z - 0.02 * k, -PI / 2, 0, 0), hull: false }); }   // a parting on top
  if (hk === 'long') for (const s of [-1, 1]) R.add(ell(0.05 * k, 0.13 * k + s * 0.012 * k, 0.034 * k, 4, 3), B.head, ...HC, { m: M4(s * 0.04 * k, hc0.y - 0.085 * k - s * 0.006 * k, hc0.z - 0.075 * k, 0.12, 0, s * 0.12) });   // two locks down the back, not one sheet
  if (hk === 'bun') R.add(ell(0.04 * k, 0.038 * k, 0.038 * k, 6, 4), B.head, ...HC, { m: M4(0, hc0.y + 0.09 * k, hc0.z - 0.07 * k) });
  if (hk === 'tail') { R.add(rod(0.026 * k, 0.012 * k, 0.15 * k, 5), B.head, ...HC, { m: M4(0, hc0.y + 0.03 * k, hc0.z - 0.1 * k, 0.5) }); R.add(ell(0.02 * k, 0.012 * k, 0.02 * k, 4, 2), B.head, L.col[1], dark(L.col[1], 0.8), { m: M4(0, hc0.y + 0.03 * k, hc0.z - 0.105 * k, 0.5), hull: false }); }   // the band that holds it
  if (hk === 'afro') R.add(bumpy(ell(0.108 * k, 0.1 * k, 0.1 * k, 9, 6)), B.head, ...HC, { m: M4(0, hc0.y + 0.045 * k, hc0.z - 0.03 * k) });
  if (hk === 'bald') R.add(ell(hb.rx * k * 1.05, hb.ry * k * 1.03, hb.rz * k * 1.05, 7, 3, PI * 0.42, PI * 0.3, PI * 1.12, PI * 0.76), B.head, ...HC, { m: M4(hc0.x, hc0.y, hc0.z, -0.25) });
  if (hk === 'cap') { R.add(cap(PI * 0.42, 0.25, 1.1), B.head, L.col[1], dark(L.col[1], 0.8)); R.add(new THREE.BoxGeometry(0.15 * k, 0.012, 0.07 * k), B.head, L.col[1], dark(L.col[1], 0.8), { m: M4(0, hc0.y + 0.055 * k, hc0.z + 0.1 * k, -0.15) }); }
  if (pat && L.pattern === 'hat') { R.add(ell(0.108 * k, 0.058 * k, 0.108 * k, 6, 2, 0, PI * 0.5), B.head, pat[0], pat[1], { m: M4(hc0.x, hc0.y + 0.082 * k, hc0.z, -0.12) }); R.add(new THREE.CircleGeometry(0.165 * k, 6).rotateX(-PI / 2), B.head, pat[0], pat[1], { m: M4(hc0.x, hc0.y + 0.045 * k, hc0.z, -0.12), hull: false }); }
  if (L.phones) { const pc = '#2a2a32'; for (const s of [-1, 1]) R.add(new THREE.CylinderGeometry(0.032 * k, 0.032 * k, 0.03 * k, 8), B.head, pc, '#1a1a20', { m: M4(s * (hb.rx * k + 0.014), hc0.y, hc0.z, 0, 0, PI / 2) }); R.add(new THREE.TorusGeometry(hb.rx * k + 0.02, 0.008, 4, 10, PI), B.head, pc, '#1a1a20', { m: M4(0, hc0.y + 0.01, hc0.z - 0.01, 0, 0, 0) }); }
  // arms and hands, legs and shoes
  for (const [u, f, h] of [[B.uaL, B.faL, B.haL], [B.uaR, B.faR, B.haR]]) { R.add(rod(0.048 * k * Math.sqrt(w), 0.041 * k * Math.sqrt(w), D.up, 6, 0.3, 0.6), u, col, colSh); R.add(rod(0.04 * k * Math.sqrt(w), 0.031 * k, D.fore, 6), f, sleeve, sleeveSh); R.add(ell(0.034 * k, 0.05 * k, 0.022 * k, 5, 3), h, skin, skSh, { m: M4(0, -0.045 * k, 0) }); }
  for (const [t, s, f] of [[B.thL, B.shL, B.ftL], [B.thR, B.shR, B.ftR]]) { const leg = long && L.top === 'dress' ? [skin, skSh] : [lg, lgSh]; R.add(rod(0.072 * k * Math.sqrt(w), 0.054 * k * Math.sqrt(w), D.thigh, 7), t, ...leg); R.add(rod(0.053 * k * Math.sqrt(w), 0.04 * k, D.shin, 6, 0.6, 0.2), s, ...(L.top === 'dress' ? [skin, skSh] : leg)); R.add(ell(0.045 * k, 0.045 * k, 0.12 * k, 6, 3), f, sc, scSh, { m: M4(0, -0.035 * k, 0.05 * k), floor: -D.ank }); }
  // things: a phone in the right hand (shown when asked), the child on the left arm, the stick, a bag
  R.add(new THREE.BoxGeometry(0.036, 0.072, 0.009), B.phone, '#26262e', '#18181e', { m: M4(0, -0.075 * k, 0.016 * k), hull: false });
  if (L.child) buildChild(R, L);
  if (L.stick) R.add(rod(0.011, 0.011, 1, 5, 0, 0), B.stick, '#5a3e2c', '#3e2a1e');
  if (L.bag) { const bc = L.pattern === 'bag' || L.carryBox ? pat[0] : L.legs[1], bs = L.pattern === 'bag' || L.carryBox ? pat[1] : dark(L.legs[1], 0.8), noHull = L.pattern === 'bag' || L.carryBox;
    if (L.carryBox) R.add(new THREE.BoxGeometry(0.34 * k, 0.27 * k, 0.24 * k), B.bag, bc, bs, { hull: !noHull });
    else R.add(new THREE.BoxGeometry(0.26 * k, 0.22 * k, 0.09 * k), B.bag, bc, bs, { m: M4(0, -0.17 * k, 0), hull: !noHull }); }
  // the shadow pass: a few boxes on the same bones
  R.shadow(0.3 * w * k, 0.46 * k, 0.2 * k, B.chest, 0, 0.2 * k, 0).shadow(0.26 * w * k, 0.2 * k, 0.18 * k, B.pelvis, 0, 0, 0).shadow(0.17 * k, 0.24 * k, 0.19 * k, B.head, 0, D.eye, 0);
  for (const b of [B.uaL, B.uaR]) R.shadow(0.08 * k, D.up + D.fore * 0.7, 0.08 * k, b, 0, -(D.up + D.fore * 0.7) / 2, 0);
  for (const b of [B.thL, B.thR]) R.shadow(0.12 * k, D.thigh, 0.12 * k, b, 0, -D.thigh / 2, 0); for (const b of [B.shL, B.shR]) R.shadow(0.09 * k, D.shin, 0.09 * k, b, 0, -D.shin / 2, 0); for (const b of [B.ftL, B.ftR]) R.shadow(0.09 * k, 0.06, 0.24 * k, b, 0, -D.ank + 0.03, 0.05 * k);
  if (L.child) R.shadow(0.22, 0.5, 0.2, B.child, 0, 0.12, 0);
  R.look = L; R.D = D; return R;
}
function buildChild(R, L) { // a small child sitting on the left forearm, held against the hip: its own bone, its frame at the seat
  const sk = L.skin, ss = tone(sk, 'main'), [tc, ts] = [['#c9786a', '#9a5a50'], ['#6f8aa8', '#526a84'], ['#b89a6a', '#8c744e']][L.seed % 3], hc = L.hair[0];
  R.add(lathe([[0, 0], [0.075, 0.01], [0.08, 0.15], [0.05, 0.24], [0, 0.25]], 7).scale(1, 1, 0.75), B.child, tc, ts);
  R.add(ell(0.072, 0.085, 0.078, 8, 6), B.child, sk, ss, { m: M4(0, 0.33, 0.005) }); R.add(ell(0.078, 0.06, 0.082, 8, 3, 0, PI * 0.5), B.child, hc, dark(hc, 0.75), { m: M4(0, 0.345, -0.004, -0.4) });
  for (const s of [-1, 1]) { R.add(disc(0.012, 0.011, 7), B.child, '#fff4dd', '#e8d8bf', { m: M4(s * 0.028, 0.335, 0.07, 0, s * 0.35, 0), hull: false }); R.add(disc(0.0075, 0.0085, 6), B.child, '#170f1c', '#170f1c', { m: M4(s * 0.028, 0.334, 0.0712, 0, s * 0.35, 0), hull: false });
    R.add(rod(0.032, 0.026, 0.2, 5), B.child, '#4a5568', '#343c4a', { m: M4(s * 0.045, 0.02, 0.02, -1.45) }); R.add(rod(0.025, 0.02, 0.18, 5), B.child, '#4a5568', '#343c4a', { m: M4(s * 0.045, 0.02 - 0.003, 0.2, 0) });
    R.add(rod(0.025, 0.02, 0.2, 5), B.child, tc, ts, { m: M4(s * 0.085, 0.22, 0.02, -0.5, 0, s * 0.25) }); }
}

// ---- a pose -> the bone matrices -------------------------------------------------------------------------------------------------------------
// P: {x, z, y (floor), yaw, hip (height of the hip centre above y), lean, roll, twist, hy, hp, hr, fL/fR: {x, y, z, yaw, pitch}, aL/aR: {to:[x,y,z]} | {sw, out, el}, blink, mouth, phone, hidden}
const Q = () => new THREE.Quaternion(), qa = (ax, a) => Q().setFromAxisAngle(ax, a), AX = V(1, 0, 0), AY = V(0, 1, 0), AZ = V(0, 0, 1);
export function poseBones(out, R, P) {
  const D = R.D, L = R.look, m = i => out.subarray(i * 16, i * 16 + 16);
  if (P.hidden) { out.fill(0); return null; }
  const y0 = P.y || 0, qy = qa(AY, P.yaw), qp = qy.clone().multiply(qa(AX, P.lean || 0)).multiply(qa(AZ, P.roll || 0)), hipC = V(P.x, y0 + P.hip, P.z); fromQ(m(B.pelvis), hipC, qp);
  const qc = qp.clone().multiply(qa(AY, P.twist || 0)).multiply(qa(AX, (P.lean2 ?? 0) + L.stoop * 0.6)), chest = hipC.clone().add(V(0, D.waist, 0).applyQuaternion(qp)); fromQ(m(B.chest), chest, qc);
  const qh = qc.clone().multiply(qa(AY, P.hy || 0)).multiply(qa(AX, (P.hp || 0) - L.stoop * 0.5)).multiply(qa(AZ, P.hr || 0)), neck = chest.clone().add(V(0, D.neck, 0.0).applyQuaternion(qc)); fromQ(m(B.head), neck, qh);
  const eyeC = V(0, D.eye + 0.006 * D.k, 0).applyQuaternion(qh).add(neck), bl = 1 - 0.9 * clamp(P.blink || 0); fromQ(m(B.eyes), eyeC, qh, 1, bl, 1); const em = m(B.eyes), off = V(0, -(D.eye + 0.006 * D.k), 0).applyQuaternion(qh); // eyes scale about their own centre
  { const mm = new THREE.Matrix4().compose(eyeC, qh, V(1, bl, 1)).multiply(new THREE.Matrix4().makeTranslation(clamp(P.gazeX || 0, -1, 1) * 0.006 * D.k, clamp(P.gazeY || 0, -1, 1) * 0.004 * D.k, 0)).multiply(new THREE.Matrix4().makeTranslation(0, -(D.eye + 0.006 * D.k), 0)); em.set(mm.elements); }
  if (R.NB > B.brow) { const bm = new THREE.Matrix4().compose(neck, qh, V(1, 1, 1)).multiply(new THREE.Matrix4().makeTranslation(0, clamp(P.brow || 0, 0, 1) * 0.016 * D.k, 0)); m(B.brow).set(bm.elements); }
  { const mc = V(0, D.eye - 0.052 * D.k, 0), o = clamp(P.mouth || 0), mm = new THREE.Matrix4().compose(mc.clone().applyQuaternion(qh).add(neck), qh, V(1 - 0.25 * o, 1 + 4.5 * o, 1)).multiply(new THREE.Matrix4().makeTranslation(0, -mc.y, 0)); m(B.mouth).set(mm.elements); }
  void off;
  const fwdC = V(0, 0, 1).applyQuaternion(qc), J = { hipC, chest, neck, head: V(0, D.eye, 0.01).applyQuaternion(qh).add(neck), qh, fwd: fwdC };
  // arms
  for (const [s, a, bu, bf, bh] of [[1, P.aL || {}, B.uaL, B.faL, B.haL], [-1, P.aR || {}, B.uaR, B.faR, B.haR]]) {
    const sh = chest.clone().add(V(s * D.shW, D.shY, 0).applyQuaternion(qc)); let el, wr;
    if (a.to) { const T = V(...a.to), r = ik(sh, T, D.up, D.fore, a.pole ? V(...a.pole) : V(s * 0.6, -0.6, -0.5).applyQuaternion(qc)); el = r.mid; wr = r.end; }
    else { const du = V(0, -1, 0).applyQuaternion(qa(AZ, s * (a.out ?? 0.1))).applyQuaternion(qa(AX, -(a.sw || 0))).applyQuaternion(qc).normalize(); el = sh.clone().addScaledVector(du, D.up); let fp = fwdC.clone().addScaledVector(du, -fwdC.dot(du)); if (fp.lengthSq() < 1e-6) fp = V(0, 1, 0); fp.normalize(); const df = du.clone().multiplyScalar(Math.cos(a.el || 0)).addScaledVector(fp, Math.sin(a.el || 0)); wr = el.clone().addScaledVector(df, D.fore); }
    limb(m(bu), sh, el, fwdC.clone().addScaledVector(V(0, 1, 0), 0.2)); limb(m(bf), el, wr, fwdC); const hd = wr.clone().sub(el).normalize(), hand = wr.clone(); limb(m(bh), hand, hand.clone().addScaledVector(hd, 0.1), a.palm ? V(...a.palm) : V(s, 0, 0).applyQuaternion(qc));
    J[s > 0 ? 'wrL' : 'wrR'] = wr; J[s > 0 ? 'elL' : 'elR'] = el; J[s > 0 ? 'shL' : 'shR'] = sh;
  }
  // legs: the ankle goes where the foot is put
  for (const [s, f, bt, bs, bf] of [[1, P.fL, B.thL, B.shL, B.ftL], [-1, P.fR, B.thR, B.shR, B.ftR]]) {
    const hj = hipC.clone().add(V(s * D.hipW, -0.02 * D.k, 0).applyQuaternion(qp)), fy = f.yaw ?? P.yaw, ff = V(Math.sin(fy), 0, Math.cos(fy)), qf = qa(AY, fy).multiply(qa(AX, -(f.pitch || 0))), an = V(f.x, (f.y ?? y0) + D.ank, f.z).add(V(0, 0, -0.0).applyQuaternion(qf));
    const r = ik(hj, an, D.thigh, D.shin, ff.clone().add(V(0, 0.05, 0)).add(f.knee ? V(...f.knee) : V())); limb(m(bt), hj, r.mid, ff); limb(m(bs), r.mid, r.end, ff); fromQ(m(bf), r.end, qf); J[s > 0 ? 'anL' : 'anR'] = r.end; J[s > 0 ? 'shortL' : 'shortR'] = r.short;
  }
  // things
  if (P.phone) m(B.phone).set(m(B.haR)); else hide(m(B.phone));
  if (R.NB > B.bag) { if (P.carryBox && P.carryAt) fromQ(m(B.bag), V(...P.carryAt), qa(AY, P.yaw || 0)); else if (L.bag && !P.drop) m(B.bag).set(m(B.haL)); else hide(m(B.bag)); }
  if (L.child) { const seat = hipC.clone().add(V(0.2 * D.k, 0.1 * D.k, 0.06 * D.k).applyQuaternion(qp)); fromQ(m(B.child), seat, qp.clone().multiply(qa(AY, 0.35)).multiply(qa(AZ, -0.12))); J.childSeat = seat; } else hide(m(B.child));
  if (L.stick) { const tip = V(P.stickAt ? P.stickAt[0] : P.x, y0, P.stickAt ? P.stickAt[1] : P.z), top = J.wrR.clone(); limb(m(B.stick), top.clone().add(V(0, 0.02, 0)), tip, fwdC, 1); const len = top.distanceTo(tip) + 0.02, e = m(B.stick); for (let i = 4; i < 7; i++) e[i] *= len; } else hide(m(B.stick));
  return J;
}

// ---- deeds -----------------------------------------------------------------------------------------------------------------------------------
// the feet of a standing person: a little apart, one a touch forward; who is asked for nothing stands still
const fwdOf = yaw => V(Math.sin(yaw), 0, Math.cos(yaw)), sideOf = yaw => V(Math.cos(yaw), 0, -Math.sin(yaw));
export function standPose(p, x = p.x, z = p.z, yaw = p.yaw) {
  const D = p.R.D, r = rng(p.seed * 3 + 1), f = fwdOf(yaw), s = sideOf(yaw), wide = (0.09 + 0.03 * r()) * D.k, lead = (r() - 0.5) * 0.12 * D.k, ty = (r() - 0.5) * 0.3;
  const foot = (sg, l) => { const q = V(x, 0, z).addScaledVector(s, sg * wide).addScaledVector(f, l + 0.02); return { x: q.x, z: q.z, y: p.y || 0, yaw: yaw + sg * 0.18 + ty * 0.3 }; };
  const arms = ARMS[p.armsKind];
  return { x, z, y: p.y || 0, yaw: yaw + ty * 0.15, hip: D.ank + (D.thigh + D.shin) * 0.985 + 0.02 * D.k, lean: 0.02, roll: (r() - 0.5) * 0.05, hy: (r() - 0.5) * 0.35, hp: (r() - 0.4) * 0.12, fL: foot(1, lead), fR: foot(-1, -lead), ...arms(p, x, z, yaw), blink: 0 };
}
// how the arms hang when nothing is asked: at the sides, hands in pockets, folded, clasped in front, one on the hip
const local = (p, x, z, yaw, lx, ly, lz) => { const f = fwdOf(yaw), s = sideOf(yaw); return [x + s.x * lx + f.x * lz, (p.y || 0) + ly, z + s.z * lx + f.z * lz]; };
const ARMS = [
  () => ({ aL: { sw: 0.02, out: 0.12, el: 0.15 }, aR: { sw: -0.02, out: 0.12, el: 0.2 } }),
  (p, x, z, yaw) => { const D = p.R.D, h = D.ank + D.thigh + D.shin - 0.02 * D.k; return { aL: { to: local(p, x, z, yaw, 0.17 * D.k * D.w, h, 0.07), pole: [1, -0.2, -1] }, aR: { to: local(p, x, z, yaw, -0.17 * D.k * D.w, h, 0.07), pole: [-1, -0.2, -1] } }; },
  (p, x, z, yaw) => { const D = p.R.D, h = D.ank + D.thigh + D.shin + D.waist + 0.26 * D.k; return { aL: { to: local(p, x, z, yaw, -0.1 * D.k, h, 0.15 * D.k * D.w + 0.06), pole: [0.2, -1, 0.3] }, aR: { to: local(p, x, z, yaw, 0.12 * D.k, h - 0.03, 0.15 * D.k * D.w + 0.09), pole: [-0.2, -1, 0.3] } }; },
  (p, x, z, yaw) => { const D = p.R.D, h = D.ank + D.thigh + D.shin + 0.04 * D.k; return { aL: { to: local(p, x, z, yaw, 0.02, h, 0.16 * D.k * D.w), pole: [0.4, -1, 0.2] }, aR: { to: local(p, x, z, yaw, -0.02, h + 0.01, 0.17 * D.k * D.w), pole: [-0.4, -1, 0.2] } }; },
  (p, x, z, yaw) => { const D = p.R.D, h = D.ank + D.thigh + D.shin + D.waist * 0.5; return { aL: { to: local(p, x, z, yaw, 0.2 * D.k * D.w, h, 0.0), pole: [1, 0, -0.4] }, aR: { sw: 0.0, out: 0.1, el: 0.2 } }; },
];
// the steps of a walk along a path: each foot is put down and stays down; the body moves between; d(t) = how far along
// path: list of [x, z]; plan: [{t0, t1, d0, d1}] moves; returns pose at t (with ys, step list for the check)
export function pathAt(path, d) { let a = 0; for (let i = 0; i < path.length - 1; i++) { const [x0, z0] = path[i], [x1, z1] = path[i + 1], l = Math.hypot(x1 - x0, z1 - z0); if (d <= a + l || i === path.length - 2) { const u = l ? (d - a) / l : 0; return { x: x0 + (x1 - x0) * u, z: z0 + (z1 - z0) * u, yaw: Math.atan2(x1 - x0, z1 - z0) }; } a += l; } return { x: path[0][0], z: path[0][1], yaw: 0 }; }
export const pathLen = path => path.slice(1).reduce((s, q, i) => s + Math.hypot(q[0] - path[i][0], q[1] - path[i][1]), 0);
// the steps of one move from d0 to d1 in [t0, t1]: step length at most sMax; feet alternate; the last step brings the feet together
export function stepsOf(moves, sMax, first = 0) { const out = []; let foot = first, at = [moves.length ? moves[0].d0 : 0, moves.length ? moves[0].d0 : 0];
  for (const mv of moves) { const dist = mv.d1 - mv.d0; if (dist <= 1e-6) continue; const n = Math.max(1, Math.ceil(dist / sMax - 1e-9)), s = dist / n, m = n + 1, T = (mv.t1 - mv.t0) / m;
    for (let j = 1; j <= m; j++) { const d = j < m ? mv.d0 + j * s : mv.d1, a = mv.t0 + (j - 1) * T, b = a + T * 0.86; out.push({ foot, from: at[foot], to: d, a, b }); at[foot] = d; foot = 1 - foot; } }
  return out; }
export function walkPose(p, path, moves, steps, t) {
  const D = p.R.D, k = D.k; let d = moves.length ? moves[0].d0 : 0, moving = 0; for (const mv of moves) { if (t >= mv.t1) d = mv.d1; else if (t > mv.t0) { const u = (t - mv.t0) / (mv.t1 - mv.t0), e = mv.ease ? ease(u) : u; d = mv.d0 + (mv.d1 - mv.d0) * e; moving = 1; break; } else break; }
  const at = [steps.length ? steps[0].from : d, steps.length ? steps[0].from : d], lift = [0, 0], pitch = [0, 0]; let phase = 0;
  for (const s of steps) { if (t >= s.b) at[s.foot] = s.to; else if (t > s.a) { const u = (t - s.a) / (s.b - s.a); at[s.foot] = s.from + (s.to - s.from) * ease(u); lift[s.foot] = Math.sin(PI * u) * 0.075 * k * Math.min(1, (s.to - s.from) / 0.3 + 0.2); pitch[s.foot] = -0.35 * Math.sin(PI * clamp(u * 1.3)) + 0.25 * Math.sin(PI * clamp(u * 1.6 - 0.6)); phase = s.foot ? -u : u; break; } else break; }
  const c = pathAt(path, d), f = fwdOf(c.yaw), sd = sideOf(c.yaw), wide = 0.09 * k, foot = (i, sg) => { const q = pathAt(path, at[i]), fy = q.yaw; return { x: q.x + Math.cos(fy) * sg * wide, z: q.z - Math.sin(fy) * sg * wide, y: (p.y || 0) + lift[i], yaw: fy + sg * 0.08, pitch: pitch[i] }; };
  const fL = foot(0, 1), fR = foot(1, -1), L2 = (D.thigh + D.shin) * 0.985, hj = (fq, sg) => { const h = V(c.x, 0, c.z).addScaledVector(sd, sg * D.hipW); return Math.hypot(fq.x - Math.sin(fq.yaw) * 0 - h.x, fq.z - h.z); };
  let hip = D.ank + L2 + 0.01 * k; for (const [fq, sg] of [[fL, 1], [fR, -1]]) hip = Math.min(hip, D.ank + fq.y - (p.y || 0) + Math.sqrt(Math.max(L2 * L2 - hj(fq, sg) ** 2, 0.1)) + 0.02 * k);
  const sw = moving ? 0.32 * phase : 0, P = { x: c.x, z: c.z, y: p.y || 0, yaw: c.yaw, hip, lean: moving ? 0.07 : 0.02, roll: moving ? 0.03 * phase : 0, twist: -0.12 * sw, hy: p.hy || 0, hp: 0.04, fL, fR, aL: { sw: -sw - (moving ? 0 : 0), out: 0.12, el: 0.25 + Math.max(-sw, 0) * 0.6 }, aR: { sw: sw, out: 0.12, el: 0.25 + Math.max(sw, 0) * 0.6 } };
  void f; return P;
}
// the head turns towards a point; the body follows when it must turn far
export function lookTo(P, p, target, k) { if (!target || k <= 0) return P; const dx = target[0] - P.x, dz = target[2] - P.z, want = Math.atan2(dx, dz); let a = Math.atan2(Math.sin(want - P.yaw), Math.cos(want - P.yaw)); const body = Math.abs(a) > 1.0 ? (a - Math.sign(a) * 1.0) : 0; P.twist = (P.twist || 0) + body * 0.6 * k; a -= body * 0.6; P.hy = (P.hy || 0) * (1 - k) + clamp(a, -1.1, 1.1) * k;
  const dy = target[1] - (P.y || 0) - 1.55 * p.R.D.k; P.hp = (P.hp || 0) * (1 - k) + clamp(-Math.atan2(dy, Math.hypot(dx, dz)), -0.5, 0.6) * k; return P; }

// ---- reactions: what the actor does -> what the bystanders do ------------------------------------------------------------------------------
// The table (stimulus -> bystanders' deeds, nearest first then cycling). Every reactor first turns his head and follows the one who acts.
export const REACT = {
  run: ['jump_back', 'film', 'duck', 'whisper', 'whisper', 'point', 'help', 'look'],
  fall: ['duck', 'jump_back', 'film', 'drop', 'whisper', 'whisper', 'point', 'help'],
  hit: ['jump_back', 'duck', 'film', 'drop', 'whisper', 'whisper', 'point', 'help'],
  slam: ['duck', 'gasp', 'film', 'drop', 'whisper', 'whisper', 'look', 'point'],
  throw: ['duck', 'film', 'jump_back', 'whisper', 'whisper', 'point', 'help', 'drop'],
  jump: ['look', 'gasp', 'film', 'whisper', 'whisper', 'point', 'clap', 'look'],
  scream: ['jump_back', 'gasp', 'film', 'whisper', 'whisper', 'point', 'help', 'duck'],
  laugh: ['look', 'laugh', 'film', 'point', 'whisper', 'whisper', 'laugh', 'clap'],
  cheer: ['clap', 'cheer', 'film', 'point', 'whisper', 'whisper', 'cheer', 'laugh'],
  fly: ['duck', 'look', 'film', 'point', 'whisper', 'whisper', 'gasp', 'help'],
  rush: ['jump_back', 'duck', 'film', 'drop', 'whisper', 'whisper', 'point', 'help'],
  look: ['look', 'gasp', 'look', 'point', 'whisper', 'whisper', 'look', 'film'],
};
const REACT_DANGER = new Set(['run', 'fall', 'hit', 'slam', 'throw', 'scream', 'fly', 'rush']);
const REACT_HELP = new Set(['run', 'fall', 'hit', 'throw', 'scream', 'fly', 'rush']);
export const REACT_ELIGIBLE = ['stand', 'sit', 'walk_by', 'queue'];
const wrapA = a => Math.atan2(Math.sin(a), Math.cos(a));
// Assign (or clear) the reactions of one crowd to one event: {kind, at (seconds), target [x,y,z], to, dur}. Nearest first, 0.05-0.12 s apart.
// Frozen people and a writer's own busy deed are never given one; the specials are guaranteed where the crowd is big enough.
export function applyReact(people, react, seed = 1) {
  for (const p of people) { p.reactKind = null; p.reactAt = null; p.reactRank = -1; p.reactTarget = null; p.reactTo = null; p.reactDur = 0; p.reactWhat = null; }
  const kind = react && REACT[react.kind] ? react.kind : null; if (!kind) return people;
  const target = react.target || [0, 1.4, 0];
  const posOf = p => p.P && Number.isFinite(p.P.x) ? [p.P.x, p.P.z] : p.path && p.path.length > 1 ? [(p.path[0][0] + p.path[p.path.length - 1][0]) / 2, (p.path[0][1] + p.path[p.path.length - 1][1]) / 2] : [p.x || 0, p.z || 0];
  const sorted = people.filter(p => REACT_ELIGIBLE.includes(p.deed) && !p.freeze && !p.out)
    .sort((a, b) => { const A = posOf(a), Bq = posOf(b); return (Math.hypot(A[0] - target[0], A[1] - target[2]) - Math.hypot(Bq[0] - target[0], Bq[1] - target[2])) || a.i - b.i; });
  const rep = REACT[kind]; let at = react.at ?? 0;
  sorted.forEach((p, rank) => { if (rank) at += 0.05 + 0.07 * hash(seed, rank, 41); p.reactKind = rep[rank % rep.length]; p.reactAt = at; p.reactRank = rank; p.reactTarget = target; p.reactTo = react.to || null; p.reactDur = react.dur || 0; p.reactWhat = kind; });
  const reserved = new Set(sorted.length ? [0] : []);      // rank 0 keeps the table's first deed (jump back or duck, nearest)
  const take = (p, k2) => { if (!p || reserved.has(p.reactRank)) return null; p.reactKind = k2; reserved.add(p.reactRank); return p; };
  if (sorted.length > 1) take(sorted[1], 'film');
  if (REACT_DANGER.has(kind) && sorted.length > 2) { const bp = sorted.find(p => p.R.look.bag && !reserved.has(p.reactRank)); take(bp || sorted[2], 'drop'); }
  const young = [...sorted].filter(p => !reserved.has(p.reactRank)).sort((a, b) => a.R.look.age - b.R.look.age || a.reactRank - b.reactRank)[0];
  take(young, 'point');
  let wh = 0; for (const p of sorted) { if (wh >= 2) break; if (!reserved.has(p.reactRank)) { take(p, 'whisper'); wh++; } }
  if (REACT_HELP.has(kind)) for (const p of sorted) { if (take(p, 'help')) break; }
  return people;
}
function reactTargetAt(p, t) {
  const tg = p.reactTarget || [0, 1.4, 0]; if (!p.reactTo || !p.reactDur) return tg;
  const u = ease((t - (p.reactAt ?? 0)) / p.reactDur); return [tg[0] + (p.reactTo[0] - tg[0]) * u, tg[1] + (p.reactTo[1] - tg[1]) * u, tg[2] + (p.reactTo[2] - tg[2]) * u];
}
function reactPose(P, p, t) {
  const kind = p.reactKind, D = p.R.D, k = D.k, Tr = t - (p.reactAt ?? 0); if (!kind || Tr < 0) return P;
  const target = reactTargetAt(p, t), seated = !!p.seat, u = ease(Tr / 0.3), uf = ease(Tr / 0.15), floorY = p.y || 0;
  lookTo(P, p, target, u * (kind === 'whisper' ? 0.75 : 1));
  { const dx = target[0] - P.x, dz = target[2] - P.z, rel = wrapA(Math.atan2(dx, dz) - P.yaw); P.gazeX = clamp(rel, -1.1, 1.1) * u;
    P.gazeY = clamp(-Math.atan2((target[1] - floorY - 1.55 * k), Math.hypot(dx, dz) || 1), -0.6, 0.6) * u; }
  const browK = { jump_back: 1, duck: 1, gasp: 1, drop: 0.9, film: 0.55, point: 0.6, whisper: 0.5, help: 0.65, look: 0.4, laugh: 0.3, clap: 0.35, cheer: 0.4 }[kind] ?? 0.5;
  P.brow = Math.max(P.brow || 0, browK * u); P.react = kind;
  const f = fwdOf(P.yaw), s = sideOf(P.yaw), headY = floorY + P.hip + D.waist + D.neck + D.eye, chestY = floorY + P.hip + D.waist + 0.1 * k;
  const away = (() => { const dx = P.x - target[0], dz = P.z - target[2], l = Math.hypot(dx, dz) || 1; return [dx / l, dz / l]; })();
  const toMe = [-away[0], -away[1]];
  const moveBy = (vx, vz) => { P.x += vx; P.z += vz; if (!seated) for (const ft of [P.fL, P.fR]) { ft.x += vx; ft.z += vz; } };
  if (kind === 'look') P.mouth = Math.max(P.mouth || 0, 0.18 * u);
  else if (kind === 'gasp') { P.mouth = Math.max(P.mouth || 0, 0.7 * uf); P.hp -= 0.15 * u; P.aL = { sw: 0.7 * u, out: 0.45, el: 1.2 }; P.aR = { sw: 0.7 * u, out: 0.45, el: 1.2 }; }
  else if (kind === 'jump_back') { const uu = clamp(Tr / 0.36), back = 0.28 * k * ease(uu);
    if (!seated) { moveBy(away[0] * back, away[1] * back); const air = Math.sin(PI * uu) * 0.09 * k; for (const ft of [P.fL, P.fR]) ft.y += air; P.hip += air * 0.8; }
    P.lean = -0.2 * Math.sin(PI * clamp(uu * 1.2)) - (seated ? 0.14 : 0.05) * u; P.hp -= 0.15 * uf; P.mouth = Math.max(P.mouth || 0, 0.6 * uf);
    P.aL = { sw: 0.9 * uf, out: 0.5, el: 1.6 }; P.aR = { sw: 0.9 * uf, out: 0.5, el: 1.6 }; }
  else if (kind === 'duck') { if (!seated) P.hip -= 0.3 * k * u; P.lean = (seated ? 0.3 : 0.48) * u; P.hp += 0.28 * u; P.mouth = Math.max(P.mouth || 0, 0.5 * u);
    const hy = floorY + P.hip + (D.waist + D.neck + 0.22 * k) * Math.cos(0.48 * u) + 0.04;
    for (const [sg, a] of [[1, 'aL'], [-1, 'aR']]) P[a] = { to: [P.x + f.x * (0.22 * k * u + toMe[0] * 0.1 * k) + s.x * sg * 0.09 * k, hy, P.z + f.z * (0.22 * k * u + toMe[1] * 0.1 * k) + s.z * sg * 0.09 * k], pole: [sg, 0.2, -0.3] }; }
  else if (kind === 'film') { P.phone = 1; P.mouth = Math.max(P.mouth || 0, 0.25 * u);
    const q = [P.x + f.x * 0.27 * k + s.x * -0.03, chestY + 0.22 * k, P.z + f.z * 0.27 * k + s.z * -0.03];
    P.aR = { to: q, pole: [-0.5, -1, -0.3], palm: [f.x, 0.6, f.z] };
    if (!p.R.look.child && !p.R.look.bag) P.aL = { to: [q[0] + s.x * 0.07, q[1] - 0.03, q[2] + s.z * 0.07], pole: [0.5, -1, -0.3] }; }
  else if (kind === 'drop') { P.drop = 1; P.mouth = Math.max(P.mouth || 0, 0.55 * uf); P.lean = -0.08 * u;
    if (!p.R.look.child) P.aL = { sw: 0.75 * u, out: 0.75, el: 0.45 }; P.aR = { sw: 0.75 * u, out: 0.75, el: 0.45 }; }
  else if (kind === 'whisper') { P.mouth = Math.max(P.mouth || 0, (0.25 + 0.15 * (0.5 + 0.5 * Math.sin(Tr * 9 + p.seed))) * u); P.hr = (P.hr || 0) + ((p.reactRank || 0) % 2 ? -1 : 1) * 0.18 * u; P.hp += 0.1 * u;
    if (!p.R.look.child) P.aR = { to: [P.x + f.x * 0.17 * k + s.x * -0.05, headY - 0.05 * k, P.z + f.z * 0.17 * k + s.z * -0.05], pole: [-0.7, -0.8, -0.2] }; }
  else if (kind === 'point') { P.mouth = Math.max(P.mouth || 0, 0.4 * u);
    const sh = V(P.x, chestY + D.shY - 0.1 * k, P.z).addScaledVector(s, -D.shW), d = V(...target).sub(sh).normalize();
    P.aR = { to: sh.clone().addScaledVector(d, (D.up + D.fore) * (0.55 + 0.43 * uf)).add(V(0, -0.3 * (1 - uf), 0)).toArray(), pole: [-0.3, -1, 0.2] }; }
  else if (kind === 'help') { P.mouth = Math.max(P.mouth || 0, 0.3 * u); P.lean = 0.22 * u;
    if (!seated) { const amt = Math.min(0.45, Math.hypot(target[0] - P.x, target[2] - P.z) * 0.4) * ease(Tr / 0.6); moveBy(toMe[0] * amt, toMe[1] * amt); }
    P.aR = { to: [P.x + toMe[0] * 0.45 * k, chestY + 0.05 * k, P.z + toMe[1] * 0.45 * k], pole: [-0.3, -1, 0] };
    if (!p.R.look.child) P.aL = { to: [P.x + toMe[0] * 0.3 * k + s.x * 0.15 * k, chestY - 0.08 * k, P.z + toMe[1] * 0.3 * k + s.z * 0.15 * k], pole: [0.6, -1, -0.2] }; }
  else if (kind === 'laugh') { const hz = 3.6 + hash(p.seed, 11), b = Math.abs(Math.sin(PI * Tr * hz)) * u; P.lean = 0.1 * b - 0.08 * u; P.lean2 = 0.06 * b; P.hp = -0.25 * u + 0.12 * b; P.mouth = Math.max(P.mouth || 0, 0.5 * u + 0.25 * b); P.blink = Math.max(P.blink || 0, 0.7 * u); if (!seated) P.hip -= 0.01 * b;
    if (p.seed % 2 && !p.R.look.child) P.aL = { to: [P.x + f.x * 0.16 * k, chestY, P.z + f.z * 0.16 * k], pole: [1, -1, -0.3] }; }
  else if (kind === 'clap') { const hz = 2.4 + 0.5 * hash(p.seed, 9), g = 0.02 + 0.09 * Math.abs(Math.sin(PI * (Tr * hz + hash(p.seed, 10)))) * u;
    const c = [P.x + f.x * 0.3 * k, chestY + 0.12 * k, P.z + f.z * 0.3 * k];
    P.aL = { to: [c[0] + s.x * g, c[1], c[2] + s.z * g], pole: [1, -1, -0.2] }; P.aR = { to: [c[0] - s.x * g, c[1], c[2] - s.z * g], pole: [-1, -1, -0.2] }; P.mouth = Math.max(P.mouth || 0, 0.3 * u); }
  else if (kind === 'cheer') { P.mouth = Math.max(P.mouth || 0, 0.55 * u); P.hp -= 0.1 * u;
    const hy2 = headY + 0.34 * k; P.aL = { to: [P.x + s.x * 0.26 * k + f.x * 0.08 * k, hy2, P.z + s.z * 0.26 * k + f.z * 0.08 * k], pole: [1, 0.3, -0.3] };
    P.aR = { to: [P.x - s.x * 0.26 * k + f.x * 0.08 * k, hy2, P.z - s.z * 0.26 * k + f.z * 0.08 * k], pole: [-1, 0.3, -0.3] };
    if (!seated) P.hip += Math.abs(Math.sin(Tr * 7 + p.seed)) * 0.035 * k * u * Math.exp(-Tr * 0.35); }
  return P;
}
// where nothing happens they live: one deed each, assigned in crowd() (p.life), never a slow sway
function lifePose(P, p, t) {
  const kind = p.life; if (!kind) return P; const D = p.R.D, k = D.k, L = p.R.look, floorY = p.y || 0;
  P.life = kind; const f = fwdOf(P.yaw), s = sideOf(P.yaw), ph = hash(p.seed, 77) * 6.28;
  const front = (fx, up, side = 0) => [P.x + f.x * fx + s.x * side, floorY + P.hip + up, P.z + f.z * fx + s.z * side];
  if (kind === 'talk') { const gate = Math.sin(t * 0.9 + ph) > -0.35 ? 1 : 0.25;
    if (p.facePt) lookTo(P, p, p.facePt, 0.55); else P.hy = (P.hy || 0) + 0.18 * gate * Math.sin(t * 0.7 + ph);
    P.hr = (P.hr || 0) + 0.05 * gate * Math.sin(t * 3.7 + ph); P.mouth = Math.max(P.mouth || 0, gate * (0.2 + 0.3 * Math.abs(Math.sin(t * 5.3 + ph))));
    if (!L.child) P.aL = { sw: 0.35 * gate + 0.2 * Math.sin(t * 2.3 + ph), out: 0.3, el: 0.9 + 0.35 * Math.sin(t * 2.9 + ph * 2) * gate };
    if (!L.stick) P.aR = { sw: 0.3 + 0.3 * Math.sin(t * 2.6 + ph + 1), out: 0.28, el: 0.8 + 0.3 * Math.cos(t * 3.1 + ph) * gate }; }
  else if (kind === 'read') { P.phone = 1; P.hp = Math.max(P.hp || 0, 0.42); P.hy = (P.hy || 0) + 0.06 * Math.sin(t * 1.3 + ph); P.gazeY = -0.7;
    P.aR = { to: front(0.22 * k, D.waist * 0.6, -0.04), pole: [-0.5, -1, -0.3], palm: [f.x, 0.5, f.z] };
    if (!L.child) P.aL = { to: front(0.2 * k, D.waist * 0.55, 0.08), pole: [0.5, -1, -0.3] }; }
  else if (kind === 'drink') { P.drink = 1; P.phone = 1; const cyc = ((t / 7 + hash(p.seed, 78)) % 1 + 1) % 1;
    const raise = cyc < 0.1 ? ease(cyc / 0.1) : cyc < 0.26 ? 1 : cyc < 0.38 ? 1 - ease((cyc - 0.26) / 0.12) : 0;
    const low = front(0.18 * k, D.waist * 0.7, -0.06), hi = front(0.17 * k, D.waist + D.neck + D.eye - 0.06 * k, -0.04);
    P.aR = { to: [low[0] + (hi[0] - low[0]) * raise, low[1] + (hi[1] - low[1]) * raise, low[2] + (hi[2] - low[2]) * raise], pole: [-0.6, -1, -0.2] };
    P.hp = (P.hp || 0) + (1 - raise) * 0.08 - raise * 0.12; P.mouth = Math.max(P.mouth || 0, 0.2 * raise); }
  else if (kind === 'clock') { P.clock = 1; const cyc = ((t / 6 + hash(p.seed, 79)) % 1 + 1) % 1, look = cyc < 0.16 ? ease(cyc / 0.05) : cyc < 0.22 ? 1 - ease((cyc - 0.16) / 0.06) : 0;
    P.aL = { to: front(0.17 * k, D.waist + 0.2 * k, 0.1 * k), pole: [0.8, -0.6, -0.3] };
    P.hy = (P.hy || 0) + 0.45 * look; P.hp = (P.hp || 0) + 0.38 * look; P.gazeX = 0.55 * look; P.gazeY = -0.5 * look; }
  else if (kind === 'oneleg') { if (p.seat) { P.fR.y = (P.fR.y || 0) + 0.1 * k * (0.5 + 0.5 * Math.sin(t * 1.8 + ph)); P.fR.knee = [0, 0, 0.3]; }
    else if (!p.path) { const q = P.fL; P.fR.x = q.x + f.x * 0.14 * k; P.fR.z = q.z + f.z * 0.14 * k; P.fR.y = (q.y || floorY) + 0.34 * k; P.fR.knee = [0, 0, 0.35]; P.hip -= 0.045 * k;
      if (!L.child && !L.bag) P.aL = { to: front(0.02, D.waist * 0.35, 0.2 * k * D.w), pole: [1, -0.4, -0.4] }; } }
  else if (kind === 'carry') { P.carryBox = 1; const at = front(0.34 * k, D.waist * 0.55); P.carryAt = at;
    P.aL = { to: [at[0] + s.x * 0.21 * k, at[1], at[2] + s.z * 0.21 * k], pole: [1, -0.8, -0.2] };
    P.aR = { to: [at[0] - s.x * 0.21 * k, at[1], at[2] - s.z * 0.21 * k], pole: [-1, -0.8, -0.2] }; P.hp = (P.hp || 0) + 0.12; }
  return P;
}

// one person in a crowd: what they do at t
export function poseAt(p, t) {
  if (p.hidden) return { hidden: 1, x: p.x || 0, z: p.z || 0, yaw: p.yaw || 0, hip: 0 };      // sieved out of this shot (stageExtras): his bones collapse to nothing in the one mesh, the cheapest way to leave him out
  const o = p.o, D = p.R.D, k = D.k, rawT = t; if (p.freeze) { const [a, b] = p.freeze; if (t > a && t < b) t = a; else if (t >= b) t -= b - a; }
  const frozenNow = p.freeze && rawT > p.freeze[0] && rawT < p.freeze[1];
  const T = t - (p.delay || 0), r = rng(p.seed * 5 + 3);
  let P;
  if (p.path) { P = walkPose(p, p.path, p.moves, p.steps, t); if (p.hideOut && (t < p.moves[0].t0 - 0.01 || t > p.moves[p.moves.length - 1].t1 + 0.01)) P.hidden = 1; }
  else if (p.seat) { const s = p.seat, f = fwdOf(s.yaw), sd = sideOf(s.yaw), hipY = s.y - (p.y || 0) + 0.075 * k, footAt = sg => { const q = V(s.x, 0, s.z).addScaledVector(f, 0.42 * k + 0.05).addScaledVector(sd, sg * 0.1 * k); return { x: q.x, z: q.z, y: p.y || 0, yaw: s.yaw + sg * 0.12 }; };
    const lap = sg => { const q = V(s.x, 0, s.z).addScaledVector(f, 0.3 * k).addScaledVector(sd, sg * 0.12 * k); return [q.x, hipY + (p.y || 0) + 0.12 * k, q.z]; };
    P = { x: s.x - f.x * 0.02, z: s.z - f.z * 0.02, y: p.y || 0, yaw: s.yaw, hip: hipY, lean: -0.12, hy: (r() - 0.5) * 0.5, hp: 0.05, fL: footAt(1), fR: footAt(-1), aL: { to: lap(1), pole: [1, -0.4, -0.6] }, aR: { to: lap(-1), pole: [-1, -0.4, -0.6] } }; }
  else P = standPose(p);
  const deed = p.deed, tt = Math.max(T, 0);
  if (deed === 'look_at' && o.target) lookTo(P, p, o.target, ease((T - 0) / 0.35));
  else if (deed === 'hold_phone') { const ear = p.seed % 3 === 0, s = sideOf(P.yaw), f = fwdOf(P.yaw), base = V(P.x, (p.y || 0) + P.hip, P.z); P.phone = 1;
    if (ear) { const q = base.clone().add(V(0, D.waist + D.neck + D.eye - 0.02 * k, 0)).addScaledVector(s, -0.1 * k).addScaledVector(f, 0.02); P.aR = { to: q.toArray(), pole: [-0.6, -1, -0.2] }; P.hy = 0.1; }
    else { const q = base.clone().add(V(0, D.waist + 0.24 * k, 0)).addScaledVector(f, 0.24 * k).addScaledVector(s, -0.04); P.aR = { to: q.toArray(), pole: [-0.5, -1, -0.3], palm: [f.x, 0.6, f.z] }; if (!p.R.look.bag) P.aL = { to: q.clone().addScaledVector(s, 0.07).add(V(0, -0.03, 0)).toArray(), pole: [0.5, -1, -0.3] }; P.hp = 0.42; P.hy = 0; } }
  else if (deed === 'clap') { const s = sideOf(P.yaw), f = fwdOf(P.yaw), c = V(P.x, (p.y || 0) + P.hip + D.waist + 0.2 * k, P.z).addScaledVector(f, 0.3 * k), hz = 2.4 + 0.5 * hash(p.seed, 9), ph = hash(p.seed, 10), g = 0.02 + 0.09 * Math.abs(Math.sin(PI * (tt * hz + ph))) * ease(T / 0.2);
    P.aL = { to: c.clone().addScaledVector(s, g).toArray(), pole: [1, -1, -0.2] }; P.aR = { to: c.clone().addScaledVector(s, -g).toArray(), pole: [-1, -1, -0.2] }; P.hp = -0.05; P.mouth = 0.15; }
  else if (deed === 'laugh') { const hz = 3.6 + hash(p.seed, 11), u = ease(T / 0.3), b = Math.abs(Math.sin(PI * tt * hz)) * u; P.lean = 0.1 * b - 0.08 * u; P.lean2 = 0.06 * b; P.hp = -0.25 * u + 0.12 * b; P.mouth = 0.5 * u + 0.25 * b; P.blink = 0.7 * u; P.hip -= 0.01 * b;
    if (p.seed % 2) { const f = fwdOf(P.yaw); P.aL = { to: [P.x + f.x * 0.16 * k, (p.y || 0) + P.hip + D.waist + 0.08 * k, P.z + f.z * 0.16 * k], pole: [1, -1, -0.3] }; } }
  else if (deed === 'jump_back') { const u = clamp(T / 0.36), back = 0.28 * k * ease(u), f = fwdOf(P.yaw), air = Math.sin(PI * u) * 0.1 * k; P.x -= f.x * back; P.z -= f.z * back; for (const ft of [P.fL, P.fR]) { ft.x -= f.x * back; ft.z -= f.z * back; ft.y += air; } P.hip += air * 0.8; P.lean = -0.2 * Math.sin(PI * clamp(u * 1.2)) - 0.05 * u; P.aL = { sw: 0.9 * ease(T / 0.15), out: 0.5, el: 1.6 }; P.aR = { sw: 0.9 * ease(T / 0.15), out: 0.5, el: 1.6 }; P.mouth = 0.6 * ease(T / 0.15); P.hp = -0.15 * ease(T / 0.15); }
  else if (deed === 'duck') { const u = ease(T / 0.4), f = fwdOf(P.yaw), s = sideOf(P.yaw); P.hip -= 0.32 * k * u; P.lean = 0.5 * u; P.hp = 0.3 * u; const top = V(P.x, 0, P.z).addScaledVector(f, (0.25 + 0.2) * k * u), hy = (p.y || 0) + P.hip + (D.waist + D.neck + 0.2 * k) * Math.cos(0.5 * u) + 0.05; for (const [sg, a] of [[1, 'aL'], [-1, 'aR']]) P[a] = u > 0.05 ? { to: top.clone().addScaledVector(s, sg * 0.08 * k).add(V(0, hy, 0)).toArray(), pole: [sg, 0.2, -0.3] } : P[a];
    for (const [ft, sg] of [[P.fL, 1], [P.fR, -1]]) { ft.knee = [0, 0, 0]; void sg; } }
  else if (deed === 'point_at' && o.target) { lookTo(P, p, o.target, ease(T / 0.3)); const sh = V(P.x, (p.y || 0) + P.hip + D.waist + D.shY, P.z).addScaledVector(sideOf(P.yaw), -D.shW), d = V(...o.target).sub(sh).normalize(), u = ease(T / 0.3); P.aR = { to: sh.clone().addScaledVector(d, (D.up + D.fore) * (0.55 + 0.43 * u)).add(V(0, -0.35 * (1 - u), 0)).toArray(), pole: [-0.3, -1, 0.2] }; }
  if (p.R.look.child) { const f = fwdOf(P.yaw), s = sideOf(P.yaw), seat = V(P.x, (p.y || 0) + P.hip, P.z).addScaledVector(s, 0.13 * k).addScaledVector(f, 0.16 * k).add(V(0, 0.07 * k, 0)); P.aL = { to: seat.toArray(), pole: [1, -0.6, -0.4] }; }
  if (p.R.look.stick && !p.path) { const f = fwdOf(P.yaw), s = sideOf(P.yaw), tip = V(P.x, 0, P.z).addScaledVector(f, 0.3 * k).addScaledVector(s, -0.2 * k); P.stickAt = [tip.x, tip.z]; if (!P.aR.to || deed === 'look_at') P.aR = { to: tip.clone().add(V(0, (p.y || 0) + 0.82 * k, 0)).addScaledVector(f, -0.02).toArray(), pole: [-1, -0.3, -0.6] }; }
  if (p.R.look.stick && p.path) { const f = fwdOf(P.yaw), s = sideOf(P.yaw), tip = V(P.fR.x, 0, P.fR.z).addScaledVector(f, 0.12 * k).addScaledVector(s, -0.12 * k); P.stickAt = [tip.x, tip.z]; P.aR = { to: tip.clone().add(V(0, (p.y || 0) + 0.82 * k, 0)).toArray(), pole: [-1, -0.3, -0.6] }; }
  if (!frozenNow && REACT_ELIGIBLE.includes(deed) && p.reactKind && t >= (p.reactAt ?? 0)) reactPose(P, p, t);      // the reaction lies over the deed once its moment comes
  else if (!frozenNow && REACT_ELIGIBLE.includes(deed) && p.life) lifePose(P, p, t);      // before that moment (and where no reaction ever comes) he lives
  if (p.R.look.stick && !p.path && p.reactKind !== 'point') { const f = fwdOf(P.yaw), s = sideOf(P.yaw), tip = V(P.x, 0, P.z).addScaledVector(f, 0.3 * k).addScaledVector(s, -0.2 * k); P.stickAt = [tip.x, tip.z]; }
  if (P.blink === undefined || P.blink === 0) P.blink = blinkAt(t, p.seed); else P.blink = Math.max(P.blink, blinkAt(t, p.seed));
  return P;
}

// ---- the place: free floor, things a person may not stand in -------------------------------------------------------------------------------
export function solidsOf(root) {
  root.updateMatrixWorld(true); const out = [], floor = new THREE.Box3();
  const walk = o => { if (!o.visible || o.userData.nosolid === true && !o.userData.solids) return; if (o.userData.solids) { for (const b of o.userData.solids) out.push(b.clone().applyMatrix4(o.matrixWorld)); return; }
    if (o.isMesh && o.material && o.material.side !== THREE.BackSide) { const g = o.geometry; g.computeBoundingBox(); const b = g.boundingBox.clone().applyMatrix4(o.matrixWorld); if (/Plane/.test(g.type)) { if (b.max.y - b.min.y < 0.05 && b.min.y < 0.1) floor.union(b); } else if (!/Circle/.test(g.type)) out.push(b); }
    o.children.forEach(walk); };
  walk(root); return { boxes: out.filter(b => b.max.y > 0.05 && b.min.y < 1.85), floor };
}
// seats some places have (where people sit when asked to): x, z, the height of the seat, which way they face
export function seatsOf(name) {
  if (name === 'bus') { const out = [], gaps = [[3.525, 4.675], [-0.375, 0.775]], fl = 0; for (const x of [2.7, 1.85, 1.0, -0.65, -1.5, -2.35, -3.2, -4.05]) { out.push({ x: x - 0.06, z: -0.73, y: fl + 0.49, yaw: PI / 2 }); if (!gaps.some(([a, b]) => x > a - 0.3 && x < b + 0.3)) out.push({ x: x - 0.06, z: 0.73, y: fl + 0.49, yaw: PI / 2 }); } for (const z of [-0.8, -0.27, 0.27, 0.8]) out.push({ x: -5.02, z, y: fl + 0.49, yaw: PI / 2 }); return out.filter(s => !(Math.abs(s.x + 3.26) < 0.1 && s.z < 0)); }
  if (name === 'airport') return [0, 1, 3, 4].map(i => ({ x: -5.27, z: 2.8 + i * 0.62, y: 0.49, yaw: PI / 2 }));
  if (name === 'restaurant') return [...[-3.9, -3.3, -2.7, -2.1, -1.5].map(x => ({ x, z: 0.55, y: 0.51, yaw: 0 })), // the bench along the back wall
    { x: -0.78, z: 4.3, y: 0.47, yaw: PI / 2 }, { x: 0.78, z: 4.3, y: 0.47, yaw: -PI / 2 }, // the round table's two chairs
    { x: -4.32, z: 1.75, y: 0.47, yaw: PI / 2 }, { x: -0.48, z: 1.75, y: 0.47, yaw: -PI / 2 }, // the bench tables' outer chairs
    ...[2.0, 3.0, 4.0].map(z => ({ x: 3.3, z, y: 0.74, yaw: PI / 2 }))]; // the bar stools
  if (name === 'classroom') return [3.15, 4.65].flatMap(z => [-2.3, 0, 2.3].map(x => ({ x, z: z + 0.62, y: 0.47, yaw: PI })));
  if (name === 'car') return [{ x: -0.43, z: 2.02, y: 0.72, yaw: 0 }, { x: 0.43, z: 2.02, y: 0.72, yaw: 0 }, { x: -0.3, z: 1.02, y: 0.72, yaw: 0 }, { x: 0.3, z: 1.02, y: 0.72, yaw: 0 }];
  return [];
}
export const BUSY = new Set(['clap', 'duck', 'laugh']);
const FLOORY = {}, WALK = { street: [-22, 0, 22, 2.95] };      // where people stand and walk when nothing is said: the street's pavement, not its road
// how far a point lies inside the picture of camera c (null = no camera): depth and the screen place
function view(c, asp) { if (!c) return null; const cam = new THREE.PerspectiveCamera(c.fov, asp || 16 / 9, 0.05, 200); cam.position.set(...c.p); cam.lookAt(...c.look); cam.updateMatrixWorld(true); return { cam, fwd: V(...c.look).sub(V(...c.p)).normalize(), p: V(...c.p), tan: Math.tan(c.fov * PI / 360), asp: asp || 16 / 9 }; }

// ---- crowd(): one call places them --------------------------------------------------------------------------------------------------------
// o: {place: K (a place), name: its name, n (<= 30), seed, where: 'all' | 'back' | [x0, z0, x1, z1] | spot name, deed, from, to ([x, z] or 'left'/'right'), target: [x,y,z],
//     t0 (when the deed starts), stagger (s between one and the next), freeze: [t0, t1], actors: [{x, z, head:[x,y,z]}], view: {p, look, fov}, asp, front: true (may stand nearer than the actors), speed}
export function crowd(o = {}) {
  const n = Math.min(o.n ?? 12, 30), seed = o.seed ?? 1, K = o.place, name = o.name || '', r = rng(seed * 17 + 5), y0 = o.y ?? FLOORY[name] ?? 0;
  const S = K ? solidsOf(K.root) : { boxes: [], floor: new THREE.Box3(V(-10, 0, -10), V(10, 0, 10)) }, actors = o.actors || Object.values(o.spots || {}), vw = view(o.view, o.asp), aDepth = vw && actors.length ? Math.min(...actors.map(a => V(a.x, 1.5, a.z).sub(vw.p).dot(vw.fwd))) : -1e9;      // never nearer than the nearest actor; and before no actor's face (below)
  // no two alike in one picture: o.taken carries the people of the other crowds of the same picture (kinds first, then looks)
  const taken = o.taken || { kinds: new Map(), looks: [] }, perm = Array.from({ length: KINDS.length }, (_, i) => i).sort((a, b) => hash(seed, a, 3) - hash(seed, b, 3)), looks = [];
  for (let i = 0; looks.length < n && i < 600; i++) { let kind = perm[i % KINDS.length]; if (o.kinds) kind = o.kinds[looks.length % o.kinds.length]; if (o.deed === 'sit' && (KINDS[kind].child || KINDS[kind].stick)) continue;
    const one = q => KINDS[q].child || KINDS[q].stick || KINDS[q].phones, open = q => !(one(q) && (taken.kinds.get(q) || (o.deed === 'sit' && !KINDS[q].phones))), fewest = Math.min(...KINDS.map((_, q) => open(q) ? taken.kinds.get(q) || 0 : 1e9)); if (!o.kinds && (taken.kinds.get(kind) || 0) > fewest) continue;
    const L = lookOf(kind, seed * 1000 + i, { plum: o.plum ?? (o.light === 'night' || !!K?.inside) }); if (o.hairs) L.hairKind = o.hairs[looks.length % o.hairs.length]; const sg = sign(L), clash = taken.looks.some(q => sign(q) === sg || q.kind === L.kind && (q.topI === L.topI || q.hairI === L.hairI || one(kind))); if (clash) continue;
    taken.looks.push(L); taken.kinds.set(kind, (taken.kinds.get(kind) || 0) + 1); looks.push(L); }
  const busy = BUSY.has(o.deed); if (busy) looks.forEach(L => { L.bag = false; });   // a hand that claps, ducks or laughs holds no bag (the phone is the right hand's; the bag hangs in the left)
  const rgbD = (a, b) => Math.hypot(...[1, 3, 5].map(i => parseInt(a.slice(i, i + 2), 16) - parseInt(b.slice(i, i + 2), 16)));
  { const pool = (o.plum ?? (o.light === 'night' || !!K?.inside)) ? TOPS.concat(TOPS_PLUM) : TOPS;      // neighbours (placed in groups, in this order) never share a top colour
    looks.forEach((L, i) => { let ix = pool.indexOf(L.col); while (ix >= 0 && (looks[i - 1]?.col === pool[ix] || looks[i - 2]?.col === pool[ix])) { ix = (ix + 1) % pool.length; L.col = pool[ix]; L.topI = ix; } });
    looks.forEach(L => { let ix = pool.indexOf(L.col); while (ix >= 0 && rgbD(L.col[0], L.skin) < 46) { ix = (ix + 1) % pool.length; L.col = pool[ix]; L.topI = ix; } });      // a top the colour of his skin reads as a bare chest: step round the palette (27 Dec 2026; placed neighbours are settled again below)
    const pats = busy ? PATTERNS.filter(x => x !== 'bag') : PATTERNS; let patN = Math.floor(hash(seed, 55) * pats.length);
    looks.forEach((L, i) => { if (i % 3) return; L.pattern = pats[patN % pats.length]; let pc = PAT_COLS[(patN * 2 + (seed | 0)) % PAT_COLS.length]; if (pc[0] === L.col[0]) pc = PAT_COLS[(patN * 2 + (seed | 0) + 1) % PAT_COLS.length]; L.patCol = pc; if (L.pattern === 'bag') L.bag = true; patN++; });
    if (!busy && looks.length >= 4 && !looks.some(L => L.bag)) { const q = looks.find(L => !L.child && !L.stick); if (q) q.bag = true; }      // somebody carries something, to drop it
    const lifeLists = { stand: ['talk', 'read', 'drink', 'clock', 'oneleg', 'talk'], sit: ['talk', 'read', 'drink', 'clock', 'oneleg', 'talk'], walk_by: ['carry', 'drink', 'clock', 'talk', 'talk', 'read'], queue: ['talk', 'read', 'drink', 'clock', 'carry', 'talk'] };      // a box is carried through (walk_by/queue), not stood with
    const list = lifeLists[o.deed || 'stand'], off = list ? Math.floor(hash(seed, 56) * list.length) : 0;
    looks.forEach((L, i) => { L.life = list ? list[(i + off) % list.length] : null; if (L.life === 'carry' && (L.child || L.stick)) L.life = 'talk'; if (L.life === 'carry') { L.carryBox = true; L.bag = true; } }); }
  const people = looks.map((L, i) => ({ i, R: buildPerson(L), seed: seed * 1000 + i + 0.5, armsKind: L.child || L.bag ? 0 : Math.floor(hash(seed, i, 7) * ARMS.length), y: y0, o, deed: o.deed || 'stand', life: L.life || null, delay: (o.t0 || 0) + (o.stagger ?? 0.16) * i + 0.08 * hash(seed, i, 8), freeze: o.freeze || (o.deed === 'freeze' ? [o.at ?? 1, o.until ?? 3] : null) }));
  const IN = K?.inside, free = (x, z, rad, others = [], ar = 0.75) => { if (IN && (x < IN[0] + rad || x > IN[1] - rad || z < IN[4] + rad || z > IN[5] - rad)) return false;      // a room ends at its walls (27 Dec 2026: some stood behind them)
    if (S.floor.max.x > S.floor.min.x && (x < S.floor.min.x + rad || x > S.floor.max.x - rad || z < S.floor.min.z + rad || z > S.floor.max.z - rad)) return false;
    for (const b of S.boxes) { if (b.max.y < y0 + 0.05 || b.min.y > y0 + 1.85) continue; const dx = Math.max(b.min.x - x, 0, x - b.max.x), dz = Math.max(b.min.z - z, 0, z - b.max.z); if (Math.hypot(dx, dz) < rad) return false; }
    for (const a of actors) if (Math.hypot(a.x - x, a.z - z) < Math.max(ar, a.room || 0)) return false; for (const q of others) if (Math.hypot(q[0] - x, q[1] - z) < 0.62) return false; for (const q of o.avoid || []) if (Math.hypot(q[0] - x, q[1] - z) < 0.6) return false;
    if (o.paths && !['queue', 'walk_by'].includes(o.deed || 'stand')) for (const [a, b] of o.paths) { const vx = b[0] - a[0], vz = b[1] - a[1], l2 = vx * vx + vz * vz || 1, tt = Math.max(0, Math.min(1, ((x - a[0]) * vx + (z - a[1]) * vz) / l2)); if (Math.hypot(x - (a[0] + vx * tt), z - (a[1] + vz * tt)) < 0.8) return false; }      // an actor who travels: nobody stands in his way (a queue or a crossing walker is timed, not placed)
    if (vw) { const d = V(x, 1.5, z).sub(vw.p).dot(vw.fwd); if (d < 2.2) return false; if (!o.front && !o.inLine && d < aDepth + 0.35) return false; if (!o.front) for (const f of faces) { if (d >= f.d + 0.3) continue; for (const h of [0.9, 1.3, 1.7]) { const q = V(x, y0 + h, z).project(vw.cam), rr = 0.3 / (d * vw.tan); if (Math.abs(q.x - f.s.x) * vw.asp < f.r + rr && Math.abs(q.y - f.s.y) < f.r + rr) return false; } } }
    return true; };
  const faces = vw ? actors.map(a => { const p = V(a.x, y0 + 1.55, a.z), d = p.clone().sub(vw.p).dot(vw.fwd); return { d, s: p.clone().project(vw.cam), r: 0.16 / (Math.max(d, 0.5) * vw.tan) }; }) : [];
  const inView = (x, z) => { if (!vw) return true; const q = V(x, (y0 || 0) + 1.2, z).project(vw.cam); return Math.abs(q.x) < 1.05 && Math.abs(q.y) < 1.1 && q.z < 1; };
  let rect = Array.isArray(o.where) ? o.where : null; if (!rect && typeof o.where === 'string' && K?.spots?.[o.where]) { const s = K.spots[o.where]; rect = [s.x - 2, s.z - 1.5, s.x + 2, s.z + 1.5]; }
  if (!rect) rect = WALK[name] || (S.floor.max.x > S.floor.min.x ? [S.floor.min.x, S.floor.min.z, S.floor.max.x, S.floor.max.z] : [-6, 0, 6, 6]);
  const deed = o.deed || 'stand';
  if (deed === 'sit') { const seats = (o.seats || seatsOf(name)).filter(s => actors.every(a => Math.hypot(a.x - s.x, a.z - s.z) > 0.6)).sort((a, b) => hash(seed, a.x, a.z) - hash(seed, b.x, b.z)); people.splice(seats.length); people.forEach((p, i) => { p.seat = seats[i]; p.x = seats[i].x; p.z = seats[i].z; p.yaw = seats[i].yaw; p.deed = 'sit'; p.y = y0; }); }
  else if (deed === 'walk_by' || (deed === 'freeze' && (o.from || o.base === 'walk_by' || !o.base))) walkers(people, o, free, rect, vw, y0, r);
  else if (deed === 'queue') { o.inLine = 1; queuers(people, { ...o, actors }, free, K); }      // a queue stands in line with the actors in it: only their faces are kept free
  else { const pts = [...(o.avoid || [])];
    // PEOPLE STAND IN TWOS AND THREES WITH GAPS (27 Dec 2026): groups round a centre, never a line at equal distances (a queue is a queue, above).
    const sizes = []; { let rem = people.length, three = hash(seed, 61) > 0.5;
      while (rem > 0) { if (rem === 4) { sizes.push(2, 2); break; } let sz = rem === 1 ? 1 : rem === 2 ? 2 : rem === 3 ? 3 : (three ? 3 : 2); three = !three; sizes.push(sz); rem -= sz;
        if (rem === 1) { if (sizes[sizes.length - 1] === 2) sizes[sizes.length - 1] = 3; else { sizes[sizes.length - 1] = 2; sizes.push(2); } rem = 0; } } }
    const cand = []; for (let gx = 0, x = rect[0] + 0.7; x <= rect[2] - 0.3; x += 2.05, gx++) for (let gz = 0, z = rect[1] + 0.65 + (gx % 2) * 0.9; z <= rect[3] - 0.2; z += 1.95, gz++) cand.push([x + (hash(seed, gx, gz, 67) - 0.5) * 0.6, z + (hash(seed, gz, gx, 68) - 0.5) * 0.6]);
    if (!cand.length) cand.push([(rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2]);
    cand.sort((a, b) => hash(seed, a[0], a[1], 69) - hash(seed, b[0], b[1], 69));
    const candIn = cand.filter(c => inView(c[0], c[1])), candOut = cand.filter(c => !inView(c[0], c[1]));      // in the placed-for view first, as the random spots were
    const anchors = [], placed = new Set(); let ci = 0;
    const anySpot = p => { let ok = null; for (let tries = 0; tries < 300 && !ok; tries++) { const x = rect[0] + (rect[2] - rect[0]) * r(), z = rect[1] + (rect[3] - rect[1]) * r(); if (free(x, z, 0.3, pts) && (tries > 200 || inView(x, z))) ok = [x, z]; } if (!ok) { p.out = 1; return false; } pts.push(ok); p.x = ok[0]; p.z = ok[1]; return true; };
    let base = 0;
    sizes.forEach((sz, gi) => {
      let anchor = null;
      while (ci < candIn.length + candOut.length && !anchor) { const c = ci < candIn.length ? candIn[ci] : candOut[ci - candIn.length]; ci++; if (free(c[0], c[1], 0.3, pts) && anchors.every(a => Math.hypot(a[0] - c[0], a[1] - c[1]) >= 1.85)) anchor = c; }
      if (!anchor) for (let tries = 0; tries < 240 && !anchor; tries++) { const x = rect[0] + (rect[2] - rect[0]) * r(), z = rect[1] + (rect[3] - rect[1]) * r(); if (free(x, z, 0.3, pts) && anchors.every(a => Math.hypot(a[0] - x, a[1] - z) >= 1.4) && (tries > 160 || inView(x, z))) anchor = [x, z]; }
      if (!anchor) { for (let mi = 0; mi < sz; mi++) { const p = people[base + mi]; if (p && !placed.has(p) && anySpot(p)) { p.group = -1 - gi; placed.add(p); } } base += sz; return; }
      anchors.push(anchor); const baseA = hash(seed, gi, 62) * 2 * PI;
      for (let mi = 0; mi < sz; mi++) { const p = people[base + mi]; if (!p) continue; let ok = null;
        const rad0 = 0.48 + 0.42 * hash(seed, gi * 10 + mi, 65);
        for (let mt = 0; mt < 140 && !ok; mt++) { const ang = baseA + mi * (2.0 + 0.9 * hash(seed, gi * 10 + mi, 63)) + (hash(seed, gi, 100 + mt) - 0.5) * (mt > 80 ? 3.4 : 1.1);
          const rad = rad0 * (mt > 80 ? 1.45 : 1);
          const x = anchor[0] + Math.cos(ang) * rad, z = anchor[1] + Math.sin(ang) * rad;
          if (free(x, z, 0.3, pts)) ok = [x, z]; }
        if (!ok) { p.out = 1; continue; }
        pts.push(ok); p.x = ok[0]; p.z = ok[1]; p.group = gi; p.facePt = [anchor[0], 1.5, anchor[1]]; placed.add(p); }
      base += sz; });
    for (const p of people) if (!placed.has(p) && !p.out) anySpot(p);      // any straggler the groups could not take: his own spot, as before
    for (const p of people) { if (p.out) continue;
      const tc = vw ? vw.p : V(0, 0, 10), face = Math.atan2(tc.x - p.x, tc.z - p.z), h = hash(seed, p.i, 4);
      p.yaw = face + (h < 0.2 ? (h - 0.1) * 3 : h < 0.55 ? (h < 0.375 ? 1 : -1) * (1.3 + h) : h < 0.75 ? PI + (h - 0.65) * 4 : (h - 0.85) * 6); }
    { const targetPt = o.target || o.react?.target || null, byG = new Map();
      for (const p of people) if (!p.out && p.group >= 0) { if (!byG.has(p.group)) byG.set(p.group, []); byG.get(p.group).push(p); }
      for (const mem of byG.values()) { if (mem.length < 2) continue;
        const cx = mem.reduce((s, p) => s + p.x, 0) / mem.length, cz = mem.reduce((s, p) => s + p.z, 0) / mem.length;
        for (const p of mem) { let fx = targetPt ? targetPt[0] : cx, fz = targetPt ? targetPt[2] : cz;
          if (!targetPt && Math.hypot(fx - p.x, fz - p.z) <= 0.2) { const near = mem.filter(q => q !== p).sort((a2, b2) => Math.hypot(a2.x - p.x, a2.z - p.z) - Math.hypot(b2.x - p.x, b2.z - p.z))[0]; if (near) { fx = near.x; fz = near.z; } }
          if (Math.hypot(fx - p.x, fz - p.z) > 0.15) p.yaw = Math.atan2(fx - p.x, fz - p.z) + (hash(seed, p.i, 66) - 0.5) * 0.5;
          p.facePt = targetPt ? [targetPt[0], targetPt[1] ?? 1.4, targetPt[2]] : [fx, 1.5, fz]; } } }
    // two who stand near each other turn to each other, as people who talk (only the ungrouped: a group's faces are settled above)
    for (let i = 0; i < people.length; i++) { const a = people[i]; if (a.pair || a.out || a.group >= 0) continue; for (let j = i + 1; j < people.length; j++) { const b = people[j]; if (b.pair || b.out || b.group >= 0 || hash(seed, i, j) > 0.7) continue; const d = Math.hypot(a.x - b.x, a.z - b.z); if (d < 1.25) { a.yaw = Math.atan2(b.x - a.x, b.z - a.z) + 0.25; b.yaw = Math.atan2(a.x - b.x, a.z - b.z) - 0.25; a.pair = b.pair = 1; a.facePt = [b.x, 1.5, b.z]; b.facePt = [a.x, 1.5, a.z]; break; } } }
    // nobody alone stands in a room with his face to its wall (K.inside: its own walls; the front is open): he turns to the middle of it
    if (K?.inside) { const [x0, x1, , , z0, z1] = K.inside; for (const p of people) { if (p.pair || p.out) continue; const x = p.x + Math.sin(p.yaw) * 0.9, z = p.z + Math.cos(p.yaw) * 0.9; if (x < x0 || x > x1 || z < z0) p.yaw = Math.atan2((x0 + x1) / 2 - p.x, (z0 + z1) / 2 - p.z); } }
    for (let i = people.length - 1; i >= 0; i--) if (people[i].out) people.splice(i, 1);
  }
  { // no two neighbours in the same colour, whatever the deed (seated and queueing neighbours too, 27 Dec 2026): swap a clash with a faraway person (his vertex colours follow)
    const pool = (o.plum ?? (o.light === 'night' || !!K?.inside)) ? TOPS.concat(TOPS_PLUM) : TOPS;
    const posOf = people.map(p => { if (p.seat || !p.path) return [p.x || 0, p.z || 0]; const Q = poseAt(p, (o.t0 || 0) + 1); return [Q.x, Q.z]; });
    const recolour = (p, entry) => { const R = p.R, swap = (arr, a, b) => { const ca = C(a), cb = C(b); for (let t = 0; t < arr.length; t += 3) if (arr[t] === ca.r && arr[t + 1] === ca.g && arr[t + 2] === ca.b) { arr[t] = cb.r; arr[t + 1] = cb.g; arr[t + 2] = cb.b; } };
      const old = p.R.look.col; swap(R.C, old[0], entry[0]); swap(R.S, old[1], entry[1]); p.R.look.col = entry; p.R.look.topI = TOPS.concat(TOPS_PLUM).indexOf(entry); };
    const dist = (i, j) => Math.hypot(posOf[i][0] - posOf[j][0], posOf[i][1] - posOf[j][1]);
    const neighCols = i => new Set(people.map((q, j) => j !== i && !q.out && dist(i, j) < 1.35 ? q.R.look.col[0] : null).filter(Boolean));
    for (let i = 0; i < people.length; i++) for (let j = i + 1; j < people.length; j++) { const a = people[i], b = people[j];
      if (a.out || b.out || dist(i, j) >= 1.35 || a.R.look.col[0] !== b.R.look.col[0]) continue;
      const mine = neighCols(i);
      let done = false;
      for (let qi = 0; qi < people.length; qi++) { const q = people[qi]; if (done || qi === i || q.out || dist(i, qi) < 2.2 || mine.has(q.R.look.col[0]) || neighCols(qi).has(a.R.look.col[0]) || rgbD(q.R.look.col[0], a.R.look.skin) < 46 || rgbD(a.R.look.col[0], q.R.look.skin) < 46) continue;
        const entry = a.R.look.col; recolour(a, q.R.look.col); recolour(q, entry); done = true; }
      if (!done) { let ix = pool.indexOf(a.R.look.col); for (let t = 0; t < pool.length && !done; t++) { const e2 = pool[(ix + 1 + t) % pool.length]; if (!mine.has(e2[0]) && rgbD(e2[0], a.R.look.skin) >= 46) { recolour(a, e2); done = true; } } } }
  }
  if ((deed === 'stand' || deed === 'sit' || deed === 'walk_by' || deed === 'queue') && o.react) applyReact(people, o.react, seed);
  else for (const p of people) { p.reactKind = null; p.reactAt = null; p.reactRank = -1; }
  // walkers and queuers turned to their walk / the head of the queue keep their yaw; group faces stand }
  const skin = new Skin(people.map(p => p.R), { name: 'crowd' }), J = [];
  const at = t => { people.forEach((p, k) => { p.P = poseAt(p, t); J[k] = poseBones(skin.mats[k], p.R, p.P); }); skin.commit(); return J; };
  const made = { root: skin.root, skin, people, at, joints: J, solids: S, y0, seed }; ALL.push(made); return made;
}
// walkers: lanes behind the actors, across the picture, half each way; or along from -> to; feet put down step by step
function walkers(people, o, free, rect, vw, y0, r) {
  const speed = o.speed ?? 1.15, sMax = 0.5, span = o.span ?? 30, lanes = [];
  const seg = (a, b) => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(2, Math.ceil(l / 0.25)); for (let i = 0; i <= n; i++) { const x = a[0] + (b[0] - a[0]) * i / n, z = a[1] + (b[1] - a[1]) * i / n; if (!free(x, z, 0.28, [], 0.5)) return false; } return true; };
  if (o.from && o.to) { const a = o.from, b = o.to, d = [b[0] - a[0], b[1] - a[1]], l = Math.hypot(...d), sx = -d[1] / l, sz = d[0] / l; for (const off of [0, 0.6, -0.6, 1.2, -1.2]) { const A = [a[0] + sx * off, a[1] + sz * off], Bp = [b[0] + sx * off, b[1] + sz * off]; if (seg(A, Bp)) lanes.push([A, Bp]); } if (!lanes.length) { people.splice(0); return; } }
  else { const x0 = rect[0] + 0.3, x1 = rect[2] - 0.3; for (let z = rect[1] + 0.4; z < rect[3] - 0.3 && lanes.length < 4; z += 0.3) { if (!lanes.every(l => Math.abs(l[0][1] - z) > 0.55)) continue; let best = null, run = null;
      for (let x = x0; x <= x1 + 1e-9; x += 0.25) { if (free(x, z, 0.28, [], 0.5)) { run = run || [x, x]; run[1] = x; if (!best || run[1] - run[0] > best[1] - best[0]) best = [...run]; } else run = null; }
      if (best && best[1] - best[0] >= 2.5) { const A = [best[0], z], Bp = [best[1], z]; lanes.push(lanes.length % 2 ? [Bp, A] : [A, Bp]); } }
    if (!lanes.length) { people.splice(0); return; } }
  const per = Math.ceil(people.length / lanes.length);
  people.forEach((p, i) => { const lane = lanes[i % lanes.length], j = Math.floor(i / lanes.length), L = pathLen(lane), gap = Math.max(L / per, 1.3), t0 = (o.t0 || 0) - j * gap / speed - hash(p.seed, 21) * 0.5 - (o.from ? 0 : L * hash(o.seed || 1, i % lanes.length, 22) / speed * 0.5);
    p.path = lane; p.moves = [{ t0, t1: t0 + L / speed, d0: 0, d1: L }]; p.steps = stepsOf(p.moves, sMax * p.R.D.k, i % 2); p.hideOut = 1; p.x = lane[0][0]; p.z = lane[0][1]; p.yaw = 0; p.hy = (hash(p.seed, 23) - 0.5) * 0.4; });
  void vw; void y0; void r; void span;
}
// a queue: one behind the other along from -> to (head first), 0.72 m apart; every few seconds all move up one place
function queuers(people, o, free, K) {
  const a = o.from || (K?.spots?.queue ? [K.spots.queue.x - 1.2, K.spots.queue.z] : [0, 2]), b = o.to || [a[0] + 8, a[1]], d = [b[0] - a[0], b[1] - a[1]], l = Math.hypot(...d), u = [d[0] / l, d[1] / l], gap = o.gap ?? 0.72, every = o.every ?? 3.2, act = o.actors || [];
  const slots = []; for (let k = 0; slots.length < people.length + act.length && k < 40; k++) { const x = a[0] + u[0] * gap * k, z = a[1] + u[1] * gap * k, byActor = act.some(q => Math.hypot(q.x - x, q.z - z) < 0.45); if (byActor) { slots.push('A'); continue; } if (!free(x, z, 0.25, [], 0.45)) break; slots.push(k); }
  const mine = slots.filter(x => x !== 'A'); people.splice(mine.length); const firstA = slots.indexOf('A'), front = firstA < 0 ? slots.length : firstA;
  // who leaves the head: forward on along the line if the floor is free, else a step aside; each one who leaves to a place of their own
  const exitOf = m => { const f = 1.3 + 0.75 * m; if ([0.4, 0.8, f].every(s => free(a[0] - u[0] * s, a[1] - u[1] * s, 0.25, [], 0.45))) return [a[0] - u[0] * f, a[1] - u[1] * f]; for (const sg of m % 2 ? [-1, 1] : [1, -1]) { const e = [a[0] - u[0] * (0.3 + 0.7 * m) - u[1] * sg * 0.9, a[1] - u[1] * (0.3 + 0.7 * m) + u[0] * sg * 0.9]; if (free(e[0], e[1], 0.25, [], 0.45)) return e; } return [a[0] - u[0] * f, a[1] - u[1] * f]; };
  const Lq = Math.hypot(b[0] - a[0], b[1] - a[1]), moveUps = Math.min(o.moves ?? 3, front);
  people.forEach((p, i) => { const k = mine[i], d0 = Lq - gap * k, moves = [], path = [[b[0], b[1]], [a[0], a[1]], k < moveUps ? exitOf(k) : [a[0] - u[0], a[1] - u[1]]], Lx = pathLen(path) - Lq; p.slot = k;
    if (k < front) for (let m = 0; m < moveUps; m++) { const ts = (o.t0 || 0) + 1.0 + m * every + 0.25 * k + 0.1 * hash(p.seed, 31), pos = k - m; if (pos < 0) break; const from = Lq - gap * pos, to = pos === 0 ? Lq + Lx : from + gap; moves.push({ t0: ts, t1: ts + (pos === 0 ? 1.8 : 1.1), d0: from, d1: to, ease: 1 }); }
    if (!moves.length) moves.push({ t0: -1, t1: -0.5, d0, d1: d0 });
    p.path = path; p.moves = moves; p.steps = stepsOf(moves, 0.42 * p.R.D.k, i % 2); p.x = a[0]; p.z = a[1]; p.hy = (hash(p.seed, 32) - 0.5) * 0.5; });
}

// ---- stills for the eye: node run.mjs scene=people_crowd out=DIR [what=street,bus,airport,dog] [t=seconds] [n=20] [strip=walk_by] -------------
export async function film(R, W, H, grab, q, log) {
  const { sun, aim } = await import('./look.js'), { person } = await import('./people.js'), STAND = (await import('./look.js')).stand;
  const shots = { street: { place: 'street', view: 'front', light: q.light || 'day', who: ['you', 'nina'], spots: ['b', 'c'], crowd: { n: +(q.n || 20), deed: q.deed || 'mixed' } },
    bus: { place: 'bus', view: 'front', light: 'day', who: ['you', 'nina'], spots: ['aisle1', 'mid_door'], crowd: { n: 30, deed: 'sit+stand' } },
    airport: { place: 'airport', view: 'front', light: 'day', who: ['you', 'nina'], spots: ['queue', 'desk'], crowd: { n: 14, deed: 'queue' } },
    office: { place: 'office', view: 'front', light: 'day', who: ['you'], spots: ['clock'], crowd: { n: 10, deed: 'mixed' } },
    look_at: { place: 'street', view: 'front', light: 'day', who: ['you', 'nina'], spots: ['b', 'c'], crowd: { n: 12, deed: 'look_at' } },
    freeze: { place: 'street', view: 'front', light: 'day', who: ['you', 'nina'], spots: ['b', 'c'], crowd: { n: 12, deed: 'freeze' } },
    walk_by: { place: 'street', view: 'front', light: 'day', who: ['you'], spots: ['b'], crowd: { n: 8, deed: 'walk_by' } },
    evening: { place: 'street', view: 'left', light: 'evening', who: ['you', 'nina'], spots: ['b', 'c'], crowd: { n: 20, deed: 'mixed' } },
    close: { place: 'street', view: 'front', light: 'day', who: ['you'], spots: ['c'], crowd: { n: 7, deed: 'stand', kinds: [3, 4, 5, 6, 9, 13, 1], where: [-6.5, 0.3, -2.0, 1.0] } },
    backs: { place: 'street', view: 'front', light: 'day', who: [], spots: [], cam: { p: [-1.2, 1.62, 5.2], look: [-1.2, 1.45, 1.2], fov: 30 }, crowd: { n: 8, deed: 'stand', kinds: [0, 1, 8, 3, 4, 11, 2, 9], hairs: ['crop', 'long', 'bob', 'tail', 'bun', 'afro', 'bald', 'cap'], where: [-3.6, 0.9, 1.2, 2.2], away: 1 } } };   // the backs of heads: half from behind, half three-quarter
  for (const key of (q.what || 'street').split(',')) { const S = shots[key]; if (!S) continue;
    const { place } = await import(`./place_${S.place}.js`), K = place(), sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(35, W / H, 0.05, 200); sc.add(K.root);
    const c = { ...K.views[S.view], ...(S.cam || {}), ...(q.cam ? JSON.parse(q.cam) : {}) }, men = S.who.map((nm, i) => { const f = person(nm); sc.add(f.root); f.reset(); f.at = K.spots[S.spots[i]]; return f; });
    const actors = men.map(f => ({ x: f.at.x, z: f.at.z })), base = { place: K, name: S.place, view: c, asp: W / H, actors, seed: +(q.seed || 3) }, parts = [];
    const d = S.crowd.deed, n = S.crowd.n;
    if (d === 'mixed') { const a = Math.round(n * 0.4), b = Math.round(n * 0.15); base.taken = { kinds: new Map(), looks: [] }; parts.push(crowd({ ...base, n: a, deed: 'stand', where: 'all' })); parts.push(crowd({ ...base, seed: base.seed + 2, n: b, deed: 'hold_phone', where: 'all', avoid: parts.flatMap(c => c.people.map(p => [p.x, p.z])) })); parts.push(crowd({ ...base, seed: base.seed + 1, n: n - a - b, deed: 'walk_by' })); }
    else if (d === 'sit+stand') { base.taken = { kinds: new Map(), looks: [] }; parts.push(crowd({ ...base, n: 22, deed: 'sit' })); parts.push(crowd({ ...base, seed: base.seed + 1, n: 8, deed: 'stand', where: [-4.6, -0.35, 1.4, 0.35] })); }
    else if (d === 'queue') { base.taken = { kinds: new Map(), looks: [] }; parts.push(crowd({ ...base, n, deed: 'queue', from: [-1.6, 3.65], to: [3.8, 3.65] })); parts.push(crowd({ ...base, seed: base.seed + 2, n: 6, deed: 'stand', where: [-5, 1.6, 5, 3.0] })); }
    else if (d === 'look_at' || d === 'point_at') parts.push(crowd({ ...base, n, deed: d, target: [actors[0].x, 1.6, actors[0].z], t0: 0.2, stagger: 0.14 }));
    else if (d === 'freeze') parts.push(crowd({ ...base, n, deed: 'freeze', at: 1.2, until: 2.4 }));
    else if (S.crowd.kinds) parts.push(crowd({ ...base, n, deed: d, kinds: S.crowd.kinds, hairs: S.crowd.hairs, where: S.crowd.where, front: S.crowd.away }));
    if (S.crowd.away) parts.forEach(cr => cr.people.forEach((p, i) => { p.yaw = Math.atan2(p.x - c.p[0], p.z - c.p[2]) + (i % 2 ? 0.75 : 0); }));
    else parts.push(crowd({ ...base, n, deed: d, target: [actors[0].x, 1.6, actors[0].z] }));
    if (q.nocrowd) parts.length = 0; parts.forEach(p => sc.add(p.root));      // nocrowd=1: the same picture without them, to measure what they cost
    const times = q.strip ? Array.from({ length: +(q.frames || 8) }, (_, i) => (+q.t || 0) + i * (+q.step || 1) / 25) : [+(q.t ?? 1.5)];
    for (const [ti, t] of times.entries()) { K.reset(); const l = K.light(S.light); K.see(S.view); K.update(t); sc.background = new THREE.Color(l.back); aim(L, l.key, c, W / H); U.uPx.value = 3.4; U.uPxRoom.value = 2.2; for (const f of men) { f.eye = V(...c.p); f.apply(STAND(f.at)); }
      parts.forEach(p => p.at(t)); cam.position.set(...c.p); cam.fov = c.fov; cam.updateProjectionMatrix(); cam.lookAt(...c.look); R.render(sc, cam);
      await grab(`${key}${q.strip ? '_' + String(ti).padStart(2, '0') : ''}.jpg`, 0.9); log(`${key} t=${t.toFixed(2)}: calls ${R.info.render.calls}, triangles ${R.info.render.triangles}, people ${parts.reduce((s, p) => s + p.people.length, 0)}`); }
  }
}

// A crowd figure is made for the distance: beside the cast it looks like a doll. So it never stands nearer to the camera than the person the picture is about and is never taller in it;
// in a picture without a person of the cast it is at most half the picture high. crowdNear counts those who break it: [how many, the highest of them, the measure], or null
const ALL = []; export const NEAR_MOST = 0.5;
const heightIn = (c, m, asp) => { const b = personBox(c, m, asp); return !b || b[1] < 0.02 || b[0] > 0.98 || b[3] < 0.02 || b[2] > 0.98 ? 0 : b[3] - b[2]; };
// does this figure stand before the person and higher than they in the picture? no person: is it over half the picture high?
export const tooNear = (c, q, m, asp) => { const h = heightIn(c, q, asp), d = p => Math.hypot(p.x - c.p[0], p.z - c.p[2]), most = m && heightIn(c, m, asp); return most ? h > 1.08 * most && d(q) < d(m) : h > NEAR_MOST; };
export const crowdNear = (c, cast, asp) => {
  const m = cast.reduce((a, b) => !a || heightIn(c, b, asp) > heightIn(c, a, asp) ? b : a, null), most = (m && heightIn(c, m, asp)) || NEAR_MOST, drawn = ALL.filter(k => { for (let o = k.root; o; o = o.parent) if (!o.visible) return false; return true; });
  const high = drawn.flatMap(k => k.people.filter(p => p.P && !p.hidden && !p.P.hidden).map(p => ({ x: p.P.x + k.root.position.x, z: p.P.z + k.root.position.z, y: (p.P.y || 0) + k.root.position.y, k: p.R.D.k })).filter(q => tooNear(c, q, m, asp)).map(q => heightIn(c, q, asp)));
  return high.length ? [high.length, +Math.max(...high).toFixed(2), +most.toFixed(2)] : null; };

// ---- the scene file asks in plain words, as it asks for actors (paper.js): crowd: [{n, deed, where, target, from, to, seed}], animals: [{animal, action, spot, near, leash, target, from, to, barks}]
// on the scene (for every shot, placed once from the place's front view, so nobody jumps at a cut) or on a shot (placed for that shot's camera).
// A name (a person of the scene, a spot of the place) stands for its place; 'near: nina' puts an animal at her side; 'leash: nina' ties it to her right hand.
export async function stageExtras(P, K, sc) {
  const live = { F: null }, shots = P.shots || [], anyAnimal = !!(P.animals || shots.some(s => s.animals)), AN = anyAnimal ? await import('./animals.js') : null, made = {};
  const stillRuns = []; { let r0 = null; for (const s of shots) { if (s.still_world) { if (!r0) r0 = [s.from / (P.fps || 25), s.to / (P.fps || 25)]; else r0[1] = s.to / (P.fps || 25); } else if (r0) { stillRuns.push(r0); r0 = null; } } if (r0) stillRuns.push(r0); }
  const warpWorld = t => { let off = 0; for (const [a, b] of stillRuns) { if (t > a && t < b) return a - off; if (t >= b) off += b - a; } return t - off; };      // a still world: the crowd and the animals stand in the run's moment, and go on from there after it
  const spotsUsed = [...new Set(shots.flatMap(s => (s.who || []).flatMap(p => [p.spot, p.to_spot]).filter(Boolean)))].map(n => K.spots[n]).filter(Boolean), name = String(P.place || '').toLowerCase();
  const point = (s, w, F) => { if (Array.isArray(w)) return w.length === 2 ? [w[0], 1.2, w[1]] : w; if (F && F[w]?.J) return F[w].J.headPos.toArray(); const p = (s?.who || []).find(q => q.person === w); const z = K.spots[p ? p.spot : w]; return z ? [z.x, 1.4, z.z] : null; };
  const xz = (s, w) => { const p = point(s, w); return p ? [p[0], p[2]] : undefined; };
  const crowdsOf = (list, s, view, taken = { kinds: new Map(), looks: [] }, avoid = []) => list.map((c, j) => { const paths = [];
    for (const w of s?.who || []) { const A = K.spots[w.spot], Bq = w.to_spot ? K.spots[w.to_spot] : null; if (A && Bq && (A.x !== Bq.x || A.z !== Bq.z)) paths.push([[A.x, A.z], [Bq.x, Bq.z]]); }      // where the actors travel: a standing crowd keeps out of their way
    return crowd({ place: K, name, taken, avoid, n: c.n, seed: (c.seed ?? 7) + j * 13, deed: c.deed || c.action || 'stand', where: c.where === 'back' ? undefined : c.where, view, asp: 16 / 9, actors: spotsUsed, light: s?.light, paths,
    from: c.from ? xz(s, c.from) : undefined, to: c.to ? xz(s, c.to) : undefined, target: c.target ? point(s, c.target) : undefined, t0: c.t0 ?? (c.at !== undefined && c.deed !== 'freeze' ? c.at : 0), at: c.at, until: c.until, front: !!c.front, stagger: c.stagger,
    react: c.react && REACT[c.react] ? { kind: c.react, at: (s?.from || 0) / (P.fps || 25) + 0.3, target: c.target ? point(s, c.target) : undefined } : (stimulusOf(s) || undefined) }); });
  const animalsOf = (list, s) => AN.animals(list.map(a => { const sp = a.spot ? K.spots[a.spot] : null, who = a.near ? (s?.who || []).find(q => q.person === a.near) : null, base = sp || (who && K.spots[who.spot]) || K.spots[Object.keys(K.spots)[0]];
    const side = who ? 0.55 : 0, f = base.yaw || 0, it = { kind: a.animal || a.kind || 'dog', breed: a.breed, deed: a.action || a.deed || 'stand', x: base.x + Math.cos(f) * side, z: base.z - Math.sin(f) * side + (who ? 0.15 : 0), yaw: a.yaw ?? f, y: FLOORY[name] || 0, barks: a.barks, t0: a.t0, wag: a.wag };
    if (a.from) it.from = xz(s, a.from); if (a.to) it.to = xz(s, a.to); if (a.target) it.target = point(s, a.target); if (a.leash && who) { const hz = K.spots[who.spot], fall = new THREE.Vector3(hz.x + Math.cos(f) * 0.2, 0.86, hz.z - Math.sin(f) * 0.2 + 0.12); it.leash = () => live.F?.[a.leash]?.J?.armR?.wr?.clone() || fall; } return it; }), { seed: 3, y: FLOORY[name] || 0 });
  const get = (key, mk) => { if (!(key in made)) { made[key] = mk(); for (const x of [].concat(made[key])) sc.add(x.root); } return made[key]; };
  // PASSERS-BY: once a shot, at its start, middle and end, who of this crowd is left out of it (shot.js passersHidden); hidden people collapse in the one mesh (poseAt), so nobody pops in or out inside a shot
  const hideMemo = new Map(), thingPoint = (s, w) => { if (!w || w === 'all') return null; const r = (s.things || []).find(x => x.what === w);
    if (r) { if (K.put?.[r.at]) return K.put[r.at]; if (K.walls?.[r.at]) { const m = K.walls[r.at]; return [m.x, m.y, m.z]; } const z = K.spots[r.at]; if (z) return [z.x + 0.5, 0, z.z - 0.15]; }
    if (K.put?.[w]) return K.put[w]; if (K.things?.[w]?.at) return K.things[w].at; if (K.walls?.[w]) { const m = K.walls[w]; return [m.x, m.y, m.z]; }
    const sp = Object.values(K.spots || {}).find(z => z.what === w); if (sp) return [sp.x, 1.2, sp.z];
    const p = (s.who || []).find(q => q.person === w); if (p && K.spots[p.spot]) { const z = K.spots[p.spot]; return [z.x, 1.4, z.z]; } return null; };
  // WHAT HAPPENS IN THIS ROW (27 Dec 2026): the event a stand/sit/queue/walk_by crowd must answer, read from the actors' deeds and faces,
  // their beats, and the row's things and words -- one event, the first that matters. A crowd group may name its own in "react" (stagerows.CROWD_REACTS).
  const stimulusOf = s => {
    if (!s || s.still_world) return null;
    const FPS = P.fps || 25, a = (s.from || 0) / FPS, dur = Math.max(((s.to ?? (s.from || 0) + FPS) - (s.from || 0)) / FPS, 0.2), ev = [];
    const ACTMAP = { run: 'run', fall: 'fall', stumble_into: 'fall', hit: 'hit', slam: 'slam', throw: 'throw', jump: 'jump', dive: 'jump', panic: 'scream', laugh: 'laugh', celebrate: 'cheer', quarrel: 'hit', push: 'hit' };
    const PRIO = { fall: 0, rush: 0, hit: 0, scream: 0, run: 1, throw: 1, fly: 1, slam: 2, jump: 2, laugh: 3, cheer: 3, look: 4 };
    const spotPt = name2 => { const z = K.spots[name2]; return z ? [z.x, 1.4, z.z] : null; };
    const push = (kind, at, target, to) => { if (kind && target) ev.push({ kind, at, target, to: to || null, dur, prio: PRIO[kind] ?? 4 }); };
    for (const p of s.who || []) { const from = spotPt(p.spot), to = p.to_spot && p.to_spot !== p.spot ? spotPt(p.to_spot) : null;
      const k2 = ACTMAP[p.action]; if (k2) push(k2, a + clamp(dur * 0.35, 0.15, 0.8), from, to);
      if ((p.face === 'scared' || p.face === 'surprised') && ['talk', 'idle', 'listen', null, undefined].includes(p.action)) push('scream', a + 0.3, from, to); }
    for (const b of s.beats || []) { const p = s.who?.[b.who]; if (!p) continue; const from = spotPt(p.spot), to = p.to_spot && p.to_spot !== p.spot ? spotPt(p.to_spot) : null;
      const at = a + (typeof b.at === 'number' && b.at <= 1 ? b.at * dur : (b.at || 0) / FPS);
      const k2 = ACTMAP[b.action]; if (k2) push(k2, at, from, to);
      if (b.face === 'scared' || b.face === 'surprised') push('scream', at, from, to); else if (b.face === 'laugh') push('laugh', at, from, to); }
    const thingsTxt = (s.things || []).map(t => `${t.what || ''} ${t.state || ''} ${t.text || ''}`).join(' ');
    const text = `${s.sound || ''} ${s.wants || ''} ${thingsTxt}`.toLowerCase();
    const firstThing = (s.things || [])[0], thingPt = firstThing ? thingPoint(s, firstThing.what) : null;
    const firstActor = s.who?.[0] ? spotPt(s.who[0].spot) : null;
    if (/\b(falls?|falling|dropped|crash(?:es|ing|ed)?)\b/.test(text) && thingPt) push('fall', a + dur * 0.45, thingPt, null);
    else if (/\b(fl(?:ies|ew|ying)|thrown|tossed)\b/.test(text)) push(/\b(fl(?:ies|ew|ying))\b/.test(text) ? 'fly' : 'throw', a + dur * 0.4, thingPt || firstActor, null);
    if (/\b(car|van|bus|motorbike|bicycle|taxi)\b/.test(thingsTxt.toLowerCase()) && /\b(rush(?:es|ing)?|speeds?|speeding|racing|hurtl\w*)\b/.test(text)) push('rush', a + dur * 0.3, thingPt || firstActor, null);
    if (/\bslam(?:s|med|ming)?\b/.test(text)) push('slam', a + dur * 0.4, thingPt || firstActor, null);
    if (/\b(scream(?:s|ed|ing)?|shout(?:s|ed|ing)?|yell(?:s|ed|ing)?)\b/.test(text)) push('scream', a + 0.35, firstActor, null);
    if (/\b(cheer(?:s|ed|ing)?|celebrat\w*|wins?|won)\b/.test(text)) push('cheer', a + dur * 0.4, firstActor, null);
    ev.sort((x, y) => x.at - y.at || x.prio - y.prio);
    const named = [...(s.crowd || []), ...(P.crowd || [])].find(c => c.react && REACT[c.react]);
    if (named) { const base = ev[0]; return { kind: named.react, at: base?.at ?? a + 0.3, target: named.target ? point(s, named.target) : base?.target || firstActor, to: base?.to || null, dur }; }
    return ev[0] || null; };
  const tall = {};      // shot index -> {moved, out} of the crowd-height law below; paper.js names it in its report
  const homeOf = p => p._tallHome || (p._tallHome = { x: p.x, z: p.z, path: p.path });
  const tallHome = cr => { for (const p of cr.people) { const h = p._tallHome; if (h) { p.x = h.x; p.z = h.z; if (h.path) p.path = h.path; } } };
  const sieve = (cr, s, i, asked, c, cams, asp) => {
    const key = i + ':' + (asked ? 1 : 0); let per = hideMemo.get(cr); if (!per) { per = new Map(); hideMemo.set(cr, per); }
    if (!per.has(key)) {
      tallHome(cr);      // the last shot's moves are undone first: this shot is decided from where they truly stand
      for (const p of cr.people) p.hidden = false;
      const FPS = P.fps || 25, saidNames = new Set((P.said || []).filter(w => w.t1 > s.from / FPS && w.t0 < s.to / FPS).map(w => w.who));
      const partAt = f => (s.who || []).filter(p => K.spots[p.spot]).map(p => { const a = K.spots[p.spot], b = p.to_spot && p.to_spot !== p.spot ? K.spots[p.to_spot] : null, up = s.up?.[p.person] || s.nearAt?.[p.person];
        const ax = up?.x ?? a.x, az = up?.z ?? a.z; return { x: ax + ((b ? b.x : ax) - ax) * f, z: az + ((b ? b.z : az) - az) * f, k: live.F?.[p.person]?.k || 1, y: 0, person: p.person }; });
      const entry = (p, j, tt) => { const Q = poseAt(p, tt), k = p.R.D.k;       // his true height in the pose: soles (the lower foot) to the crown over the eye
        if (Q.hidden) return { x: Q.x, z: Q.z, k, y: p.y || 0, h: 1.82 * k, seat: !!p.seat, hidden: 1 };
        const J = poseBones(cr.skin.mats[j], p.R, Q), lo = Math.min(Q.fL?.y ?? p.y ?? 0, Q.fR?.y ?? p.y ?? 0);
        return { x: Q.x, z: Q.z, k, y: lo, h: Math.max(J.head.y + 0.16 * k - lo, 0.1), seat: !!p.seat }; };
      const build = () => [0, 0.5, 1].map(f => {
        const cam = cams ? cams(f) : c, tt = warpWorld(s.from / FPS + f * (s.to - s.from) / FPS), part = partAt(f), boxes = [];
        const onPt = s.camera?.on && s.camera.on !== 'all' && !(s.who || []).some(p => p.person === s.camera.on) ? thingPoint(s, s.camera.on) : null;
        const box = pt => { const b = pointBox(cam, pt, asp, 0.14); if (b) boxes.push(Object.assign(b, { dist: Math.hypot(...pt.map((v, k) => v - cam.p[k])) })); };
        if (onPt) box(onPt);
        for (const p of s.who || []) if (p.target && !(s.who || []).some(q => q.person === p.target)) { const pt = thingPoint(s, p.target); if (pt) box(pt); }
        const dOf = m => Math.hypot(m.x - cam.p[0], 1.2 * (m.k || 1) - cam.p[1], m.z - cam.p[2]);
        let onDist = null; const on = s.camera?.on;
        if (on === 'all') onDist = part.length ? Math.max(...part.map(dOf)) : null;
        else if (part.some(m => m.person === on)) onDist = dOf(part.find(m => m.person === on));
        else if (onPt) onDist = Math.hypot(onPt[0] - cam.p[0], onPt[1] - cam.p[1], onPt[2] - cam.p[2]);
        return { cam, asp, size: s.camera?.size, crowd: cr.people.map((p, j) => entry(p, j, tt)), part, boxes,
                 faces: asked ? part.filter(m => saidNames.has(m.person)).map(m => personBox(cam, m, asp, 'head')).filter(Boolean) : [], onDist };
      });
      let instants = build();
      // CROWD LAW (shot.js CROWD_CAST_FACTOR, CROWD_NO_CAST_TALLEST, CROWD_ABSOLUTE_TALLEST): at each of the shot's first, middle and
      // last camera, a crowd figure in the picture may be no nearer than the nearest cast figure in it (depth along the line of sight)
      // and no taller than CROWD_CAST_FACTOR times the tallest cast figure in it; with no cast figure in the picture, at most
      // CROWD_NO_CAST_TALLEST, and never over CROWD_ABSOLUTE_TALLEST. The decision is once for the whole shot. Too near or too tall:
      // back along that camera's line of sight to the nearest free ground spot within 6 m (not in a wall, a thing, an actor or another
      // crowd person), else left out of this shot. One on a set's seat is never moved: left out or kept.
      const castStats = instants.map(I => { const seen = I.part.map(m => ({ share: crowdShare(I.cam, m, I.asp), depth: crowdDepth(I.cam, m) })).filter(x => x.share !== 0);
        return seen.length ? { depth: Math.min(...seen.map(x => x.depth)), tallest: Math.max(...seen.map(x => x.share)) } : null; });
      const violates = (idx, m) => { if (m.hidden) return false; const share = crowdShare(instants[idx].cam, m, instants[idx].asp);
        if (!share) return false; const cast = castStats[idx];
        return !cast ? share > CROWD_NO_CAST_TALLEST : share > CROWD_ABSOLUTE_TALLEST || share > CROWD_CAST_FACTOR * cast.tallest || crowdDepth(instants[idx].cam, m) < cast.depth; };
      const S = cr.solids, IN = K.inside, y0 = cr.y0 || 0;
      const ground = (x, z) => { if (IN && (x < IN[0] + 0.35 || x > IN[1] - 0.35 || z < IN[4] + 0.35 || z > IN[5] - 0.35)) return false;
        const F = S.floor; if (F && F.max.x > F.min.x && (x < F.min.x + 0.3 || x > F.max.x - 0.3 || z < F.min.z + 0.3 || z > F.max.z - 0.3)) return false;
        for (const b of S.boxes) { if (b.max.y < y0 + 0.05 || b.min.y > y0 + 1.85) continue; if (Math.hypot(Math.max(b.min.x - x, 0, x - b.max.x), Math.max(b.min.z - z, 0, z - b.max.z)) < 0.35) return false; } return true; };
      const dest = new Map(), gone = new Set(); let movedN = 0, outN = 0;
      cr.people.forEach((p, j) => {
        const shares = instants.map(I => I.crowd[j].hidden ? 0 : crowdShare(I.cam, I.crowd[j], I.asp));
        const bad = instants.map((I, idx) => violates(idx, I.crowd[j]) ? idx : -1).filter(idx => idx >= 0);
        if (!bad.length) return;
        const worst = bad.reduce((a, b) => shares[b] > shares[a] ? b : a);
        if (instants.some(I => I.crowd[j].seat)) { gone.add(j); outN++; return; }
        const cam = instants[worst].cam, at = instants[worst].crowd[j], dx = at.x - cam.p[0], dz = at.z - cam.p[2], dl = Math.hypot(dx, dz);
        const yaw = Math.atan2(cam.look[0] - cam.p[0], cam.look[2] - cam.p[2]), ux = dl > 1e-6 ? dx / dl : Math.sin(yaw), uz = dl > 1e-6 ? dz / dl : Math.cos(yaw);
        for (let d = 0.25; d <= 6.001; d += 0.25) { const ox = ux * d, oz = uz * d;
          const ok = instants.every((I, idx) => { const m = I.crowd[j], x = m.x + ox, z = m.z + oz;
            if (violates(idx, { ...m, x, z }) || !ground(x, z)) return false;
            const seg = Math.max(1, Math.ceil(d / 0.25));      // the way there must be ground too: no jumping a wall or a car to the far side of it
            for (let u = 1; u < seg; u++) if (!ground(m.x + ox * u / seg, m.z + oz * u / seg)) return false;
            if (I.part.some(a => Math.hypot(a.x - x, a.z - z) < 0.6)) return false;
            return I.crowd.every((q, e) => { if (e === j || gone.has(e)) return true; const o = dest.get(e); return Math.hypot((o ? q.x + o.dx : q.x) - x, (o ? q.z + o.dz : q.z) - z) >= 0.55; }); });
          if (ok) { dest.set(j, { dx: ox, dz: oz }); movedN++; return; } }
        gone.add(j); outN++;
      });
      for (const [j, o] of dest) { const p = cr.people[j], h = homeOf(p); p.x = h.x + o.dx; p.z = h.z + o.dz; if (h.path) p.path = h.path.map(([x, z]) => [x + o.dx, z + o.dz]); }
      if (dest.size) instants = build();      // the passers-by are sieved from where the moved ones now stand
      const hid = passersHidden(instants, asked);
      const on = s.camera?.on; for (const I of instants) { const m = I.part.find(q => q.person === on) || I.part.reduce((a, b) => !a || heightIn(I.cam, b, asp) > heightIn(I.cam, a, asp) ? b : a, null); if (m && heightIn(I.cam, m, asp)) I.crowd.forEach((q, j) => { if (tooNear(I.cam, q, m, asp)) hid[j] = true; }); }      // the crowd is made for the distance: nobody of it stands before the person the picture is about, larger than they
      per.set(key, new Set(cr.people.filter((p, j) => hid[j] || gone.has(j))));
      const t = tall[i] || (tall[i] = { moved: 0, out: 0 }); t.moved += movedN; t.out += outN;
    }
    const set = per.get(key); for (const p of cr.people) p.hidden = set.has(p);
  };
  return { made, tall, clear(places) { spotsUsed.push(...places); },      // where two people talk closer than their spots (paper.js NEAR): said before the first frame, no passer-by is placed there
    frame(s, i, t, c, F, cams = null, asp = 16 / 9, bare = false) { const want = new Set(), life = P.crowd && !s.crowd && !bare;      // bare: a moment typed by hand is a whole picture: nobody walks through it whom it did not place
    if (P.animals) want.add(get('scene-animals', () => animalsOf(P.animals, shots[0])));
    if (s.animals) want.add(get('animals-' + i, () => animalsOf(s.animals, s)));
    const pets = [made['scene-animals'], made['animals-' + i]].filter(Boolean).flatMap(A => A.items.flatMap(a => a.path ? a.path.flatMap(([x0, z0], j, L) => j ? Array.from({ length: 6 }, (_, u) => [L[j - 1][0] + (x0 - L[j - 1][0]) * u / 5, L[j - 1][1] + (z0 - L[j - 1][1]) * u / 5]) : []) : [[a.o.x ?? 0, a.o.z ?? 0], [(a.o.x ?? 0) + Math.sin(a.o.yaw || 0) * 0.9, (a.o.z ?? 0) + Math.cos(a.o.yaw || 0) * 0.9]]));      // where the animals are and go: no person stands there
    if (life) want.add(get('scene-crowd', () => crowdsOf(P.crowd, shots[0], K.views.front, undefined, pets)));
    if (s.crowd?.length) want.add(get('crowd-' + i, () => crowdsOf(s.crowd, s, s.still_world ? K.views.front : c, undefined, pets)));      // a still crowd stands at the same spots from shot to shot, whichever camera looks
    for (const v of Object.values(made)) for (const x of [].concat(v)) x.root.visible = want.has(v);
    live.F = F;
    if (life) for (const cr of [].concat(made['scene-crowd'])) sieve(cr, s, i, false, c, cams, asp);
    if (s.crowd?.length) for (const cr of [].concat(made['crowd-' + i])) sieve(cr, s, i, true, c, cams, asp);
    { const stim = stimulusOf(s), key = stim ? [stim.kind, stim.at, stim.target, stim.to].join('|') : 'none';      // one assignment per event and crowd: ranks never reshuffle mid-reaction
      for (const v of want) for (const cr of [].concat(v)) if (cr.people && cr._reactKey !== key) { applyReact(cr.people, stim, cr.seed || 7); cr._reactKey = key; } }
    for (const v of want) for (const x of [].concat(v)) x.at(warpWorld(t)); } };
}
