// SMALL PARTS: seven more people for the same skeleton (people.js takes them into LOOKS). person('mayor') -> a Figure. See docs/CURRENT/SYSTEM.md.
import * as THREE from 'three';
import { V, Loft, box, ball, tube } from './shapes.js'; import { bake } from './figure_batch.js'; import { mat, inked } from './ink.js';
const SKIN = { warm: { skin: '#ea965b', skinSh: '#cb7446', lid: '#d9844f' }, pale: { skin: '#f3b98f', skinSh: '#d18d6c', lid: '#e2a07c' }, rose: { skin: '#eda184', skinSh: '#c87764', lid: '#db8b72' }, brown: { skin: '#a8663e', skinSh: '#7f4829', lid: '#955834' }, deep: { skin: '#7b4a33', skinSh: '#583122', lid: '#6b3f2b' } };
const INK = { ink: '#170f1c', white: '#fff4dd', mouth: '#4a1420', tongue: '#d9606a', brow: '#1d141c' };
const ring = (r, t, c, s) => { const g = inked(new THREE.TorusGeometry(r, t, 8, 28), mat(c, { fig: 1, shade: s })); return g; };
const onChest = (fig, g) => { bake(g); fig.root.add(g); fig.chains.push(J => { g.position.copy(J.nb); g.quaternion.copy(J.qC); }); };
// a gold chain of office hung round the neck, its medallion over the tie
const chain = () => fig => {
  const g = new THREE.Group(), tm = box(0.05, 0.05, 0.05, '#e8bc4a', 0, 0, 0, { fig: 1, shade: '#a87c22' }).main.material;
  const l = new Loft(tm, { line: 0.8 }); l.addTo(g);
  tube(l, [V(-0.105, 0.025, 0.13), V(-0.115, -0.09, 0.185), V(-0.075, -0.22, 0.215), V(0, -0.295, 0.225), V(0.075, -0.22, 0.215), V(0.115, -0.09, 0.185), V(0.105, 0.025, 0.13)], () => 0.0115, V(0, 0, 1), { n: 30, S: 8 });
  g.add(ball(0.047, 0.058, 0.018, '#e8bc4a', 0, -0.315, 0.225, { fig: 1, shade: '#a87c22', s: 18, s2: 12 }),
    ball(0.027, 0.034, 0.010, '#8c1f36', 0, -0.315, 0.240, { fig: 1, shade: '#5e1226', s: 14, s2: 10 }));
  onChest(fig, g);
};
// a black waistcoat over a white shirt, a bow tie, and a white cloth over the left forearm
const waiterKit = fig => {
  const g = new THREE.Group();
  for (const s of [-1, 1]) {
    const p = box(0.115, 0.34, 0.030, '#1b1822', s * 0.088, -0.20, 0.118, { fig: 1, shade: '#0e0c14', r: 0.012 }); p.rotation.x = -0.12; p.rotation.z = s * 0.12; g.add(p);
    for (const y of [-0.12, -0.20, -0.28]) g.add(ball(0.011, 0.011, 0.008, '#c8ccd4', s * 0.040, y, 0.140, { fig: 1, shade: '#8892a4', s: 10, s2: 8 }));
  }
  for (const s of [-1, 1]) { const b = box(0.056, 0.028, 0.020, '#14121a', s * 0.034, -0.055, 0.100, { fig: 1, shade: '#0a0810', r: 0.008 }); b.rotation.z = -s * 0.45; g.add(b); }
  g.add(box(0.026, 0.026, 0.024, '#14121a', 0, -0.055, 0.105, { fig: 1, shade: '#0a0810', r: 0.008 }));
  onChest(fig, g);
  const c = new THREE.Group();
  const fold = box(0.13, 0.10, 0.10, '#fffaf0', 0, 0, 0, { fig: 1, shade: '#d8cbb2', r: 0.018 }); c.add(fold);
  c.add(box(0.13, 0.27, 0.022, '#fffaf0', 0, 0.09, 0.052, { fig: 1, shade: '#e2d5ba', r: 0.01 }), box(0.13, 0.24, 0.022, '#f7efdb', 0, -0.04, -0.052, { fig: 1, shade: '#d8cbb2', r: 0.01 }));
  c.add(box(0.132, 0.030, 0.024, '#9db8cc', 0, 0.21, 0.052, { fig: 1, shade: '#6f8aa3', r: 0.006 }), box(0.132, 0.030, 0.024, '#9db8cc', 0, -0.145, -0.052, { fig: 1, shade: '#6f8aa3', r: 0.006 }));
  bake(c); fig.root.add(c); fig.cloth = c;
  fig.chains.push(J => { const a = J.armL, fd = a.wr.clone().sub(a.el).normalize(); let zz = a.hn.clone().addScaledVector(fd, -a.hn.dot(fd)); if (zz.lengthSq() < 1e-8) zz.set(0, 0, 1); zz.normalize(); const xx = V().crossVectors(fd, zz).normalize(), z2 = V().crossVectors(xx, fd).normalize(); c.position.copy(a.el).lerp(a.wr, 0.52); c.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(xx, fd, z2)); });
};
// a chest pocket with a comb in it, and the tunic's buttons down his side
const combKit = fig => {
  const g = new THREE.Group();
  const p = box(0.078, 0.105, 0.024, '#7fa8c8', -0.098, -0.215, 0.168, { fig: 1, shade: '#547b9c', r: 0.008 }); p.rotation.x = -0.10; g.add(p);
  g.add(box(0.026, 0.085, 0.014, '#241c20', -0.098, -0.150, 0.172, { fig: 1, shade: '#120d10', r: 0.004 }));
  g.add(box(0.030, 0.018, 0.016, '#d8d2c4', -0.098, -0.112, 0.172, { fig: 1, shade: '#a39a86', r: 0.004 }));
  for (const y of [-0.10, -0.18, -0.26]) g.add(ball(0.013, 0.013, 0.010, '#f2e6cf', 0.118, y, 0.160, { fig: 1, shade: '#bfae8e', s: 10, s2: 8 }));
  onChest(fig, g);
};
// a headband round the forehead and a towel round the neck; its two ends lie on the chest (figure.js, towel)
const gymKit = (fig, h) => {
  const hw = (fig.look.head || {}).w || 1, band = ring(0.158 * hw, 0.026, '#f5d13d', '#c79a1e');
  band.position.set(0, 0.362, -0.008); band.rotation.x = Math.PI / 2 - 0.22; h.add(band);
  const knot = box(0.045, 0.07, 0.02, '#f5d13d', -0.155 * hw, 0.33, -0.10, { fig: 1, shade: '#c79a1e', r: 0.008 }); knot.rotation.set(0.3, 0.4, 0.5); h.add(knot);
  const g = new THREE.Group(), roll = ring(0.088, 0.030, '#fffaf0', '#d8cbb2'); roll.position.set(0, -0.008, -0.005); roll.rotation.x = Math.PI / 2 - 0.10; g.add(roll);
  onChest(fig, g);
};
// a white helmet on the head; the two pale bands lie on the coat (figure.js, topo.bands)
const chiefKit = (fig, h) => {
  const hw = (fig.look.head || {}).w || 1;
  h.add(ball(0.190 * hw, 0.135, 0.200, '#f2efe6', 0, 0.415, -0.040, { fig: 1, shade: '#c4bda9', s: 20, s2: 12, bias: 0.01 }));
  h.add(ball(0.228 * hw, 0.026, 0.238, '#f2efe6', 0, 0.372, -0.040, { fig: 1, shade: '#c4bda9', s: 20, s2: 8, bias: 0.01 }));
  const ridge = box(0.045, 0.038, 0.26, '#f2efe6', 0, 0.532, -0.040, { fig: 1, shade: '#c4bda9', r: 0.014 }); h.add(ridge);
  const shield = box(0.072, 0.092, 0.020, '#c8552e', 0, 0.425, 0.150, { fig: 1, shade: '#8f3610', r: 0.008 }); shield.rotation.x = -0.18; h.add(shield);
};
// a small watch pinned on the chest
const watchKit = fig => {
  const g = new THREE.Group();
  g.add(box(0.020, 0.052, 0.012, '#3a4a52', -0.085, -0.148, 0.124, { fig: 1, shade: '#222c33', r: 0.005 }));
  g.add(ball(0.031, 0.031, 0.014, '#c8ccd4', -0.085, -0.190, 0.128, { fig: 1, shade: '#8892a4', s: 16, s2: 10 }));
  g.add(ball(0.022, 0.022, 0.008, '#f5efdc', -0.085, -0.190, 0.140, { fig: 1, glow: 1, s: 14, s2: 10 }));
  const hand1 = box(0.016, 0.004, 0.004, '#222c33', -0.080, -0.187, 0.149, { fig: 1, glow: 1 }); hand1.rotation.z = 0.7; g.add(hand1);
  onChest(fig, g);
};

