// THINGS: what a hand holds. Each function returns {root, grip: [x, y, z]}: grip is where the palm closes, in the thing's own metres.
// True to size beside a hand of 0.10 m; a little larger than life where it must be read (the note, the booklet, the phone).
// Some have more: open(k) (umbrella, suitcase lid), text (the note), picture(tex) (the phone's glass). Lit like the figures.
import * as THREE from 'three';
import { mat } from './ink.js'; import { drawTex } from './shapes.js'; import { Kit, group, dark } from './stock.js'; import { folded } from './shot.js';
const kit = (o = {}) => new Kit({ fig: 1, rim: 0, line: 0.8, nosolid: true, ...o });
const out = (K, grip, more = {}) => { const root = group(); K.build(root); return { root, grip, ...more }; };
const S = { s: 10, s2: 6 };
export function pad(o = {}) { const K = kit(); K.box(0.15, 0.012, 0.21, '#efd56a', 0, 0.006, 0, { sh: '#c9ad48' }).box(0.15, 0.004, 0.025, '#b9893a', 0, 0.013, -0.093, { line: 0.5 }); for (let i = 0; i < 6; i++) K.box(0.12, 0.0015, 0.002, '#8aa0b8', 0, 0.0128, -0.05 + i * 0.024, { line: 0 }); return out(K, [0, 0.006, 0]); }
export function pencil(o = {}) { const K = kit({ line: 0.6 }); K.cyl(0.0045, 0.0045, 0.16, '#d9a83c', 0, 0, 0, { s: 6 }).cyl(0.0045, 0.0005, 0.02, '#e8cfa6', 0, 0.09, 0, { s: 6 }).cyl(0.0048, 0.0048, 0.015, '#c9746a', 0, -0.087, 0, { s: 6 }); return out(K, [0, -0.02, 0]); }
// one loose note: the text by options (text, or lines up to three), letters drawn by code, large
export function note(o = {}) { const { w = 0.2, h = 0.15, col = '#f4e7a0' } = o, lines = o.lines || folded(o.text), root = group();
  const tex = drawTex(512, 384, (g, W, H) => { g.fillStyle = col; g.fillRect(0, 0, W, H); g.fillStyle = 'rgba(0,0,0,0.06)'; g.fillRect(0, H - 30, W, 30); g.fillStyle = '#1d1a22'; g.textAlign = 'center'; g.textBaseline = 'middle'; const n = lines.length, lh = H * 0.8 / n; if (!n) for (let i = 0; i < 4; i++) g.fillRect(W * 0.12, H * (0.2 + i * 0.17), W * (i === 3 ? 0.4 : 0.74 - 0.08 * (i % 2)), 14);      // nobody said what it says: strokes of a pen, never the word NOTE
    lines.forEach((s, i) => { g.font = `900 ${Math.round(lh * 0.82)}px "Arial Black", Impact, sans-serif`; const m = Math.max(g.measureText(s).width, 1); g.save(); g.translate(W / 2, H * 0.1 + lh * (i + 0.5)); g.rotate(i % 2 ? 0.015 : -0.02); g.scale(Math.min(W * 0.86 / m, 1.3), 1); g.fillText(s, 0, 0); g.restore(); }); });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h, 1, 4), mat('#ffffff', { map: tex, fig: 1, rim: 0, paper: 1, side: THREE.DoubleSide })); m.castShadow = true; root.add(m); return { root, grip: [-w / 2 + 0.005, -h / 2 - 0.02, 0], tex }; }
export function booklet(o = {}) { const K = kit(); K.box(0.105, 0.15, 0.012, '#6b2a2e', 0, 0, 0, { sh: '#4a1c22' }).box(0.098, 0.143, 0.008, '#efe6d2', 0.004, 0, 0.0005, { line: 0 }).box(0.06, 0.006, 0.0125, '#c4a35a', 0, 0.035, 0, { line: 0 }); return out(K, [-0.03, -0.04, 0]); }
export function plate(o = {}) { const K = kit(); K.lathe([[0, 0.004], [0.08, 0], [0.09, 0.003], [0.13, 0.022], [0.128, 0.026], [0.09, 0.01], [0, 0.01]], o.col || '#f1ebdf', 0, 0, 0, { s: 18 }); return out(K, [0, 0.004, 0]); }
// a slice of cake on its plate: the one kitchen.js draws, so the two are the same cake
export async function cakeOnPlate() { const { cake } = await import('./kitchen.js'); const p = plate(), c = cake(); c.position.y = 0.012; p.root.add(c); return { root: p.root, grip: p.grip, cake: c }; }
export function fork(o = {}) { const K = kit({ line: 0.5 }); K.box(0.012, 0.004, 0.11, '#c4c8cc', 0, 0, -0.03); for (let i = 0; i < 4; i++) K.box(0.0025, 0.003, 0.04, '#c4c8cc', -0.0075 + i * 0.005, 0, 0.045); K.box(0.02, 0.004, 0.012, '#c4c8cc', 0, 0, 0.024); return out(K, [0, 0, -0.05]); }
export function spoon(o = {}) { const K = kit({ line: 0.5 }); K.box(0.011, 0.004, 0.12, '#c4c8cc', 0, 0, -0.035).ball(0.02, 0.006, 0.03, '#c4c8cc', 0, 0.002, 0.045, S); return out(K, [0, 0, -0.06]); }
export function bowl(o = {}) { const K = kit(); K.lathe([[0, 0], [0.04, 0], [0.075, 0.03], [0.08, 0.06], [0.075, 0.062], [0.068, 0.033], [0, 0.008]], o.col || '#8aa3a8', 0, 0, 0, { s: 16 }); return out(K, [0, 0.004, 0]); }
export function cup(o = {}) { const K = kit(); K.lathe([[0, 0], [0.033, 0], [0.04, 0.085], [0.036, 0.087], [0.03, 0.01], [0, 0.01]], o.col || '#e8e1d2', 0, 0, 0, { s: 14 }); K.cyl(0.031, 0.031, 0.003, '#3e2a20', 0, 0.075, 0, { s: 12, line: 0 }); K.add(new THREE.TorusGeometry(0.022, 0.006, 5, 10, Math.PI * 1.2), o.col || '#e8e1d2', 0.045, 0.045, 0, { rz: -Math.PI * 0.6 }); return out(K, [0.06, 0.045, 0]); }
// umbrella: closed at open(0), a dome at open(1); the shaft along +y, the hand at the crook
export function umbrella(o = {}) { const col = o.col || '#3c4458', root = group(), K = kit(), ribs = group(0, 0.82, 0), R = kit({ line: 0.9 }); K.rod([0, 0, 0], [0, 0.88, 0], 0.007, '#2b2b30'); K.add(new THREE.TorusGeometry(0.035, 0.009, 5, 10, Math.PI), '#5a3f2f', -0.035, 0, 0, { rz: Math.PI }); K.build(root);
  const seg = 8, canopy = []; for (let i = 0; i < seg; i++) { const g = group(0, 0, 0, i / seg * Math.PI * 2), P = kit({ line: 0.8 }); P.shape([[0, 0], [0.56, -0.21], [0.56, 0.21]], 0.004, i % 2 ? col : dark(col, 0.9), 0, 0, 0, { rx: -Math.PI / 2 }); P.build(g); ribs.add(g); canopy.push(g); } root.add(ribs);
  const open = k => canopy.forEach((g, i) => { g.children[0].rotation.z = -1.35 * (1 - k) - 0.35; g.scale.setScalar(1); }); open(o.open === true || o.umbrella_open ? 1 : typeof o.open === 'number' ? o.open : 0); return { root, grip: [0, 0.05, 0], open }; }
