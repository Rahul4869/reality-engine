// THINGS_LOOK: each new thing by name, alone on a plain floor, to be judged by eye: node run.mjs scene=things_look out=DIR [w=640 h=480]
import * as THREE from 'three'; import { U } from './ink.js'; import { sun, aim } from './look.js'; import * as T from './things.js';
export async function film(R, W, H, grab, q, log) {
  const sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(30, W / H, 0.01, 100); sc.background = new THREE.Color('#4d8c80'); U.uKeyRoom.value.set('#fffaf2'); U.uShRoom.value.set('#93a4c8'); U.uKeyFig.value.set('#fff6e6'); U.uShFig.value.set('#b3a6c4'); U.uPx.value = 3; U.uPxRoom.value = 2;
  const list = [['bus', {}, 'shut'], ['bus', {}, 'open', 1], ['chair', {}], ['officechair', {}], ['cake', { text: 'ABC' }, 'whole'], ['cake', {}, 'cut', 1], ['passport', {}], ['plane', { text: 'AB' }], ['boardingpass', { text: 'LATE' }], ['boardingpass', { old: true }, 'old'], ['doorway', {}, 'open', 1], ['doorway', { real: true }, 'real', 1]];
  for (const [n, o, tag, k] of list) {
    const t = T.ALL[n](o); if (t.open && k !== undefined) t.open(k); else if (t.open && tag === 'shut') t.open(0); sc.add(t.root); const b = new THREE.Box3().setFromObject(t.root), c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3()), r = Math.max(s.x / (W / H), s.y, s.z * 0.6) * 0.62 + s.length() * 0.12, d = r / Math.tan(15 * Math.PI / 180);
    const flat = s.y < 0.06, dir = new THREE.Vector3(0.45, flat ? 1.6 : 0.35, 1).normalize(), p = c.clone().addScaledVector(dir, d); cam.position.copy(p); cam.lookAt(c); cam.updateProjectionMatrix(); aim(L, [-0.4, 0.75, 0.55], { p: [p.x, p.y, p.z], look: [c.x, c.y, c.z], fov: 30 }, W / H); R.render(sc, cam); await grab(`thing_${n}${tag ? '_' + tag : ''}.jpg`); sc.remove(t.root);
  }
  log(`things drawn: ${list.length}`);
}
