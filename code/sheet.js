// SHEET: the figure alone - 4 views and 6 faces on one still.
import * as THREE from 'three';
import { U, mat } from './ink.js'; import { Figure } from './figure.js'; import { FACES } from './face.js'; import { V } from './shapes.js';
export async function turnSheet(R, W, H, grab) {
  const sc = new THREE.Scene(), f = new Figure(); sc.add(f.root); sc.background = new THREE.Color('#5fb3bd');
  const k = new THREE.DirectionalLight('#fff', 1); k.position.set(-1.4, 3.2, 2.2); k.castShadow = true; k.shadow.mapSize.set(2048, 2048); Object.assign(k.shadow.camera, { left: -1.4, right: 1.4, top: 2.2, bottom: -1, near: 0.1, far: 8 }); k.shadow.radius = 1; k.shadow.bias = -0.0008; k.shadow.normalBias = 0.012; sc.add(k, k.target);
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), mat('#7fc6cc')); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; sc.add(fl); U.uMoonOn.value = 0; U.uLampOn.value = 0; U.uVig.value = 0; U.uKeyDir.value.copy(k.position).normalize();
  R.autoClear = false; R.setScissorTest(true); const vp = (x, y, w, h) => { R.setViewport(x, y, w, h); R.setScissor(x, y, w, h); R.clear(); U.uRes.value.set(w, h); };
  const views = [0, 0.75, Math.PI / 2, Math.PI], cam = new THREE.PerspectiveCamera(24, 1, 0.1, 50); U.uPx.value = 4.5;
  const at = (P, i) => { const b = { x: 0, z: 0, dy: -0.004, fL: { p: [0.085, 0, 0.10], yaw: 0.22, pitch: 0, toe: 0 }, fR: { p: [-0.085, 0, 0.10], yaw: -0.22, pitch: 0, toe: 0 }, aL: { sw: 0.06, out: 0.16, el: 0.32 }, aR: { sw: 0.0, out: 0.16, el: 0.4 }, yaw: 0, hr: 0.03, lean: 0.03, roll: 0.03, side: -0.02, ...P }; return b; };
  for (let i = 0; i < 4; i++) { const w = W * 0.6 / 4; vp(i * w, 0, w, H); f.eye = V(-Math.sin(views[i]) * 4, 1.5, Math.cos(views[i]) * 4); f.apply(at({ face: FACES[['deadpan', 'sly', 'smug', 'deadpan'][i]] })); cam.aspect = w / H; cam.fov = 30; cam.updateProjectionMatrix(); const a = -views[i], d = 4.15; cam.position.set(Math.sin(a) * d, 1.15, Math.cos(a) * d); cam.lookAt(0, 0.93, 0); R.render(sc, cam); }
  ['deadpan', 'sly', 'wide', 'grin', 'smug', 'effort'].forEach((n, i) => { const w = W * 0.4 / 2, h = H / 3, a = [-0.55, 0.5, 0, -0.35, 0.65, -0.8][i]; vp(W * 0.6 + (i % 2) * w, H - h - Math.floor(i / 2) * h, w, h); U.uPx.value = 11; f.eye = V(Math.sin(a) * 2.3, 1.6, Math.cos(a) * 2.3); f.apply(at({ face: { ...FACES[n], px: -Math.sin(a) * 0.9 }, hp: n === 'grin' ? -0.05 : 0.02 })); cam.aspect = w / h; cam.fov = 19; cam.updateProjectionMatrix(); cam.position.set(Math.sin(a) * 2.3, 1.62, Math.cos(a) * 2.3); cam.lookAt(0, 1.60, 0); R.render(sc, cam); });
  await grab('turn.png');
}
