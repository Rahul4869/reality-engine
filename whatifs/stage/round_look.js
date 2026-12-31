// ROUND_LOOK (throwaway test): round-headed people with dot eyes act before a flat painted picture. node run.mjs scene=round_look w=1280 h=720 out=DIR; needs plate.jpg beside it.
import * as THREE from 'three'; import { U } from './ink.js'; import { V, ball, box } from './shapes.js'; import { clamp, lerp } from './motion.js';
import * as ACT from './actions.js'; import * as FC from './face.js'; import { LOOKS } from './people.js'; import { Figure } from './figure.js'; import { sun, aim } from './look.js';
const SK = { skin: '#f7bd92', skinSh: '#cf8763', ink: '#0d0a12', brow: '#0d0a12', lip: null, stubble: null, tick: null, blush: null, glasses: null, beard: null, earring: null, plaster: null, dot: 1, noEars: 1, fringe: 0 };
const plain = { crook: 0, brow: 1, er: 1, ex: 0.0655, hairY: 0.60 };
const HE = { ...LOOKS.brother, ...SK, name: 'he', hairKind: 'bald', col: '#24522f', colSh: '#12301d', rib: '#1c4326', ribSh: '#0f2716', trim: '#1c4326', trimSh: '#0f2716', tee: '#f3f3f6', teeSh: '#b9bbd0', legs: '#2f4a8a', legsSh: '#1b2c58', shoe: '#ece9ee', shoeSh: '#aba6bd', sole: '#ffffff', head: {}, headK: 1.06, face: plain, extra: (fig, h) => h.add(ball(0.02, 0.02, 0.02, '#f7bd92', 0, 0.2, 0, { fig: 1, shade: '#cf8763', line: 0, s: 8, s2: 6 })) };
const cap = fig => 0, braids = (fig, h) => { const o = { fig: 1, shade: '#0b0910', s: 24, s2: 16, bias: 0.01 }; h.add(ball(0.207, 0.205, 0.200, '#241d2a', 0, 0.216, -0.034, o));
  for (const s of [-1, 1]) for (let i = 0; i < 4; i++) h.add(ball(0.040 - 0.004 * i, 0.044, 0.038 - 0.004 * i, '#241d2a', s * (0.185 + 0.018 * i), 0.10 - 0.066 * i, -0.055 - 0.02 * i, { ...o, s: 14, s2: 10 })); };