// umbrella_open: the same umbrella, built open (the option of umbrella above)
export function umbrella_open(o = {}) { return umbrella({ ...o, open: o.open === undefined ? 1 : o.open }); }
// phone: picture(tex) puts a picture on its glass (null = dark glass)
export function phone(o = {}) { const K = kit(); K.box(0.074, 0.152, 0.009, '#26282e', 0, 0, 0); const r = out(K, [0, -0.04, 0]); const g = new THREE.Mesh(new THREE.PlaneGeometry(0.066, 0.142), mat('#1b1f2a', { fig: 1, rim: 0, flat: 1 })); g.position.z = 0.0052; r.root.add(g);
  r.picture = tex => { g.material.uniforms.uMap.value = tex || g.material.uniforms.uMap.value; g.material.uniforms.uMapMode.value = tex ? 1 : 0; g.material.uniforms.uColor.value.set(tex ? '#ffffff' : '#1b1f2a'); g.material.uniforms.uGlow.value = tex ? 0.8 : 0; }; return r; }
export function coat(o = {}) { const col = o.col || '#5b5048', K = kit(); K.box(0.36, 0.08, 0.5, col, 0, 0.04, 0).box(0.36, 0.04, 0.12, dark(col, 0.85), 0, 0.09, -0.18).box(0.08, 0.03, 0.4, dark(col, 0.85), 0.12, 0.085, 0.03, { ry: 0.1 }); return out(K, [0.17, 0.04, 0]); }
export function sock(o = {}) { const col = o.col || '#7a8a9a', K = kit({ line: 0.6 }); K.box(0.07, 0.2, 0.025, col, 0, 0.1, 0).box(0.12, 0.06, 0.025, col, 0.035, 0.0, 0, { rz: 0.1 }).box(0.072, 0.03, 0.027, dark(col, 0.8), 0, 0.19, 0); return out(K, [0, 0.18, 0]); }
export function broom(o = {}) { const K = kit(); K.rod([0, 0.15, 0], [0, 1.35, 0], 0.012, '#8a6a48'); K.box(0.32, 0.05, 0.06, '#5d4b3a', 0, 0.14, 0); for (let i = 0; i < 9; i++) K.box(0.03, 0.13, 0.045, i % 2 ? '#b89a5c' : '#a8894e', -0.135 + i * 0.034, 0.06, 0, { line: 0.4, rz: (i - 4) * 0.03 }); return out(K, [0, 1.0, 0]); }
export function strainer(o = {}) { const K = kit(); K.lathe([[0, 0], [0.03, 0.002], [0.07, 0.03], [0.08, 0.055], [0.078, 0.058]], '#b8bcc0', 0, 0, 0, { s: 14 }); K.rod([0.078, 0.055, 0], [0.26, 0.07, 0], 0.007, '#3a3a40'); for (let i = 0; i < 5; i++) K.box(0.11, 0.001, 0.002, '#8e9296', 0, 0.02 + i * 0.006, -0.04 + i * 0.02, { line: 0 }); return out(K, [0.22, 0.068, 0]); }
export function microphone(o = {}) { const K = kit(); K.cyl(0.016, 0.012, 0.17, '#2b2c31', 0, 0.085, 0, { s: 10 }); K.ball(0.026, 0.028, 0.026, '#8a8e94', 0, 0.19, 0, S); K.cyl(0.027, 0.02, 0.02, '#3c3e44', 0, 0.17, 0, { s: 10 }); return out(K, [0, 0.07, 0]); }
export function paperBag(o = {}) { const K = kit(); K.box(0.22, 0.28, 0.13, '#b9935e', 0, 0.14, 0, { sh: '#8e6c42' }); K.box(0.22, 0.04, 0.13, '#a8834f', 0, 0.3, 0, { rx: 0.1 }); K.box(0.004, 0.26, 0.004, '#8e6c42', 0.06, 0.14, 0.066, { line: 0 }); return out(K, [0.105, 0.3, 0]); }
export function paperStack(o = {}) { const n = o.n || 6, K = kit({ line: 0.6 }); for (let i = 0; i < n; i++) K.box(0.21, 0.004, 0.297, i % 2 ? '#f3efe5' : '#e9e4d8', ((i * 37) % 9 - 4) * 0.002, 0.002 + i * 0.0045, ((i * 53) % 7 - 3) * 0.002, { ry: ((i * 13) % 5 - 2) * 0.01 }); return out(K, [0, 0.01, 0]); }
export function magnet(o = {}) { const K = kit({ line: 0.7 }); K.add(new THREE.TorusGeometry(0.035, 0.012, 6, 10, Math.PI), '#9c3a34', 0, 0.035, 0, { rz: 0 }); K.box(0.024, 0.02, 0.024, '#c8ccd0', -0.035, 0.025, 0).box(0.024, 0.02, 0.024, '#c8ccd0', 0.035, 0.025, 0); return out(K, [0, 0.07, 0]); }
export function jamJar(o = {}) { const K = kit(); K.cyl(0.035, 0.035, 0.09, '#7a2a36', 0, 0.045, 0, { s: 12 }).cyl(0.037, 0.037, 0.02, '#c9b07a', 0, 0.1, 0, { s: 12 }).cyl(0.036, 0.036, 0.04, '#efe4cc', 0, 0.05, 0, { s: 12, line: 0 }); return out(K, [0.036, 0.05, 0]); }
export function guitar(o = {}) { const col = o.col || '#a8703e', K = kit(); K.ball(0.19, 0.03, 0.17, col, 0, 0, 0.12, S).ball(0.15, 0.03, 0.13, col, 0, 0, -0.14, S).cyl(0.04, 0.04, 0.005, '#1c1a1e', 0, 0.031, 0.0, { s: 12, line: 0 }); K.box(0.05, 0.02, 0.5, '#3a2a20', 0, 0.02, -0.5).box(0.07, 0.025, 0.14, '#3a2a20', 0, 0.02, -0.8); return out(K, [0, 0.02, -0.55]); }
export function tuba(o = {}) { const K = kit({ line: 0.9 }); K.lathe([[0.05, 0], [0.06, 0.25], [0.09, 0.42], [0.2, 0.58], [0.21, 0.6]], '#c9a24a', 0, 0.25, 0, { s: 16, sh: '#8f6e2c' }); K.add(new THREE.TorusGeometry(0.16, 0.035, 6, 14), '#c9a24a', 0, 0.2, 0.0, { ry: Math.PI / 2 }); for (let i = 0; i < 3; i++) K.cyl(0.012, 0.012, 0.08, '#d8b864', -0.04 + i * 0.04, 0.32, 0.1, { s: 6 }); return out(K, [0, 0.3, 0.1]); }
// a flat card with words on it, the words only from the caller's text option
const wordPlane = (w, h, text, bg = '#f6efdc', fg = '#2a2530') => { const tex = drawTex(512, Math.max(48, Math.round(512 * h / w)), (g, W, H) => { g.fillStyle = bg; g.fillRect(0, 0, W, H); g.fillStyle = fg; g.font = '900 110px "Arial Black", Impact, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; const m = Math.max(g.measureText(text).width, 1); g.save(); g.translate(W / 2, H / 2); g.scale(Math.min(W * 0.88 / m, 1), 1); g.fillText(text, 0, 0); g.restore(); }); const mm = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat('#ffffff', { map: tex, fig: 1, rim: 0, side: THREE.DoubleSide })); mm.castShadow = true; return mm; };
// envelope: thick, its flap hinged at the top; open(k) flips the flap up and lifts the banknotes out; {text} = the address on the front
export function envelope(o = {}) { const root = group(), K = kit(), W = 0.24, H = 0.16;
  K.box(W, H, 0.004, '#e9dfc8', 0, 0, -0.009, { sh: '#c3ae85' }).box(W, 0.118, 0.004, '#f3ead2', 0, -0.021, 0.009, { sh: '#d8c8a2' }).box(0.005, 0.12, 0.022, '#dccdaa', -W / 2 + 0.003, -0.02, 0, { line: 0.5 }).box(0.005, 0.12, 0.022, '#dccdaa', W / 2 - 0.003, -0.02, 0, { line: 0.5 }).box(W - 0.012, 0.012, 0.014, '#8a7a5c', 0, 0.04, 0, { line: 0 });
  K.shape([[W / 2 - 0.004, -0.078], [W / 2 - 0.03, -0.055], [W / 2 - 0.004, -0.032]], 0.003, '#b7a37e', 0, 0, 0.012, { line: 0.4 }); K.box(0.07, 0.002, 0.002, '#c9b891', -0.05, -0.045, 0.012, { rz: 0.5, line: 0 });
  if (o.text) { const p = wordPlane(0.16, 0.045, o.text, '#f7f0dd', '#4a4033'); p.position.set(-0.01, -0.035, 0.012); root.add(p); }
  else for (let i = 0; i < 3; i++) K.box(0.11 - i * 0.018, 0.003, 0.002, '#9a8d72', -0.02, -0.015 - i * 0.022, 0.012, { line: 0 });
  K.build(root);
  const notes = group(); const N = kit({ line: 0.6 }); for (let i = 0; i < 3; i++) { const a = [-0.06, 0.02, 0.07][i]; N.box(0.17, 0.085, 0.002, i === 1 ? '#7fa86e' : '#67955a', -0.008 + i * 0.008, 0.018, -0.003 + i * 0.003, { rz: a, sh: '#4c7242' }); N.cyl(0.016, 0.016, 0.003, '#cfe0b8', -0.008 + i * 0.008, 0.018, -0.001 + i * 0.003, { rx: Math.PI / 2, rz: a, s: 10, line: 0 }); } N.build(notes); root.add(notes);
  const flap = group(0, H / 2, 0.005), F = kit(); F.shape([[-W / 2, 0], [W / 2, 0], [0, -0.098]], 0.003, '#e3d5b2', 0, 0, 0, { sh: '#b7a37e' }); F.cyl(0.015, 0.015, 0.004, '#b8402f', 0, -0.062, 0.003, { rx: Math.PI / 2, s: 10, line: 0.5 }); F.build(flap); root.add(flap);
  const open = k => { flap.rotation.x = 2.45 * k; notes.position.y = 0.04 * k; notes.rotation.z = 0.05 * k; }; open(0); return { root, grip: [-W / 2 + 0.012, -H / 2 + 0.012, 0], open }; }
// lanyard: a cord loop with a swivel clip; badge:false = the bare clip alone, no card
export function lanyard(o = {}) { const root = group(), K = kit({ line: 0.7 }), cord = '#2e4470', pts = [[-0.058, 0.005, 0], [-0.07, 0.16, 0], [-0.045, 0.27, 0], [0, 0.295, 0], [0.045, 0.27, 0], [0.07, 0.16, 0], [0.058, 0.005, 0], [0.03, -0.03, 0], [0, -0.04, 0], [-0.03, -0.03, 0], [-0.058, 0.005, 0]];
  for (let i = 0; i < pts.length - 1; i++) K.rod(pts[i], pts[i + 1], 0.0042, i === 5 ? '#b8402f' : cord, { s: 6 });
  K.box(0.15, 0.014, 0.01, '#54575e', 0, 0.2, 0.002, { line: 0.5 }).cyl(0.007, 0.007, 0.02, '#b8bcc0', 0, -0.045, 0, { rz: Math.PI / 2, s: 8 }).add(new THREE.TorusGeometry(0.011, 0.003, 5, 10), '#c9ccd0', 0, -0.062, 0); K.rod([-0.058, 0.005, 0], [-0.072, -0.025, 0.004], 0.0012, '#8b93a5', { s: 4, line: 0 });
  if (o.badge !== false) { K.box(0.098, 0.132, 0.003, '#e8e4da', 0, -0.145, -0.001, { sh: '#b9b2a2' }).box(0.098, 0.026, 0.004, '#2e6ea8', 0, -0.092, 0, { line: 0.5 }).box(0.034, 0.042, 0.004, '#aebfd0', -0.022, -0.135, 0.001, { line: 0.4 });
    K.ball(0.009, 0.011, 0.003, '#e8b48c', -0.022, -0.13, 0.003, { s: 7, s2: 5 }).ball(0.0095, 0.005, 0.003, '#5a4030', -0.022, -0.122, 0.003, { s: 7, s2: 5 }).box(0.026, 0.014, 0.003, '#7a5a44', -0.022, -0.148, 0.003, { line: 0 });
    for (let i = 0; i < 3; i++) K.box(0.036, 0.003, 0.002, '#8b93a5', 0.02, -0.125 - i * 0.012, 0.002, { line: 0 }); K.box(0.02, 0.012, 0.005, '#d9c27a', 0.038, -0.205, 0.001, { rz: 0.35, line: 0.5 }); K.build(root);
    if (o.text) { const p = wordPlane(0.07, 0.02, o.text, '#f2eee2', '#333a4a'); p.position.set(0, -0.185, 0.003); root.add(p); }
    return { root, grip: [0, 0.295, 0] }; }
  K.box(0.016, 0.03, 0.006, '#c9ccd0', 0, -0.085, 0, { line: 0.6 }).box(0.008, 0.014, 0.008, '#8e9296', 0, -0.1, 0, { line: 0.4 }); K.build(root); return { root, grip: [0, 0.295, 0] }; }
// toyplane: an old red metal toy plane, 0.16 m nose to tail; flap(t) beats the wings
export function toyplane(o = {}) { const root = group(), K = kit(), red = '#c23a30', sh = '#8f2721', bare = '#b9c0c4';
  K.cyl(0.007, 0.016, 0.12, red, 0, 0, 0.008, { rx: Math.PI / 2, s: 12, sh }).ball(0.008, 0.008, 0.01, red, 0, 0, 0.068, { sh }).add(new THREE.CylinderGeometry(0.007, 0.002, 0.022, 10), red, 0, 0, -0.06, { rx: Math.PI / 2, sh }).ball(0.007, 0.01, 0.008, '#2b4a5e', 0, 0.013, -0.005, { sh });
  K.shape([[-0.002, 0], [0.002, 0], [0.002, 0.028], [-0.002, 0.03]], 0.003, red, 0, 0.004, -0.062, { ry: -Math.PI / 2, sh }).box(0.052, 0.0025, 0.014, red, 0, 0.002, -0.062, { sh });
  K.box(0.005, 0.005, 0.012, bare, 0, 0.001, 0.075, { ry: Math.PI / 2, line: 0 }); K.box(0.002, 0.052, 0.004, '#7a4a3a', 0, 0, 0.082, { rz: 0.3 }).box(0.052, 0.002, 0.004, '#7a4a3a', 0, 0, 0.082, { rz: 0.12, line: 0.4 });
  for (const s of [-1, 1]) { K.rod([s * 0.012, -0.008, 0.02], [s * 0.026, -0.028, 0.024], 0.0025, bare, { s: 6 }); K.cyl(0.009, 0.009, 0.004, '#26262b', s * 0.028, -0.032, 0.024, { rz: Math.PI / 2, s: 10 }); }
  K.box(0.012, 0.002, 0.006, bare, 0.011, 0.006, 0.03, { ry: 0.4, line: 0 }).box(0.009, 0.002, 0.005, bare, -0.008, -0.01, -0.02, { ry: -0.3, line: 0 }); K.build(root);
  const wings = {}; for (const s of [-1, 1]) { const g = group(), Wk = kit({ line: 0.7 }); Wk.shape([[s * 0.006, -0.017], [s * 0.09, -0.013], [s * 0.094, 0.013], [s * 0.006, 0.019]], 0.003, red, 0, 0.004, 0.012, { rx: Math.PI / 2, sh }); Wk.box(0.011, 0.0012, 0.008, bare, s * 0.078, 0.0062, 0.008, { ry: s * 0.4, line: 0 }); Wk.build(g); root.add(g); wings[s < 0 ? 'L' : 'R'] = g; }
  const flap = t => { const a = Math.sin((+t || 0) * 7) * 0.52; wings.R.rotation.z = a; wings.L.rotation.z = -a; return a; }; flap(0);
  const open = k => { const q = Math.min(1, Math.max(0, +k || 0)); wings.R.rotation.z = 0.55 * q; wings.L.rotation.z = -0.55 * q; }; return { root, grip: [0, -0.016, 0], flap, open }; }
// passport_open: the book open flat, a photo card on the right page; {text} = a line stamped on a page
export function passport_open(o = {}) { const root = group(), K = kit({ line: 0.6 });
  K.box(0.19, 0.005, 0.128, '#792935', 0, 0.002, 0, { sh: '#571e28' }).box(0.01, 0.006, 0.128, '#571e28', 0, 0.003, 0, { line: 0.4 }); K.build(root);
  const mkPage = s => { const g = group(), P = kit({ line: 0.6 }); P.box(0.09, 0.003, 0.12, '#f0e8d8', s * 0.046, 0.005, 0, { sh: '#cfc3a8' }); P.build(g); g.rotation.z = s * 0.075; root.add(g); return g; };
  const L = mkPage(-1), Rr = mkPage(1);
  { const P = kit({ line: 0.5 }); for (let i = 0; i < 4; i++) P.box(0.062, 0.0012, 0.002, '#9a917e', -0.046, 0.0075, -0.03 + i * 0.016, { line: 0 });
    P.box(0.034, 0.001, 0.002, '#5a6ea8', -0.05, 0.008, 0.032, { line: 0 }).box(0.034, 0.001, 0.002, '#5a6ea8', -0.05, 0.008, 0.038, { line: 0 }).box(0.002, 0.001, 0.012, '#5a6ea8', -0.067, 0.008, 0.035, { line: 0 }).box(0.002, 0.001, 0.012, '#5a6ea8', -0.033, 0.008, 0.035, { line: 0 });
    P.box(0.05, 0.0012, 0.003, '#b8a888', -0.046, 0.0075, 0.048, { rz: 0.2, line: 0 }); P.build(L); }
  { const P = kit({ line: 0.5 }); P.box(0.036, 0.0015, 0.046, '#f7f2e4', 0.045, 0.0075, -0.022, { line: 0.5 }).box(0.031, 0.001, 0.041, '#9db8c8', 0.045, 0.0085, -0.022, { line: 0 });
    P.ball(0.0085, 0.0016, 0.0105, '#e8b48c', 0.045, 0.0095, -0.026, { s: 7, s2: 5 }).ball(0.009, 0.0016, 0.006, '#4a3526', 0.045, 0.0098, -0.031, { s: 7, s2: 5 }).box(0.022, 0.0016, 0.01, '#5e7a9e', 0.045, 0.0092, -0.011, { line: 0 });
    for (let i = 0; i < 3; i++) P.box(0.055, 0.001, 0.002, '#9a917e', 0.045, 0.0075, 0.012 + i * 0.014, { line: 0 }); P.build(Rr); }
  if (o.text) { const p = wordPlane(0.075, 0.022, o.text, '#f0e8d8', '#5a4632'); p.rotation.x = -Math.PI / 2; p.position.set(0.045, 0.0085, 0.038); Rr.add(p); }
  return { root, grip: [0, 0.006, 0.02] }; }
// photostrip: four equal prints on one paper strip, the top corner curled
export function photostrip(o = {}) { const root = group(), K = kit({ line: 0.6 }); K.box(0.074, 0.29, 0.0025, '#f4efe2', 0, 0, 0, { sh: '#c9bfa4' });
  const bgs = ['#7fa8c9', '#e0b978', '#8fae7a', '#c98a94']; for (let i = 0; i < 4; i++) { const y = 0.107 - i * 0.0715; K.box(0.056, 0.06, 0.0012, bgs[i], 0, y, 0.0018, { sh: dark(bgs[i], 0.8), line: 0.4 });
    if (i % 2 === 0) { K.ball(0.011, 0.013, 0.002, '#eec39a', 0, y + 0.004, 0.003, { s: 7, s2: 5 }).ball(0.0115, 0.006, 0.002, i ? '#4a3526' : '#6e4a2f', 0, y + 0.013, 0.003, { s: 7, s2: 5 }).box(0.03, 0.016, 0.002, i ? '#8a4a5e' : '#546e8a', 0, y - 0.014, 0.003, { line: 0 }); }
    else { K.ball(0.009, 0.009, 0.002, '#f2d06b', -0.016, y + 0.016, 0.003, { s: 7, s2: 5 }).box(0.05, 0.018, 0.002, dark(bgs[i], 0.75), 0, y - 0.018, 0.003, { line: 0 }).box(0.012, 0.02, 0.002, '#8a5a44', 0.008, y + 0.002, 0.003, { line: 0 }); } }
  K.build(root); const curl = new THREE.Mesh(new THREE.PlaneGeometry(0.024, 0.03), mat('#d9d0ba', { fig: 1, rim: 0, side: THREE.DoubleSide })); curl.position.set(0.028, 0.132, 0.004); curl.rotation.set(-0.9, 0.2, 0.3); root.add(curl);
  const tag = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.014, 0.001), mat('#e8c85e', { fig: 1, rim: 0 })); tag.position.set(-0.02, -0.125, 0.002); tag.rotation.z = 0.4; root.add(tag);
  if (o.text) { const p = wordPlane(0.06, 0.018, o.text, '#f4efe2', '#6e5a44'); p.position.set(0, -0.125, 0.002); root.add(p); }
  return { root, grip: [0.032, -0.138, 0] }; }
// stamp: a hand stamp with a wooden knob handle and a red ink pad foot
export function stamp(o = {}) { const K = kit(); K.box(0.062, 0.007, 0.04, '#8a2f3a', 0, 0.0035, 0, { sh: '#5e1f28' }).box(0.07, 0.024, 0.046, '#9a6b48', 0, 0.019, 0, { sh: '#715034' }).cyl(0.011, 0.013, 0.03, '#4a4d52', 0, 0.046, 0, { s: 10 });
  K.lathe([[0.001, 0], [0.021, 0.001], [0.025, 0.012], [0.013, 0.028], [0.012, 0.05], [0.02, 0.062], [0.024, 0.075], [0.013, 0.09], [0.001, 0.094]], '#b5824e', 0, 0.06, 0, { s: 12, sh: '#85603a' });
  K.box(0.012, 0.01, 0.003, '#d8c8a8', 0.032, 0.014, 0.02, { rz: 0.3, line: 0 }); K.ball(0.016, 0.0015, 0.012, '#6e3350', 0.05, 0.001, 0.01, S); const r = out(K, [0, 0.1, 0]);
  if (o.text) { const p = wordPlane(0.05, 0.014, o.text, '#9a6b48', '#f2e4c8'); p.position.set(0, 0.02, 0.024); r.root.add(p); } return r; }
// notebook_cover: a small book whose cover carries a child's drawing; {text} = little words under the drawing
export function notebook_cover(o = {}) { const root = group(), K = kit({ line: 0.6 });
  K.box(0.15, 0.2, 0.004, '#3e7a8a', 0, 0, -0.011, { sh: '#2c5a66' }).box(0.142, 0.192, 0.018, '#f1ead8', 0.002, 0, -0.001, { line: 0.4, sh: '#c9bfa4' }).box(0.15, 0.2, 0.004, '#4d8a99', 0, 0, 0.011, { sh: dark('#4d8a99') }).box(0.012, 0.2, 0.026, '#2c5a66', -0.072, 0, 0, { line: 0.5 }).box(0.004, 0.19, 0.003, '#24303a', 0.062, 0, 0.014, { line: 0 });
  K.build(root);
  const tex = drawTex(384, 512, (g, W, H) => { g.fillStyle = '#f7f2e2'; g.fillRect(0, 0, W, H); g.lineCap = 'round';
    const cray = (c, w) => { g.strokeStyle = c; g.lineWidth = w; };
    cray('#e8a13a', 9); g.beginPath(); g.arc(W * 0.24, H * 0.2, 34, 0, 7); g.stroke(); for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2; g.beginPath(); g.moveTo(W * 0.24 + Math.cos(a) * 44, H * 0.2 + Math.sin(a) * 44); g.lineTo(W * 0.24 + Math.cos(a) * 62, H * 0.2 + Math.sin(a) * 62); g.stroke(); }
    cray('#5e8a4e', 8); g.beginPath(); for (let x = 16; x < W - 10; x += 26) { g.lineTo(x, H * 0.9); g.lineTo(x + 13, H * 0.84); } g.stroke();
    cray('#7a4a8a', 9); g.strokeRect(W * 0.52, H * 0.52, 96, 86); cray('#c0392b', 9); g.beginPath(); g.moveTo(W * 0.52 - 12, H * 0.52); g.lineTo(W * 0.52 + 48, H * 0.4); g.lineTo(W * 0.52 + 108, H * 0.52); g.stroke(); cray('#2e6ea8', 8); g.strokeRect(W * 0.52 + 34, H * 0.52 + 40, 30, 46);
    cray('#5e8a4e', 7); g.beginPath(); g.moveTo(W * 0.22, H * 0.82); g.lineTo(W * 0.22, H * 0.68); g.stroke(); cray('#e06a9e', 8); for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2 - 1.2; g.beginPath(); g.arc(W * 0.22 + Math.cos(a) * 16, H * 0.64 + Math.sin(a) * 16, 11, 0, 7); g.stroke(); }
    cray('#8ab0c9', 7); g.beginPath(); g.arc(W * 0.74, H * 0.2, 22, 3.4, 6); g.arc(W * 0.82, H * 0.22, 18, 1.2, 4.6); g.stroke();
    if (o.text) { g.fillStyle = '#b8402f'; g.font = '900 44px "Arial Black", Impact, sans-serif'; g.textAlign = 'center'; const m = Math.max(g.measureText(o.text).width, 1); g.save(); g.translate(W / 2, H * 0.95); g.scale(Math.min(W * 0.86 / m, 1), 1); g.fillText(o.text, 0, 0); g.restore(); } });
  const p = new THREE.Mesh(new THREE.PlaneGeometry(0.132, 0.182), mat('#ffffff', { map: tex, fig: 1, rim: 0 })); p.position.set(0.002, 0, 0.0135); p.castShadow = true; root.add(p);
  const ear = new THREE.Mesh(new THREE.BoxGeometry(0.028, 0.028, 0.0015), mat('#2c5a66', { fig: 1, rim: 0 })); ear.position.set(0.062, -0.088, 0.014); ear.rotation.z = Math.PI / 4; root.add(ear);
  return { root, grip: [-0.062, -0.085, 0] }; }
