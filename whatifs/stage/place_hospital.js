// PLACE hospital: a serious hospital room. A bed along the left wall with its head raised and a white sheet, a deep blue blanket;
// a monitor on the back wall with one green line beating (update(t) runs the bright dot along it); a drip stand at the bed head;
// a visitor's chair beside the bed; a wide window with venetian blinds; a door with a small round window; a curtain rail across
// the foot of the bed with its curtain bunched at the left end. Strong mint above a dark teal band. The contract is
// place_kitchen.js's head; the bed spot is free floor before the bed's front edge, seat = the edge where the sitter lands.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, tiles, floorSheet, flat, cable, lights, door, bed, chair, viewTex } from './stock.js'; import { pools } from './law.js';
const MINT = '#288c74', TEAL = '#14586e', NAVY = '#1c2c4a', METAL = '#aeb8bc', GREEN = '#39e07a';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 2.0 }, add = x => { root.add(x); return x; }, W = 6.8, D = 6.0, HH = 2.9;
  add(floorSheet(W + 0.4, D + 0.4, tiles('#2e7f7a', '#296e74', '#00000030', 2), 0, D / 2, [W / 1.4, D / 1.4]));
  const S = new Kit({ line: 0.8 }), wx0 = -2.9, wx1 = -0.4, wy0 = 0.95, wy1 = 2.45, wsh = dark(MINT, 0.8);
  S.box(wx0 + W / 2, HH, 0.12, MINT, (-W / 2 + wx0) / 2, HH / 2, -0.06, { sh: wsh }).box(W / 2 - wx1, HH, 0.12, MINT, (wx1 + W / 2) / 2, HH / 2, -0.06, { sh: wsh }).box(wx1 - wx0, wy0, 0.12, MINT, (wx0 + wx1) / 2, wy0 / 2, -0.06, { sh: wsh }).box(wx1 - wx0, HH - wy1, 0.12, MINT, (wx0 + wx1) / 2, (HH + wy1) / 2, -0.06, { sh: wsh });
  S.box(0.12, HH, D + 1.4, MINT, -W / 2 - 0.06, HH / 2, D / 2 + 0.7, { sh: wsh, line: 0, lit: true }).box(0.12, HH, D + 1.4, MINT, W / 2 + 0.06, HH / 2, D / 2 + 0.7, { sh: wsh, line: 0, lit: true });
  // the dark teal band round the room, with its pale rail at the top of the band
  S.box(wx0 + W / 2, 1.02, 0.025, TEAL, (-W / 2 + wx0) / 2, 0.51, 0.012, { solid: false }).box(wx1 - wx0, wy0, 0.025, TEAL, (wx0 + wx1) / 2, wy0 / 2, 0.012, { solid: false }).box(W / 2 - wx1, 1.02, 0.025, TEAL, (wx1 + W / 2) / 2, 0.51, 0.012, { solid: false });
  S.box(wx0 + W / 2, 0.05, 0.04, '#d8e2da', (-W / 2 + wx0) / 2, 1.045, 0.02, { solid: false }).box(W / 2 - wx1, 0.05, 0.04, '#d8e2da', (wx1 + W / 2) / 2, 1.045, 0.02, { solid: false }).box(0.04, 0.05, D, '#d8e2da', -W / 2 + 0.02, 1.045, D / 2, { solid: false, lit: true }).box(0.04, 0.05, D, '#d8e2da', W / 2 - 0.02, 1.045, D / 2, { solid: false, lit: true });
  S.box(0.025, 1.02, D, TEAL, -W / 2 + 0.012, 0.51, D / 2, { solid: false, lit: true }).box(0.025, 1.02, D, TEAL, W / 2 - 0.012, 0.51, D / 2, { solid: false, lit: true });
  for (let i = 0; i <= 4; i++) S.box(0.06, wy1 - wy0, 0.1, '#d8dcd2', wx0 + i * (wx1 - wx0) / 4, (wy0 + wy1) / 2, 0.0, { solid: false }); for (const y of [wy0, wy1]) S.box(wx1 - wx0, 0.07, 0.12, '#d8dcd2', (wx0 + wx1) / 2, y, 0.0, { solid: false }); S.box(wx1 - wx0 + 0.1, 0.05, 0.26, '#9fb2ac', (wx0 + wx1) / 2, wy0 - 0.05, 0.12);
  const st = viewTex('street', 1024, 512, ['#a08c68', '#5e8098']); add(flat(wx1 - wx0 + 2, wy1 - wy0 + 1.5, st, (wx0 + wx1) / 2, (wy0 + wy1) / 2 + 0.2, -1.2)); K.street = st;
  const pane = drawTex(4, 4, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = 'rgba(120,168,188,0.45)'; g.fillRect(0, 0, w, h); }); add(flat(wx1 - wx0, wy1 - wy0, pane, (wx0 + wx1) / 2, (wy0 + wy1) / 2, -0.06, { flat: 1, transparent: true, order: 2 }));
  // venetian blinds over the top of the window: one tilted slat a group, open(k) levels them all
  S.box(wx1 - wx0, 0.09, 0.09, '#8fa39c', (wx0 + wx1) / 2, wy1 + 0.01, 0.12, { solid: false }); S.build(root);
  const slats = []; for (let i = 0; i < 9; i++) { const g = group((wx0 + wx1) / 2, 2.38 - i * 0.115, 0.1); g.rotation.x = 0.85; const bk = new Kit({ line: 0.6 }); bk.box(wx1 - wx0 - 0.16, 0.018, 0.11, '#5c776d', 0, 0, 0, { solid: false, sh: '#4c665e' }); bk.build(g); add(g); slats.push(g); }
  // the door with its small round window, built onto the leaf so it swings with it
  const bd = door({ col: '#2a6a78', frame: '#d8dcd2' }); bd.root.position.set(2.35, 0, 0.0); add(bd.root);
  const PK = new Kit({ line: 0.6 }); PK.cyl(0.17, 0.17, 0.03, '#bfe0ea', 0.44, 1.5, 0.045, { rx: Math.PI / 2, s: 18, solid: false }); PK.add(new THREE.TorusGeometry(0.17, 0.022, 6, 20), '#d8dcd2', 0.44, 1.5, 0.052, { solid: false }); PK.box(0.16, 0.3, 0.015, '#8fa5ad', 0.62, 0.95, 0.04, { solid: false }); PK.build(bd.leaf);
  // the bed along the left wall, head at the wall: stock bed turned, its backrest raised on a white panel, a rail on the open side
  const b = bed({ w: 1.5, l: 2.05, col: '#1f5a66', sheet: '#eef2ee', cover: '#2f6fb4' }); b.root.position.set(-3.22, 0, 1.65); b.root.rotation.y = Math.PI / 2; add(b.root);
  const RB = new Kit({ line: 0.8 }); RB.box(1.34, 0.85, 0.08, '#eef2ee', 0, 0.89, 0.42, { rx: -0.5, sh: '#b9c4c0' }).box(0.66, 0.3, 0.09, '#f6f8f4', 0, 1.0, 0.34, { rx: -0.5, solid: false, sh: '#c3cfca' });
  for (const z of [0.95, 1.75]) RB.box(0.035, 0.42, 0.035, METAL, -0.79, 0.66, z, { solid: false });
  RB.box(0.03, 0.045, 0.95, METAL, -0.79, 0.86, 1.35, { solid: false }).box(0.03, 0.045, 0.95, METAL, -0.79, 0.66, 1.35, { solid: false }); RB.build(b.root);
  // drip stand at the bed head's front corner, its bag hanging over the bed edge, the tube sagging to the pillow
  const DP = new Kit({ line: 0.8 }); DP.cyl(0.16, 0.19, 0.04, '#5a6a72', -2.55, 0.02, 2.62, { s: 12 }).rod([-2.55, 0.02, 2.62], [-2.55, 1.95, 2.62], 0.016, METAL, { solid: false }).rod([-2.55, 1.92, 2.62], [-2.28, 1.92, 2.48], 0.01, METAL, { solid: false });
  DP.box(0.17, 0.3, 0.07, '#cfe2e4', -2.28, 1.68, 2.46, { sh: '#9fb8bc' }).cyl(0.018, 0.022, 0.07, '#9fb8bc', -2.28, 1.5, 2.46, { s: 8, solid: false });
  DP.box(0.11, 0.016, 0.006, '#2a7a8a', -2.28, 1.74, 2.5, { solid: false, line: 0 }).box(0.11, 0.016, 0.006, '#2a7a8a', -2.28, 1.64, 2.5, { solid: false, line: 0 }).box(0.09, 0.04, 0.006, '#e8f2f2', -2.28, 1.56, 2.5, { solid: false, line: 0 }); DP.build(root);
  const TK = new Kit({ line: 0.5 }); cable(TK, [-2.28, 1.47, 2.46], [-2.6, 0.88, 2.44], 0.04); cable(TK, [-2.6, 0.88, 2.44], [-2.88, 0.92, 1.95], 0.03); TK.build(root);
  // cabinet under the monitor, its drawer sliding out; a small warm lamp on top for the night charting
  const CB = new Kit({ line: 0.8 }); CB.box(0.9, 0.78, 0.46, '#1f5a66', 0.35, 0.39, 0.38, { sh: '#17454f' }).box(0.96, 0.05, 0.52, '#2a6a78', 0.35, 0.805, 0.38).box(0.7, 0.42, 0.02, '#1a4c58', 0.35, 0.24, 0.615, { solid: false }).box(0.7, 0.2, 0.02, '#123a44', 0.35, 0.58, 0.615, { solid: false, line: 0 });
  CB.box(0.34, 0.012, 0.26, '#eef2ee', 0.12, 0.84, 0.4, { solid: false, line: 0.4 }).box(0.3, 0.006, 0.02, NAVY, 0.12, 0.85, 0.36, { solid: false, line: 0 }).box(0.3, 0.006, 0.02, NAVY, 0.12, 0.85, 0.42, { solid: false, line: 0 }); CB.build(root);
  const drG = group(0.35, 0.58, 0.63); add(drG); const DK = new Kit({ line: 0.8 }); DK.box(0.7, 0.2, 0.045, '#2a6a78', 0, 0, 0.02).box(0.28, 0.03, 0.03, METAL, 0, 0, 0.055, { solid: false }); DK.build(drG);
  const lg = group(0.62, 0.83, 0.35); add(lg); const LK = new Kit({ line: 0.7 }); LK.cyl(0.07, 0.085, 0.025, NAVY, 0, 0.012, 0, { s: 12, solid: false }).rod([0, 0.02, 0], [0, 0.3, 0], 0.01, NAVY, { solid: false }); LK.lathe([[0.11, 0.24], [0.115, 0.26], [0.075, 0.4], [0.07, 0.41]], '#d99a38', 0, 0, 0, { s: 14, solid: false, sh: '#b57c26' }); LK.build(lg);
  const BG = new Kit({ glow: 1, line: 0, cast: false }); BG.ball(0.032, 0.032, 0.032, '#ffe2ae', 0, 0.3, 0, { solid: false }); const bulb = BG.build(lg);
  // the monitor on its wall arm, one green line across it; tilting it is open(k)
  const monG = group(0.35, 1.82, 0.2); add(monG); const MN = new Kit({ line: 0.8 }); MN.box(1.25, 0.78, 0.07, NAVY, 0, 0, 0, { sh: '#141f38' }).box(1.1, 0.64, 0.02, '#0d1c26', 0, 0, 0.045, { solid: false, line: 0.4 }); MN.build(monG);
  const WA = new Kit({ line: 0.7 }); WA.box(0.2, 0.3, 0.05, '#5a6a72', 0.35, 1.95, 0.03, { solid: false }).box(0.08, 0.08, 0.2, '#5a6a72', 0.35, 1.95, 0.12, { solid: false }); WA.build(root);
  const TG = new Kit({ glow: 1, line: 0, cast: false, nosolid: true });
  TG.box(0.34, 0.025, 0.012, GREEN, -0.39, 0, 0.06, { solid: false }).box(0.11, 0.02, 0.012, GREEN, -0.17, 0.05, 0.06, { rz: 0.35, solid: false }).box(0.2, 0.025, 0.012, GREEN, -0.02, 0.085, 0.06, { rz: 0.95, solid: false }).box(0.2, 0.025, 0.012, GREEN, 0.12, 0.085, 0.06, { rz: -0.95, solid: false }).box(0.36, 0.025, 0.012, GREEN, 0.37, 0, 0.06, { solid: false }); TG.build(monG);
  const dotG = group(-0.5, 0, 0.072); monG.add(dotG); const DT = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); DT.ball(0.028, 0.028, 0.012, '#b8ffd2', 0, 0, 0, { s: 10, s2: 7, solid: false }); DT.build(dotG);
  // visitor's chair beside the bed foot, turned to the bed
  const ch = chair({ col: '#3a6a8a', seat: '#4a7ea8' }); ch.root.position.set(1.56, 0, 2.77); ch.root.rotation.y = -1.85; add(ch.root);
  // curtain rail across the foot of the bed on ceiling drops, its curtain bunched at the left end
  const CR = new Kit({ line: 0.7 }); CR.rod([-3.35, 2.52, 2.62], [-0.95, 2.52, 2.62], 0.016, METAL, { solid: false });
  for (const x of [-3.2, -2.1, -1.05]) CR.rod([x, 2.9, 2.62], [x, 2.52, 2.62], 0.01, METAL, { solid: false });
  CR.ball(0.035, 0.035, 0.035, METAL, -3.38, 2.52, 2.62, { solid: false, s: 8, s2: 6 }); CR.ball(0.035, 0.035, 0.035, METAL, -0.92, 2.52, 2.62, { solid: false, s: 8, s2: 6 }); CR.build(root);
  const CU = new Kit({ line: 0.7 }); for (let i = 0; i < 5; i++) CU.box(0.11, 1.3, 0.05, i % 2 ? '#22665f' : '#2a7a72', -3.06 + i * 0.115, 1.87, 2.62 + (i % 2) * 0.03, { solid: false, sh: '#1a4f4a' }); CU.build(root);
  // ceiling: two panels that glow by day and evening and go dark at night
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 1.4, '#5d968a', 0, HH + 0.05, D / 2 + 0.7, { solid: false }); Cl.build(root);
  const CF = new Kit({ line: 0.7 }); for (const x of [-1.6, 0.8]) CF.box(1.4, 0.03, 0.45, '#5a6a72', x, HH - 0.015, 2.2, { solid: false }); const ceilFrame = CF.build(root);
  const CG = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); for (const x of [-1.6, 0.8]) CG.box(1.3, 0.03, 0.35, '#f4ecd8', x, HH - 0.045, 2.2, { solid: false }); const ceilGlow = CG.build(root);
  K.inside = [-W / 2, W / 2, 0, HH, 0, D + 0.2];      // the inside box, from its own walls: side and back walls, floor, ceiling; the front is open
  K.spots = { bed: { x: -1.35, z: 2.95, yaw: 0, what: 'bed', seat: [-1.35, 0.55, 2.28] }, visitor: { x: 0.98, z: 2.6, yaw: -1.85, what: 'chair', seat: [1.56, 0.46, 2.77] }, window: { x: -0.55, z: 1.05, yaw: 0, what: 'window' },
    door: { x: 1.45, z: 1.15, yaw: 0, what: 'door' }, talk_l: { x: 0.8, z: 3.85, yaw: Math.PI / 2, what: '' }, talk_r: { x: 1.95, z: 3.85, yaw: -Math.PI / 2, what: '' } };
  K.views = { front: { p: [0.2, 1.7, 6.9], look: [0.1, 1.25, 0.6], fov: 52 }, left: { p: [-2.6, 1.7, 6.6], look: [0.2, 1.15, 0.8], fov: 52 }, right: { p: [2.85, 1.65, 6.3], look: [-1.6, 1.2, 1.0], fov: 50 } };
  K.see = () => {};
  let cur = 'day';
  const POOL = n => n === 'day' ? [{ kind: 'shaft', at: [-1.65, 1.8, 0.05], dir: [0.28, -0.52, 0.8], half: [1.15, 0.65], bar: 0.14, col: '#eef4ff', gain: 1.12 }]
    : n === 'evening' ? [{ kind: 'cone', at: [-0.8, 2.84, 2.4], to: [-1.2, 0, 2.2], deg: 42, col: '#ffe2b8', gain: 1.35 }, { kind: 'shaft', at: [-1.65, 1.7, 0.05], dir: [0.45, -0.3, 0.84], half: [1.1, 0.55], bar: 0.12, col: '#ffc088', gain: 1.3 }]
    : [{ kind: 'cone', at: [0.62, 1.15, 0.4], to: [0.3, 0, 1.2], deg: 34, col: '#ff9a50', gain: 1.25 }];
  const TINT = { day: ['#fffaf2', '#93a4c8'], evening: ['#ffeeda', '#807cb4'], night: ['#ccd3ee', '#5f6aa8'] };
  K.light = n => { cur = ['day', 'evening', 'night'].includes(n) ? n : 'day'; st.set(cur); pools(POOL(cur)); bulb.visible = cur !== 'day'; ceilGlow.visible = ceilFrame.visible = cur !== 'night';
    const r = lights(cur, { lamp: [0.62, 1.12, 0.4, 1.9], back: { day: '#aebfc4', evening: '#4c5468', night: '#101a26' }, key: { day: [-0.3, 0.8, 0.55], evening: [0.65, 0.4, 0.55], night: [0.15, 0.85, 0.5] } });
    U.uKeyRoom.value.set(TINT[cur][0]); U.uShRoom.value.set(TINT[cur][1]); return r; };
  K.things = { door: { open: k => bd.open(k), at: [2.35 + 0.34, 1.0, 0.06] }, drawer: { open: k => { drG.position.z = 0.63 + 0.28 * k; }, at: [0.35, 0.58, 0.7] },
    blinds: { open: k => slats.forEach(g => g.rotation.x = 0.85 - 0.75 * k), at: [-0.6, 1.9, 0.16] }, monitor: { open: k => { monG.rotation.x = -0.18 * k; }, at: [0.35, 1.82, 0.3] } };
  K.put = { cabinet: [0.12, 0.84, 0.4], sill: [-1.65, 0.95, 0.18] }; K.walls = { wall: { x: 1.35, y: 1.7, z: 0.012, yaw: 0 }, side: { x: W / 2 - 0.04, y: 1.7, z: 2.8, yaw: -Math.PI / 2 } };
  const beat = q => { const ph = (((q % 2) / 2) + 1) % 1, d = Math.abs(ph - 0.5); dotG.position.set(-0.5 + ph * 1.0, d < 0.08 ? 0.15 * (1 - d / 0.08) : 0, 0.072); };
  K.reset = () => { bd.open(0); drG.position.z = 0.63; slats.forEach(g => g.rotation.x = 0.85); monG.rotation.x = 0; beat(0); };
  K.update = t => beat(+t || 0);
  return K;
}
