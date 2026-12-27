// PLACE runway: an airfield at night, bright and readable. The runway runs along z from the far end (z = 0, red lamps) to the near
// apron (z = 100+), where a small open desk stands under one tall lamp, its sides striped red and white, a step before it and a post
// at its corner. Two rows of white lamps (the last ones, at the far end, red), a white stripe down the middle, wet patches catching
// the lamps, a windsock, a small tower with a lit top far off to the left, one parked jet to the right, stars and the warm glow of
// a city behind a low hill at the far end. Lights: night (the main one), evening, day, rain. K.run(m) moves ground seams, stripe
// and lamps past the lens by m metres without end (the pattern repeats every 6 m), so a person or vehicle can seem to race along.
// Things: lamps {on(k) turns the row lights on or off; open(k) raises the pop-up posts}, windsock {blow(t) swings the sock at
// second t; open(k) sets how hard it blows}, desk_lamp {on(k) its bulb, open(k) tilts its head}. The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { U, mat } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, floorSheet, flat, stain, lights } from './stock.js'; import { pools } from './law.js'; import { wearPools } from './ink.js'; import { weather } from './place_kitchen.js';
const NAVY = '#22365e', JETC = '#263f6e', CREAM = '#f2e4bc', RED = '#c53b2e', ORANGE = '#e07b2e', SLATE = '#4d6a94', DESKC = '#2a4f86';
const PAL = {
  night: { sky: ['#6e54a4', '#946aaa', '#d490a4'], hill: '#7e5ea0', glow: 1, stars: 1, grass: '#5c6e34', asphalt: '#8c78a0', key: [-0.35, 0.82, 0.45], lit: '#fff2de', shade: '#b09cc4' },
  evening: { sky: ['#404a86', '#756e9e', '#bd7a4c'], hill: '#4d6394', glow: 0.55, stars: 0.35, grass: '#357a56', asphalt: '#465e96', key: [-0.65, 0.42, 0.55], lit: '#fff0e0', shade: '#807cb4' },
  day: { sky: ['#3a6a9e', '#527fb2', '#759cc2'], hill: '#527a5e', glow: 0, stars: 0, grass: '#3f9a4f', asphalt: '#5a74a4', key: [-0.4, 0.8, 0.5], lit: '#fffaf2', shade: '#93a4c8' },
  rain: { sky: ['#3f5c82', '#5b7a9e', '#7e96b0'], hill: '#557a6e', glow: 0.3, stars: 0, grass: '#2e7d55', asphalt: '#46609c', key: [-0.15, 0.92, 0.35], lit: '#eef2ff', shade: '#7d8ab4' },
};
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, kind: 'outside', sat: 1.8, tint: true, edge: [NAVY, ORANGE], states: ['night', 'evening', 'day', 'rain'] }, add = x => { root.add(x); return x; };
  let cur = 'night', lampK = 1, lampUpK = 0, deskK = 1, deskTiltK = 0, sockK = 0.55, lastT = 0, runM = 0; const wet = weather(o) !== 'dry';
  // ---- ground: grass, the dark runway slab, the near apron
  const grassTex = drawTex(256, 256, () => {}, { repeat: 1 }), asphTex = drawTex(256, 256, () => {}, { repeat: 1 });
  const drawGrass = n => grassTex.redraw((g, w, h) => { g.fillStyle = PAL[n].grass; g.fillRect(0, 0, w, h); for (let i = 0; i < 340; i++) { g.fillStyle = i % 3 ? 'rgba(10,26,18,0.18)' : 'rgba(205,232,200,0.10)'; g.fillRect((i * 97.3) % w, (i * 57.1) % h, 2, 4 + i % 4); } });
  const drawAsph = (n, col) => asphTex.redraw((g, w, h) => { g.fillStyle = col || PAL[n].asphalt; g.fillRect(0, 0, w, h); for (let i = 0; i < 260; i++) { g.fillStyle = i % 4 ? 'rgba(8,12,30,0.14)' : 'rgba(210,224,250,0.07)'; g.fillRect((i * 83.7) % w, (i * 47.9) % h, 2 + i % 3, 2); } for (let i = 0; i < 7; i++) { g.strokeStyle = 'rgba(10,16,36,0.35)'; g.lineWidth = 1; g.beginPath(); const x = (i * 61) % w; g.moveTo(x, 0); g.lineTo(x + 14, h); g.stroke(); } });
  add(floorSheet(300, 300, grassTex, 0, 52, [100, 100]));
  const asph = add(floorSheet(16, 104, asphTex, 0, 46, [3, 26])); asph.position.y = 0.01;
  // ---- the sky: one dome round the whole field (stars, moon, city glow behind a low hill all round), redrawn for each light, so no
  // picture edge ever finds the end of a backdrop, wherever the camera stands or turns; the glow fades inside the picture, box-less
  const skyTex = drawTex(1024, 512, () => {});
  const drawSky = n => { const P = PAL[n]; skyTex.redraw((g, w, h) => {
    const hz = h / 2, q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, P.sky[0]); q.addColorStop(0.36, P.sky[0]); q.addColorStop(0.46, P.sky[1]); q.addColorStop(0.517, P.sky[2]); q.addColorStop(0.53, P.hill); q.addColorStop(1, P.hill); g.fillStyle = q; g.fillRect(0, 0, w, h);
    if (P.stars) { g.fillStyle = '#fff6da'; for (let i = 0; i < 170 * P.stars; i++) { const ax = Math.abs(Math.sin(i * 12.9898) * 43758.5453), ay = Math.abs(Math.sin(i * 78.233) * 12543.21), s = 1 + (i % 5 === 0 ? 1 : 0), x = (ax - Math.floor(ax)) * w, y = (ay - Math.floor(ay)) * h * 0.46; g.globalAlpha = 0.35 + 0.6 * ((i * 37) % 10) / 10; for (const ox of [-w, 0, w]) g.fillRect(x + ox, y, s, s); } g.globalAlpha = 1; }
    if (n === 'night' || n === 'evening') { const cut = '#' + new THREE.Color(P.sky[0]).lerp(new THREE.Color(P.sky[1]), 0.6).getHexString(); g.fillStyle = n === 'night' ? '#f2ecd4' : '#e8dcc0'; g.beginPath(); g.arc(w * 0.68, h * 0.42, 6, 0, 7); g.fill(); g.fillStyle = cut; g.beginPath(); g.arc(w * 0.68 + 3, h * 0.42 - 2, 5, 0, 7); g.fill(); }
    if (n === 'day' || n === 'rain') { g.fillStyle = n === 'day' ? 'rgba(255,255,255,0.75)' : 'rgba(190,200,212,0.55)'; for (let i = 0; i < 9; i++) { const x = (i * 173 + 60) % w, y = h * (0.3 + (i * 29 % 40) / 512); for (const ox of [-w, 0, w]) { g.beginPath(); g.ellipse(x + ox, y, 12 + (i % 3) * 5, 3 + (i % 2) * 1.5, 0, 0, 7); g.fill(); } } }
    if (P.glow) { const x = w * 0.71, y = hz, r = g.createRadialGradient(x, y, 8, x, y, 85); r.addColorStop(0, `rgba(244,184,108,${0.5 * P.glow})`); r.addColorStop(1, 'rgba(244,184,108,0)'); g.fillStyle = r; g.fillRect(0, 0, w, h); }
    const hillY = x => hz - 6 - 3.5 * Math.sin(x / w * Math.PI * 6) - 2 * (0.5 + 0.5 * Math.sin(x / w * Math.PI * 14 + 1.3));
    g.fillStyle = P.hill; g.beginPath(); g.moveTo(0, h); g.lineTo(0, hillY(0)); for (let x = 0; x <= w; x += 16) g.lineTo(x, hillY(x)); g.lineTo(w, h); g.fill();
    if (P.glow) { g.fillStyle = '#e8b878'; for (let i = 0; i < 130 * P.glow; i++) { const ax = Math.abs(Math.sin(i * 12.9898) * 43758.5453), ay = Math.abs(Math.sin(i * 78.233) * 12543.21); g.fillRect(w * 0.6 + (ax - Math.floor(ax)) * w * 0.22, hz - 3 + (ay - Math.floor(ay)) * 5, 1, 1); } }
  }); };
  const skyDome = new THREE.Mesh(new THREE.SphereGeometry(135, 48, 24), mat('#ffffff', { map: skyTex, flat: 1, side: THREE.BackSide })); skyDome.position.set(0, 0, 52); skyDome.userData.nosolid = true; skyDome.castShadow = false; skyDome.receiveShadow = false; add(skyDome);
  // ---- static things: edge lines, thresholds, apron, fence, desk, tall lamp pole, tower, windsock pole, drums, cones
  const S = new Kit({ line: 0.9 });
  for (const sx of [-7.55, 7.55]) S.box(0.18, 0.012, 96, CREAM, sx, 0.014, 48, { solid: false, line: 0 });
  for (const z of [3, 95]) for (let i = 0; i < 8; i++) S.box(1.1, 0.012, 2.4, CREAM, -6.3 + i * 1.8, 0.014, z, { solid: false, line: 0 });
  const apron = add(floorSheet(28, 13, asphTex, 0, 103.5, [6, 3])); apron.position.y = 0.016; // the near apron the desk stands on: the same asphalt the light paints
  for (const sx of [-17, 17]) { for (let i = 0; i <= 8; i++) S.box(0.09, 1.1, 0.09, SLATE, sx, 0.55, 15 + i * 10); S.box(0.05, 0.07, 82, SLATE, sx, 0.98, 55, { solid: false }).box(0.05, 0.07, 82, SLATE, sx, 0.55, 55, { solid: false }); }
  // the desk: open underneath, cream top, navy front, both sides striped red and white
  const DX = 5.8, DZ = 99.5;
  S.box(1.9, 0.07, 0.85, CREAM, DX, 1.03, DZ).box(1.9, 0.78, 0.06, CREAM, DX, 0.58, DZ + 0.42).box(1.9, 0.34, 0.05, DESKC, DX, 0.8, DZ - 0.4, { solid: false });
  for (let i = 0; i < 5; i++) S.box(0.16, 0.78, 0.025, RED, DX - 0.72 + i * 0.36, 0.58, DZ + 0.465, { solid: false, line: 0.4 });
  for (const sx of [-1, 1]) { S.box(0.06, 0.95, 0.8, CREAM, DX + sx * 0.92, 0.48, DZ); for (let i = 0; i < 4; i++) S.box(0.025, 0.95, 0.15, RED, DX + sx * 0.965, 0.48, DZ - 0.3 + i * 0.2, { solid: false, line: 0.4 }); }
  S.box(0.5, 0.02, 0.34, '#fdf6e2', DX - 0.45, 1.08, DZ + 0.1, { solid: false, line: 0.4, ry: 0.2 }).box(0.34, 0.045, 0.24, NAVY, DX + 0.5, 1.09, DZ - 0.12, { solid: false, ry: -0.15 });
  S.box(1.7, 0.16, 0.55, '#cbb98e', DX, 0.08, DZ + 1.35).box(1.7, 0.03, 0.06, RED, DX, 0.165, DZ + 1.6, { solid: false, line: 0 });
  S.cyl(0.055, 0.07, 1.15, NAVY, DX - 1.05, 0.58, DZ + 0.95).cyl(0.16, 0.19, 0.06, NAVY, DX - 1.05, 0.03, DZ + 0.95).ball(0.09, 0.09, 0.09, CREAM, DX - 1.05, 1.2, DZ + 0.95, { solid: false });
  for (const [x, z, ry] of [[3.3, 102.4, 0.4], [7.9, 101.6, -0.3], [-8.9, 95.5, 1.0]]) { S.cyl(0.04, 0.17, 0.5, ORANGE, x, 0.25, z, { s: 10 }); S.cyl(0.095, 0.12, 0.1, CREAM, x, 0.3, z, { solid: false, s: 10 }); }
  S.cyl(0.32, 0.32, 0.9, NAVY, -10.6, 0.45, 86).cyl(0.32, 0.32, 0.9, RED, -11.4, 0.45, 86.6).box(0.8, 0.6, 0.8, '#6a5638', -10.9, 0.3, 88.4, { ry: 0.3 });
  // the tall lamp over the desk: pole and arm in the static kit, head in its own tilting group
  S.cyl(0.16, 0.2, 0.12, NAVY, 7.15, 0.06, 98.55).cyl(0.055, 0.075, 4.3, NAVY, 7.15, 2.15, 98.55, { s: 10 }).rod([7.15, 4.28, 98.55], [6.15, 4.05, 99.35], 0.045, NAVY, { solid: false });
  const headG = group(6.05, 4.02, 99.42); add(headG);
  const Hd = new Kit({ line: 0.8 }); Hd.cyl(0.13, 0.44, 0.38, '#24466e', 0, -0.08, 0, { s: 14, solid: false }); Hd.build(headG);
  const Bulb = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); Bulb.ball(0.14, 0.12, 0.14, '#ffe9ae', 0, -0.3, 0, { solid: false }); const bulbG = Bulb.build(headG);
  // tower far off to the left, lit top
  S.box(3.2, 1.0, 3.2, NAVY, -19, 0.5, 9).cyl(0.95, 1.45, 9, SLATE, -19, 5.5, 9, { s: 12 }).box(3.3, 1.5, 3.3, NAVY, -19, 10.6, 9).box(3.9, 0.35, 3.9, dark(NAVY, 0.8), -19, 11.55, 9).rod([-19, 11.7, 9], [-19, 13.1, 9], 0.035, NAVY, { solid: false });
  const Tg = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); Tg.box(3.44, 0.74, 3.44, '#ffd98a', -19, 10.65, 9, { solid: false }); const towerGlow = Tg.build(root);
  const Bc = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); Bc.ball(0.16, 0.16, 0.16, '#ff5a44', -19, 13.2, 9, { solid: false }); const beacon = Bc.build(root);
  // windsock pole (the sock itself hangs from its own pivot below)
  S.cyl(0.22, 0.26, 0.2, NAVY, -11, 0.1, 58).cyl(0.045, 0.065, 6, SLATE, -11, 3, 58, { s: 10 });
  // red end lamps at the far threshold: posts here, heads in their own glow kit
  for (const z of [1.8, 4.8]) for (const sx of [-8.4, 8.4]) { S.box(0.22, 0.16, 0.22, NAVY, sx, 0.08, z).cyl(0.045, 0.045, 0.34, NAVY, sx, 0.32, z, { solid: false, s: 8 }); }
  S.build(root);
  const RG = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); for (const z of [1.8, 4.8]) for (const sx of [-8.4, 8.4]) RG.ball(0.17, 0.14, 0.17, '#ff5040', sx, 0.56, z, { solid: false, s: 8, s2: 6 }); const redGlow = RG.build(root);
  // ---- the parked jet, dark shape with lit windows, nose to the far end
  const jetG = group(14.5, 0, 38, 0.06); add(jetG); const J = new Kit({ line: 0.9 });
  J.ball(1.15, 1.05, 8.2, JETC, 0, 2.35, 0.3, { s: 12, s2: 8 }).cyl(0.18, 0.95, 3.2, JETC, 0, 2.3, -8.6, { rx: -Math.PI / 2, s: 12 }).cyl(0.85, 0.28, 3.4, JETC, 0, 2.6, 8.2, { rx: -Math.PI / 2, s: 10 });
  J.shape([[-6.2, 0], [6.2, 0], [1.4, 3.0], [-1.4, 3.0]], 0.22, JETC, 0, 1.95, -1.2, { rx: Math.PI / 2 }).shape([[-2.7, 0], [2.7, 0], [0.7, 1.4], [-0.7, 1.4]], 0.16, JETC, 0, 3.0, 7.2, { rx: Math.PI / 2 });
  J.shape([[0, 0], [3.2, 0.2], [2.7, 2.4], [1.0, 2.9], [0.2, 1.0]], 0.18, JETC, 0, 3.0, 6.2, { ry: -Math.PI / 2 });
  for (const sx of [-2.3, 2.3]) { J.cyl(0.55, 0.55, 2.4, dark(JETC, 0.85), sx, 1.25, 0.2, { rx: Math.PI / 2, s: 10 }).cyl(0.42, 0.42, 0.08, '#101c30', sx, 1.25, -1.05, { rx: Math.PI / 2, solid: false }); }
  J.box(1.3, 0.42, 0.1, '#101e38', 0, 2.95, -7.9, { rx: -0.35, solid: false, line: 0.5 });
  for (const sx of [-0.7, 0.7]) J.rod([sx, 1.6, 1.5], [sx, 0.3, 1.5], 0.06, NAVY, { solid: false });
  for (const sx of [-0.9, 0.9]) J.cyl(0.33, 0.33, 0.2, '#141a26', sx, 0.33, 1.5, { rz: Math.PI / 2, solid: false });
  J.rod([0, 1.5, -6.5], [0, 0.3, -6.5], 0.05, NAVY, { solid: false }).cyl(0.26, 0.26, 0.16, '#141a26', 0, 0.26, -6.5, { rz: Math.PI / 2, solid: false });
  J.build(jetG);
  const JG = new Kit({ line: 0, glow: 1, cast: false, nosolid: true });
  for (const side of [-1, 1]) for (let i = 0; i < 9; i++) { const z = -5 + i * 1.25, f = Math.max(0.05, 1 - ((z - 0.3) / 8.2) ** 2 - 0.145); JG.box(0.05, 0.32, 0.55, '#ffdf9a', side * (1.15 * Math.sqrt(f) + 0.02), 2.75, z, { solid: false }); }
  const jetWin = JG.build(jetG);
  // ---- the windsock: striped cone on a pivot at the pole top
  const sockG = group(-11, 5.95, 58); add(sockG);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.44, 0.03, 6, 18), mat(NAVY)); ring.rotation.y = Math.PI / 2; ring.castShadow = true; sockG.add(ring);
  const Sk = new Kit({ line: 0.8 });
  Sk.cyl(0.24, 0.44, 0.75, ORANGE, 0.38, 0, 0, { rz: -Math.PI / 2, s: 12, solid: false }).cyl(0.18, 0.24, 0.65, CREAM, 1.05, 0, 0, { rz: -Math.PI / 2, s: 12, solid: false })
    .cyl(0.11, 0.18, 0.65, ORANGE, 1.7, 0, 0, { rz: -Math.PI / 2, s: 10, solid: false }).cyl(0.03, 0.11, 0.55, CREAM, 2.3, 0, 0, { rz: -Math.PI / 2, s: 8, solid: false });
  Sk.build(sockG);
  const blowSock = t => { const a = 0.45 * sockK * Math.sin(t * 0.7), droop = -(1 - sockK) * 0.9 - 0.25 * sockK + 0.3 * sockK * Math.sin(t * 1.3 + 1); sockG.rotation.set(0, -0.3 + a, droop); sockG.scale.x = 1; };
  // ---- what moves when K.run(m) is called: seams, centre stripe dashes, lamp posts and heads, wet patches, verge tufts (period 6 m)
  const moveG = group(); add(moveG);
  const M = new Kit({ line: 0.6, cast: false, nosolid: true });
  for (let z = 7.5; z <= 109.5; z += 6) { M.box(0.38, 0.012, 3.0, CREAM, 0, 0.014, z, { line: 0 }); M.box(15.6, 0.006, 0.14, '#33465f', 0, 0.012, z - 3, { line: 0 }); }
  const lampG = group(); moveG.add(lampG); const LP = new Kit({ line: 0.8, cast: false, nosolid: true });
  for (let z = 7.5; z <= 109.5; z += 6) for (const sx of [-8.4, 8.4]) { LP.box(0.22, 0.16, 0.22, NAVY, sx, 0.08, z).cyl(0.045, 0.045, 0.34, NAVY, sx, 0.32, z, { s: 8 }); }
  LP.build(lampG);
  const LG = new Kit({ line: 0, glow: 1, cast: false, nosolid: true });
  for (let z = 7.5; z <= 109.5; z += 6) for (const sx of [-8.4, 8.4]) { LG.ball(0.17, 0.14, 0.17, '#ffe9b0', sx, 0.56, z, { s: 8, s2: 6 }); LG.box(0.3, 0.008, 1.7, '#ffdf9a', sx * 0.96, 0.02, z + 0.9, { line: 0 }); }
  const lampGlowW = LG.build(lampG);
  for (let z = 4.5; z <= 106; z += 6) { M.ball(0.17, 0.1, 0.17, '#27684a', -10.6, 0.08, z, { solid: false, s: 7, s2: 5 }).ball(0.15, 0.09, 0.15, '#27684a', 10.8, 0.07, z + 3, { solid: false, s: 7, s2: 5 }); }
  M.build(moveG);
  for (let z = 4.5; z <= 106; z += 6) { moveG.add(stain(1.15, 2.7, '#8fa5c0', -5.1, 0.02, z, { rx: -Math.PI / 2, rz: 0.12 })); moveG.add(stain(1.0, 2.3, '#9db2ca', 5.3, 0.02, z + 3, { rx: -Math.PI / 2, rz: -0.1 })); }
  // rain: three streak curtains that fall with t, only in the rain light
  const rainTex = drawTex(256, 512, (g, w, h) => { g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(225,232,240,0.55)'; g.lineWidth = 1.5; for (let i = 0; i < 90; i++) { const x = (i * 83.7) % w, y = (i * 151.3) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 3, y + 26); g.stroke(); } }, { repeat: 1 });
  const rainG = group(); rainG.visible = false; add(rainG); K.rain = [20, 48, 76].map((z, i) => { const m = flat(56, 17, rainTex, 0, 8.5, z, { transparent: true, glow: 0.5, order: 2 }); m.material.uniforms.uTile.value.set(9 + i * 3, 3); m.material.uniforms.uColor.value.set('#ffffff'); m.castShadow = false; rainG.add(m); return m; });
  K.spots = { desk: { x: DX, z: 98.15, yaw: 0, what: 'desk' }, desk_front: { x: DX, z: 101.75, yaw: Math.PI, what: 'desk' }, desk_post: { x: 3.95, z: 100.95, yaw: Math.PI / 2, what: 'post' },
    middle: { x: 0, z: 62, yaw: Math.PI, what: '' }, near_left: { x: -9.8, z: 94, yaw: 0.5, what: '' }, near_right: { x: 12, z: 97, yaw: -0.5, what: '' }, far: { x: -1.8, z: 10, yaw: 0, what: 'runway' } };
  K.views = { front: { p: [6.4, 1.75, 106.5], look: [-0.5, 1.1, 38], fov: 46 }, left: { p: [-13, 2.0, 98], look: [2, 1.0, 48], fov: 48 }, right: { p: [15.5, 2.2, 102], look: [0, 1.0, 44], fov: 48 },
    low: { p: [-6.4, 0.55, 97], look: [-7.4, 0.4, 55], fov: 52 }, top: { p: [0, 44, 80], look: [0, 0, 38], fov: 56 } };
  K.see = () => {};
  K.run = m => { runM = ((+m % 6) + 6) % 6; moveG.position.z = runM; return runM; };
  const applyPools = () => { const s = cur; pools(deskK > 0 && s !== 'day' ? [{ kind: 'cone', at: [6.05, 3.85, 99.42], to: [DX, 1.05, DZ], deg: 40, col: '#ffe2ae', gain: 1.5, k: deskK * (s === 'night' ? 1 : s === 'evening' ? 0.85 : 0.6) }] : []); wearPools(root); };
  const applyLamps = () => { const on = lampK > 0; lampGlowW.visible = on; redGlow.visible = on; };
  const applyDesk = () => { bulbG.visible = deskK > 0; U.uLampOn.value = deskK > 0 && cur !== 'day' ? 1 : 0; U.uLamp.value.set(6.05, 3.85, 99.42, 3.2); applyPools(); };
  K.light = n => { const s0 = PAL[n] ? n : 'night', s = s0 === 'day' && wet ? 'rain' : s0; cur = s; const P = PAL[s];
    drawSky(s); drawGrass(s); drawAsph(s); rainG.visible = wet || s0 === 'rain'; jetWin.visible = s !== 'day';
    const l = lights(s === 'rain' ? 'day' : s, { lamp: [6.05, 3.85, 99.42, 3.2], back: { night: P.sky[0], evening: P.sky[0], day: P.sky[0], rain: P.sky[0] }, key: { night: P.key, evening: P.key, day: P.key, rain: P.key } });
    U.uKeyRoom.value.set(P.lit); U.uShRoom.value.set(P.shade); U.uRimOn.value = s === 'night' ? 1 : 0;
    applyLamps(); applyDesk(); return { key: P.key, back: P.sky[0] }; };
  K.things = {
    lamps: { on: k => { lampK = +k > 0 ? 1 : 0; applyLamps(); }, open: k => { lampUpK = Math.min(Math.max(+k || 0, 0), 1); lampG.position.y = lampUpK * 0.14; }, at: [8.4, 0.56, 97.5] },
    windsock: { blow: t => { lastT = +t || 0; blowSock(lastT); }, open: k => { sockK = Math.min(Math.max(+k || 0, 0), 1); blowSock(lastT); }, at: [-11, 5.9, 58] },
    desk_lamp: { on: k => { deskK = +k > 0 ? 1 : 0; applyDesk(); }, open: k => { deskTiltK = Math.min(Math.max(+k || 0, 0), 1); headG.rotation.x = -deskTiltK * 0.55; }, at: [6.05, 3.8, 99.42] },
  };
  K.put = { desk: [DX, 1.07, DZ] }; K.walls = { desk: { x: DX, y: 0.62, z: DZ + 0.46, yaw: 0 }, tower: { x: -19, y: 10.6, z: 10.73, yaw: 0 } };
  K.reset = () => { lampK = 1; lampUpK = 0; lampG.position.y = 0; deskK = 1; deskTiltK = 0; headG.rotation.x = 0; sockK = 0.55; lastT = 0; runM = 0; moveG.position.z = 0; blowSock(0); beacon.visible = true; applyLamps(); applyDesk(); };
  K.update = t => { lastT = +t || 0; blowSock(lastT); beacon.visible = (lastT % 2) < 1.2; K.rain.forEach((m, i) => { m.position.y = 8.5 - ((lastT * (5 + 1.5 * i)) % 6); }); };
  // the painted view all round stands before the sky; under it the ground is as dark and blue as its lower edge
  K.skin = { gain: { night: 1.5, evening: 1.4, day: 1.3 }, hide: [skyDome], front: [{ ring: { r: 118, n: 6, eye: 1.8, sky: 0.33 }, at: [0, 60], far: 0.6 }], shade: { night: '#6f8fc8' }, ground: s => { if (s === 'night') drawAsph(s, '#34507e'); }, off: () => { skyDome.visible = true; } };
  K.reset(); return K;
}