// keys: three keys and a scratched tag on one ring
export function keys(o = {}) { const root = group(), K = kit({ line: 0.6 });
  K.add(new THREE.TorusGeometry(0.027, 0.0038, 5, 12), '#b8bcc0', 0, 0.055, 0);
  const keyMakers = [[-0.62, '#c9a24a', 0.05], [0.08, '#c9ccd0', 0.058], [0.66, '#7a7e85', 0.046]];
  for (const [ang, col, len] of keyMakers) { const g = group(Math.sin(ang) * 0.024, 0.055 - Math.cos(ang) * 0.012, 0, 0); g.rotation.z = -ang; const P = kit({ line: 0.6 });
    P.add(new THREE.TorusGeometry(0.011, 0.0032, 4, 10), col, 0, -0.016, 0).box(0.0075, len, 0.0028, col, 0, -0.028 - len / 2, 0).box(0.013, 0.005, 0.003, col, 0, -0.038, 0, { line: 0.4 }).box(0.008, 0.009, 0.0028, col, 0.006, -0.026 - len, 0, { line: 0.4 }).box(0.006, 0.007, 0.0028, col, 0.005, -0.034 - len, 0, { line: 0.4 }); P.build(g); root.add(g); }
  K.box(0.032, 0.048, 0.003, '#b8402f', -0.042, 0.012, 0.004, { rz: 0.35, sh: '#8a2c22' }).cyl(0.004, 0.004, 0.005, '#3a3d42', -0.05, 0.03, 0.004, { rx: Math.PI / 2, s: 8, line: 0 });
  K.box(0.014, 0.002, 0.001, '#e8b8b0', -0.04, 0.008, 0.006, { rz: 0.35, line: 0 }); K.build(root); return { root, grip: [0, 0.082, 0] }; }
