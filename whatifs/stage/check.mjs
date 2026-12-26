// CHECK: node check.mjs [place=kitchen,street]  loads every place_*.js with a stand-in for the canvas and proves the contract of place_kitchen.js:
//   its spots (six; seven at the runway desk, eight at the airport's second counter) on free floor, 0.6 m from each other and outside every thing; the three cameras inside the scene with no thing nearer than 0.4 m
//   before the lens; update(t) twice with the same t gives the same; reset() really resets; every open(k) moves something; the limit
//   (draw calls 450, triangles 200,000 in any view without people, counted as the renderer counts them: a mesh, its shadow pass).
// node check.mjs selftest  plants one fault at a time in a small good place and proves each is caught (and the good place passes).
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const base = path.dirname(fileURLToPath(import.meta.url)), arg = Object.fromEntries(process.argv.slice(2).map(s => s.includes('=') ? s.split(/=(.*)/s).slice(0, 2) : [s, '1']));
const stub = () => new Proxy(function () {}, { get: (t, k) => k === 'width' ? 0 : k === 'measureText' ? () => ({ width: 100 }) : k === Symbol.toPrimitive ? () => 0 : stub(), set: () => true, apply: () => stub() });
globalThis.document = { createElement: () => ({ width: 1, height: 1, getContext: () => stub(), style: {}, addEventListener() {} }) };
const THREE = await import('three'); const { U } = await import('./ink.js');
export const LIMIT = { calls: 450, tris: 200000, spot: 0.6, body: 0.25, lens: 0.4 };
const shown = o => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; };
function solids(root) { // the boxes a person may not stand in: a Kit's own list, else the box of a plain mesh (pictures, floors, ink hulls left out)
  root.updateMatrixWorld(true); const out = [];
  const walk = o => { if (!o.visible) return; if (o.userData.solids) { for (const b of o.userData.solids) out.push({ b: b.clone().applyMatrix4(o.matrixWorld), o }); return; }
    if (o.isMesh && !o.userData.nosolid && o.material.side !== THREE.BackSide && !/Plane|Circle/.test(o.geometry.type)) { o.geometry.computeBoundingBox(); out.push({ b: o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld), o }); }
    o.children.forEach(walk); };
  walk(root); return out;
}
function count(root) { let calls = 0, tris = 0; root.updateMatrixWorld(true); root.traverse(o => { if (!o.isMesh || !shown(o)) return; const g = o.geometry, n = (g.index ? g.index.count : g.getAttribute('position').count) / 3; calls++; tris += n; if (o.castShadow) { calls++; tris += n; } }); return { calls, tris: Math.round(tris) }; }
function snap(K, withU) { const a = [], seen = new Set(); K.root.updateMatrixWorld(true); K.root.traverse(o => { a.push(o.visible ? 1 : 0, ...o.matrixWorld.elements.map(v => +v.toFixed(5))); const p = o.geometry?.getAttribute?.('position'); if (p && !seen.has(p)) { seen.add(p); let s = 0; for (let i = 0; i < p.array.length; i += 7) s += p.array[i] * (i % 13 + 1); a.push(+s.toFixed(4)); } });
  if (withU) for (const [k, u] of Object.entries(U)) { const v = u.value; a.push(k, typeof v === 'number' ? v : v?.toArray ? v.toArray().map(x => +x.toFixed(5)).join() : String(v)); } return JSON.stringify(a); }
