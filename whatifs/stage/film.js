// FILM: the page. Sets up the renderer, hands it to a scene, sends the frames to run.mjs. scene=NAME loads ./NAME.js, whose film(R, W, H, grab, q, log) draws; without it the figure's own sheet is drawn.
import * as THREE from 'three';
import { U } from './ink.js';
const q = Object.fromEntries(new URLSearchParams(location.search)), W = +q.w || 1920, H = +q.h || 1080, post = (p, b) => fetch(p + (p.includes('?') ? '&' : '?') + `b=${q.b || 0}&g=${q.g || 0}`, { method: 'POST', body: b });      // b, g = which browser of draw.mjs, its how-manieth start
addEventListener('error', e => post('/err', e.message + ' ' + (e.error?.stack || ''))); addEventListener('unhandledrejection', e => post('/err', String(e.reason?.stack || e.reason)));
const cv = document.createElement('canvas'); document.body.append(cv); cv.addEventListener('webglcontextlost', () => post(q.b ? '/lost' : '/err', 'CONTEXT LOST: the drawing engine died, every later frame would be black'));
const R = new THREE.WebGLRenderer({ canvas: cv, antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); R.setPixelRatio(1); R.setSize(W, H, false); R.outputColorSpace = THREE.LinearSRGBColorSpace; R.toneMapping = THREE.NoToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.debug.onShaderError = (gl, p, v, f) => post('/err', 'SHADER ' + gl.getShaderInfoLog(v) + ' | ' + gl.getShaderInfoLog(f)); U.uRes.value.set(W, H);
const smearCv = document.createElement('canvas'); smearCv.width = W; smearCv.height = H;
const grab = async (name, ql = 0.95, b = null) => { const px = globalThis.__whipPx || 0; globalThis.__whipPx = 0;
  if (!b && px > 1) { const g = smearCv.getContext('2d'), taps = Math.max(11, Math.min(81, Math.ceil(px / 3))); g.clearRect(0, 0, W, H); g.globalAlpha = 1 / taps; for (let k = 0; k < taps; k++) g.drawImage(cv, -px / 2 + px * k / (taps - 1), 0); b = await new Promise(r => smearCv.toBlob(r, name.endsWith('png') ? 'image/png' : 'image/jpeg', ql)); }      // the whip's sideways smear: a one-direction blur in the last pass, as long as the camera moves in one frame
  b ??= await new Promise(r => cv.toBlob(r, name.endsWith('png') ? 'image/png' : 'image/jpeg', ql)); await post('/frame?n=' + name, b); return b; };      // b = a picture that was taken before, sent again as it is
const g = R.getContext(), dbg = g.getExtension('WEBGL_debug_renderer_info'); await post('/log', 'GPU ' + (dbg ? g.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : '?'));
if (q.scene) await (await import(`./${q.scene.replace(/[^a-z0-9_]/g, '')}.js`)).film(R, W, H, grab, q, m => post('/log', m), n => post('/note', JSON.stringify(n)));
else await (await import('./sheet.js')).turnSheet(R, W, H, grab);
await post('/done', '1');
