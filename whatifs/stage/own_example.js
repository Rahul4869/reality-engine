// AN EXAMPLE OF A MOMENT TYPED BY HAND (own.js has the rules): in the street, four seconds, a strap tied to the bus pulls him along on his heels. The row is {"own": "example", ...} with "hero" in its "who".
// scene(c) is a pure function of c.t: the same second gives the same answer, in any order; no Math.random, no clock, nothing kept from the call before. Metres and radians; x to the right, y up, z towards the audience; yaw 0 looks at the audience, +90 degrees to the right.
import { K, seg, ring, clamp } from './motion.js'; import { rope } from './rope.js';
export const make = () => ({ strap: rope({ r: 0.014, col: '#8a4b2c', sh: '#5b2f22' }) });      // things only this moment has: {name: {root, set?(v), open?(k)}}
export function scene(c) {
  const t = c.t, go = K(t, [[0, 0], [0.9, 0], [1.1, 0.35, 'out'], [3.0, 2.1, 'lin'], [3.3, 2.2, 'out']]), jerk = ring(t, 0.95, 3, 4), tight = seg(t, 0.75, 0.95, 'in');      // the slack goes out of the strap, one jerk, then he slides
  const x = 0.4 + go, z = 1.7 + go * 0.18, yaw = 1.15, bus = 9.3 + K(t, [[0, 0], [0.9, 0.3, 'in'], [3.0, 2.4, 'lin'], [3.4, 2.5, 'out']]);
  const P = c.carry(c.base.hero, { x, z, yaw }), hand = [x + 0.42 - 0.16 * tight, 1.02 + 0.05 * jerk, z + 0.2 - 0.07 * tight];      // the row's own pose, set down here with its feet; then only what differs
  P.x -= 0.26 * tight * Math.sin(yaw); P.z -= 0.26 * tight * Math.cos(yaw);      // the hips go back while the feet stay ahead: he hangs on the strap
  Object.assign(P, { lean: -0.10 - 0.42 * tight + 0.12 * jerk, dy: -0.06 - 0.08 * tight, hp: 0.12 * tight, hy: 0, gaze: false, shrug: 0.5 * tight, face: t < 0.8 ? 'surprised' : 'scared' });
  P.hL = [{ w: 1, p: [hand[0] + 0.05, hand[1] + 0.02, hand[2] + 0.02], dir: [0.8, 0.1, 0.5], nor: [0, -1, 0] }]; P.hR = [{ w: 1, p: hand, dir: [0.8, 0.1, 0.5], nor: [0, -1, 0] }]; P.gL = P.gR = { curl: [0.9, 1.4, 1.45, 1.5, 1.5], spread: 0.02 };
  const slide = tight * (1 - seg(t, 3.2, 3.5)); for (const f of ['fL', 'fR']) P[f] = { ...P[f], pitch: -0.32 * slide, toe: -0.32 * slide };      // on his heels
  const tail = [bus - 4.3, 0.75, 3.9], sag = 0.45 * (1 - tight), mid = k => [0, 1, 2].map(i => hand[i] + (tail[i] - hand[i]) * k - (i === 1 ? sag * 4 * k * (1 - k) : 0));
  return { people: { hero: P }, things: { bus: { at: [bus, 0, 4.4], turn: [0, 0, 0] }, strap: { set: [hand, mid(0.25), mid(0.5), mid(0.75), tail] } },
    camera: { p: [x + 0.6, 1.3 + 0.03 * jerk, 8.6], look: [x + 2.1, 1.0 + 0.03 * jerk, 2.0], fov: 37 - 5 * clamp(go / 2.2) } }; }
