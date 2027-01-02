// Numbers of the shelf deeds: where the hands and the held thing really are. node --import nodeload.mjs kit3d_hands.mjs STAGE3D
import { pathToFileURL } from 'node:url';
const base = pathToFileURL(process.argv[2] + '/').href, A = await import(base + 'data_parts.js'), D = await import(base + 'data_deeds.js'), THREE = await import('three');
const V = p => new THREE.Vector3(...p), dist = (a, b) => V(a).distanceTo(V(b));
const act = (name, o = {}) => A.DEEDS[name]({}, { from: [0, 0], yaw: 0, floor: 0, as: 'stand', speed: 1, ...o });
const thing = (is, at) => ({ name: is, is, at, yaw: 0, state: {} });
const on = (got, t, v) => V(v).applyQuaternion(new THREE.Quaternion(...got.thing(t).q)).add(V(got.thing(t).p)).toArray();   // a point of the held thing, in the room
const neck = P => V(D.spotOn(P, 'shoulder')).add(V(D.spotOn(P, 'shoulder_l'))).multiplyScalar(0.5).add(new THREE.Vector3(0, 0.045, 0)).toArray();
const out = {};

// the blade: how near the neck it stops, and stays
{ const got = act('blade_to_neck', { thing: thing('long_blade', [-0.32, 1.07, 0.3]) }), other = act('blade_to_neck_other', { with: { at: [0, 0], yaw: 0 } });
  const gap = t => { const a = V(on(got, t, [0, 0.014, -0.28])), b = V(on(got, t, [0, 0.014, 0.55])), n = V(neck(other.pose(t))), ab = b.clone().sub(a), k = Math.max(0, Math.min(1, n.clone().sub(a).dot(ab) / ab.lengthSq())); return a.addScaledVector(ab, k).distanceTo(n); };
  out.blade = { at_stop: gap(1.55), held: gap(3.0), before: gap(1.1), tip: on(got, 2.5, [0, 0.014, 0.55]), neck: neck(other.pose(2.5)), hand: D.palm(got.pose(2.5), 'R'), grip: on(got, 2.5, [0, 0.018, -0.385]) }; }

// the catch: the bare hand on the blade
{ const got = act('blade_caught', { thing: thing('long_blade', [-0.32, 1.07, 0.3]) }), other = act('blade_caught_other', { with: { at: [0, 0], yaw: 0 } });
  const a = V(on(got, 2.2, [0, 0.014, -0.28])), b = V(on(got, 2.2, [0, 0.014, 0.55])), h = V(D.palm(other.pose(2.2), 'L')), ab = b.clone().sub(a), k = Math.max(0, Math.min(1, h.clone().sub(a).dot(ab) / ab.lengthSq()));
  out.caught = { hand_to_blade: a.addScaledVector(ab, k).distanceTo(h), along: k, hand: h.toArray(), tip: b.toArray() }; }

// every held thing: the hand is on its grip when it is taken, and when it is left
const TAKE = { crack_egg: ['egg', [-0.32, 1.07, 0.36], 0.5, 2.2], light_burner: ['match', [-0.3, 1.07, 0.35], 0.45, null], take_plate_down: ['white_plate', [-0.15, 1.62, 0.45], 0.9, 2.4], slide_plate: ['white_plate', [-0.14, 1.07, 0.38], 0.4, 1.5],
  turn_hourglass: ['running_hourglass', [-0.24, 1.07, 0.42], 0.6, 4.45], eat_bite: ['bread_piece', [-0.24, 1.07, 0.4], 0.5, 2.85], cover_with_glass: ['glass_cover', [-0.4, 1.07, 0.45], 0.6, 2.7], hold_on_fingertips: ['egg', [-0.3, 1.07, 0.4], 0.5, null],
  blade_to_neck: ['long_blade', [-0.32, 1.07, 0.3], 0.5, null], seat_eat_bite: ['bread_piece', [-0.22, 0.75, 0.42], 0.5, 2.85] };