const SHE = { ...LOOKS.girl, ...SK, name: 'she', k: 0.74, hairKind: 'bald', bandCol: null, bib: null, teeDraw: null, tee: '#ffbf1f', teeSh: '#c47a10', legs: '#4a2b22', legsSh: '#2b1714', shoe: '#f3d3dc', shoeSh: '#c58aa0', sole: '#ffffff', head: {}, headK: 1.22, face: plain, extra: braids };
const ring_ = (fig, h) => { const o = { fig: 1, shade: '#b9790f', s: 24, s2: 12, line: 0.8 }; for (let i = 0; i < 9; i++) { const a = i / 9 * Math.PI * 2, x = Math.sin(a) * 0.142, z = Math.cos(a) * 0.142 - 0.008; const b = box(0.092, 0.050, 0.018, '#ffc83a', x, 0.365, z, { fig: 1, shade: '#c98912', r: 0.004, line: 0.8 }); b.rotation.y = a; h.add(b); h.add(ball(0.022, 0.050, 0.014, '#ffc83a', x, 0.405, z, o), ball(0.012, 0.012, 0.012, '#fff0a8', x, 0.455, z, { ...o, s: 10, s2: 8 })); } };
const ROBE = { ...LOOKS.lady, ...SK, name: 'robe', k: 1.06, hairKind: 'bald', bandCol: null, dims: { shW: 0.138, hipW: 0.082, neck: 0.078 }, foot: 1, hand: 1.05, neckR: 0.05, top: 'dress', col: '#2b3f96', colSh: '#141f55', trim: '#22337c', trimSh: '#141f55', tee: '#2b3f96', teeSh: '#141f55', stock: '#f7bd92', stockSh: '#cf8763', legs: '#22337c', legsSh: '#141f55', head: {}, headK: 1.0, face: plain, extra: ring_ };
const F = FC.FACES, mixF = (a, b, k) => FC.face(F[a], F[b], clamp(k)), at = (x, z, yaw) => ({ x, z, yaw }), R90 = Math.PI / 2;
const WIDE = { p: [0, 1.25, 6.4], look: [0, 1.22, 0], fov: 32 };
const scenes = () => [
  { cam: t => ({ ...WIDE, p: [-0.5 + 0.25 * t, 1.25, 6.4 - 0.15 * t], look: [-0.5 + 0.25 * t, 1.22, 0] }), cast: [
    { look: SHE, deed: 'run', from: at(-2.7, 0.35, R90), to: at(0.55, 0.30, R90), face: t => mixF('scared', 'angry', (t - 0.8) * 2) },
    { look: HE, deed: 'scared', from: at(1.35, 0.1, -0.9), start: 0.6, face: t => t < 0.9 ? F.sad : mixF('wide', 'happy', (t - 2.6) * 2) },
    { look: ROBE, deed: 'point', from: at(-1.75, -0.7, 0.9), target: [1.35, 1.4, 0.1], start: 0.5, face: t => mixF('calm', 'surprised', (t - 0.9) * 4) }] },
  { cam: t => ({ ...WIDE, p: [0.1, 1.15, 5.8 + (t > 0.95 && t < 1.25 ? 0.04 * Math.sin(t * 90) : 0)], look: [0.1, 1.05, 0] }), cast: [
    { look: HE, deed: 'fall', way: 'front', from: at(-0.75, 0.3, 0.75), start: 0.5, face: t => mixF('angry', 'scared', (t - 0.5) * 6) },
    { look: ROBE, deed: 'throw', from: at(1.25, -0.2, -1.05), target: [-0.5, 1.2, 0.3], start: 0, face: t => mixF('angry', 'sad', (t - 1.6) * 2) },
    { look: SHE, deed: 'run', from: at(-3.1, -0.3, R90), to: at(-0.95, -0.25, R90), start: 1.3, face: t => F.cry }] },
  { cam: t => ({ p: [0, 1.32, 3.35 - 0.10 * t], look: [0, 1.30, 0], fov: 32 }), cast: [
    { look: ROBE, deed: 'laugh', from: at(-0.42, 0, 0.28), d: 3.6, face: t => mixF('sad', 'laugh', (t - 0.35) * 6) },
    { look: HE, deed: 'talk', from: at(0.52, 0.05, -0.42), target: [-0.42, 1.5, 0], d: 3.6, face: t => { const b = t < 1.2 ? F.sad : mixF('sad', 'angry', (t - 1.2) * 3), w = (t * 4.6) % 1; return t > 0.4 && t < 3.4 ? FC.speak(b, w, 0.9) : b; } }] },
];
export async function film(R, W, H, grab, q, log) {
  const tx = await new THREE.TextureLoader().loadAsync('/plate.jpg'); tx.colorSpace = THREE.NoColorSpace; let n0 = 0; const T = [];
  for (const [i, S] of scenes().entries()) {
    const sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(32, W / H, 0.05, 200); sc.background = tx;
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShadowMaterial({ opacity: 0.55, color: 0x0a0618 })); fl.rotation.x = -R90; fl.receiveShadow = true; sc.add(fl);
    for (const [j, p] of S.cast.entries()) { p.fig = new Figure(p.look); p.fig.seed = j * 1.7 + 0.4; sc.add(p.fig.root); p.fig.reset(); p.fig.eye = V(...S.cam(0).p); if (p.target === undefined && p.deed === 'scared') p.target = [-2, 1.2, 0.4];
      p.fn = ACT.DEEDS[p.deed]({ fig: p.fig, from: p.from, to: p.to || null, target: p.target || null, seed: p.fig.seed, d: p.d, way: p.way }); }
    U.uRim.value.set('#ffb545'); U.uRimDir.value.set(-0.75, 0.30, -0.6).normalize(); U.uRimOn.value = 1; U.uMoonOn.value = 0; U.uLampOn.value = 0; U.uVig.value = 0; U.uKeyFig.value.set('#fff1e2'); U.uShFig.value.set('#a99bd0');
    const t1 = performance.now();
    for (let n = 0; n < 100; n++) { const t = n / 25, c = S.cam(t); aim(L, [0.5, 0.75, 0.55], c, W / H); U.uPx.value = 4.2; U.uPxRoom.value = 2.1;
      for (const p of S.cast) { const Q = { ...p.fn(Math.max(0, t - (p.start || 0))) }; Q.face = p.face(t); Q.blink = Math.max(Q.shut || 0, ACT.blinkAt(t, p.fig.seed)); p.fig.eye = V(...c.p); if (n > 0) p.fig.sim(Q, 1 / 25); p.fig.apply(Q); }
      cam.position.set(...c.p); cam.fov = c.fov; cam.updateProjectionMatrix(); cam.lookAt(...c.look); R.render(sc, cam); await grab(`f${String(n0++).padStart(5, '0')}.jpg`); }
    T.push(((performance.now() - t1) / 1000 / 100).toFixed(3)); }
  log('seconds a picture ' + T.join(' '));
}
