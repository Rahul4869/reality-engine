// LAWCHECK: the law of law.js, drawn: node run.mjs scene=lawcheck [place=kitchen,street] [w=480 h=270] out=DIR [soft=1 = report, do not refuse]
// Every place, empty, in every light state: the wide picture, the wall behind a face at each spot, the lower edge. One line a state; exit 1 with the reasons.
import * as THREE from 'three'; import { U } from './ink.js'; import { sun, aim } from './look.js'; import { split } from './split.js'; import { camera, choose, headBox, side } from './shot.js'; import { V } from './shapes.js'; import * as LW from './law.js';
export async function film(R, W, H, grab, q, log) {
  const names = q.place ? q.place.split(',') : Object.keys(await (await fetch('/places.json')).json()), asp = W / H, flat = document.createElement('canvas'), bad = []; flat.width = W; flat.height = H; const g = flat.getContext('2d', { willReadFrequently: true });
  for (const n of names) {
    const { place } = await import(`./place_${n.replace(/[^a-z_]/g, '')}.js`), K = LW.load(place), sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(35, asp, 0.05, 200); split(THREE, K.root); sc.add(K.root);
    const draw = (light, c, v, wide) => { K.see(v, wide); sc.background = new THREE.Color(light.back); aim(L, light.key, c, asp); cam.position.set(...c.p); cam.fov = c.fov; cam.updateProjectionMatrix(); cam.lookAt(...c.look); R.render(sc, cam); g.drawImage(R.domElement, 0, 0); return g.getImageData(0, 0, W, H).data; };
    for (const state of q.light ? q.light.split(',') : K.states) {
      K.reset(); const light = K.light(state); K.update(1); U.uPx.value = 3.4; U.uPxRoom.value = 2.0;
      const wide = draw(light, K.views.front, 'front', false), m = LW.measure(wide); m.key = light.key; const k = U.uKeyRoom.value, s = U.uShRoom.value; m.lit = LW.luma(k.r, k.g, k.b); m.shade = LW.luma(s.r, s.g, s.b); m.edges = {};
      for (const v of ['front', 'left', 'right']) { const A = draw(light, K.views[v], v, false), Z = draw(light, K.views[v], v, true); let d = 0, all = 0; for (let i = (H - (H >> 2)) * W * 4; i < A.length; i += 4) { all++; if (Math.abs(A[i] - Z[i]) + Math.abs(A[i + 1] - Z[i + 1]) + Math.abs(A[i + 2] - Z[i + 2]) > 20) d++; } m.edges[v] = d / all; if (v === 'front') await grab(`${n}_${state}.jpg`); }
      // the face picture is taken from where the FILM would stand (paper.js): a place to the side is taken when a seat or a post is in the way
      const ray = new THREE.Raycaster(), solid = {}, blocks = (c, a, b) => { const v = side(c, K.views); if (!solid[v]) { K.see(v); K.root.updateMatrixWorld(true); solid[v] = []; K.root.traverseVisible(o => { if (o.isMesh && !o.material.transparent && o.material.depthWrite !== false && o.material.side !== THREE.BackSide) solid[v].push(o); }); }
        const d = V(...b).sub(V(...a)), far = d.length(); ray.set(V(...a), d.normalize()); ray.far = Math.max(far - 0.45, 0); return ray.intersectObjects(solid[v], false).length > 0; };
      const shots = [];
      m.faces = Object.entries(K.spots).map(([spot, p]) => { const shot = { view: 'front', on: 'p', size: 'face', move: 'still' }, who = { p: { x: p.x, z: p.z } }, { pick } = choose(shot, K.views, who, {}, asp, {}, [], blocks), c = camera(shot, K.views, who, {}, asp, 0, null, pick), A = draw(light, c, side(c, K.views), false), [x0, x1, y0, y1] = headBox(c, { x: p.x, z: p.z }, asp), mx = (x1 - x0) * 0.2, cl = (v, m) => Math.min(Math.max(Math.round(v), 0), m);
        if (q.faces?.split(',').includes(spot)) shots.push([`face_${n}_${state}_${spot}.jpg`, c]);
        return { spot, ...LW.behind(A, W, cl((x0 - mx) * W, W - 1), cl((x1 + mx) * W, W), cl((1 - y1 - 0.04) * H, H - 1), cl((1 - y0) * H, H)) }; });
      for (const [name, c] of shots) { draw(light, c, side(c, K.views), false); await grab(name); }
      const why = LW.judge(`${n}, ${state}`, m); bad.push(...why);
      log(`${why.length ? 'REFUSED' : 'ok'} ${n} ${state}: chroma ${m.chroma.toFixed(1)}, colours ${m.colours}, faces ${m.faces.map(f => f.spot + ' ' + f.luma.toFixed(0) + '/' + f.warm.toFixed(0) + '/' + (f.calm * 100).toFixed(0)).join(' ')}, edges ${Object.values(m.edges).map(v => (v * 100).toFixed(0)).join(' ')}, calls ${R.info.render.calls}`);
    }
  }
  for (let i = 0; i < bad.length; i += 6) log('WHY ' + bad.slice(i, i + 6).join(' | '));
  if (bad.length && !q.soft) throw new Error(`the law refuses (${bad.length}): ${bad.slice(0, 8).join(' | ')}`);
}