// wristphone_case: a phone in a clear pocket on a wrist strap
export function wristphone_case(o = {}) { const root = group(), K = kit();
  K.box(0.072, 0.142, 0.009, '#26282e', 0, 0, 0).box(0.063, 0.126, 0.002, '#9fc3d8', 0, 0, 0.005, { line: 0.4, sh: '#6e93a8' }).box(0.063, 0.02, 0.002, '#2e4a66', 0, 0.055, 0.006, { line: 0 }).cyl(0.005, 0.005, 0.002, '#e8eef2', 0, -0.058, 0.006, { rx: Math.PI / 2, s: 8, line: 0 });
  K.box(0.003, 0.026, 0.001, '#ffffff', 0.018, -0.03, 0.0065, { rz: 0.5, line: 0 }); K.box(0.002, 0.016, 0.001, '#ffffff', 0.024, -0.038, 0.0065, { rz: 0.5, line: 0 });
  K.box(0.084, 0.006, 0.014, '#bcd4e2', 0, 0.076, 0.002, { line: 0.4 }).box(0.084, 0.006, 0.014, '#bcd4e2', 0, -0.076, 0.002, { line: 0.4 }).box(0.006, 0.156, 0.014, '#bcd4e2', -0.042, 0, 0.002, { line: 0.4 }).box(0.006, 0.156, 0.014, '#bcd4e2', 0.042, 0, 0.002, { line: 0.4 }).box(0.02, 0.01, 0.004, '#3a3d42', 0.01, 0.082, 0.002);
  K.build(root);
  const clear = new THREE.MeshBasicMaterial({ color: '#bcd8e8', transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide });
  const front = new THREE.Mesh(new THREE.PlaneGeometry(0.08, 0.15), clear); front.position.set(0, 0, 0.0095); front.renderOrder = 3; root.add(front);
  const band = pts => { for (let i = 0; i < pts.length - 1; i++) { const a = new THREE.Vector3(...pts[i]), b = new THREE.Vector3(...pts[i + 1]), d = b.clone().sub(a), len = d.length(); const m = new THREE.Mesh(new THREE.BoxGeometry(0.046, len + 0.006, 0.004), mat('#33405c', { fig: 1, rim: 0 })); m.position.copy(a).add(b).multiplyScalar(0.5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); m.castShadow = true; root.add(m); } };
  band([[0, 0.07, -0.004], [0, 0.075, -0.07], [0, 0.03, -0.115], [0, -0.03, -0.115], [0, -0.07, -0.07], [0, -0.07, -0.004]]);
  const buckle = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.018, 0.007), mat('#c9a24a', { fig: 1, rim: 0 })); buckle.position.set(0, 0.048, -0.1); buckle.rotation.x = 0.5; buckle.castShadow = true; root.add(buckle);
  return { root, grip: [0.045, 0, 0.002] }; }
