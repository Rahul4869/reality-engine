// what is tried: [name, deed, a, camera { side, far, high, aim height, view angle }, man]
export const TRY = [
  ['walk', 'walk', { from: [-2, 0], to: [2, 0] }, { d: 7.0 }],
  ['walk_open', 'walk_open', { from: [-1, 0], to: [1, 0] }, { d: 5.2, az: -0.9 }],
  ['stand', 'stand', { from: [0, 0], yaw: 0.5 }, { d: 4.2 }],
  ['rise', 'rise', { from: [0, 0], yaw: 0.9 }, { d: 4.4 }],
  ['sit_kerb', 'sit_kerb', { from: [0, 0], yaw: 0.9 }, { d: 4.2, kerb: 0.30, h: 0.6 }],
  ['crawl', 'crawl', { from: [-1.6, 0], to: [0.6, 0], nofeet: 1 }, { d: 5.0, h: 0.3, y: 0.9 }],
  ['push', 'push', { from: [-4.6, 0], yaw: Math.PI / 2, run: 3.6, push: 1.3 }, { d: 9.5, x: 0.6, mid: 1 }],
  ['tip', 'tip', { from: [-1.0, 0], yaw: Math.PI / 2 }, { d: 6.0, x: 0.4 }],
  ['climb_in', 'climb_in', { from: [0, 0], yaw: Math.PI, nofeet: 1 }, { d: 4.9, h: 0.6, az: 0.45 }],
  ['climb_out', 'climb_out', { from: [0, 0], yaw: Math.PI, nofeet: 1 }, { d: 4.9, h: 0.6, az: 0.45 }],
  ['rock', 'rock', { from: [0, 0], yaw: Math.PI, nofeet: 1 }, { d: 4.3, h: 0.45, az: 0.25, y: 0.9 }],
  ['lie_boat', 'lie_boat', { from: [0, 0], yaw: Math.PI, nofeet: 1 }, { d: 3.9, h: 0.4, az: 0.25, y: 0.9 }]];