export function check(K, name = 'place') {
  const bad = [], say = s => bad.push(`${name}: ${s}`);
  const spots = Object.entries(K.spots || {}), want = { runway: 7, airport: 8 }[name] || 6; if (spots.length !== want) say(`${spots.length} spots, not ${want}`);
  for (const k of ['root', 'views', 'see', 'light', 'things', 'reset', 'update', 'put', 'walls']) if (!(k in K)) say(`no ${k}`);
  for (const v of ['front', 'left', 'right']) if (!K.views?.[v]) say(`no ${v} view`);
  if (bad.length) return bad;
  for (const [n, l] of ['day', 'evening', 'night'].map(n => [n, K.light(n)])) if (!l || !Array.isArray(l.key) || !l.back) say(`light ${n} returns no key or back`);
  K.reset(); K.update(0); K.see('front'); const all = solids(K.root), box = new THREE.Box3(); all.forEach(s => box.union(s.b)); K.root.traverse(o => { if (o.isMesh && shown(o) && /Plane/.test(o.geometry.type) && Math.abs(new THREE.Vector3(0, 0, 1).applyQuaternion(o.getWorldQuaternion(new THREE.Quaternion())).y) > 0.9) { o.geometry.computeBoundingBox(); box.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld)); } }); // the floor counts as the place
  for (let i = 0; i < spots.length; i++) { const [n, s] = spots[i];
    for (let j = i + 1; j < spots.length; j++) { const [m, q] = spots[j], d = Math.hypot(s.x - q.x, s.z - q.z); if (d < LIMIT.spot) say(`spots ${n} and ${m} are ${d.toFixed(2)} m apart`); }
    if (s.x < box.min.x || s.x > box.max.x || s.z < box.min.z || s.z > box.max.z) say(`spot ${n} is outside the place`);
    for (const { b, o } of all) { if (b.max.y < 0.05 || b.min.y > 1.85) continue; if (s.sit && b.max.y < 1.0) continue; const dx = Math.max(b.min.x - s.x, 0, s.x - b.max.x), dz = Math.max(b.min.z - s.z, 0, s.z - b.max.z);
      if (Math.hypot(dx, dz) < LIMIT.body) { say(`spot ${n} stands in a thing (${o.name || o.parent?.name || 'unnamed'}, box ${b.min.x.toFixed(2)},${b.min.z.toFixed(2)} to ${b.max.x.toFixed(2)},${b.max.z.toFixed(2)})`); break; } } }
  for (const v of ['front', 'left', 'right']) { K.reset(); K.light('day'); K.see(v); K.update(0); const c = K.views[v], p = new THREE.Vector3(...c.p), dir = new THREE.Vector3(...c.look).sub(p).normalize(), vis = solids(K.root), vb = new THREE.Box3(); vis.forEach(s => vb.union(s.b));
    K.root.traverse(o => { if (o.isMesh && shown(o) && /Plane/.test(o.geometry.type)) { o.geometry.computeBoundingBox(); vb.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld)); } });
    if (!vb.clone().expandByScalar(0.05).containsPoint(p)) say(`${v} camera stands outside the scene`);
    for (const { b, o } of vis) { const d = b.distanceToPoint(p), ctr = b.getCenter(new THREE.Vector3()).sub(p); if (d < LIMIT.lens && (b.containsPoint(p) || ctr.dot(dir) > 0)) { say(`${v} camera has a thing ${d.toFixed(2)} m before the lens`); break; } }
    const { calls, tris } = count(K.root); if (calls > LIMIT.calls) say(`${v}: ${calls} draw calls`); if (tris > LIMIT.tris) say(`${v}: ${tris} triangles`); }
  K.reset(); K.update(3.7); const a = snap(K, 1); K.update(1.3); K.update(3.7); if (snap(K, 1) !== a) say('update(t) twice with the same t gives two pictures');
  K.reset(); K.update(0); const r0 = snap(K, 0); Object.values(K.things).forEach(t => t.open?.(1)); K.update(5.3); K.reset(); K.update(0); if (snap(K, 0) !== r0) say('reset() does not reset');
  for (const [n, t] of Object.entries(K.things)) { if (typeof t.open !== 'function') { say(`thing ${n} has no open`); continue; } K.reset(); K.update(0); const b0 = snap(K, 1); t.open(1); K.update(0); if (snap(K, 1) === b0) say(`open(1) of ${n} moves nothing`); if (!Array.isArray(t.at)) say(`thing ${n} has no at`); }
  K.reset(); return bad;
}
async function places() { const names = arg.place ? arg.place.split(',') : fs.readdirSync(base).filter(f => /^place_[a-z_]+\.js$/.test(f)).map(f => f.slice(6, -3)); const out = [];
  const { load } = await import('./law.js'); for (const n of names) { const { place } = await import(`./place_${n}.js`); out.push([n, load(place)]); } return out; }