const grips = { egg: [0, 0.028, 0], match: [0, 0.006, -0.025], white_plate: [0.134, 0.022, 0], running_hourglass: [0.0645, 0.14, 0.037], bread_piece: [0, 0.022, 0], glass_cover: [0, 0.224, 0], long_blade: [0, 0.018, -0.385] };
out.take = {};
for (const [n, [is, at, t0, t1]] of Object.entries(TAKE)) {
  const seat = n.startsWith('seat_'), got = act(n, { thing: thing(is, at), as: seat ? 'chair' : 'stand' }), r = { on_grip: dist(D.palm(got.pose(t0), 'R'), on(got, t0, grips[is])), from_rest: dist(got.thing(t0 - 0.01).p, at) };
  if (t1 !== null) { r.left_grip = dist(D.palm(got.pose(t1), 'R'), on(got, t1, grips[is])); r.left = got.thing(got.len).p; }
  r.end = got.thing(got.len).p; out.take[n] = r; }
{ const got = act('turn_hourglass', { thing: thing('running_hourglass', [-0.24, 1.07, 0.42]) }), up = t => on(got, t, [0, 1, 0])[1] - got.thing(t).p[1];
  out.glass = { up_start: up(0.5), up_mid: up(2.5), up_end: up(4.9), low_mid: Math.min(got.thing(2.5).p[1], on(got, 2.5, [0, 0.28, 0])[1]), also: got.also }; }

// whisper: how far the mouth is from the ear
{ const got = act('whisper_in_ear', { with: { at: [0.3, 0.5], yaw: Math.PI } }), other = act('whisper_in_ear_other', { from: [0.3, 0.5], with: { at: [0, 0], yaw: got.end.yaw } }), t = 2.0;
  const head = (P, v) => V(D.spotOn(P, 'head')).add(V(v).applyQuaternion(new THREE.Quaternion(...P.qn))).toArray(), P = got.pose(t), Q = other.pose(t), mouth = head(P, [0, -0.07, 0.005]);
  out.whisper = { mouth, ears: [head(Q, [0.085, -0.02, -0.1]), head(Q, [-0.085, -0.02, -0.1])], near: Math.min(dist(mouth, head(Q, [0.085, -0.02, -0.1])), dist(mouth, head(Q, [-0.085, -0.02, -0.1]))), faces: dist(head(P, [0, 0, 0]), head(Q, [0, 0, 0])) }; }

// seated: on a chair and on a bar stool the hands keep the same height over the seat; getting up ends standing, beside the seat
{ const c = act('seat_lean_in', { as: 'chair' }).pose(1.5), s = act('seat_lean_in', { as: 'stool' }).pose(1.5), up = act('seat_get_up', { as: 'stool' }), u2 = act('seat_get_up', { as: 'chair' });
  out.seat = { chair_hip: c.hip[1], stool_hip: s.hip[1], chair_hand: D.palm(c, 'L')[1], stool_hand: D.palm(s, 'L')[1], end: up.end, end_hip: up.pose(up.len).hip, chair_end: u2.end, stool_feet: act('seat_talk', { as: 'stool' }).pose(0.1).aL[1] }; }

// stepping between: ends where it walked to, arms wide
{ const got = act('step_between'), P = got.pose(2.5); out.between = { end: got.end.at, hip: P.hip, wide: dist(D.palm(P, 'L'), D.palm(P, 'R')) }; }
{ const P = act('freeze_mid_step').pose(1.5); out.freeze = { low: Math.min(P.aL[1], P.aR[1]), high: Math.max(P.aL[1], P.aR[1]) }; }
// nothing is NaN anywhere
out.bad = [];
for (const n of Object.keys((await import(base + 'library.js')).LIB.deeds)) for (const k of [n, n + '_other']) { if (!A.DEEDS[k]) continue; const g = act(k, { as: n.startsWith('seat_') ? 'chair' : 'stand', with: { at: [0, 1], yaw: Math.PI } }); for (let t = 0; t <= g.len + 0.01; t += 0.1) { const P = g.pose(t), T = g.thing && g.thing(t); if ([...P.hip, ...P.hL, ...P.hR, ...P.qn, ...(T ? [...T.p, ...T.q] : [])].some(x => !Number.isFinite(x))) { out.bad.push(k); break; } } }
out.notes = A.NOTES;
process.stdout.write(JSON.stringify(out, (k, v) => typeof v === 'number' ? Math.round(v * 1000) / 1000 : v));