export const SMALL = {
  mayor: { name: 'mayor', ...INK, ...SKIN.warm, k: 1.0, hair: '#cfd3dc', hairSh: '#9aa0ae', brow: '#8d91a0', hairKind: 'back', top: 'jacket', col: '#22355a', colSh: '#16263f', trim: '#2b3f66', trimSh: '#1a2a46', button: '#d8b25e', buttonSh: '#a37c2e', tee: '#f5f1e6', teeSh: '#d3c9ae', points: 1, tie: { col: '#b02318', col2: '#b02318', sh: '#7a140e', w: 0.050, end: 0.20 }, legs: '#3a3f4a', legsSh: '#282b34', shoe: '#17131a', shoeSh: '#0c0910', shoeL: '#17131a', shoeLSh: '#0c0910', shoeR: '#7a4522', shoeRSh: '#54300f', sole: '#241a12', feet: 'shoe', foot: 1.05, hand: 1.08, fat: 1.30, neckR: 0.062, armR: 1.30, legR: 1.20, armOut: 0.14, extra: chain(),
    dims: { shW: 0.170, hipW: 0.096, neck: 0.074 }, head: { w: 1.02, jaw: 1.25, cheek: 0.06, chin: 0.006 }, face: { crook: 0.0030, age: 0.72, brow: 1.10, by: -0.004, er: 0.90, ex: 0.063, mw: 0.95 }, girth: [[-0.2, 1.20, 1.20, 1.20], [0, 1.32, 1.55, 1.25], [0.25, 1.45, 1.80, 1.30], [0.5, 1.38, 1.60, 1.28], [0.8, 1.18, 1.25, 1.18], [1.02, 1.12, 1.12, 1.12]] },
  waiter: { name: 'waiter', ...INK, ...SKIN.pale, k: 1.08, hair: '#241c24', hairSh: '#140f16', brow: '#241c24', hairKind: 'parting', tache: { c: '#241c24', s: '#140f16', w: 0.50, d: -0.002, r: 0.38 }, top: null, col: '#1b1822', colSh: '#1b1822', tee: '#ffffff', teeSh: '#cfd2cc', legs: '#22222c', legsSh: '#14141c', shoe: '#1c1a20', shoeSh: '#100e14', sole: '#0c0a10', feet: 'shoe', foot: 1.0, hand: 0.95, fat: 0.80, neckR: 0.042, armR: 0.88, legR: 0.90, armOut: 0.05, extra: fig => waiterKit(fig),
    dims: { shW: 0.130, hipW: 0.070, neck: 0.085, hip: 0.760, thigh: 0.340, shin: 0.330, sp1: 0.260, sp2: 0.280 }, headK: 0.94, head: { w: 0.95, jaw: 0.85, cheek: 0.01, chin: 0.002, sq: -0.35 }, face: { crook: 0.0026, age: 0.25, brow: 0.80, er: 0.95, ex: 0.064, nw: 0.80, nl: 0.85, mw: 0.92, tache: 1 }, girth: [[-1, 0.92, 0.92, 0.95], [0.2, 0.82, 0.88, 0.90], [0.65, 0.86, 0.95, 0.95], [1.02, 0.90, 0.90, 0.92]] },
  barber: { name: 'barber', ...INK, ...SKIN.rose, k: 0.97, hair: '#2e211c', hairSh: '#1c130f', brow: '#2e211c', hairKind: 'curls_short', top: 'coat', topo: { hem: -0.35, belt: 0, buttons: [] }, col: '#9fc3dd', colSh: '#6f97b5', trim: '#7fa8c8', trimSh: '#547b9c', tee: '#cfe2f0', teeSh: '#a8bfd2', legs: '#4a4038', legsSh: '#332b25', shoe: '#3c2a1c', shoeSh: '#241812', sole: '#150d08', feet: 'shoe', foot: 1.0, hand: 1.05, fat: 1.22, neckR: 0.055, armR: 1.15, legR: 1.10, armOut: 0.12, extra: combKit,
    dims: { shW: 0.155, hipW: 0.090, neck: 0.080 }, head: { w: 1.0, jaw: 1.15, cheek: 0.09, chin: 0.004 }, face: { crook: 0.0030, age: 0.55, brow: 1.0, er: 0.90, ex: 0.062, nw: 0.95, nl: 0.85, mw: 0.98 }, girth: [[-0.2, 1.10, 1.10, 1.10], [0.15, 1.22, 1.35, 1.18], [0.55, 1.25, 1.40, 1.20], [0.85, 1.15, 1.20, 1.14], [1.02, 1.10, 1.10, 1.10]] },
  gymman: { name: 'gymman', ...INK, ...SKIN.brown, k: 0.90, hair: '#2a2320', hairSh: '#17130f', brow: '#2a2320', hairKind: 'crop', top: null, col: '#e8361e', colSh: '#e8361e', tee: '#e8361e', teeSh: '#b02013', sleeve: 0.15, legs: '#26356e', legsSh: '#18244c', shoe: '#e8e2d2', shoeSh: '#b3a98e', sole: '#8c3324', feet: 'shoe', foot: 0.95, hand: 0.92, fat: 0.85, neckR: 0.045, armR: 0.95, legR: 0.90, armOut: 0.06, towel: '#fffaf0', towelSh: '#d8cbb2', extra: gymKit,
    dims: { shW: 0.132, hipW: 0.072, neck: 0.082, up: 0.250, fore: 0.230 }, head: { w: 0.95, jaw: 0.90, cheek: 0.02, chin: 0.003, sq: -0.35 }, face: { crook: 0.0028, age: 0.20, brow: 0.90, er: 1.0, ex: 0.064, nw: 0.90, nl: 0.85, mw: 0.95 }, girth: [[-1, 0.90, 0.92, 0.94], [0.2, 0.80, 0.86, 0.90], [0.65, 0.90, 0.98, 0.95], [1.02, 0.95, 0.95, 0.96]] },
  oldman: { name: 'oldman', ...INK, ...SKIN.warm, k: 0.86, stubble: '#9e8f8a', hair: '#b4b8c4', hairSh: '#84899a', brow: '#8d91a0', hairKind: 'curls_thin', hat: { kind: 'flat', c: '#6b4a2f', s: '#4a3220' }, top: 'cardigan', col: '#8a5f36', colSh: '#5f3f20', rib: '#6e4c28', ribSh: '#5f3f20', ribLine: '#3f2a14', tee: '#e8dcc0', teeSh: '#c9b891', legs: '#5a5248', legsSh: '#3e382f', shoe: '#33241a', shoeSh: '#1f150f', sole: '#120b07', feet: 'shoe', foot: 0.95, hand: 0.95, fat: 0.95, neckR: 0.045, armR: 0.90, legR: 0.90, armOut: 0.05, stoop: 0.24, jut: 0.035, glasses: { col: '#4a3421', r: 0.060, t: 0.0050 },
    dims: { shW: 0.125, hipW: 0.074, neck: 0.080 }, head: { w: 1.0, jaw: 0.90, cheek: -0.02, chin: 0.008, ear: 1.75 }, face: { crook: 0.0030, age: 1.0, brow: 1.30, by: -0.004, er: 0.85, ex: 0.062, nw: 1.0, nl: 0.9, mw: 0.90 }, girth: [[-1, 0.95, 0.95, 0.98], [0.2, 0.90, 0.98, 0.95], [0.65, 0.95, 1.05, 1.0], [1.02, 0.95, 0.95, 0.95]] },
  firechief: { name: 'firechief', ...INK, ...SKIN.warm, k: 1.04, hair: '#b9bcc6', hairSh: '#868a9c', brow: '#8d91a0', hairKind: 'crop', tache: { c: '#c9ccd4', s: '#9aa0ae', w: 1.0, d: 0.008, r: 1.0 }, top: 'coat', topo: { belt: 0, bands: [0.36, 0.10] }, bands: '#e9dfc2', bandsSh: '#b3a37c', col: '#7e1f24', colSh: '#521216', trim: '#8f282e', trimSh: '#5e161b', button: '#d8b25e', buttonSh: '#a37c2e', tee: '#4a4e5e', teeSh: '#2e303c', legs: '#242830', legsSh: '#161a20', shoe: '#1c1a20', shoeSh: '#100e14', sole: '#0c0a10', feet: 'boot', foot: 1.05, hand: 1.10, fat: 1.28, neckR: 0.060, armR: 1.32, legR: 1.22, armOut: 0.16, extra: chiefKit,
    dims: { shW: 0.182, hipW: 0.096, neck: 0.070 }, head: { w: 1.05, jaw: 1.20, cheek: 0.04, chin: 0.005 }, face: { crook: 0.0030, age: 0.60, brow: 1.25, by: -0.004, er: 0.90, ex: 0.063, nw: 1.05, nl: 0.9, mw: 0.95, tache: 1 }, girth: [[-0.2, 1.20, 1.20, 1.20], [0.15, 1.30, 1.40, 1.25], [0.55, 1.28, 1.35, 1.22], [0.85, 1.18, 1.22, 1.15], [1.02, 1.12, 1.12, 1.12]] },
  nurse: { name: 'nurse', ...INK, ...SKIN.deep, k: 0.96, lip: '#8a4a42', hair: '#1d1820', hairSh: '#100c14', brow: '#1d1924', hairKind: 'bun', top: 'jacket', col: '#6fcfa8', colSh: '#479b78', trim: '#5db894', trimSh: '#3d8266', button: '#f2e6cf', buttonSh: '#bfae8e', tee: '#eafff4', teeSh: '#bcd8c6', legs: '#5db894', legsSh: '#3d8266', shoe: '#e8e4da', shoeSh: '#b3ac9c', sole: '#4a4438', feet: 'shoe', foot: 0.92, hand: 0.94, fat: 0.90, neckR: 0.044, armR: 0.95, legR: 0.95, armOut: 0.05, extra: watchKit,
    dims: { shW: 0.130, hipW: 0.082, neck: 0.085, hip: 0.740, thigh: 0.330, shin: 0.320, sp1: 0.240, sp2: 0.265 }, head: { w: 0.96, jaw: 0.88, cheek: 0.03, chin: 0.004, sq: -0.35 }, face: { crook: -0.0024, age: 0.30, brow: 0.90, er: 1.0, ex: 0.063, lash: 1, nw: 0.85, nl: 0.80, mw: 0.98 }, girth: [[-1, 1.0, 1.0, 1.02], [0.22, 0.90, 0.94, 0.96], [0.65, 0.95, 1.02, 0.98], [1.02, 0.95, 0.95, 0.95]] },
};