function good() { // a small place that keeps the contract, for the selftest
  const root = new THREE.Group(), box = (w, h, d, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial()); m.position.set(x, y, z); root.add(m); return m; };
  box(8, 3, 0.1, 0, 1.5, -0.05); box(0.1, 3, 6, -4, 1.5, 3); box(0.1, 3, 6, 4, 1.5, 3); const fl = new THREE.Mesh(new THREE.PlaneGeometry(8, 6), new THREE.MeshBasicMaterial()); fl.rotation.x = -Math.PI / 2; fl.position.set(0, 0, 3); root.add(fl);
  const door = box(0.9, 2, 0.05, 2, 1, 0.1); const K = { root, things: { door: { open: k => { door.rotation.y = k; }, at: [2, 1, 0.1] } }, put: {}, walls: {},
    spots: { a: { x: -2, z: 1.5, yaw: 0 }, b: { x: 0, z: 1.5, yaw: 0 }, c: { x: 2, z: 1.5, yaw: 0 }, d: { x: -2, z: 3, yaw: 0 }, e: { x: 0, z: 3, yaw: 0 }, f: { x: 2, z: 3, yaw: 0 } },
    views: { front: { p: [0, 1.5, 5.5], look: [0, 1, 0], fov: 40 }, left: { p: [-3, 1.5, 5], look: [1, 1, 0], fov: 40 }, right: { p: [3, 1.5, 5], look: [-1, 1, 0], fov: 40 } },
    see: () => {}, light: () => ({ key: [0, 1, 1], back: '#000' }), reset: () => { door.rotation.y = 0; }, update: () => {} }; return K; }
const FAULTS = {
  'spot in a thing': K => { const m = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.8, 0.8), new THREE.MeshBasicMaterial()); m.position.set(0, 0.4, 1.5); K.root.add(m); },
  'spots too near': K => { K.spots.b.x = -1.6; },
  'thing before the lens': K => { const m = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.3, 0.3), new THREE.MeshBasicMaterial()); m.position.set(0, 1.5, 5.2); K.root.add(m); },
  'camera outside': K => { K.views.left.p = [-9, 1.5, 12]; },
  'clock in update': K => { let n = 0; const m = K.root.children[0]; K.update = () => { m.position.x = n++ * 0.01; }; },
  'reset forgets': K => { K.reset = () => {}; },
  'open moves nothing': K => { K.things.door.open = () => {}; },
  'too many triangles': K => { const m = new THREE.Mesh(new THREE.SphereGeometry(0.2, 400, 300), new THREE.MeshBasicMaterial()); m.position.set(0, 2.6, 0.5); K.root.add(m); },
  'five spots': K => { delete K.spots.f; } };
if (arg.selftest) { let fail = 0; const g = check(good(), 'good'); if (g.length) { console.log('RED: the good place fails:', g.join('; ')); fail = 1; } else console.log('green: the good place passes');
  for (const [n, f] of Object.entries(FAULTS)) { const K = good(); f(K); const r = check(K, n); if (r.length) console.log(`green: planted "${n}" caught: ${r[0]}`); else { console.log(`RED: planted "${n}" not caught`); fail = 1; } } process.exit(fail); }
else { let fail = 0; for (const [n, K] of await places()) { const r = check(K, n); if (r.length) { fail = 1; r.forEach(s => console.log('FAIL ' + s)); } else { const c = ['front', 'left', 'right'].map(v => { K.reset(); K.see(v); return count(K.root); }); console.log(`ok ${n}: ${c.map(x => `${x.calls}/${x.tris}`).join(' ')}`); } } process.exit(fail); }
