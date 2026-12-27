// PLACE street: a row of old town houses (z = 0 is their fronts): a calm slate ground floor, blue floors above, each roof its own height, a pavement, a
// kerb at z = 3, the road beyond it. One kitchen door stands open and lit; a city bus waits at its stop to the right; lamp posts, a sheet on a line,
// striped umbrellas. Night is its strong state: dark sky, hard pools of lamp, door and headlights. By day: sunlit cream and ochre floors above, panes that mirror the sky, a cream pavement, no lamp. Dry or wet (o.weather / ?weather=).
// The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js'; import { weather } from './place_kitchen.js';
import { Kit, group, window as pane, tiles, floorSheet, flat, stain, cable, lights, dark } from './stock.js'; import { cityBus, doorway } from './props.js'; import { pools, near, paint } from './law.js';
const SLATE = '#a26a80', BLUE = '#9a74a8', NAVY = '#14264a', TRIM = '#c9b48c', WARM = '#d98c37', DARK = '#1b2f55';
export const STATES = {
  night: { key: [-0.35, 0.75, 0.56], lit: '#fff0dc', shade: '#b09cc4', back: '#6a4e94', far: '#7a5c94', lamp: 0.95 },
  evening: { key: [0.72, 0.45, 0.52], lit: '#ffe6c0', shade: '#a89a92', back: '#ffc27e', far: '#ffe0b4', lamp: 0.45 },
  day: { key: [-0.35, 0.78, 0.55], lit: '#fffaf2', shade: '#9cb8b0', back: '#9fd0f2', far: '#ffffff', lamp: 0 },
};
// by day the upper floors are sunlit cream and pale ochre, every pane mirrors the sky, the pavement is warm cream; night keeps its colours
const P = (c, k) => [c, dark(c, k)], NIGHTLY = { base: P(SLATE), up: P(BLUE), up2: P(BLUE), glass: P(DARK) };
const GOLDEN = { base: P('#f3d2b8', 0.8), up: P('#f8d48c', 0.8), up2: P('#e9a868', 0.8), glass: P('#44608c', 0.86) };      // the last sun on the houses (27 Dec 2026): purple is the night's alone
const PAINT = { day: { base: P('#fbdccc', 0.8), up: P('#efd9a6', 0.8), up2: P('#e6bd7a', 0.8), glass: P('#8cc4ea', 0.86) }, evening: GOLDEN, night: NIGHTLY };
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, kind: 'outside', sat: 1.75, edge: ['#14264a', '#a26a80'] }, wet = weather(o) !== 'dry', add = x => { root.add(x); return x; };
  // ground: pavement, kerb, road with its marks, a drain, puddles when wet
  const paveDusk = tiles('#b89cbc', '#ae92b2', '#00000030', 2), paveDay = tiles('#ecd3a2', '#e3c792', '#00000026', 2), paveNight = tiles('#8d90a4', '#7f8399', '#00000038', 2), pave = add(floorSheet(66, 3.2, paveDusk, 0, 1.5, [60 / 1.2, 3.2 / 1.2]));
  const asphalt = c => drawTex(256, 256, (g, w, h) => { g.fillStyle = c; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(0,0,0,0.14)'; for (let i = 0; i < 60; i++) g.fillRect((i * 97) % w, (i * 61) % h, 3 + i % 4, 2); }, { repeat: 1 }), road = asphalt('#5a4a7c'), roadDay = asphalt('#4e6488'), roadNight = asphalt('#33476f');
  K.road = add(floorSheet(66, 11, road, 0, 8.5, [16.5, 2.75])); const R = new Kit({ line: 0.8 }); R.box(66, 0.13, 0.22, '#8a94a8', 0, 0.065, 3.1); const M = new Kit({ line: 0, cast: false, nosolid: true });
  for (let i = 0; i < 14; i++) M.box(1.6, 0.004, 0.12, '#c9d2dc', -19 + i * 3, 0.003, 7.4); M.box(40, 0.004, 0.1, WARM, 0, 0.003, 3.45); R.box(0.6, 0.02, 0.35, DARK, -4.0, 0.01, 3.4, { solid: false, line: 0.5 }); R.build(root); M.build(root);
  K.puddles = new THREE.Group(); for (const [x, z, a, b] of [[-2.5, 5.0, 2.2, 0.9], [3.8, 6.4, 1.6, 0.7], [-9, 4.6, 2.6, 1.1], [1.2, 1.9, 1.1, 0.5]]) { const m = stain(a, b, '#c9d2da', x, 0.012, z, { rx: -Math.PI / 2 }); m.userData.mirror = 0.38; K.puddles.add(m); } add(K.puddles);
  // the houses: one slate band of ground floor, above it each house its own height, roof and windows; no two rows of glass alike
  const H = new Kit({ line: 0.9, pal: { base: SLATE, up: BLUE, up2: BLUE, glass: DARK } }), lit = new Kit({ line: 0, cast: false, glow: 1, nosolid: true }), sky = new Kit({ line: 0, cast: false, nosolid: true, pal: { glass: DARK } }), DOOR = -0.85, DW = 0.95;
  const slab = (x0, x1, y0, y1, c, d = 0.3, z = -0.15) => H.box(x1 - x0, y1 - y0, d, c, (x0 + x1) / 2, (y0 + y1) / 2, z);
  slab(-18, DOOR - DW / 2, 0, 3.0, '$base'); slab(DOOR + DW / 2, 18, 0, 3.0, '$base'); slab(DOOR - DW / 2, DOOR + DW / 2, 2.14, 3.0, '$base'); slab(-18, DOOR - DW / 2 - 0.1, 0, 0.32, NAVY, 0.34, -0.14); slab(DOOR + DW / 2 + 0.1, 18, 0, 0.32, NAVY, 0.34, -0.14);
  const roofs = [2.3, 0.8, 2.6, 0.7, 1.9, 1.2]; roofs.forEach((h, i) => { const x = -15 + i * 6; slab(x - 3, x + 3, 3.0, 3.0 + h, i % 2 ? '$up2' : '$up'); H.box(6.2, 0.22, 0.45, NAVY, x, 3.0 + h + 0.11, -0.1); H.box(6.04, 0.12, 0.34, TRIM, x, 3.0, -0.13, { solid: false, line: 0.6 }); H.box(0.08, 3.0 + h, 0.34, NAVY, x - 3, (3.0 + h) / 2, -0.13, { solid: false }); H.box(0.34, 0.6, 0.34, NAVY, x + 1.6 - (i % 3), 3.0 + h + 0.5, -0.2, { solid: false }); });
  const win = (x, y, w, h, on, bars = 1) => { H.box(w + 0.14, h + 0.14, 0.05, TRIM, x, y, 0.0, { solid: false, line: 0.6 }); if (on) { lit.box(w, h, 0.02, WARM, x, y, 0.035, { solid: false, line: 0 }); sky.box(w, h, 0.02, '$glass', x, y, 0.035, { solid: false, line: 0 }); } else H.box(w, h, 0.02, '$glass', x, y, 0.035, { solid: false, line: 0 }); for (let i = 1; i <= bars; i++) H.box(0.045, h, 0.02, TRIM, x - w / 2 + i * w / (bars + 1), y, 0.05, { solid: false, line: 0 }); H.box(w + 0.24, 0.07, 0.16, TRIM, x, y - h / 2 - 0.1, 0.05, { solid: false, line: 0.6 }); };
  win(-16.4, 4.1, 0.8, 1.1, 1); win(-13.8, 4.1, 0.8, 1.1, 0); win(-10.2, 3.5, 1.9, 0.5, 1, 3); win(-4.6, 4.5, 0.7, 1.5, 0, 0); win(-1.0, 4.35, 1.3, 0.95, 1, 2); win(1.7, 3.42, 0.5, 0.42, 0); win(4.3, 3.42, 1.0, 0.42, 1, 2); win(7.6, 4.2, 1.5, 0.9, 1, 2); win(10.6, 4.2, 0.6, 0.9, 0, 0); win(14.8, 3.8, 1.2, 0.7, 0);
  win(-12.4, 1.45, 2.6, 1.5, 1, 3); win(-7.4, 1.5, 1.3, 1.2, 1); win(4.95, 1.55, 1.0, 1.25, 1); win(9.3, 1.45, 2.4, 1.5, 0, 3);
  for (const [x, c] of [[-9.6, '#8a3f3a'], [7.0, '#2f5a6e']]) { H.box(1.06, 2.3, 0.06, TRIM, x, 1.15, 0.02, { solid: false }); H.box(0.9, 2.14, 0.05, c, x, 1.07, 0.04, { solid: false }); H.ball(0.035, 0.035, 0.035, '#d5b56a', x + 0.3, 1.05, 0.08, { solid: false }); }
  const houses = H.build(root), glow = lit.build(root), mirror = sky.build(root);   // a lit pane at dusk and night, the same pane mirroring the sky by day
  const real = pane({ w: 0.9, h: 1.3, kind: 'room', frame: TRIM }); real.root.position.set(-2.6, 4.55, 0.04); add(real.root); K.houses = [null, null, { open: k => real.open(k) }];
  const dw = K.kitchenDoor = doorway({ w: DW, h: 2.14, real: true, leafCol: '#a8452f' }); dw.root.position.set(DOOR, 0, 0.02); add(dw.root);
  const lamplit = []; dw.root.traverse(m => { if (m.isMesh && m.material.uniforms?.uGlow?.value > 0) lamplit.push([m, Math.min(m.material.uniforms.uGlow.value, 0.95)]); });   // by day the room through the door is lit by the day, not by its lamp
  const town = (cols, pane) => drawTex(512, 256, (g, w, h) => { g.clearRect(0, 0, w, h); cols.forEach((c, i) => { const x = i * w / 5, top = 40 + (i * 37) % 60; g.fillStyle = c; g.fillRect(x, top, w / 5 + 1, h); g.fillStyle = pane; for (let yy = top + 18; yy < h - 20; yy += 40) for (let xx = x + 12; xx < x + w / 5 - 14; xx += 30) if ((xx * 7 + yy + i) % 5 < 2) g.fillRect(xx, yy, 11, 17); }); });
  const far = town(['#b0889c', '#7c5688', '#96709a', '#84608e', '#b0889c'], WARM);
  const farDay = town(['#f3cb98', '#e5a873', '#f8e0b0', '#dc9468', '#f3cb98'], '#7db4da');
  K.far = [-21, 21].map(x => add(flat(15, 7.5, far, x, 3.75, 6, { ry: x < 0 ? Math.PI / 2 : -Math.PI / 2, transparent: true })));
  const S = new Kit({ line: 0.8 }), D = new Kit({ line: 0.8 }); cable(D, [-6, 5.0, 0.1], [0, 5.2, 0.1], 0.35); cable(D, [0, 5.2, 0.1], [6, 4.6, 0.1], 0.3);
  // the washing line over the pavement, one cream sheet on it
  for (const x of [-5.6, -3.4]) D.rod([x, 3.0, 0.02], [x, 2.92, 1.25], 0.022, NAVY, { solid: false }); cable(D, [-5.6, 2.92, 1.25], [-3.4, 2.92, 1.25], 0.06, '#c9d2dc');
  D.shape([[0, 0], [1.3, 0], [1.34, -0.86], [1.0, -0.8], [0.66, -0.9], [0.3, -0.8], [-0.03, -0.86]], 0.02, '#e4e0d4', -5.2, 2.89, 1.25, { solid: false }); for (const x of [-4.87, -4.53, -4.22]) D.box(0.02, 0.72, 0.026, '#c4c4d2', x, 2.5, 1.25, { solid: false, line: 0 }); for (const x of [-5.13, -3.97]) D.box(0.04, 0.1, 0.05, WARM, x, 2.92, 1.25, { solid: false });
  // striped umbrellas set down to dry along the fronts
  [['#a8452f', '#e4d8c0', -5.25, 0.5, 0.5], ['#2f6f73', '#c9b48c', -5.9, 0.75, -0.3], ['#d98c37', '#274964', 3.95, 0.45, 0.25], ['#6a5a8c', '#d9cdb8', 4.55, 0.55, -0.45], ['#4f7a52', '#e4d8c0', -8.4, 0.5, 0.2]].forEach(([a, b, x, z, tilt]) => {
    for (let i = 0; i < 8; i++) D.add(new THREE.SphereGeometry(0.36, 3, 4, i * Math.PI / 4, Math.PI / 4, 0, Math.PI * 0.36), i % 2 ? a : b, x, 0.04, z, { rz: tilt, rx: 0.5, solid: false, line: 0.6 }); D.rod([x, 0.1, z + 0.1], [x - tilt * 0.3, 0.62, z + 0.36], 0.012, '#3a3d46', { solid: false }); });
  // the stop sign on its pole
  S.cyl(0.035, 0.035, 2.5, '#8a94a8', 3.55, 1.25, 2.88, { s: 8, solid: false }).cyl(0.11, 0.13, 0.05, NAVY, 3.55, 0.03, 2.88).cyl(0.26, 0.26, 0.05, '#e4d8c0', 3.55, 2.55, 2.88, { rx: Math.PI / 2, s: 20, solid: false }).cyl(0.2, 0.2, 0.06, '#225a9d', 3.55, 2.55, 2.88, { rx: Math.PI / 2, s: 20, solid: false }).box(0.22, 0.1, 0.075, '#e4d8c0', 3.55, 2.55, 2.88, { solid: false, line: 0 });
  // the lamp posts: 16 cm round, a clear shaft for two notes; a bin out of the way of the route
  for (const x of [-7.5, -1.95, 5.0]) { S.cyl(0.11, 0.14, 0.3, DARK, x, 0.15, 2.72, { s: 14 }).cyl(0.08, 0.08, 3.7, DARK, x, 1.85, 2.72, { s: 14 }).rod([x, 3.72, 2.72], [x, 3.95, 3.15], 0.035, DARK, { solid: false }).lathe([[0.02, 0], [0.17, -0.06], [0.19, -0.13], [0, -0.13]], DARK, x, 3.99, 3.2, { solid: false }); }
  S.cyl(0.22, 0.2, 0.75, '#2f5a6e', -4.9, 0.375, 0.45, { s: 12 }).cyl(0.235, 0.235, 0.05, NAVY, -4.9, 0.76, 0.45, { s: 12 });
  S.build(root); const deco = D.build(root);
  const Bu = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); for (const x of [-7.5, -1.95, 5.0]) Bu.ball(0.13, 0.06, 0.13, '#ffe09a', x, 3.83, 3.2); K.bulbs = Bu.build(root);
  const B = K.bus = cityBus({}); B.root.position.set(10.9, 0, 4.4); B.root.rotation.y = Math.PI; add(B.root);
  // rain: three flat curtains of streaks that fall with t, only when wet
  const rt = drawTex(256, 512, (g, w, h) => { g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(225,232,240,0.55)'; g.lineWidth = 1.5; for (let i = 0; i < 90; i++) { const x = (i * 83.7) % w, y = (i * 151.3) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 3, y + 26); g.stroke(); } }, { repeat: 1 });
  K.rain = [1.0, 4.1, 8.8].map((z, i) => { const m = flat(36, 18, rt, 0, 9, z - 0.5, { transparent: true, glow: 0.6, order: 2 }); m.material.uniforms.uTile.value.set(10 + i * 3, 3); m.material.uniforms.uColor.value.set('#ffffff'); m.castShadow = false; return add(m); });
  K.spots = { a: { x: -3.6, z: 1.3, yaw: 0.2, what: 'bin' }, b: { x: -1.5, z: 1.25, yaw: 0, what: 'house door' }, c: { x: 0.9, z: 1.3, yaw: -0.2, what: '' },
    d: { x: -2.6, z: 2.35, yaw: 0.4, what: '' }, e: { x: 0.0, z: 2.3, yaw: Math.PI, what: 'kerb' }, f: { x: 2.2, z: 2.2, yaw: -0.5, what: '' } };
  K.views = { front: { p: [-0.4, 1.55, 9.2], look: [-0.4, 1.6, 0], fov: 42 }, left: { p: [-5.0, 1.6, 8.2], look: [2.0, 1.4, 1.0], fov: 44 }, right: { p: [5.3, 1.6, 8.6], look: [-2.2, 1.4, 1.0], fov: 44 } };
  K.see = () => {};
  K.light = n => { const s = STATES[n] ? n : 'day', S = STATES[s], on = s !== 'day'; K.bulbs.visible = on; paint(root, PAINT[s]); glow.visible = on; mirror.visible = !on; pave.material.uniforms.uMap.value = s === 'night' ? paveDusk : paveDay; K.road.material.uniforms.uMap.value = s === 'night' ? road : roadDay; lamplit.forEach(([m, g]) => { m.material.uniforms.uGlow.value = on ? g : 0; }); real.tex.set(on ? 'room_lit' : 'day', wet); K.puddles.visible = wet; K.rain.forEach(m => m.visible = wet); K.road.material.uniforms.uColor.value.set(wet ? '#a8adc8' : '#ffffff');
    K.far.forEach(f => { f.material.uniforms.uMap.value = s === 'night' ? far : farDay; f.material.uniforms.uColor.value.set(S.far); }); lights(s); U.uLampOn.value = 0; U.uRimOn.value = s === 'night' ? 1 : 0;
    const lamp = x => ({ kind: 'cone', at: [x, 3.83, 3.2], to: [x, 0, 2.4], deg: 31, col: '#ffdf9a', gain: 1.75, k: S.lamp });
    pools(on ? [lamp(-1.95), { kind: 'ground', at: [DOOR, 0, -0.05], dir: [0, 0, 1], len: 2.6, w: [0.48, 1.05], col: '#ffbe6a', gain: 1.8, k: s === 'night' ? 1 : 0.6 },
      { kind: 'ground', at: [5.75, 0, 3.75], dir: [-1, 0, 0], len: 4.5, w: [0.1, 0.42], col: '#e8f6f4', gain: 1.4, k: s === 'night' ? 0.7 : 0 }, { kind: 'ground', at: [5.75, 0, 5.1], dir: [-1, 0, 0], len: 4.5, w: [0.1, 0.42], col: '#e8f6f4', gain: 1.4, k: s === 'night' ? 0.7 : 0 }, lamp(5.0)] : []);
    const day = wet && !on; U.uKeyRoom.value.set(day ? '#d9dde2' : S.lit); U.uShRoom.value.set(S.shade); return { key: S.key, back: day ? '#8e979e' : wet && on ? '#283050' : S.back }; };
  K.things = { window: { open: k => real.open(k), at: [-2.6, 4.55, 0.1] }, bus: { root: B.root, open: k => B.open(k), at: [6.75, 1.2, 3.1] } };
  K.put = { bin: [-4.9, 0.79, 0.45] }; K.walls = { house: { x: -5.6, y: 1.6, z: 0.012, yaw: 0 }, lamp: { x: -7.5, y: 1.6, z: 2.81, yaw: 0 }, bus: { x: 12.6, y: 0.85, z: 3.14, yaw: Math.PI } };
  // before the lens: the post of a lamp and the top of a rail
  near(K, 'front', { x: -0.68, top: 0.14, w: 0.3, d: 2.2 }, (k, w, h) => { k.rod([-w / 2, -0.02, 0], [w / 2, -0.02, 0], 0.03, NAVY); for (let i = 0; i <= 5; i++) k.rod([-w / 2 + i * w / 5, 0, 0], [-w / 2 + i * w / 5, -h, 0], 0.016, NAVY); });
  // PAINTED (skins.js): one picture is 20 m of street, so its doors are 2.4 m high; its brown door is ours. A second front stands across the road: half of our cameras look that way
  K.skin = { gain: { night: 1.7, evening: 1.1, day: 1 }, hide: [houses, glow, mirror, real.root, deco, ...K.far],
    front: [{ at: [1.31, 0, 0.045], yaw: 0, w: 20, n: 3, hole: [DOOR - DW / 2 - 1.31, DOOR + DW / 2 - 1.31, 2.14], door: 'kitchenDoor' }, { at: [-4.5, 0, 13.6], yaw: Math.PI, w: 22, n: 3, far: 1.6 }, { at: [-31, 0, 6], yaw: Math.PI / 2, w: 22, n: 1, far: 2.2 }, { at: [33, 0, 6], yaw: -Math.PI / 2, w: 22, n: 1, far: 2.2 }],
    shade: { night: '#6f8fc8' }, wet: { night: 0.9, w: 66, d: 10.6, at: [0, 0.012, 8.4], a: [0, 1.31, 1], b: [13.6, -4.5, -1] }, far: { r: 60, at: [0, -2, 6] }, floor: { at: [0, 0.006, 7.5], w: 66, d: 9, tile: 12 },
    ground: (s, painted) => { K.road.visible = true; if (s !== 'night') return; pave.material.uniforms.uMap.value = paveNight; K.road.material.uniforms.uMap.value = roadNight; }, off: () => { houses.visible = real.root.visible = deco.visible = true; K.far.forEach(f => { f.visible = true; }); } };
  K.reset = () => { K.things.window.open(0); B.open(0); dw.open(1); }; K.update = t => { K.rain.forEach((m, i) => { m.position.y = 9 - ((t * (5 + 1.5 * i)) % 6); }); }; // the streaks repeat every 6 m: falling is a shift
  return K;
}