// briefcase: a worn case for wearing across the chest, its lid hinged at the back (open(k) lifts it); strap(points) lays the wide red strap through the given points
export function briefcase(o = {}) { const root = group(), K = kit(), col = o.col || '#6e4f36';
  K.box(0.44, 0.195, 0.11, col, 0, -0.0675, 0, { sh: dark(col, 0.78) }).box(0.405, 0.19, 0.012, dark(col, 0.9), 0, -0.07, 0.057);
  for (const x of [-0.13, 0.13]) K.box(0.032, 0.19, 0.014, '#3f2d20', x, -0.07, 0.06);
  K.box(0.38, 0.015, 0.08, '#2e2118', 0, 0.038, 0, { line: 0.4 }).box(0.3, 0.018, 0.06, '#efe6d2', 0, 0.045, 0, { line: 0.4 });
  for (const x of [-0.2, 0.2]) K.box(0.03, 0.03, 0.115, '#3f2d20', x, -0.15, 0, { line: 0.5 });
  K.cyl(0.02, 0.02, 0.003, '#d9a441', -0.15, -0.06, 0.065, { rx: Math.PI / 2, s: 12, line: 0.4 }).box(0.09, 0.008, 0.003, '#c8a878', -0.1, -0.155, 0.057, { line: 0 });
  K.build(root);
  const lidG = group(0, 0.03, -0.055); root.add(lidG); const L = kit();
  L.box(0.44, 0.135, 0.11, col, 0, 0.0675, 0.055, { sh: dark(col, 0.78) }).box(0.405, 0.12, 0.012, dark(col, 0.9), 0, 0.07, 0.112);
  for (const x of [-0.13, 0.13]) { L.box(0.032, 0.13, 0.014, '#3f2d20', x, 0.0675, 0.115).box(0.026, 0.032, 0.008, '#c9a24a', x, 0.07, 0.12, { line: 0.5 }); }
  L.rod([-0.07, 0.135, 0.055], [-0.07, 0.185, 0.055], 0.009, '#3f2d20').rod([0.07, 0.135, 0.055], [0.07, 0.185, 0.055], 0.009, '#3f2d20').box(0.18, 0.024, 0.03, '#241812', 0, 0.192, 0.055);
  L.box(0.045, 0.03, 0.003, '#b8402f', 0.12, 0.02, 0.12, { rz: 0.25, line: 0.4 });
  for (const x of [-0.2, 0.2]) L.box(0.03, 0.03, 0.115, '#3f2d20', x, 0.12, 0.055, { line: 0.5 });
  L.build(lidG);
  const open = k => { lidG.rotation.x = -1.7 * Math.min(1, Math.max(0, +k || 0)); }; open(o.open || 0);
  const sg = group(); root.add(sg);
  const strap = ptsIn => { for (let i = sg.children.length - 1; i >= 0; i--) { const c = sg.children[i]; sg.remove(c); }; const pts = (ptsIn || [[-0.34, 0.28, -0.06], [-0.19, 0.15, 0.068], [0.2, -0.17, 0.068], [0.32, -0.28, -0.06]]).map(p => new THREE.Vector3(+p[0] || 0, +p[1] || 0, +p[2] || 0));
    for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1], d = b.clone().sub(a), len = d.length(); if (len < 1e-6) continue; const m = new THREE.Mesh(new THREE.BoxGeometry(len + 0.01, 0.055, 0.006), mat('#c03a30', { fig: 1, rim: 0 })); m.position.copy(a).add(b).multiplyScalar(0.5); m.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), d.normalize()); m.castShadow = true; sg.add(m);
      if (i === 0) { const bk = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.068, 0.01), mat('#c9a24a', { fig: 1, rim: 0 })); bk.position.copy(a).lerp(b, 0.45); bk.quaternion.copy(m.quaternion); sg.add(bk); } } };
  strap(o.strap); return { root, grip: [0, 0.22, 0], strap, open }; }
