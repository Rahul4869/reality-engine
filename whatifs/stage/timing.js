// TIMING: the same wide picture of a place with two people, drawn many times; says ms a frame: node run.mjs scene=timing place=kitchen [n=40]
import * as THREE from 'three'; import { U } from './ink.js'; import { V } from './shapes.js'; import { person } from './people.js'; import { sun, aim, stand } from './look.js'; import { split } from './split.js';
export async function film(R, W, H, grab, q, log) {
  const names = (q.place || 'kitchen,street,bus,office,park,airport').split(','), N = +q.n || 24; let LW = null; try { LW = await import('./law.js'); } catch {}
  for (const n of names) {
    const { place } = await import(`./place_${n}.js`), K = LW ? LW.load(place) : place(), sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(35, W / H, 0.05, 200), v = K.views.front; split(THREE, K.root); sc.add(K.root);
    const men = ['you', 'nina'].map(p => { const f = person(p); sc.add(f.root); f.reset(); return f; }), spots = Object.values(K.spots).slice(0, 2);
    K.reset(); const light = K.light('night'); if (q.nopool) { U.uPN.value = 0; (await import('./ink.js')).wearPools(K.root); } U.uPx.value = 3.6; U.uPxRoom.value = 2.1; K.see('front', true); sc.background = new THREE.Color(light.back); cam.position.set(...v.p); cam.fov = v.fov; cam.updateProjectionMatrix(); cam.lookAt(...v.look);
    men.forEach((f, i) => { const s = spots[i]; f.eye = V(...v.p); f.apply(stand({ x: s.x, z: s.z, yaw: 0 })); });
    const px = new Uint8Array(4), gl = R.getContext(), one = t => { K.update(t); aim(L, light.key, v, W / H); R.render(sc, cam); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); }; for (let i = 0; i < 4; i++) one(i / 30);
    const times = []; for (let i = 0; i < N; i++) { const a = performance.now(); one(1 + i / 30); times.push(performance.now() - a); } times.sort((a, b) => a - b); log(`TIME ${n} ${times[N >> 1].toFixed(1)} ms median, calls ${R.info.render.calls}`); sc.remove(K.root);
  }
}
