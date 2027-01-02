// CASES: each deed once, as it will be used; for the numbers check and for the trial pictures. cam = [from, to, fov] in metres
const PI = Math.PI, six = [0, 1, 2, 3, 4, 5];
const sit = { from: [0, 0], yaw: 0, stance: 'sit', seat: 0.30, y: 0 }, friend = { from: [-0.34, 0.84], yaw: PI - 0.35, stance: 'kneel' };
export const CASES = [
  { n: 'helmet', who: [{ m: 'man', deed: 'helmet_off', a: { from: [0, 0] } }], cam: [[0.95, 1.55, 2.7], [0, 1.15, 0], 36] },
  { n: 'bag', who: [{ m: 'man', deed: 'bag_off', a: { from: [0, 0] } }], cam: [[1.0, 1.5, 2.7], [0, 1.15, 0], 36] },
  { n: 'belt', who: [{ m: 'man', deed: 'belt_off', a: { from: [0, 0] } }], cam: [[-0.8, 1.45, 2.8], [0, 1.05, 0], 36] },
  { n: 'give', who: [{ m: 'man', deed: 'hand_over', a: { from: [0, 0], yaw: 0.3, to: { from: [1.05, 0.2] }, thing: 'helmet' } }, { m: 'w1', deed: 'receive', a: { from: [1.05, 0.2], yaw: -0.7, to: { from: [0, 0] }, thing: 'helmet' } }], cam: [[0.5, 1.5, 3.4], [0.55, 1.1, 0.1], 36] },
  { n: 'givebelt', who: [{ m: 'man', deed: 'hand_over', a: { from: [0, 0], yaw: 0, stance: 'kneel', to: { from: [1.0, 0.1] }, thing: 'belt' } }, { m: 'w1', deed: 'receive', a: { from: [1.0, 0.1], yaw: -0.2, stance: 'kneel', to: { from: [0, 0] }, thing: 'belt' } }], cam: [[0.5, 1.2, 3.0], [0.5, 0.75, 0.1], 36] },
  { n: 'buckle', who: [{ m: 'man', deed: 'buckle_fail', a: { ...sit } }], cam: [[1.1, 1.15, 1.9], [0, 0.72, 0.2], 36] },
  { n: 'sleeve', who: [{ m: 'man', deed: 'hold_sleeve', a: { ...sit, with: friend } }, { m: 'w1', deed: 'buckle_help', a: { ...friend, with: sit } }], cam: [[2.2, 1.25, 1.3], [-0.15, 0.78, 0.42], 36] },
  { n: 'pull', who: [{ m: 'man', deed: 'pull', a: { from: [0, 0], beats: 1 } }], cam: [[3.0, 1.3, 1.3], [0, 0.85, 0.05], 36], rope: 1 },
  { n: 'six', who: six.map(i => ({ m: ['man', 'w1', 'w2', 'w3', 'w4', 'w5'][i], deed: 'pull', a: { from: [(i % 2 ? -1 : 1) * 0.17, -i * 0.72], side: i % 2 ? -1 : 1, i, beats: 1 } })), cam: [[3.6, 1.6, 2.6], [0, 0.8, -1.5], 42], rope: 1 },
  { n: 'gone', who: six.map(i => ({ m: ['man', 'w1', 'w2', 'w3', 'w4', 'w5'][i], deed: 'rope_gone', a: { from: [(i % 2 ? -1 : 1) * 0.30, -i * 0.80], side: i % 2 ? -1 : 1, i } })), cam: [[4.2, 1.7, 2.4], [0, 0.55, -2.0], 44] },
  { n: 'shield', who: [{ m: 'man', deed: 'shield', a: { from: [0, 0] } }, { m: 'eddie', deed: 'shielded', a: { from: [0, 0] } }], cam: [[2.0, 1.5, 1.3], [0, 0.2, -0.05], 38] },
  { n: 'load', who: [{ m: 'sniper', deed: 'load_bolt', a: { from: [0, 0] } }], cam: [[-1.15, 1.55, 1.75], [0, 1.28, 0.15], 32], sill: 1 },
  { n: 'eyeoff', who: [{ m: 'sniper', deed: 'eye_off', a: { from: [0, 0] } }], cam: [[-1.0, 1.5, 1.9], [0, 1.30, 0.10], 32], sill: 1 },
  { n: 'radio', who: [{ m: 'sniper', deed: 'radio', a: { from: [0, 0] } }], cam: [[-0.9, 1.5, 2.0], [0, 1.25, 0.1], 34], sill: 1 },
  { n: 'orange', who: [{ m: 'man', deed: 'orange_push', a: { from: [0, 0], roll: 5, time: 2.0 } }], cam: [[2.6, 1.3, 2.3], [0, 0.65, 0.35], 40] },
  { n: 'point', who: [{ m: 'man', deed: 'point', a: { from: [0, 0], to: [6, 1.6, 6] } }, { m: 'w1', deed: 'look', a: { from: [-0.95, -0.2], to: [6, 1.6, 6] } }], cam: [[0.6, 1.55, 3.4], [-0.3, 1.15, 0], 36] },
  { n: 'laugh', who: [0, 1, 2].map(i => ({ m: ['w1', 'w3', 'w4'][i], deed: 'laugh', a: { from: [(i - 1) * 0.95, -0.1 * i], i, stance: i === 1 ? 'kneel' : 'stand', to: i === 1 ? null : { from: [0, -0.1] } } })), cam: [[0.3, 1.5, 3.5], [0, 1.1, 0], 36] },
];