// glasses: two rimmed lenses, bridge, and temple arms folded back, one arm taped
export function glasses(o = {}) { const root = group(), K = kit({ line: 0.6 }), col = o.col || '#2b2f3a';
  for (const s of [-1, 1]) { const rim = new THREE.TorusGeometry(0.026, 0.0034, 5, 12); rim.scale(1.18, 0.96, 1); K.add(rim, col, s * 0.033, 0, 0);
    K.box(0.008, 0.006, 0.006, '#c9a24a', s * 0.064, 0.006, 0, { line: 0.4 }).rod([s * 0.064, 0.006, -0.002], [s * 0.068, 0.004, -0.09], 0.0026, col, { s: 6 }).rod([s * 0.068, 0.004, -0.09], [s * 0.062, -0.014, -0.132], 0.0026, col, { s: 6 });
    K.ball(0.005, 0.003, 0.004, '#c9ccd0', s * 0.009, -0.008, -0.004, { s: 7, s2: 5 }); }
  K.add(new THREE.TorusGeometry(0.014, 0.0028, 4, 8, Math.PI), col, 0, 0.006, 0); K.rod([-0.014, 0.004, 0], [0.014, 0.004, 0], 0.0022, col, { s: 6 });
  K.box(0.014, 0.007, 0.007, '#d8c8a8', 0.066, 0.004, -0.055, { rx: 0.08, line: 0.4 }); K.build(root);
  const clear = new THREE.MeshBasicMaterial({ color: '#cfe2ec', transparent: true, opacity: 0.2, depthWrite: false, side: THREE.DoubleSide });
  for (const s of [-1, 1]) { const lens = new THREE.Mesh(new THREE.CircleGeometry(0.0245, 14), clear); lens.position.set(s * 0.033, 0, 0.001); lens.scale.set(1.18, 0.96, 1); lens.renderOrder = 2; root.add(lens); }
  return { root, grip: [0, 0.012, 0] }; }
