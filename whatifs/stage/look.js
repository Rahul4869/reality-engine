// LOOK: stills of one place, to be judged by eye. node run.mjs scene=look place=kitchen out=DIR [light=day,evening,night] [view=front,left,right] [folk=0] [open=1] [t=seconds]
// Every view in every light, the hero on the spots; one line of numbers a still: draw calls, triangles. set() is the light and the shadow of a shot: the shell uses the same.
import * as THREE from 'three'; import { U } from './ink.js'; import { V } from './shapes.js'; import { passer } from './people.js'; import { FACES } from './face.js'; import { lit } from './light.js';
export const sun = (scene, size = 2048) => { const L = new THREE.DirectionalLight('#fff', 1); L.castShadow = true; L.shadow.mapSize.set(size, size); Object.assign(L.shadow.camera, { near: 0.1, far: 40 }); L.shadow.radius = 1; L.shadow.bias = -0.0006; L.shadow.normalBias = 0.014; scene.add(L, L.target); return L; };
export function aim(L, key, c, asp, reach = 6) { // the shadow follows what the camera looks at
  U.uKeyDir.value.set(...key).normalize(); const tg = V(...c.look); tg.y = 0.7; L.target.position.copy(tg); L.position.copy(tg).addScaledVector(U.uKeyDir.value, 20);
  const h = Math.min(Math.max(V(...c.p).distanceTo(V(...c.look)) * Math.tan(c.fov * Math.PI / 360) * asp * 1.25, 1.1), reach); Object.assign(L.shadow.camera, { left: -h, right: h, top: h, bottom: -h, near: 20 - Math.max(2.6, 0.9 * h) });      // only what stands near throws a shadow: a side wall behind the light lay as a dark sheet over her coat
  L.shadow.camera.updateProjectionMatrix(); }
export const stand = (s, face = 'deadpan') => ({ x: s.x, z: s.z, yaw: s.yaw, dy: -0.004, fL: { p: [s.x + 0.085 * Math.cos(s.yaw) + 0.1 * Math.sin(s.yaw), 0, s.z - 0.085 * Math.sin(s.yaw) + 0.1 * Math.cos(s.yaw)], yaw: s.yaw + 0.22, pitch: 0, toe: 0 }, fR: { p: [s.x - 0.085 * Math.cos(s.yaw) + 0.1 * Math.sin(s.yaw), 0, s.z + 0.085 * Math.sin(s.yaw) + 0.1 * Math.cos(s.yaw)], yaw: s.yaw - 0.22, pitch: 0, toe: 0 }, aL: { sw: 0.06, out: 0.16, el: 0.32 }, aR: { sw: 0, out: 0.16, el: 0.4 }, hr: 0.03, lean: 0.03, roll: 0.03, side: -0.02, face: FACES[face] });
export async function film(R, W, H, grab, q, log) {
  const { place } = await import(`./place_${(q.place || 'kitchen').replace(/[^a-z_]/g, '')}.js`), K = (await import('./law.js')).load(place), sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(35, W / H, 0.05, 200), t = +q.t || 0; sc.add(K.root);
  const men = q.folk === '0' ? [] : Object.entries(K.spots).map(([n, s], i) => { const f = passer(i + 1); sc.add(f.root); f.reset(); f.at = s; f.spot = n; return f; });
  const pass = !(q.pass === '0' || q.pass === 0);
  for (const n of (q.light || 'day,evening,night').split(',')) for (const v of (q.view || 'front,left,right').split(',')) {
    K.reset(); const l = K.light(n), c = K.views[v]; if (q.open) Object.values(K.things).forEach(x => x.open?.(1)); K.see(v, true); K.update(t); sc.background = new THREE.Color(l.back); aim(L, l.key, c, W / H);
    U.uPx.value = 3.4; U.uPxRoom.value = 2.2; for (const f of men) { f.eye = V(...c.p); f.apply(stand(f.at)); }
    cam.position.set(...c.p); cam.fov = c.fov; cam.updateProjectionMatrix(); cam.lookAt(...c.look); if (pass) lit(R, sc, cam, { state: K.state, on: true }); else R.render(sc, cam); await grab(`${q.place || 'kitchen'}_${n}_${v}${q.open ? '_open' : ''}.jpg`); log(`${q.place || 'kitchen'} ${n} ${v}: draw calls ${R.info.render.calls}, triangles ${R.info.render.triangles}`); }
}
