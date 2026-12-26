// DUO: two people standing in a place, to be judged by eye: node run.mjs scene=duo place=kitchen light=night out=DIR [w= h= name=x spots=back,right]
// The wide picture from the front, with what stands before the lens. Works with and without law.js (so the same scene draws "before").
import * as THREE from 'three'; import { U } from './ink.js'; import { V } from './shapes.js'; import { person } from './people.js'; import { sun, aim, stand } from './look.js'; import { split } from './split.js';
const PAIR = { kitchen: ['back_left', 'back_right'], street: ['b', 'c'], bus: [{ x: 2.6, z: -0.26 }, { x: 1.55, z: 0.34 }], office: ['clock', 'window'], park: ['path_a', 'path_b'], airport: ['queue', 'queue2'] };
export async function film(R, W, H, grab, q, log) {
  const n = (q.place || 'kitchen').replace(/[^a-z_]/g, ''), { place } = await import(`./place_${n}.js`); let LW = null; try { LW = await import('./law.js'); } catch {}
  const K = LW ? LW.load(place) : place(), sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(35, W / H, 0.05, 200), spots = q.spots ? q.spots.split(',') : PAIR[n] || Object.keys(K.spots).slice(0, 2); split(THREE, K.root); sc.add(K.root);
  const at = k => typeof k === 'object' ? k : K.spots[k], men = ['you', 'nina'].map(p => { const f = person(p); sc.add(f.root); f.reset(); return f; });
  for (const state of (q.light || 'day').split(',')) {
    K.reset(); const light = K.light(state); K.update(1); U.uPx.value = 3.6; U.uPxRoom.value = 2.1; const v = K.views.front; let c = v;
    if (q.close) { const a = at(spots[0]), b = at(spots[1]), mx = (a.x + b.x) / 2, mz = (a.z + b.z) / 2, dx = v.p[0] - mx, dz = v.p[2] - mz, l = Math.hypot(dx, dz), d = Math.min(Math.max((Math.abs(a.x - b.x) + 1.1) / 0.8, 2.2), l); c = { p: [mx + dx / l * d, 1.5, mz + dz / l * d], look: [mx, 1.3, mz], fov: 30 }; }
    K.see('front', !q.close); sc.background = new THREE.Color(light.back); aim(L, light.key, c, W / H);
    men.forEach((f, i) => { const s = at(spots[i]), yaw = Math.atan2(c.p[0] - s.x, c.p[2] - s.z) * 0.6 + (i ? -0.25 : 0.25); f.eye = V(...c.p); f.apply(stand({ x: s.x, z: s.z, yaw })); });
    cam.position.set(...c.p); cam.fov = c.fov; cam.updateProjectionMatrix(); cam.lookAt(...c.look); R.render(sc, cam); await grab(`${q.name || n}_${state}${q.close ? '_close' : ''}.jpg`); log(`${n} ${state}: calls ${R.info.render.calls}, triangles ${R.info.render.triangles}`);
  }
}
