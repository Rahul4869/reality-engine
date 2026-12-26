// MOVES_LOOK: the recorded deeds and their four mends, to be judged by eye. node run.mjs scene=moves_look n=0 w=1280 h=720 out=DIR
// Six scenes of 4 s at 25 frames a second, frames f00000.jpg .. f00099.jpg in DIR (n=0..5; all=1 draws all six as m0_f00000.jpg and so on):
// 0 a tall one hugs a child (kitchen)   1 a quarrel, a third one only watches (office)   2 one runs in and stops beside another (street)
// 3 one pulls, one holds back (street)  4 a fright, two watchers (kitchen)                 5 one laughs, one cries (kitchen)
import * as THREE from 'three'; import { U } from './ink.js'; import { V } from './shapes.js'; import { clamp, lerp } from './motion.js';
import * as ACT from './actions.js'; import * as FC from './face.js'; import { person, LOOKS } from './people.js'; import { Figure } from './figure.js';
import { sun, aim } from './look.js'; import { lit } from './light.js'; import { reactionFor } from './shot.js'; import { START } from './motion4.js';
const F25 = n => n / 25, wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
// the bystander reaction of paper.js, over a deed's pose (shot.js reactionFor): head and eyes to the hit, weight
// onto the other hip, a hand and the shoulders, 4 to 10 frames after it by his seed, then he stays there.
function react(Q, fig, R) {
  if (!R || Q.gaze === false) return Q;
  const aimP = R.aim, dx = aimP[0] - Q.x, dz = aimP[2] - Q.z, dist = Math.hypot(dx, dz) || 1, k = R.k, amt = R.amount;
  Q.hy = lerp(Q.hy || 0, clamp(wrap(Math.atan2(dx, dz) - (Q.yaw || 0) - (Q.tw || 0)) * 0.72, -1, 1), clamp(k * 1.3));
  Q.hp = lerp(Q.hp || 0, clamp(-Math.atan2(aimP[1] - fig.eyeY, dist) * 0.6, -0.45, 0.6), k * 0.8);
  if (k > 0) { Q.eyes = aimP; Q.eyesK = Math.max(Q.eyesK || 0, k); }
  const loc = clamp((dx * Math.cos(Q.yaw || 0) - dz * Math.sin(Q.yaw || 0)) / dist, -1, 1);
  Q.side = (Q.side || 0) + loc * 0.055 * k * amt; Q.sx = (Q.sx || 0) + loc * 0.035 * k * amt; Q.roll = (Q.roll || 0) - loc * 0.03 * k; Q.shrug = (Q.shrug || 0) + 0.28 * k * amt;
  return Q;
}
const child = () => new Figure({ ...LOOKS.you, k: 0.62, name: 'child', headK: 1.12 });
function cast(list) { return list.map((p, i) => { const f = p.fig || person(p.who); f.seed = i * 1.7 + 0.4; return { ...p, fig: f, seed: f.seed }; }); }
function scenes() {
  const at = (x, z, yaw) => ({ x, z, yaw }), off = (name, dx, dz) => { const s = START(name); return { x: s.x + dx, z: s.z + dz, yaw: s.yaw }; };
  return [
    { place: 'kitchen', cam: { p: [-1.8, 1.35, 5.6], look: [-1.8, 0.95, 1.6], fov: 38 }, people: cast([
        { who: 'grubb', fig: person('grubb'), deed: 'comfort', role: 'b', from: at(-1.8, 0.95, 0), face: t => t < 1.6 ? 'sad' : 'calm' },
        { fig: child(), deed: 'comfort', role: 'a', from: at(-1.8, 2.35, Math.PI), face: t => t < 1.6 ? 'sad' : 'happy' }]),
      setup: ps => { const [b, a] = ps; b.target = [a.from.x, a.fig.eyeY, a.from.z]; a.target = [b.from.x, b.fig.eyeY, b.from.z]; } },
    { place: 'office', cam: { p: [0.1, 1.55, 6.2], look: [0.0, 1.0, 1.4], fov: 40 }, people: cast([
        { who: 'you', deed: 'quarrel', role: 'a', from: off('quarrel_a', -0.55, -0.8), face: () => 'angry' },
        { who: 'nina', deed: 'quarrel', role: 'b', from: off('quarrel_b', -0.55, -0.8), face: () => 'angry' },
        { who: 'lady', deed: 'idle', from: at(1.15, 3.35, -2.35), face: () => 'surprised', watch: 0 }]),
      hits: [0.4, 0.4] },
    { place: 'street', people: cast([
        { who: 'nina', deed: 'run', from: at(-2.6, 2.35, 1.35), face: () => 'happy', to: at(0, 2.3, Math.atan2(-0.45, 0.05)), beside: { x: 0, z: 2.3, k: 1, axis: [1, 0] } },
        { who: 'you', deed: 'idle', from: at(0, 2.3, -1.2), face: () => 'calm', watch: 0 }]) },
    { place: 'street', people: cast([
        { who: 'you', deed: 'pull_resist', role: 'a', from: off('pull_resist_a', -0.3, 0.1), face: t => t < 0.5 ? 'calm' : 'effort' },
        { who: 'nina', deed: 'pull_resist', role: 'b', from: off('pull_resist_b', -0.3, 0.1), face: () => 'surprised' }]),
      hits: [F25(17), F25(17)] },
    { place: 'kitchen', cam: { p: [-1.9, 1.4, 6.0], look: [-1.9, 1.0, 1.6], fov: 38 }, people: cast([
        { who: 'you', deed: 'scared', from: at(-1.9, 2.2, 0.25), face: t => t < 0.44 ? 'calm' : 'scared' },
        { who: 'lady', deed: 'idle', from: at(-2.4, 2.5, 0.85), face: () => 'calm', watch: 0 },
        { who: 'driver', deed: 'idle', from: at(-1.05, 2.6, -0.85), face: () => 'calm', watch: 0 }]),
      hits: [F25(11)] },
    { place: 'kitchen', cam: { p: [-1.85, 1.4, 6.0], look: [-1.85, 1.0, 1.6], fov: 38 }, people: cast([
        { who: 'you', deed: 'laugh', from: at(-2.45, 2.35, 0.15), face: () => 'laugh' },
        { who: 'nina', deed: 'cry', from: at(-1.3, 2.3, -0.15), face: () => 'cry' }]) },
  ];
}
export async function film(R, W, H, grab, q, log) {
  const { load } = await import('./law.js'), all = q.all === '1' || q.all === 1, which = all ? [0, 1, 2, 3, 4, 5] : [clamp(+q.n || 0, 0, 5)];
  for (const idx of which) {
    const S = scenes()[idx], { place } = await import(`./place_${S.place}.js`), K = load(place), sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(35, W / H, 0.05, 200);
    sc.add(K.root); const c = S.cam || K.views.front, pass = !(q.pass === '0' || q.pass === 0);
    S.setup?.(S.people);
    for (const p of S.people) { sc.add(p.fig.root); p.fig.reset(); p.fig.eye = V(...c.p);
      p.fn = ACT.DEEDS[p.deed]({ fig: p.fig, from: p.from, to: p.to || null, target: p.target || null, role: p.role, beside: p.beside || null, seed: p.seed, d: p.deed === 'run' ? 2.2 : undefined }); }
    const plan = S.people.map((p, i) => [{ person: p.who || 'child', action: p.watch !== undefined ? 'idle' : p.deed, at: 0, t0: 0, d: 4, hit: (S.hits || [])[i] ?? (p.fn.d || 3) * 0.45 }]);
    const aimOf = ai => { const p = S.people[ai]; return [p.from.x, 1.32 * (p.fig.k || 1), p.from.z]; };
    const pre = `m${idx}_`;
    for (let n = 0; n < 100; n++) {
      const t = n / 25; K.reset(); const li = K.light('day'); K.see('front', true); K.update(t); sc.background = new THREE.Color(li.back); aim(L, li.key, c, W / H);
      U.uPx.value = 3.8; U.uPxRoom.value = 2.1;
      for (let j = 0; j < S.people.length; j++) { const p = S.people[j], Q = { ...p.fn(t) };
        if (p.watch !== undefined) { const R = reactionFor(plan, j, t, { seed: p.seed, hitOf: pc => pc.hit, aimOf }); react(Q, p.fig, R); }
        Q.face = FC.FACES[p.face(t)] || FC.FACES.calm; Q.blink = Math.max(Q.shut || 0, ACT.blinkAt(t, p.seed));
        p.fig.eye = V(...c.p); if (n > 0) p.fig.sim(Q, 1 / 25); p.fig.apply(Q); }
      cam.position.set(...c.p); cam.fov = c.fov; cam.updateProjectionMatrix(); cam.lookAt(...c.look);
      if (pass) lit(R, sc, cam, { state: K.state, on: true }); else R.render(sc, cam);
      await grab(all ? `${pre}f${String(n).padStart(5, '0')}.jpg` : `f${String(n).padStart(5, '0')}.jpg`);
    }
    log(`scene ${idx} (${S.place}): 100 frames`);
  }
}
