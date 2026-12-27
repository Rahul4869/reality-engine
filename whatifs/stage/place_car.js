// PLACE car: the inside of a car on the road, at the height of its people, seen through the windscreen side. Front seats, wheel,
// dashboard with small lights, mirror and the back bench face the nose (+z, towards the front camera); behind the side windows a
// street slides past with t, as in place_bus.js. Dark blue inside, the seats the one red accent. The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { U, mat } from './ink.js'; import { drawTex } from './shapes.js'; import { weather } from './place_kitchen.js';
import { Kit, group, dark, tiles, floorSheet, flat, lights, viewTex } from './stock.js'; import { pools } from './law.js';
const IN = '#3a649e', IN2 = '#2e4f7d', BODY = '#44679c', RED = '#b5432f', REDSH = '#8f3527', GOLD = '#d7a94c', NAVY = '#263d66';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 2.3, edge: [BODY, NAVY] }, add = x => { root.add(x); return x; }, wet = weather(o) !== 'dry';
  add(floorSheet(62, 72, tiles('#2e3c58', '#2b3852', '#00000018', 2), 0, 6, [50, 58]));
  const dashG = group(0, 0, 0); add(dashG); const DK = new Kit({ line: 0, cast: false, nosolid: true });
  for (let z = -6; z <= 30; z += 3) for (const x of [-2.1, 2.1]) DK.box(0.16, 0.012, 1.3, '#e8e2cc', x, 0.008, z);
  DK.build(dashG);
  // outside: a far town behind the car (viewTex), and two near strips each side that slide past with t; the band at head height is one calm tone
  const far = viewTex('sky', 1024, 512); far.wrapS = THREE.RepeatWrapping;
  const sky3 = new THREE.Mesh(new THREE.CylinderGeometry(26, 26, 24, 24, 1, true), mat('#ffffff', { map: far, flat: 1, side: THREE.BackSide }));
  sky3.position.set(0, 9, 2); sky3.material.uniforms.uTile.value.set(4, 1); sky3.userData.nosolid = true; sky3.receiveShadow = false; add(sky3);
  const skylineT = drawTex(1024, 256, () => {});
  const skyline = new THREE.Mesh(new THREE.CylinderGeometry(25, 25, 14, 24, 1, true), mat('#ffffff', { map: skylineT, flat: 1, side: THREE.BackSide, transparent: true }));
  skyline.position.set(0, 5, 2); skyline.material.uniforms.uTile.value.set(6, 1); skyline.material.depthWrite = false; skyline.renderOrder = 1; skyline.userData.nosolid = true; skyline.receiveShadow = false; add(skyline);
  const town = drawTex(1024, 256, () => {});
  const TOWN = { day: { sky: ['#8fb6d9', '#b8cfe0'], band: ['#58779a', '#62819f'], roof: '#3c4c62', win: '#33465e', far: ['#8a7a68', '#937f6c'], farRoof: '#5a4636' },
    evening: { sky: ['#e89a5c', '#c98a7a'], band: ['#7a6a9c', '#84739f'], roof: '#322a4e', win: '#f2b45c', far: ['#85707c', '#8d7884'], farRoof: '#3a2c44' },
    night: { sky: ['#1a2c52', '#3c5a92'], band: ['#4f6fa6', '#5778ab'], roof: '#16223f', win: '#f2c46a', far: ['#4f6fa6', '#5778ab'], farRoof: '#16223f' } };
  town.wrapS = THREE.RepeatWrapping; skylineT.wrapS = THREE.RepeatWrapping;
  const drawSkyline = n => skylineT.redraw((g, w, h) => { const T = TOWN[n];
    for (let i = 0; i < 10; i++) { const x = i * w / 10, top = h * (0.16 + ((i * 41) % 5) * 0.04); g.fillStyle = T.far[i % 2]; g.fillRect(x, top, w / 10 + 1, h - top);
      g.fillStyle = T.farRoof; g.fillRect(x, top, w / 10 + 1, h * 0.05);
      g.fillStyle = T.win; for (let k = 0; k < 12; k++) { const on = n !== 'day' ? (i * 7 + k) % 3 === 0 : true; if (on) g.fillRect(x + 10 + (k % 4) * 24, top + 26 + Math.floor(k / 4) * 44, 8, 12); } } });
  const drawTown = (n, isWet) => town.redraw((g, w, h) => { const T = TOWN[n], q = g.createLinearGradient(0, 0, 0, h * 0.3);
    q.addColorStop(0, T.sky[0]); q.addColorStop(1, T.sky[1]); g.fillStyle = q; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 24; i++) { const x = i * w / 24, top = h * (0.04 + ((i * 37) % 5) * 0.012); g.fillStyle = T.band[i % 2]; g.fillRect(x, top, w / 24 + 1, h - top);
      g.fillStyle = T.roof; g.fillRect(x, top, w / 24 + 1, h * 0.035);
      for (let r2 = 0; r2 < 3; r2++) for (let k = 0; k < 3; k++) { const on = n !== 'day' && ((i * 5 + r2 * 3 + k) % 4 === 0); g.fillStyle = on ? T.win : (n === 'day' ? T.win : T.roof); g.fillRect(x + 6 + k * 12, h * (0.6 + r2 * 0.13), 7, 10); } }
    if (isWet) { g.strokeStyle = 'rgba(220,228,235,0.5)'; g.lineWidth = 1.2; for (let i = 0; i < 110; i++) { const x = (i * 97.13) % w, y = (i * 53.7) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 5, y + 22); g.stroke(); } } });
  drawTown('day', wet);
  K.strips = [];
  for (const s of [-1, 1]) { const ry = s > 0 ? -Math.PI / 2 : Math.PI / 2;
    const tn = add(flat(44, 2.0, town, s * 5.8, 1.2, -6, { ry })); tn.material.uniforms.uTile.value.set(4, 1);
    K.strips.push({ tn }); }
  // the body: floor pan, lower sides, pillars and roof around real window holes; the bonnet lifts on a hinge group at its rear edge
  const B = new Kit({ line: 0.85 });
  B.box(1.9, 0.18, 5.1, NAVY, 0, 0.42, 2.75).box(1.86, 0.1, 2.75, BODY, 0, 1.97, 1.95);
  B.box(1.7, 0.04, 2.6, dark(IN, 0.95), 0, 1.9, 1.95, { solid: false, lit: true });
  B.box(1.8, 1.5, 0.09, IN, 0, 1.22, 0.48, { sh: IN2, lit: true });   // the rear panel behind the back bench faces: lit like the bus panels, so a face never stands before shade
  for (const s of [-1, 1]) {
    if (s < 0) B.box(0.09, 0.58, 2.55, BODY, s * 0.92, 0.74, 1.78, { sh: dark(BODY, 0.82) });
    else B.box(0.09, 0.58, 1.55, BODY, s * 0.92, 0.74, 1.23, { sh: dark(BODY, 0.82) }).box(0.09, 0.58, 0.45, BODY, s * 0.92, 0.74, 3.38, { sh: dark(BODY, 0.82) });
    B.box(0.09, 0.68, 0.22, BODY, s * 0.92, 1.37, 0.61, { sh: dark(BODY, 0.82) }).box(0.09, 0.23, 2.6, BODY, s * 0.92, 1.835, 1.85, { sh: dark(BODY, 0.82) });
    if (s < 0) B.box(0.09, 0.68, 0.16, BODY, s * 0.92, 1.37, 2.0, { sh: dark(BODY, 0.82) });
    B.box(0.09, 1.0, 0.17, BODY, s * 0.88, 1.42, 3.36, { rx: -0.42, sh: dark(BODY, 0.82) });   // the windscreen pillars, raking back
    B.box(0.03, 0.5, 1.15, IN, s * 0.86, 0.75, 1.3, { solid: false, lit: true });
    B.cyl(0.34, 0.34, 0.22, '#1f2430', s * 0.9, 0.34, 1.15, { rx: Math.PI / 2, s: 14, solid: false }).cyl(0.15, 0.15, 0.24, '#8a929e', s * 0.9, 0.34, 1.15, { rx: Math.PI / 2, s: 10, solid: false }).cyl(0.34, 0.34, 0.22, '#1f2430', s * 0.9, 0.34, 4.3, { rx: Math.PI / 2, s: 14, solid: false }).cyl(0.15, 0.15, 0.24, '#8a929e', s * 0.9, 0.34, 4.3, { rx: Math.PI / 2, s: 10, solid: false });
    B.rod([s * 0.94, 1.3, 3.3], [s * 1.06, 1.3, 3.36], 0.015, '#232936', { solid: false }).box(0.06, 0.17, 0.25, BODY, s * 1.09, 1.3, 3.38, { solid: false }).box(0.02, 0.13, 0.2, '#9fc4dc', s * 1.13, 1.3, 3.38, { solid: false, line: 0 }); }
  B.box(1.82, 0.16, 0.18, BODY, 0, 1.9, 3.2, { sh: dark(BODY, 0.82) });   // the windscreen header
  B.box(1.82, 0.5, 0.1, BODY, 0, 0.68, 5.08, { sh: dark(BODY, 0.82) }).box(1.86, 0.16, 0.14, NAVY, 0, 0.42, 5.12, { solid: false }).box(0.34, 0.14, 0.05, '#e9e2c8', -0.62, 0.8, 5.14, { solid: false }).box(0.34, 0.14, 0.05, '#e9e2c8', 0.62, 0.8, 5.14, { solid: false }).box(0.12, 0.08, 0.05, '#e08a3a', -0.85, 0.8, 5.14, { solid: false, line: 0 }).box(0.12, 0.08, 0.05, '#e08a3a', 0.85, 0.8, 5.14, { solid: false, line: 0 }).box(0.3, 0.1, 0.03, '#c9ccd4', 0, 0.52, 5.15, { solid: false, line: 0 });
  const bonnetG = group(0, 1.08, 3.62); add(bonnetG); const BK = new Kit({ line: 0.85 }); BK.box(1.82, 0.08, 1.5, BODY, 0, -0.04, 0.75, { sh: dark(BODY, 0.82) }); BK.build(bonnetG);
  bonnetG.rotation.x = 0.16;
  // the front door on the +x side: a hinged group at its front edge, swinging out
  const doorG = group(0.92, 0, 3.2); add(doorG); const DR = new Kit({ line: 0.85 });
  DR.box(0.08, 0.58, 1.2, BODY, 0, 0.74, -0.6, { sh: dark(BODY, 0.82) }).box(0.08, 0.23, 1.2, BODY, 0, 1.835, -0.6, { sh: dark(BODY, 0.82) }).box(0.08, 0.68, 0.1, BODY, 0, 1.37, -1.15, { sh: dark(BODY, 0.82) }).box(0.03, 0.5, 1.1, IN, -0.055, 0.75, -0.6, { solid: false, lit: true }).box(0.05, 0.035, 0.18, GOLD, 0.06, 0.98, -1.05, { solid: false }); DR.build(doorG);
  // dashboard, dials with a needle, small lights along its front edge, the glovebox flap, wheel and mirror
  B.box(1.72, 0.3, 0.4, IN2, 0, 1.08, 3.42, { sh: '#243d63' }).box(1.72, 0.05, 0.46, '#1e3358', 0, 1.25, 3.42, { solid: false }).box(0.52, 0.13, 0.3, IN2, -0.58, 1.29, 3.32, { solid: false });
  B.cyl(0.11, 0.11, 0.03, '#f4ecd8', -0.58, 1.22, 3.22, { rx: Math.PI / 2, s: 18, solid: false }).cyl(0.09, 0.09, 0.03, NAVY, -0.3, 1.2, 3.22, { rx: Math.PI / 2, s: 14, solid: false });
  B.rod([-0.58, 1.02, 3.38], [-0.58, 1.18, 3.06], 0.028, '#232936', { solid: false });
  B.box(0.3, 0.35, 0.95, IN2, 0, 0.72, 2.72, { sh: '#243d63' }).box(0.07, 0.09, 0.2, '#232936', 0, 0.95, 2.5, { solid: false });
  B.box(0.34, 0.13, 0.03, '#1c2a44', 0, 1.8, 3.2, { solid: false }).box(0.3, 0.1, 0.008, '#9fc4dc', 0, 1.8, 3.18, { solid: false, line: 0 }).rod([0, 1.86, 3.2], [0, 1.92, 3.22], 0.012, '#232936', { solid: false });
  B.build(root);
  const needle = new THREE.Group(), nk = new Kit({ line: 0, cast: false, nosolid: true }); nk.box(0.01, 0.085, 0.008, '#d94035', 0, 0.032, 0, { solid: false }); nk.build(needle); needle.position.set(-0.58, 1.22, 3.2); add(needle);
  const wheelG = group(-0.58, 1.2, 3.02); wheelG.rotation.x = -1.02; add(wheelG); const WK = new Kit({ line: 0.7 });
  WK.add(new THREE.TorusGeometry(0.2, 0.026, 8, 24), '#232936', 0, 0, 0, { solid: false }).box(0.38, 0.035, 0.03, '#232936', 0, 0, 0, { solid: false }).box(0.035, 0.19, 0.03, '#232936', 0, -0.09, 0, { solid: false }).ball(0.05, 0.05, 0.045, '#333d52', 0, 0, 0, { solid: false, s: 10, s2: 8 }); WK.build(wheelG);
  const gloveG = group(0.58, 0.94, 3.24); add(gloveG); const GL = new Kit({ line: 0.8 });
  GL.box(0.55, 0.26, 0.04, IN, 0, 0.13, 0, { sh: IN2 }).box(0.18, 0.03, 0.03, GOLD, 0, 0.22, -0.03, { solid: false }); GL.build(gloveG);
  const LG = new Kit({ glow: 1, line: 0, cast: false, nosolid: true });
  [-0.32, -0.12, 0.08, 0.28, 0.48].forEach((x, i) => LG.ball(0.022, 0.022, 0.014, ['#7fd08a', '#f2c46a', '#d94035', '#7fd08a', '#f2c46a'][i], x, 1.19, 3.64, { s: 8, s2: 6, solid: false }));
  LG.ball(0.03, 0.02, 0.014, '#e08a3a', 0.72, 1.19, 3.64, { s: 8, s2: 6, solid: false }); const dashLights = LG.build(root);
  // seats: red cushions and backs; the backs and headrests carry no solid, so a sitting spot stands clear of them
  const S2 = new Kit({ line: 0.85 });
  for (const x of [-0.58, 0.58]) S2.box(0.56, 0.16, 0.52, RED, x, 0.86, 2.62, { sh: REDSH }).box(0.4, 0.34, 0.4, '#333d52', x, 0.62, 2.58).box(0.56, 0.66, 0.13, RED, x, 1.28, 2.33, { rx: -0.1, solid: false, lit: true, sh: REDSH }).box(0.3, 0.22, 0.1, RED, x, 1.72, 2.29, { solid: false, lit: true, sh: REDSH }).box(0.5, 0.035, 0.02, GOLD, x, 0.82, 2.89, { solid: false, line: 0.4 });
  S2.box(1.62, 0.16, 0.52, RED, 0, 0.86, 0.98, { sh: REDSH }).box(1.62, 0.32, 0.5, '#333d52', 0, 0.62, 0.97).box(1.62, 0.66, 0.13, RED, 0, 1.28, 0.7, { rx: -0.1, solid: false, lit: true, sh: REDSH });
  for (const x of [-0.58, 0.58]) S2.box(0.3, 0.22, 0.1, RED, x, 1.72, 0.66, { solid: false, lit: true, sh: REDSH });
  S2.build(root);
  K.spots = { driver: { x: -0.58, z: 2.62, yaw: 0, what: 'driver seat', seat: [-0.58, 0.96, 2.62], sit: true }, passenger: { x: 0.58, z: 2.62, yaw: 0, what: 'passenger seat', seat: [0.58, 0.96, 2.62], sit: true },
    back_l: { x: -0.58, z: 0.98, yaw: 0, what: 'back bench', seat: [-0.58, 0.96, 0.98], sit: true }, back_r: { x: 0.58, z: 0.98, yaw: 0, what: 'back bench', seat: [0.58, 0.96, 0.98], sit: true },
    door: { x: 2.35, z: 2.6, yaw: 0, what: 'front door' }, bonnet: { x: -1.0, z: 5.7, yaw: 0, what: 'bonnet' } };
  K.views = { front: { p: [0.4, 1.62, 7.4], look: [0, 1.28, 2.4], fov: 54 }, left: { p: [-4.1, 1.75, 7.8], look: [0.7, 1.2, 1.6], fov: 52 }, right: { p: [4.1, 1.75, 7.8], look: [-0.7, 1.2, 1.6], fov: 52 } };
  K.see = () => {};
  const STATES = { day: { lit: '#fffaf2', shade: '#93a4c8', key: [0.3, 0.62, 0.72], back: '#4a78a6' }, evening: { lit: '#fff0e0', shade: '#9a8cc4', key: [0.55, 0.5, 0.62], back: '#7a6a9c' }, night: { lit: '#eef0ff', shade: '#6c76b0', key: [-0.3, 0.8, 0.5], back: '#2c4472' } };
  K.light = n => { const s = n === 'day' || n === 'evening' || n === 'night' ? n : 'day', S = STATES[s]; drawTown(s, wet); far.set(s, wet); drawSkyline(s);
    lights(s, {}); U.uRimOn.value = s === 'night' ? 1 : 0; U.uKeyRoom.value.set(S.lit); U.uShRoom.value.set(S.shade);
    if (s === 'day') pools([{ kind: 'shaft', at: [0, 1.75, 3.35], dir: [0.15, -0.45, -0.85], half: [0.8, 0.5], bar: 0.05, col: '#fff2c4', gain: 1.5 }]);
    else if (s === 'evening') pools([{ kind: 'cone', at: [0, 1.88, 2.2], to: [0, 0.5, 2.4], deg: 38, col: '#ffd890', gain: 1.2 }]);
    else pools([{ kind: 'cone', at: [0, 1.88, 2.4], to: [0, 0.5, 2.6], deg: 30, col: '#ffd890', gain: 1.7 }]);
    return { key: S.key, back: S.back }; };
  K.things = { door: { open: k => { doorG.rotation.y = -1.15 * k; }, at: [0.98, 1.0, 2.15] }, glovebox: { open: k => { gloveG.rotation.x = -1.2 * k; }, at: [0.58, 1.14, 3.26] },
    bonnet: { open: k => { bonnetG.rotation.x = 0.16 - 0.55 * k; }, at: [0.6, 1.02, 4.9] } };
  K.put = { dash: [0.35, 1.29, 3.42], bench: [-0.35, 0.96, 0.98], bonnet: [0.55, 1.04, 4.5] };
  K.walls = { rear: { x: 0, y: 1.55, z: 0.54, yaw: 0 }, side: { x: -0.84, y: 1.25, z: 1.3, yaw: Math.PI / 2 } };
  K.reset = () => { doorG.rotation.y = 0; gloveG.rotation.x = 0; bonnetG.rotation.x = 0.16; };
  K.update = t => { needle.rotation.z = 0.5 + 0.1 * Math.sin(t * 1.7) + 0.04 * Math.sin(t * 5.1);
    dashG.position.z = -((t * 2.4) % 3);
    K.strips.forEach(({ tn }) => { tn.position.z = -6 + (((t * 2.4) % 11) - 5.5); }); };
  return K;
}
