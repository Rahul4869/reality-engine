// SPLIT: large surfaces cut into small ones. A wall of two triangles with one corner just in the plane of the camera is left out by a renderer that works on the processor: a black hole for one picture. cut() is sums only; split() does it to a room.
const MID = [0, 1, 4], room = (p, most) => Math.max(most, 0.2 * Math.hypot(p[0] - MID[0], p[1] - MID[1], p[2] - MID[2]));      // so long may a side be: far away more, or an open field had a million triangles
export function cut(attrs, most) {      // attrs = {name: {array, size}}, three corners a triangle; -> {name: [numbers]}
  const names = Object.keys(attrs), n = attrs.position.array.length / 9, out = Object.fromEntries(names.map(k => [k, []]));
  const at = i => Object.fromEntries(names.map(k => { const { array, size } = attrs[k]; return [k, Array.from({ length: size }, (_, j) => array[i * size + j])]; }));
  const half = (a, b) => Object.fromEntries(names.map(k => [k, a[k].map((v, j) => (v + b[k][j]) / 2)])), far = (a, b) => { const p = a.position, q = b.position; return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]) / room(p.map((v, j) => (v + q[j]) / 2), most); };
  for (let t = 0; t < n; t++) { const todo = [[at(3 * t), at(3 * t + 1), at(3 * t + 2)]];
    while (todo.length) { let [a, b, c] = todo.pop(); const L = [far(a, b), far(b, c), far(c, a)], m = Math.max(...L); if (m <= 1) { for (const p of [a, b, c]) for (const k of names) out[k].push(...p[k]); continue; }
      const i = L.indexOf(m); if (i === 1) [a, b, c] = [b, c, a]; else if (i === 2) [a, b, c] = [c, a, b]; const h = half(a, b); todo.push([a, h, c], [h, b, c]); } }      // always the side that is most too long, at its middle: two triangles that share it are cut at the same point
  return out;
}
export function split(THREE, root, most = 1.2) {
  const done = new Map(); root.traverse(o => { const g = o.isMesh && !o.isInstancedMesh && !o.isSkinnedMesh && o.geometry, P = g && g.attributes.position; if (!P || Object.values(g.attributes).some(a => a.isInterleavedBufferAttribute)) return;
    if (!done.has(g)) { const I = g.index, n = I ? I.count : P.count, ix = i => (I ? I.getX(i) : i), q = i => [P.getX(ix(i)), P.getY(ix(i)), P.getZ(ix(i))], d = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]); let big = false; for (let i = 0; i + 2 < n && !big; i += 3) { const a = q(i), b = q(i + 1), c = q(i + 2); big = Math.max(d(a, b), d(b, c), d(c, a)) > most;      // asked roughly here, exactly in cut
      }
      if (big && !g.groups.length) { const f = I ? g.toNonIndexed() : g, r = cut(Object.fromEntries(Object.entries(f.attributes).map(([k, a]) => [k, { array: a.array, size: a.itemSize }])), most), N = new THREE.BufferGeometry(); for (const k in r) N.setAttribute(k, new THREE.BufferAttribute(new f.attributes[k].array.constructor(r[k]), f.attributes[k].itemSize, f.attributes[k].normalized)); done.set(g, N); } else done.set(g, g); }
    o.geometry = done.get(g); });
}