// the list: name -> maker, for check.mjs and for whoever picks a thing by name
export const ALL = { pad, pencil, note, booklet, plate, fork, spoon, bowl, cup, umbrella, umbrella_open, phone, coat, sock, broom, strainer, microphone, paperBag, paperStack, magnet, jamJar, guitar, tuba, envelope, lanyard, toyplane, passport_open, photostrip, stamp, notebook_cover, keys, wristphone_case, briefcase, glasses };
// the things of props.js, by the same names: a paper's row asks for them as for any other
export { chair, officechair, cake, passport, plane, boardingpass, doorway } from './props.js';
export const bus = o => cityBus(o), ticket = o => boardingpass(o);
import { cityBus, chair as chair_, officechair, cake, passport, plane, boardingpass, doorway } from './props.js';
Object.assign(ALL, { bus, chair: chair_, officechair, cake, passport, plane, boardingpass, ticket, doorway });
// the large things of things_big.js, by the same names: a paper's row asks for them as for any other
export { canoe, foldingchair, photocamera, stopsign, sheetline, kettle, fridge, ticketdesk, moving_box, washing_basket, trolley_caserow } from './things_big.js';
import { canoe, foldingchair, photocamera, stopsign, sheetline, kettle, fridge, ticketdesk, moving_box, washing_basket, trolley_caserow } from './things_big.js';
Object.assign(ALL, { canoe, foldingchair, photocamera, stopsign, sheetline, kettle, fridge, ticketdesk, moving_box, washing_basket, trolley_caserow });
// the street things of things_street.js, by the same names: a paper's row asks for them as for any other (its suitcase and ladder stand here now)
export { car, van, motorbike, bicycle, piano, televisions, television, pram, ladder, suitcase, CAR_COLS } from './things_street.js';
import { car, van, motorbike, bicycle, piano, televisions, television, pram, ladder, suitcase } from './things_street.js';
Object.assign(ALL, { car, van, motorbike, bicycle, piano, televisions, television, pram, ladder, suitcase });
// fire and smoke of things_fire.js, by the same names: a paper's row asks for them as for any other; update(t) is theirs (paper.js lays the paper's clock on them)
export { fire, smoke } from './things_fire.js';
import { fire, smoke } from './things_fire.js';
Object.assign(ALL, { fire, smoke });
// the mayor's chair of things_mayor.js, by the same name: a paper's row asks for it as for any other; sink(k) lowers it, seat() is the sitting point
export { mayorchair } from './things_mayor.js';
import { mayorchair } from './things_mayor.js';
Object.assign(ALL, { mayorchair });
// the film things of things_film1.js, by the same names: a paper's row asks for them as for any other
export { sailboat, captaincap, alarmclock, notepad, clippers, fishplate } from './things_film1.js';
import { sailboat, captaincap, alarmclock, notepad, clippers, fishplate } from './things_film1.js';
Object.assign(ALL, { sailboat, captaincap, alarmclock, notepad, clippers, fishplate });
