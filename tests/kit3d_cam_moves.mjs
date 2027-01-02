// Copied from the camera part (test_cam.mjs); one change: the first shot has no walk in it, because a walk is followed even when it opens a place.
// the pure moves on made-up people and a made-up wall: node test_cam.mjs
import { registerHooks } from 'node:module';
registerHooks({ resolve(s, c, n) { if (s === 'three') return { url: 'THREE_URL', shortCircuit: true }; return n(s, c); } });
const M = await import('KIT_URLcam_more.js'); let red = 0; const ok = (v, what) => { if (!v) { red++; console.log('RED', what); } };
const man = (x, z, yaw = 0) => ({ eyes: () => [x, 1.6, z], chest: () => [x, 1.3, z], hip: () => [x, 0.93, z], yaw: () => yaw });
const walk = { eyes: t => [0, 1.6, t * 1.2], chest: t => [0, 1.3, t * 1.2], hip: t => [0, 0.93, t * 1.2], yaw: () => 0 };
for (const aspect of [16 / 9, 9 / 16]) {
  const P = { aspect, floor: () => 0, free: () => true, others: [] }, a = man(0, 0, 0), b = man(1.4, 1.2, Math.PI);
  for (const m of Object.keys(M.PLAN)) {
    const S = m === 'follow' ? walk : a, o = { to: b }, f = M.PLAN[m](3, S, P, o); let prev = null, jump = 0;
    for (let i = 0; i <= 90; i++) { const c = f(i / 30); ok([...c.p, ...c.l, c.fov, c.focus].every(Number.isFinite), `${m} ${aspect.toFixed(2)} numbers`); ok(c.p[1] > 0.2, `${m} in the ground`); ok(Math.hypot(...c.p.map((v, k) => v - S.eyes(i / 30)[k])) > 0.42, `${m} in his head`); if (prev) jump = Math.max(jump, Math.hypot(...c.p.map((v, k) => v - prev[k]))); prev = c.p; }
    ok(!f.bad, `${m} ${aspect.toFixed(2)} breaks the law in an empty place: ${JSON.stringify(f.why)}`); ok(jump < 1.3, `${m} jumps ${jump.toFixed(2)} m in one picture`);
    const face = m === 'whip' || m === 'rack' ? b : S, c = f(2.9), [x, y, z] = M.inPicture(c, face.eyes(2.9), aspect); ok(m === 'leave' || z > 0 && Math.abs(x) < 0.9 && Math.abs(y) < 0.9, `${m} ${aspect.toFixed(2)} the face is not in the picture at the end: ${x.toFixed(2)} ${y.toFixed(2)}`);
  }
  // a wall between him and where the camera was asked to stand: it must go elsewhere
  const wall = (p, q) => { for (let i = 0; i <= 40; i++) { const k = i / 40, x = p[0] + (q[0] - p[0]) * k, z = p[2] + (q[2] - p[2]) * k; if (z > 0.6 && z < 0.8 && x > -0.5) return false; } return true; };
  for (const m of ['settle', 'round', 'crash', 'blow', 'reveal', 'loom']) { const f = M.PLAN[m](3, a, { ...P, free: wall }, {}); for (let i = 0; i <= 30; i++) ok(wall(a.eyes(), f(i / 10).p), `${m}: a wall between the camera and the face`); }
}
for (const e of Object.values(M.EASE)) { ok(Math.abs(e(0)) < 1e-6 && Math.abs(e(1) - 1) < 1e-6, 'an ease does not go 0 to 1'); }
ok(M.EASE.weigh(0.08) < 0.01, 'weight does not leave late'); ok(M.EASE.weigh(1) - M.EASE.weigh(0.9) < 0.02, 'weight does not arrive softly');
const j = M.jolt({ p: [0, 1.6, 3], l: [0, 1.5, 0] }, 1.05, 1); ok(Math.abs(j.l[1] - 1.5) > 0.005, 'no jolt'); ok(M.jolt({ p: [0, 1.6, 3], l: [0, 1.5, 0] }, 2, 1).l[1] === 1.5, 'the jolt does not stop');
// the choice
const sh = (a, who, more) => ({ a, b: a + 3, pl: 'road', who, ...more }), story = [
  sh(0, { x: {} }), sh(3, { x: { face: 'hard' } }), sh(6, { x: { face: 'calm' }, y: { do: [['lib_punch', '+1', 'x']] } }), sh(9, { x: { face: 'shock' } }), sh(12, { x: { face: 'shock' } }),
  sh(15, { y: { do: [['run', '-0.3', 'spot']] } }), sh(18, { x: {}, y: {} }), sh(40, { x: { face: 'shock' } }), sh(43, { x: {} }, { cam: { move: 'push' } })];
const got = M.chooseAll(story).map(c => c.move); console.log('choice:', got.join(' '));
ok(got[0] === 'dive', 'the first shot of a place'); ok(got[1] === 'settle', 'a great move 3 s after another'); ok(got[2] === 'blow', 'a blow'); ok(got[3] === 'settle' || got[3] === 'crash', 'shock'); ok(got[5] === 'follow', 'a run is followed'); ok(got[6] === 'rack', 'two quiet'); ok(got[7] === 'settle', 'the same great move twice in a minute'); ok(got[8] === 'push', 'the paper wins');
ok(M.chooseAll([sh(0, { x: {} }), sh(70, { x: { face: 'shock' } })])[1].move === 'crash', 'shock, long after');
const many = M.chooseAll(Array.from({ length: 60 }, (_, i) => sh(i * 2, { x: { face: 'shock' } }))); const great = many.filter(c => M.GREAT.includes(c.move)).length; ok(great <= 6, `${great} great moves in 2 minutes`);
console.log(red ? red + ' RED' : 'all green');
