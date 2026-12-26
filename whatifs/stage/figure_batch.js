// BATCH: all moving parts of a figure share one set of buffers: a few draw calls instead of some 260.
// Part = a loft that writes into the shared buffers. bake() = things of the head melted into one mesh, with lag groups.
import * as THREE from 'three';
import { mat, inkMat } from './ink.js'; import { Loft } from './shapes.js';
const swap = (s, a, b) => { if (!s.includes(a)) throw new Error('ink.js changed: ' + a); return s.replace(a, b); };
export function vcMat(o = {}) { // ink.js material that takes its two colours from the vertices
  const m = mat('#ffffff', { fig: 1, shade: '#ffffff', ...o }); m.vertexShader = swap(swap(m.vertexShader, 'varying vec3 vN;', 'attribute vec3 aCol; attribute vec3 aSh; varying vec3 vCol; varying vec3 vSh; varying vec3 vN;'), 'void main(){', 'void main(){ vCol=aCol; vSh=aSh;');
  m.fragmentShader = swap(m.fragmentShader, 'uniform vec3 uColor,uShade;', 'varying vec3 vCol; varying vec3 vSh;\n#define uColor vCol\n#define uShade vSh\n'); return m; }
export function vcInk() { const m = inkMat({ fig: 1 }); m.vertexShader = swap(m.vertexShader, 'uniform float uPxM,uPx,uPxRoom,uFig,uBias;', 'uniform float uPx,uPxRoom,uFig; attribute vec2 aPB;\n#define uPxM aPB.x\n#define uBias aPB.y\n'); return m; }
export class Part extends Loft {
  constructor(col, o = {}) { super(null, o); this.col = col; } // col: {c, s} two colours, or {mat} a material of its own
  build(R, S) { this.R = R; this.S = S; const n = R * (S + 1); this.pos = { array: new Float32Array(n * 3) }; this.nor = { array: new Float32Array(n * 3) }; this.uv = new Float32Array(n * 2); for (let i = 0; i < R; i++) for (let j = 0; j <= S; j++) this.uv.set([j / S, i / (R - 1)], (i * (S + 1) + j) * 2); this.geo = { setIndex: id => { this.idx = id; } }; this.obj = {}; }
}
const mesh = (g, m, cast, recv) => { const o = new THREE.Mesh(g, m); o.castShadow = cast; o.receiveShadow = recv; o.frustumCulled = false; return o; };
export class Batch {
  constructor(root) { this.root = root; this.parts = []; this.done = false; }
  add(p) { this.parts.push(p); return p; }
  finish() { // after the first pose: sizes are known
    let n = 0; for (const p of this.parts) { p.off = n; n += p.pos.array.length / 3; } const at = {}; for (const [k, s] of [['position', 3], ['normal', 3], ['uv', 2], ['aCol', 3], ['aSh', 3], ['aPB', 2]]) at[k] = new THREE.BufferAttribute(new Float32Array(n * s), s); at.onormal = at.normal;
    const lists = { cast: [], small: [], hull: [] }, own = new Map(), C = new THREE.Color();
    for (const p of this.parts) { const o = p.off, m = p.pos.array.length / 3; at.position.array.set(p.pos.array, o * 3); at.normal.array.set(p.nor.array, o * 3); at.uv.array.set(p.uv, o * 2); p.pos = { array: at.position.array.subarray(o * 3, (o + m) * 3) }; p.nor = { array: at.normal.array.subarray(o * 3, (o + m) * 3) };
      const c = p.col.mat ? [1, 1, 1] : C.set(p.col.c).toArray(), s = p.col.mat ? [1, 1, 1] : C.set(p.col.s || p.col.c).toArray(); for (let i = 0; i < m; i++) { at.aCol.array.set(c, (o + i) * 3); at.aSh.array.set(s, (o + i) * 3); at.aPB.array.set([p.o.line ?? 1, p.o.bias ?? 0.002], (o + i) * 2); }
      const id = p.idx.map(i => i + o); if (p.o.line !== 0) lists.hull.push(id); if (p.col.mat) { if (!own.has(p.col.mat)) own.set(p.col.mat, []); own.get(p.col.mat).push(id); } else (p.o.small ? lists.small : lists.cast).push(id); }
    const geo = L => { const g = new THREE.BufferGeometry(); for (const k in at) g.setAttribute(k, at[k]); g.setIndex(new THREE.BufferAttribute(new Uint32Array(L.flat()), 1)); return g; }; this.at = at; const vm = vcMat();
    this.root.add(mesh(geo(lists.cast), vm, true, true)); if (lists.small.length) this.root.add(mesh(geo(lists.small), vm, false, true)); for (const [m, L] of own) this.root.add(mesh(geo(L), m, false, true)); this.root.add(mesh(geo(lists.hull), vcInk(), false, false)); this.done = true;
  }
  flush() { if (!this.done) this.finish(); else this.at.position.needsUpdate = this.at.normal.needsUpdate = true; }
}
// bake(group): every inked thing under it becomes one mesh and one line hull. userData.lag = [group, k] moves with a spring
export function bake(group, th = 0.02) {
  group.updateMatrixWorld(true); const inv = group.matrixWorld.clone().invert(), P = [], N = [], O = [], C = [], S = [], B = [], I = [], I2 = [], H = [], lag = [], col = new THREE.Color(), v = new THREE.Vector3(), gone = []; let off = 0;
  group.traverse(o => { if (!o.isMesh || o.material.isShaderMaterial && o.material.side === THREE.BackSide) return; const hull = o.parent.hull, g = o.geometry, u = o.material.uniforms, m = inv.clone().multiply(o.matrixWorld), nm = new THREE.Matrix3().getNormalMatrix(m), p = g.getAttribute('position'), n = g.getAttribute('normal'), on = g.getAttribute('onormal') || n; let q = o, L = null; while (q && q !== group) { L ||= q.userData.lag; q = q.parent; }
    const c = u.uColor.value.toArray(), s = (u.uHasShade.value ? u.uShade.value : u.uColor.value).toArray(), px = hull ? [hull.material.uniforms.uPxM.value, hull.material.uniforms.uBias.value] : [0, 0]; for (let i = 0; i < p.count; i++) { P.push(...v.fromBufferAttribute(p, i).applyMatrix4(m).toArray()); N.push(...v.fromBufferAttribute(n, i).applyMatrix3(nm).normalize().toArray()); O.push(...v.fromBufferAttribute(on, i).applyMatrix3(nm).normalize().toArray()); C.push(...c); S.push(...s); B.push(...px); lag.push(L); }
    const id = g.index ? Array.from(g.index.array) : Array.from({ length: p.count }, (_, i) => i); for (const i of id) { (o.castShadow ? I : I2).push(i + off); if (hull) H.push(i + off); } off += p.count; gone.push(o); if (hull) gone.push(hull); });
  gone.forEach(o => o.removeFromParent()); if (!off) return null; const g = new THREE.BufferGeometry(), g2 = new THREE.BufferGeometry(), g3 = new THREE.BufferGeometry(), base = new Float32Array(P), at = (k, a, s) => { const b = new THREE.BufferAttribute(new Float32Array(a), s); g.setAttribute(k, b); g2.setAttribute(k, b); g3.setAttribute(k, b); return b; }; const pos = at('position', P, 3); at('normal', N, 3); at('onormal', O, 3); at('uv', new Array(off * 2).fill(0), 2); at('aCol', C, 3); at('aSh', S, 3); at('aPB', B, 2); g.setIndex(I); g2.setIndex(H); g3.setIndex(I2);
  const vm = vcMat({ th }), m = mesh(g, vm, true, true), h = mesh(g2, vcInk(), false, false); group.add(m, h); if (I2.length) group.add(mesh(g3, vcMat({ th, rim: 0 }), false, true)); const moving = [], turning = []; lag.forEach((l, i) => { if (!l) return; if (Array.isArray(l)) return moving.push([i, l[0], l[1]]); const p = l.p, d = Math.hypot(base[i * 3] - p[0], base[i * 3 + 1] - p[1], base[i * 3 + 2] - p[2]); turning.push([i, l, (l.s || 1) * (l.len ? Math.min(d / l.len, 1.1) : 1)]); });
  m.lag = (D, rot = {}) => { const A = pos.array; // a turning mass goes round its root; its parent (the bun under its loose tips) takes it along
    const turn = (x, y, z, p, a, w) => { const ca = Math.cos(a[0] * w), sa = Math.sin(a[0] * w), cb = Math.cos(a[1] * w), sb = Math.sin(a[1] * w); x -= p[0]; y -= p[1]; z -= p[2]; const y1 = y * ca - z * sa, z1 = y * sa + z * ca; return [x * cb - y1 * sb + p[0], x * sb + y1 * cb + p[1], z1 + p[2]]; };
    for (const [i, l, w] of turning) { const a = rot[l.g]; if (!a) continue; const j = i * 3; let q = turn(base[j], base[j + 1], base[j + 2], l.p, a, w); if (l.par && rot[l.par.g]) q = turn(...q, l.par.p, rot[l.par.g], 1); A[j] = q[0]; A[j + 1] = q[1]; A[j + 2] = q[2]; } if (turning.length) pos.needsUpdate = true; for (const [i, k, w] of moving) { const d = D[k]; if (!d) continue; const j = i * 3; A[j] = base[j] + d[0] * w; A[j + 1] = base[j + 1] + d[1] * w; A[j + 2] = base[j + 2] + d[2] * w; } if (moving.length) pos.needsUpdate = true; }; return m;
}
