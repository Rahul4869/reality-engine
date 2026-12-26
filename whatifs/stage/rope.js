// ROPE: a strap, a rope, a cable, a stretched sleeve: its points change with every frame. rope({r, col, flat}) -> {root, set([[x, y, z], ...])}, in metres of the place; two points or more, always the same number.
import * as THREE from 'three'; import { V, Loft, tube } from './shapes.js'; import { mat } from './ink.js';
export function rope(o = {}) { const { r = 0.012, col = '#6b4a34', sh = '#46301f', S = 8, n = 24 } = o, root = new THREE.Group(), L = new Loft(mat(col, { fig: 1, shade: sh }), { line: 0.8 }); L.addTo(root);
  return { root, set(pts) { tube(L, pts.map(p => V(...p)), () => r, V(0, 0.02, 1), { n, S }); L.obj.traverse(m => { m.frustumCulled = false; }); } }; }
