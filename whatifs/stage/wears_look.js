// WEARS_LOOK: what somebody wears, by a word in his row (stagerows.WEARS), to be judged by eye: node run.mjs scene=wears_look w=960 h=540 out=DIR
// The apron on grubb standing, talking with an arm up, and sitting (front and half left); the shaved stripe on two different people (front, half left, from behind over the shoulder).
import * as THREE from 'three'; import { U } from './ink.js'; import { V } from './shapes.js';
import * as ACT from './actions.js'; import * as FC from './face.js'; import { person } from './people.js'; import { chair } from './stock.js';
import { sun, aim } from './look.js'; import { lit } from './light.js';
const P = [0, 0, 2.2];      // where he stands, facing +z (the front camera)
const ENTRIES = [      // [name, who, wears, deed, at seconds, camera p, camera look, his z, his yaw, his x]: the front poses beside the island (behind it, the island hides his knees), the behind poses turned to the back wall so the room is behind him, not the void
  ['wears_apron_grubb_standing_front', 'grubb', ['apron'], 'idle', 0, [1.55, 1.35, 5.7], [1.55, 1.0, 2.6], 2.6, 0, 1.55],
  ['wears_apron_grubb_talking_front', 'grubb', ['apron'], 'talk', 1.65, [1.55, 1.35, 5.7], [1.55, 1.0, 2.6], 2.6, 0, 1.55],
  ['wears_apron_grubb_sitting_front', 'grubb', ['apron'], 'sit', 1.2, [1.55, 1.3, 5.5], [1.55, 0.95, 2.4], 2.6, 0, 1.55],
  ['wears_apron_grubb_sitting_half_left', 'grubb', ['apron'], 'sit', 1.2, [-2.3, 1.35, 4.7], [0, 0.95, 2.0], 2.2, 0],
  ['wears_stripe_you_front', 'you', ['shaved_stripe'], 'idle', 0, [0, 1.62, 4.05], [0, 1.45, 2.2]],
  ['wears_stripe_you_half_left', 'you', ['shaved_stripe'], 'idle', 0, [-0.95, 1.66, 3.8], [0, 1.45, 2.2]],
  ['wears_stripe_you_behind', 'you', ['shaved_stripe'], 'idle', 0, [0.30, 1.88, 3.75], [-0.02, 1.5, 2.2], 2.2, Math.PI],
  ['wears_stripe_driver_front', 'driver', ['shaved_stripe'], 'idle', 0, [0, 1.62, 4.05], [0, 1.45, 2.2]],
  ['wears_stripe_driver_half_left', 'driver', ['shaved_stripe'], 'idle', 0, [-0.95, 1.66, 3.8], [0, 1.45, 2.2]],
  ['wears_stripe_driver_behind', 'driver', ['shaved_stripe'], 'idle', 0, [0.30, 1.88, 3.75], [-0.02, 1.5, 2.2], 2.2, Math.PI],
];
export async function film(R, W, H, grab, q, log) {
  const { load } = await import('./law.js'), { place } = await import('./place_kitchen.js'), K = load(place), sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(36, W / H, 0.05, 200);
  sc.add(K.root);
  for (const [name, who, wears, deed, at, cp, cl, pz, yaw, px] of ENTRIES) { const z0 = pz === undefined ? P[2] : pz, yw = yaw || 0, x0 = px || 0;
    K.reset(); const li = K.light('day'); K.see('front', true); K.update(0); sc.background = new THREE.Color(li.back); aim(L, li.key, { p: cp, look: cl, fov: 36 }, W / H);
    U.uPx.value = 3.8; U.uPxRoom.value = 2.1;
    const fig = person(who, wears); fig.seed = 0.4; sc.add(fig.root); fig.reset();
    let seatThing = null;
    if (deed === 'sit') { seatThing = chair({}); seatThing.root.position.set(x0 - Math.sin(yw) * 0.25, 0, z0 - Math.cos(yw) * 0.25); seatThing.root.rotation.y = yw; sc.add(seatThing.root); }
    const from = { x: x0, z: z0, yaw: yw }, fn = ACT.DEEDS[deed]({ fig, from, seed: fig.seed, d: 3, ...(deed === 'sit' ? { seat: [x0 - Math.sin(yw) * 0.25, 0.46, z0 - Math.cos(yw) * 0.25] } : {}) });
    const c = { p: cp, look: cl, fov: 36 };
    for (let u = 0; u < at; u += 1 / 25) { const Q = { ...fn(u) }; Q.face = FC.FACES[deed === 'talk' ? 'happy' : 'calm']; Q.blink = 0; fig.eye = V(...cp); fig.sim(Q, 1 / 25); }
    const Q = { ...fn(at) }; Q.face = FC.FACES[deed === 'talk' ? 'happy' : 'calm']; Q.blink = 0; fig.eye = V(...cp); fig.apply(Q);
    cam.position.set(...cp); cam.fov = 36; cam.updateProjectionMatrix(); cam.lookAt(...cl);
    lit(R, sc, cam, { state: K.state, on: true });
    await grab(name + '.jpg');
    sc.remove(fig.root); if (seatThing) sc.remove(seatThing.root);
    log(`${name}: ${who} ${wears.join('+') || 'plain'} ${deed}`);
  }
}
