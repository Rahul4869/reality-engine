// DIVE: what the camera flies into (shot.js diveCamera), found in the posed scene: a thing lying, hanging or held, a part of the room that names itself (userData.dive), a person's face or eye; and whether the way there is clear.
import * as THREE from 'three'; import { diveCamera, diveShare, diveSwing, diveTurn, DIVE_FRAMES, DIVE_SWING } from './shot.js';
const AS = { photo: ['photo', 'photostrip'], sign: ['sign', 'stopsign'], door: ['door', 'doorway'] }, EYES = ['eye', 'eyes', 'an eye', 'the eye'];      // stagewrite.DIVE_AS, the same words
const V = (...a) => new THREE.Vector3(...a), shown = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; };
const face = (obj, c, a, b) => ({ c: c.applyMatrix4(obj.matrixWorld).toArray(), a: a.applyMatrix3(new THREE.Matrix3().setFromMatrix4(obj.matrixWorld)).toArray(), b: b.applyMatrix3(new THREE.Matrix3().setFromMatrix4(obj.matrixWorld)).toArray(), skip: obj });
// the face of a drawn thing's box that shows most to a camera at eye, in the thing's own axes
function faceOf(root, eye) {
  root.updateMatrixWorld(true); const box = new THREE.Box3(), inv = root.matrixWorld.clone().invert();
  root.traverseVisible(m => { if (m.isMesh) { m.geometry.computeBoundingBox(); box.union(m.geometry.boundingBox.clone().applyMatrix4(inv.clone().multiply(m.matrixWorld))); } });
  if (box.isEmpty()) return null;
  const half = box.getSize(V()).multiplyScalar(0.5).toArray(), side = k => V().setComponent(k, half[k]), mid = box.getCenter(V());
  const faces = [[0, 1], [0, 2], [1, 2]].map(([i, j]) => face(root, mid.clone(), side(i), side(j))), shows = t => { const n = V(...t.a).cross(V(...t.b)); return Math.abs(n.dot(V(...eye).sub(V(...t.c)).normalize())); };      // its area as the eye sees it
  return faces.sort((p, q) => shows(q) - shows(p))[0];
}
// a person's face, or one eye, from the head as it is posed (figure.js J.headPos, J.qH); a head is round: its face is measured square to the camera, so one seen from the side is as large
function headOf(f, eye, from) {
  const J = f.J, k = f.hk * f.k, at = (x, y, z) => V(x, y, z).multiplyScalar(k).applyQuaternion(J.qH), c = J.headPos.clone().add(eye ? at(f.F.ex, f.F.ey, 0.146) : at(0, f.F.ey - 0.03, 0.14));
  const across = V(...from).sub(c).negate().cross(V(0, 1, 0)).normalize();
  return { c: c.toArray(), a: across.multiplyScalar((eye ? 0.03 : 0.12) * k).toArray(), b: [0, (eye ? 0.022 : 0.13) * k, 0], skip: f.root };
}
// every thing of this name that can be seen now: F = the figures by name, made = the drawer's things by "name|text", K = the room, s = the row, eye = where the row's camera stands
export function targets(name, s, F, made, K, eye) {
  const w = String(name || '').trim().toLowerCase(), who = (s.who || []).map(p => p.person);
  if (EYES.includes(w)) { const n = who.includes(s.camera.on) ? s.camera.on : who[0]; return F[n]?.J ? [headOf(F[n], true, eye)] : []; }
  const person = who.find(n => n.toLowerCase() === w); if (person) return F[person]?.J ? [headOf(F[person], false, eye)] : [];
  const names = AS[w] || [w], out = [], seen = new Set();
  const thing = root => { if (root && !seen.has(root) && shown(root)) { seen.add(root); const t = faceOf(root, eye); if (t) out.push(t); } };
  for (const [key, o] of Object.entries(made)) if (o?.root && names.includes(key.split('|')[0])) thing(o.root);
  for (const n of names) thing(K.things?.[n]?.root);
  K.root.updateMatrixWorld(true);
  K.root.traverseVisible(o => { const d = o.userData.dive; if (d && names.includes(d.kind)) out.push(face(o, V(...(d.at || [0, 0, 0])), V(d.w / 2, 0, 0), V(0, d.h / 2, 0))); });
  return out;
}
const at2 = (c, p, asp) => { const v = new THREE.PerspectiveCamera(c.fov, asp, 0.02, 200); v.position.set(...c.p); v.lookAt(...c.look); v.updateMatrixWorld(true); return V(...p).project(v); };
const size = (t, c, asp) => { const q = [[1, 1], [-1, 1], [-1, -1], [1, -1]].map(([i, j]) => at2(c, t.c.map((x, k) => x + i * t.a[k] + j * t.b[k]), asp)); return (Math.max(...q.map(v => v.x)) - Math.min(...q.map(v => v.x))) * (Math.max(...q.map(v => v.y)) - Math.min(...q.map(v => v.y))); };
// does a wall, a body or a thing stand between one of these camera places and the thing (its middle and four points round it)?
function blocked(sc, places, t) {
  const skip = new Set(); t.skip.traverse?.(o => skip.add(o));
  if (t.skip.userData.dive) skip.add(t.skip);
  const solid = [], kept = [], ray = new THREE.Raycaster(); sc.updateMatrixWorld(true);
  sc.traverseVisible(m => { if (m.isMesh && !skip.has(m) && !m.material.transparent && m.material.depthWrite !== false && m.material.side !== THREE.BackSide) solid.push(m); });
  for (const m of solid) { const g = m.geometry; kept.push([g, g.boundingSphere, g.boundingBox]); g.boundingSphere = null; g.boundingBox = null; }      // a figure's mesh is laid anew every frame: its old bounds would miss it
  const points = [[0, 0], [0.4, 0.4], [-0.4, 0.4], [-0.4, -0.4], [0.4, -0.4]].map(([i, j]) => V(...t.c.map((x, k) => x + i * t.a[k] + j * t.b[k])));
  const hit = places.some(p => points.some(q => { const from = V(...p), d = q.clone().sub(from), far = d.length(); ray.set(from, d.normalize()); ray.near = 0.02; ray.far = Math.max(far - 0.1, 0.02); return ray.intersectObjects(solid, false).length > 0; }));
  for (const [g, s, b] of kept) { g.boundingSphere = s; g.boundingBox = b; }
  return hit;
}
// the thing and the turn of the look for a flight from (or to) the camera own: {t, swing} or {why}. The largest in the picture first, then from each side the 12 degrees allow
export function flight(sc, own, list, asp) {
  const seen = list.filter(t => { const q = at2(own, t.c, asp); return Math.abs(q.x) <= 1 && Math.abs(q.y) <= 1 && q.z < 1; }).sort((a, b) => size(b, own, asp) - size(a, own, asp));
  if (!seen.length) return { why: 'it is not seen in the picture' };
  let edge = true;
  for (const t of seen) for (const swing of [diveSwing(own, t), ...[[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]].map(([y, p]) => diveTurn(own, y * DIVE_SWING, p * DIVE_SWING))]) {
    const way = Array.from({ length: DIVE_FRAMES + 1 }, (_, k) => k ? diveCamera(own, t, swing, diveShare(-k), asp) : own);
    if (!way.every(Boolean)) continue;
    edge = false; if (!blocked(sc, way.map(c => c.p), t)) return { t, swing };
  }
  return { why: edge ? 'it is seen edge on: too thin to fill the picture' : 'something stands in the way' };
}
