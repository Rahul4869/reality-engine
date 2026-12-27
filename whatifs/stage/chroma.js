// CHROMA: the mean chroma (CIELAB C*) of each place's empty wide picture, in each light: node run.mjs scene=chroma out=DIR [w=480 h=270]
// Works with and without law.js, so the same scene measures an older stage.
import * as THREE from 'three'; import { U } from './ink.js'; import { sun, aim } from './look.js'; import { split } from './split.js';
const lab = (r, g, b) => { const f = c => { c /= 255; return c > 0.04045 ? ((c + 0.055) / 1.055) ** 2.4 : c / 12.92; }, R = f(r), G = f(g), B = f(b), h = t => t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116, x = h((0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047), y = h(0.2126 * R + 0.7152 * G + 0.0722 * B), z = h((0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883); return Math.hypot(500 * (x - y), 200 * (y - z)); };
export async function film(R, W, H, grab, q, log) {
  const names = q.place ? q.place.split(',') : Object.keys(await (await fetch('/places.json')).json()), flat = document.createElement('canvas'); flat.width = W; flat.height = H; const g = flat.getContext('2d', { willReadFrequently: true }); let LW = null; try { LW = await import('./law.js'); } catch {}
  for (const n of names) {
    const { place } = await import(`./place_${n.replace(/[^a-z_]/g, '')}.js`), K = LW ? LW.load(place) : place(), sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(35, W / H, 0.05, 200), v = K.views.front, out = []; split(THREE, K.root); sc.add(K.root);
    for (const state of ['day', 'evening', 'night']) {
      K.reset(); const light = K.light(state); K.update(1); K.see?.('front'); U.uPx.value = 3.4; U.uPxRoom.value = 2.0; sc.background = new THREE.Color(light.back); aim(L, light.key, v, W / H); cam.position.set(...v.p); cam.fov = v.fov; cam.updateProjectionMatrix(); cam.lookAt(...v.look); R.render(sc, cam); g.drawImage(R.domElement, 0, 0);
      const p = g.getImageData(0, 0, W, H).data; let sum = 0, k = 0; for (let i = 0; i < p.length; i += 16) { sum += lab(p[i], p[i + 1], p[i + 2]); k++; } out.push(`${state} ${(sum / k).toFixed(0)}`);
    }
    log(`CHROMA ${n}: ${out.join(', ')}`);
  }
}
