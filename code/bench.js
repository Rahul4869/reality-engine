// BENCH: how long one frame takes on a machine with no graphics chip. A stand-in shot (room of ~70 boxes, figures that move every frame, a moving camera), or the proof's own scene.
import * as THREE from 'three'; import { U, mat } from './ink.js'; import { Figure } from './figure.js'; import { FACES } from './face.js'; import { box, ball } from './shapes.js'; import { walk, noise } from './motion.js';
const q = Object.fromEntries(new URLSearchParams(location.search)), W = +q.w || 1920, H = +q.h || 1080, post = (p, b) => fetch(p, { method: 'POST', body: b });
addEventListener('error', e => post('/err', e.message + ' ' + (e.error?.stack || ''))); addEventListener('unhandledrejection', e => post('/err', String(e.reason?.stack || e.reason)));
const cv = document.createElement('canvas'); document.body.append(cv);
const R = new THREE.WebGLRenderer({ canvas: cv, antialias: q.aa !== '0', preserveDrawingBuffer: true }); R.setPixelRatio(1); R.setSize(W, H, false); R.outputColorSpace = THREE.LinearSRGBColorSpace; R.toneMapping = THREE.NoToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap;
const g = R.getContext(), dbg = g.getExtension('WEBGL_debug_renderer_info'); await post('/log', 'GPU ' + (dbg ? g.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : '?'));
const grab = async n => { const b = await new Promise(r => cv.toBlob(r, 'image/jpeg', 0.92)); await post('/frame?n=' + n, b); };
const sc = new THREE.Scene(); sc.background = new THREE.Color('#5fb3bd'); U.uRes.value.set(W, H);
const k = new THREE.DirectionalLight('#fff', 1), sm = +q.shadow || 2048; k.position.set(-2, 4, 3); k.castShadow = true; k.shadow.mapSize.set(sm, sm); Object.assign(k.shadow.camera, { left: -4, right: 4, top: 4, bottom: -3, near: 0.1, far: 12 }); k.shadow.radius = 1; k.shadow.bias = -0.0008; k.shadow.normalBias = 0.012; sc.add(k, k.target); U.uKeyDir.value.copy(k.position).normalize();
const add = o => sc.add(o); add(box(8, 0.1, 6, '#c9824a', 0, -0.05, 2)); add(box(8, 3, 0.1, '#2f8f9d', 0, 1.5, -0.05)); add(box(0.1, 3, 6, '#2a7f8c', -4, 1.5, 2));
for (let i = 0; i < 60; i++) { const a = i % 12, r = Math.floor(i / 12); add(i % 3 ? box(0.3, 0.3 + 0.1 * (i % 4), 0.3, ['#e0563b', '#f2c14e', '#4f7cac', '#9bc53d'][i % 4], -3.4 + a * 0.6, 0.2 + r * 0.55, 0.25) : ball(0.16, 0.16, 0.16, '#f2c14e', -3.4 + a * 0.6, 0.2 + r * 0.55, 0.25)); }
const figs = Array.from({ length: +q.figs || 2 }, (_, i) => { const f = new Figure(); sc.add(f.root); return f; }), cam = new THREE.PerspectiveCamera(30, W / H, 0.1, 50), every = +q.every || 1;
const pose = (t, i) => { const w = walk(t, { from: { x: -1.6 + i * 1.3, z: 1.4 + i * 0.5 }, to: { x: 1.2 + i * 0.8, z: 1.8 + i * 0.4 }, style: i ? 'strut' : 'sneak' }), s = w.swing; return { x: w.x, z: w.z, dy: w.dy, fL: w.L, fR: w.R, yaw: w.yaw, hipYaw: w.hipYaw, tw: w.tw, lean: w.lean, roll: w.roll, aL: { sw: 0.3 - s * 0.5, out: 0.16, el: 0.9 }, aR: { sw: 0.3 + s * 0.5, out: 0.16, el: 0.9 }, hr: 0.05 * noise(t, i), side: 0, breath: Math.sin(t * 2), face: FACES[i ? 'smug' : 'sly'] }; };
const from = +q.from || 0, to = +q.to || 30, sum = { fig: 0, draw: 0, send: 0 }; let first = 0; const px = new Uint8Array(4);
for (let n = from; n < to; n++) { const t = n / 30, a = performance.now();
  if ((n - from) % every === 0) figs.forEach((f, i) => f.apply(pose(t, i)));
  const b = performance.now(); cam.position.set(-1 + t * 0.25, 1.5, 6.2 - t * 0.1); cam.lookAt(0, 0.95, 1.4); cam.updateProjectionMatrix(); R.render(sc, cam); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px);      // wait until it is really drawn
  const c = performance.now(); await grab(String(n).padStart(5, '0') + '.jpg'); const d = performance.now();
  if (n === from) first = d - a; else { sum.fig += b - a; sum.draw += c - b; sum.send += d - c; } }
const m = Math.max(1, to - from - 1); await post('/log', JSON.stringify({ frames: to - from, first_ms: Math.round(first), figure_ms: +(sum.fig / m).toFixed(1), draw_ms: +(sum.draw / m).toFixed(1), jpeg_ms: +(sum.send / m).toFixed(1), calls: R.info.render.calls, triangles: R.info.render.triangles })); await post('/done', '1');
