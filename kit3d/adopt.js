// ADOPT: a thing or place somebody made with plain three.js materials gets OUR paint: our brush, our ink line, our shadow.
// What it needs on every shape: aCol (colour), aInk (way the line stands out, its strength), aUv (.., kind of paint). Shapes that are ours already are left alone.
import * as THREE from 'three';
import { mats } from './paint.js';
const KIND = m => m.metalness > 0.3 ? 3 : 5;
function dress(g, col, kind, line) { const P = g.attributes.position, n = P.count; if (!g.attributes.normal) g.computeVertexNormals(); const N = g.attributes.normal, vc = g.attributes.color, C = new Float32Array(n * 4), K = new Float32Array(n * 4), T = new Float32Array(n * 3), c = new THREE.Color(), sum = new Map(), key = i => `${Math.round(P.getX(i) * 2000)},${Math.round(P.getY(i) * 2000)},${Math.round(P.getZ(i) * 2000)}`;
  // one line direction for all corners that lie on one spot, or the line tears open at hard edges
  for (let i = 0; i < n; i++) { const k = key(i), s = sum.get(k) || [0, 0, 0]; const x = [N.getX(i), N.getY(i), N.getZ(i)]; if (!sum.has(k) || x[0] * s[0] + x[1] * s[1] + x[2] * s[2] < 0.999 * Math.hypot(...s)) { s[0] += x[0]; s[1] += x[1]; s[2] += x[2]; } sum.set(k, s); }
  for (let i = 0; i < n; i++) { if (vc) { c.setRGB(vc.getX(i) * col.r, vc.getY(i) * col.g, vc.getZ(i) * col.b); } else c.copy(col); const o = c.getRGB({}, THREE.SRGBColorSpace), s = sum.get(key(i)), l = Math.hypot(...s) || 1; C.set([o.r, o.g, o.b, 1], i * 4); K.set([s[0] / l, s[1] / l, s[2] / l, line], i * 4); T[i * 3 + 2] = kind; }
  g.setAttribute('aCol', new THREE.BufferAttribute(C, 4)); g.setAttribute('aInk', new THREE.BufferAttribute(K, 4)); g.setAttribute('aUv', new THREE.BufferAttribute(T, 3)); if (!g.index) g.setIndex([...Array(n).keys()]); return g; }
export function adopt(group) { const out = { ours: 0, taken: 0, left: [] }, seen = new Map(); group.traverse(o => { if (o.userData.m) { out.ours++; return; } if (!o.isMesh) { if (o.isLine || o.isPoints || o.isSprite || o.isLight) { out.left.push(o.type); o.visible = false; } return; } const m = Array.isArray(o.material) ? o.material[0] : o.material;
    // glass and gleams: our paint knows no seeing through; a thin pane is left out, a thick one is painted
    if (o.isInstancedMesh || o.isSkinnedMesh) { out.left.push(o.type); o.visible = false; o.userData.adoptedOut = 1; return; } if (m.transparent && m.opacity < 0.45) { out.left.push('glass'); o.visible = false; o.userData.adoptedOut = 1; return; }
    const col = (m.color || new THREE.Color(1, 1, 1)).clone(); if (m.emissive) col.add(m.emissive.clone().multiplyScalar(m.emissiveIntensity ?? 1)); const id = col.getHexString() + KIND(m), had = seen.get(o.geometry); if (had && had !== id) o.geometry = o.geometry.clone(); seen.set(o.geometry, id); dress(o.geometry, col, KIND(m), 1);
    const w = mats({}, {}, { two: m.side === THREE.DoubleSide }); o.material = w.main; o.userData.m = w; o.frustumCulled = false; out.taken++; }); return out; }
