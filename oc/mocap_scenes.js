// EIGHT SHORT SCENES, the same room, camera, light and faces; only the bodies' deeds differ. mode=clip scene=mocap_scenes n=0..7 v=old|new
//  v=new: deeds from key poses of recorded people.  v=old: the nearest deed code3 had.  No sound, no words on screen.
import { place } from './kitchen.js'; import { START } from './motion4.js';
const q = Object.fromEntries(new URLSearchParams(globalThis.location?.search || '')), N = +(q.n || 0), NEW = q.v === 'new';
// eyes only: the head is left to the deed
const eyes = p => (P, t) => { P.eyes = p(t); P.eyesK = 1; };
const at = (n, x, y, z) => ({ at: START(n) });
const toCam = () => [0, 1.35, 6];
const E_ = (x, z, y = 1.42) => eyes(() => [x, y, z]);
// what each scene is: d seconds, the shot (middle of the picture, its height in metres), hits that shake the picture, and two people
const LIST = [
  // 0 one pulls, the other holds back
  () => { const a = START('pull_resist_a'), b = START('pull_resist_b'), T = [0.33, 1.02, 2.50];
    return { name: 'pull_resist', d: 3.6, on: [-0.20, 0.84, 2.36], h: 2.15, cast: {
      you: { at: a, seed: 2, partner: 'nina', deeds: [NEW ? { t: 0, do: 'pull_resist', role: 'a' } : { t: 0, do: 'pull', side: 'R', target: T, tugs: [1.25, 2.65], strain: 0.4 }], face: [[0, 'calm'], [0.45, 'angry'], [1.2, 'effort']], tune: E_(b.x, b.z, 1.38) },
      nina: { at: b, seed: 4, partner: 'you', deeds: [NEW ? { t: 0, do: 'pull_resist', role: 'b' } : { t: 0, do: 'pull', side: 'R', target: T, tugs: [1.95, 3.0], strain: 0.3 }], face: [[0, 'calm'], [0.5, 'surprised'], [1.3, 'effort']], tune: E_(a.x, a.z) } } }; },
  // 1 a quarrel
  () => { const a = START('quarrel_a'), b = START('quarrel_b');
    return { name: 'quarrel', d: 3.8, on: [0.02, 0.88, 2.34], h: 2.12, cast: {
      you: { at: a, seed: 2, mood: 'angry', deeds: [NEW ? { t: 0, do: 'quarrel', role: 'a' } : { t: 0, do: 'talk', side: 'R', mood: 'angry' }], say: [{ t: 0.80, text: 'I *never* said that!', loud: 0.9 }, { t: 2.20, text: 'You *did*.', loud: 0.8 }], face: [[0, 'angry']], tune: E_(b.x, b.z, 1.38) },
      nina: { at: b, seed: 4, mood: 'angry', deeds: [NEW ? { t: 0, do: 'quarrel', role: 'b' } : { t: 0, do: 'talk', side: 'R', mood: 'angry' }], say: [{ t: 0.15, text: 'You *always* do this.', loud: 0.9 }, { t: 2.75, text: 'Get *out*!', loud: 1.0 }], face: [[0, 'angry']], tune: E_(a.x, a.z) } } }; },
  // 2 comfort: both hands on the shoulders
  () => { const a = START('comfort_a'), b = START('comfort_b');
    return { name: 'comfort', d: 3.4, on: [0.14, 0.88, 2.34], h: 2.12, cast: {
      nina: { at: a, seed: 4, mood: 'tired', deeds: [NEW ? { t: 0, do: 'comfort', role: 'a' } : { t: 0, do: 'listen', arms: 'down' }], face: [[0, 'sad'], [1.6, 'cry', 0.3]], tune: (P, t) => { P.eyes = [a.x + 0.35, 0.7, a.z]; P.eyesK = 1; } },
      you: { at: b, seed: 2, partner: 'nina', deeds: NEW ? [{ t: 0, do: 'comfort', role: 'b' }] : [{ t: 0, do: 'walk', to: { x: a.x + 0.50, z: b.z, yaw: b.yaw }, d: 1.1 }, { t: 1.15, do: 'hug', target: [a.x, 1.10, a.z] }], face: [[0, 'calm'], [0.5, 'sad', 0.25]], tune: E_(a.x + 0.1, a.z, 1.32) } } }; },
  // 3 crying
  () => { const a = START('cry');
    return { name: 'cry', d: 3.6, on: [0.12, 0.87, 2.36], h: 2.12, cast: {
      nina: { at: a, seed: 4, deeds: [NEW ? { t: 0, do: 'cry', d: 3.6 } : { t: 0, do: 'cry_c3', d: 3.6 }], face: [[0, 'sad'], [0.45, 'cry', 0.3]], tune: E_(a.x, a.z + 0.5, 0.6) },
      you: { at: { x: 0.66, z: 2.30, yaw: -1.05 }, seed: 2, deeds: [{ t: 0, do: 'idle' }], face: [[0, 'calm'], [1.2, 'sad', 0.3]], tune: E_(a.x, a.z, 1.25) } } }; },
  // 4 laughing
  () => { const a = START('laugh');
    return { name: 'laugh', d: 3.4, on: [0.12, 0.87, 2.36], h: 2.12, cast: {
      you: { at: a, seed: 2, deeds: [NEW ? { t: 0, do: 'laugh', d: 3.4 } : { t: 0, do: 'laugh_c3', d: 3.4 }], face: [[0, 'happy'], [0.30, 'laugh', 0.2]], tune: E_(0.66, 2.30, 1.38) },
      nina: { at: { x: 0.66, z: 2.30, yaw: -1.05 }, seed: 4, deeds: [{ t: 0, do: 'idle' }], face: [[0, 'calm'], [1.3, 'doubt', 0.2]], tune: E_(a.x, a.z) } } }; },
  // 5 scared
  () => { const a = START('scared');
    return { name: 'scared', d: 3.0, on: [0.12, 0.87, 2.36], h: 2.12, cast: {
      nina: { at: a, seed: 4, mood: 'afraid', deeds: NEW ? [{ t: 0, do: 'scared', mood: 'calm' }] : [{ t: 0, do: 'idle' }, { t: 0.36, do: 'react', size: 1.5, mood: 'afraid' }], face: [[0, 'calm'], [0.36, 'scared', 0.12]], tune: E_(a.x - 1.0, 3.6, 1.3) },
      you: { at: { x: 0.66, z: 2.30, yaw: -1.05 }, seed: 2, deeds: [{ t: 0, do: 'idle' }], face: [[0, 'calm']], tune: E_(a.x, a.z, 1.38) } } }; },
  // 6 one stumbles into the other (the hit is at 0.40 s)
  () => { // the old stumble goes straight ahead: it is stood side on, so that it meets the other and does not hide them
    const a = NEW ? START('stumble_into_a') : { x: 0.82, z: 2.36, yaw: -1.45 }, b = NEW ? START('stumble_into_b') : { x: -0.12, z: 2.30, yaw: -0.15 };
    const H = NEW ? 0.40 : 0.68;      // the moment they meet
    return { name: 'stumble_into', d: 3.0, on: [-0.02, 0.88, 2.40], h: 2.18, hits: [[H, 0.035]], cast: {
      you: { at: a, seed: 2, deeds: NEW ? [{ t: 0, do: 'stumble_into', role: 'a' }] : [{ t: 0, do: 'idle' }, { t: 0.32, do: 'stumble', dist: 0.55 }], face: [[0, 'calm'], [0.32, 'scared', 0.12], [1.5, 'surprised', 0.2], [2.1, 'sad', 0.2]], tune: (P, t) => { P.eyes = t < 1.2 ? [a.x + 1, 0.4, a.z] : [b.x + 0.7, 1.38, b.z]; P.eyesK = 1; } },
      nina: { at: b, seed: 4, deeds: NEW ? [{ t: 0, do: 'stumble_into', role: 'b' }] : [{ t: 0, do: 'idle' }, { t: H, do: 'react', size: 1.2, target: [a.x, 1.2, a.z] }], face: [[0, 'calm'], [H, 'surprised', 0.12], [1.5, 'angry', 0.2]], tune: (P, t) => { P.eyes = [a.x + Math.min(t, 1.8) * 0.5, 1.3, a.z]; P.eyesK = 1; } } } }; },
  // 7 an ordinary walk past one who stands
  () => { const from = { x: -1.55, z: 2.30, yaw: Math.PI / 2 }, to = { x: 0.62, z: 2.30, yaw: Math.PI / 2 };
    return { name: 'walk', d: 3.0, on: [-0.20, 0.90, 2.30], h: 2.18, cast: {
      nina: { at: from, seed: 4, deeds: [{ t: 0, do: NEW ? 'walk_rec' : 'walk_c3', to, d: 2.7 }], face: [[0, 'calm']], tune: E_(2, 2.3, 1.4) },
      you: { at: { x: 1.40, z: 1.85, yaw: -0.85 }, seed: 2, deeds: [{ t: 0, do: 'idle' }], face: [[0, 'calm']], tune: (P, t) => { P.eyes = [from.x + Math.min(t, 2.6) * 0.8, 1.4, 2.3]; P.eyesK = 1; } } } }; } ];
const S_ = LIST[N]();
export const scene = { d: S_.d, place, hits: S_.hits, cast: S_.cast, bounds: { x: [-3.0, 3.25], y: [0.12, 2.8], z: [0.75, 7.0] },
  shots: [{ name: S_.name, t0: 0, t1: S_.d, size: 'whole', on: S_.on, from: 0, scale: S_.h / 2.05, high: 0.22 }] };
