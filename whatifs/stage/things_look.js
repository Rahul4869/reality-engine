// THINGS_LOOK: each new thing by name, alone on a plain floor, to be judged by eye: node run.mjs scene=things_look out=DIR [w=640 h=480]
import * as THREE from 'three'; import { U } from './ink.js'; import { sun, aim } from './look.js'; import * as T from './things.js';
export async function film(R, W, H, grab, q, log) {
  const sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(30, W / H, 0.01, 100); sc.background = new THREE.Color('#4d8c80'); U.uKeyRoom.value.set('#fffaf2'); U.uShRoom.value.set('#93a4c8'); U.uKeyFig.value.set('#fff6e6'); U.uShFig.value.set('#b3a6c4'); U.uPx.value = 3; U.uPxRoom.value = 2;
  const list = [['bus', {}, 'shut'], ['bus', {}, 'open', 1], ['chair', {}], ['officechair', {}], ['cake', { text: 'ABC' }, 'whole'], ['cake', {}, 'cut', 1], ['passport', {}], ['plane', { text: 'AB' }], ['boardingpass', { text: 'ABC' }], ['boardingpass', { old: true }, 'old'], ['doorway', {}, 'open', 1], ['doorway', { real: true }, 'real', 1],
    ['envelope', { text: 'ABC' }, 'open', 1], ['envelope', { text: 'ABC' }, 'openfront', 1, 'front'], ['envelope', {}, 'shutfront', 0, 'front'],
    ['lanyard', { text: 'ABC' }], ['lanyard', { text: 'ABC' }, 'front', undefined, 'front'], ['lanyard', { badge: false }, 'barefront', undefined, 'front'],
    ['toyplane', {}], ['toyplane', {}, 'front', undefined, 'front'],
    ['passport_open', { text: 'ABC' }], ['passport_open', { text: 'ABC' }, 'front', undefined, 'front'],
    ['photostrip', { text: 'ABC' }], ['photostrip', {}, 'front', undefined, 'front'],
    ['stamp', { text: 'ABC' }], ['stamp', {}, 'front', undefined, 'front'],
    ['notebook_cover', { text: 'ABC' }], ['notebook_cover', {}, 'front', undefined, 'front'],
    ['keys', {}], ['keys', {}, 'front', undefined, 'front'],
    ['wristphone_case', {}], ['wristphone_case', {}, 'front', undefined, 'front'],
    ['briefcase', {}], ['briefcase', {}, 'front', undefined, 'front'],
    ['glasses', {}], ['glasses', {}, 'front', undefined, 'front'],
    ['umbrella_open', {}], ['umbrella_open', {}, 'front', undefined, 'front'],
    ['canoe', {}], ['canoe', {}, 'front', undefined, 'front'],
    ['foldingchair', {}], ['foldingchair', {}, 'front', undefined, 'front'], ['foldingchair', {}, 'folded', 1],
    ['photocamera', {}, 'flash', 1], ['photocamera', {}, 'flashfront', 1, 'front'],
    ['stopsign', { text: 'ABC' }], ['stopsign', { text: 'ABC' }, 'front', undefined, 'front'], ['stopsign', {}, 'bent', 0.55],
    ['sheetline', {}], ['sheetline', {}, 'front', undefined, 'front'],
    ['kettle', {}], ['kettle', {}, 'front', undefined, 'front'],
    ['fridge', {}, 'open', 1], ['fridge', {}, 'openfront', 1, 'front'], ['fridge', {}, 'shutfront', 0, 'front'],
    ['ticketdesk', { striped: true, text: 'ABC' }], ['ticketdesk', { striped: true }, 'front', undefined, 'front'],
    ['moving_box', {}], ['moving_box', {}, 'front', undefined, 'front'],
    ['washing_basket', {}], ['washing_basket', {}, 'front', undefined, 'front'],
    ['trolley_caserow', {}], ['trolley_caserow', {}, 'front', undefined, 'front'],
    ['car', { lamps: true, roll: 0.7 }], ['car', {}, 'front', undefined, 'front'],
    ['van', {}, 'open', 1], ['van', {}, 'shut', 0],
    ['motorbike', {}], ['motorbike', {}, 'front', undefined, 'front'],
    ['bicycle', {}], ['bicycle', {}, 'front', undefined, 'front'],
    ['piano', {}, 'open', 1], ['piano', {}, 'front', 1, 'front'],
    ['televisions', {}], ['televisions', {}, 'front', undefined, 'front'],
    ['television', { show: '#7fb8d8' }], ['television', { show: '#e88aa8' }, 'front', undefined, 'front'],
    ['pram', {}], ['pram', {}, 'front', undefined, 'front'],
    ['ladder', {}], ['ladder', { lean: 0.35 }, 'leaning', undefined],
    ['suitcase', {}], ['suitcase', {}, 'front', undefined, 'front'],
    ['sailboat', { text: 'ABC' }], ['sailboat', { text: 'ABC' }, 'front', undefined, 'front'],
    ['captaincap', {}], ['captaincap', {}, 'front', undefined, 'front'],
    ['alarmclock', {}], ['alarmclock', {}, 'front', undefined, 'front'],
    ['notepad', { text: 'ABC' }], ['notepad', {}, 'front', undefined, 'front'],
    ['clippers', {}], ['clippers', {}, 'front', undefined, 'front'],
    ['fishplate', {}], ['fishplate', {}, 'front', undefined, 'front']];
  for (const [n, o, tag, k, view] of list) {
    const t = T.ALL[n](o); if (t.open && k !== undefined) t.open(k); else if (t.open && tag === 'shut') t.open(0);
    if (t.fold && k !== undefined) t.fold(k); if (t.bend && k !== undefined) t.bend(k); if (t.flash && k !== undefined) t.flash(k);
    if (t.flap) t.flap(0.35); if (t.wave) t.wave(1.25); if (t.rock) t.rock(0.7); if (t.ring) t.ring(0.45); if (t.eye) t.eye(0.65); if (t.buzz) t.buzz(0.3);
    sc.add(t.root); const b = new THREE.Box3().setFromObject(t.root), c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3()), r = Math.max(s.x / (W / H), s.y, s.z * 0.6) * 0.62 + s.length() * 0.12, d = r / Math.tan(15 * Math.PI / 180);
    const flat = s.y < 0.06, dir = view === 'front' ? new THREE.Vector3(0, flat ? 1.9 : 0.42, flat ? 0.35 : 1).normalize() : new THREE.Vector3(0.45, flat ? 1.6 : 0.35, 1).normalize(), p = c.clone().addScaledVector(dir, d); cam.position.copy(p); cam.lookAt(c); cam.updateProjectionMatrix(); aim(L, [-0.4, 0.75, 0.55], { p: [p.x, p.y, p.z], look: [c.x, c.y, c.z], fov: 30 }, W / H); R.render(sc, cam); await grab(`thing_${n}${tag ? '_' + tag : ''}.jpg`); sc.remove(t.root);
  }
  log(`things drawn: ${list.length}`);
}
