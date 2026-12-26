// FILM: the page. Sets up the renderer, plays shots, sends frames.
import * as THREE from 'three';
import { U } from './ink.js';
import { Figure } from './figure.js';
import { V } from './shapes.js';
import { FACES } from './face.js';
import { turnSheet } from './sheet.js';
const q = Object.fromEntries(new URLSearchParams(location.search)), W = +q.w || 1920, H = +q.h || 1080, post = (p, b) => fetch(p + (p.includes('?') ? '&' : '?') + 'b=' + q.b + '&g=' + q.g, { method: 'POST', body: b });
addEventListener('error', e => post('/err', e.message + ' ' + (e.error?.stack || ''))); addEventListener('unhandledrejection', e => post('/err', String(e.reason?.stack || e.reason)));
const cv = document.createElement('canvas'); document.body.append(cv);
const R = new THREE.WebGLRenderer({ canvas: cv, antialias: q.aa !== "0", preserveDrawingBuffer: true, powerPreference: 'high-performance' }); R.setPixelRatio(1); R.setSize(W, H, false); R.outputColorSpace = THREE.LinearSRGBColorSpace; R.toneMapping = THREE.NoToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.debug.onShaderError = (gl, p, v, f) => post('/err', 'SHADER ' + gl.getShaderInfoLog(v) + ' | ' + gl.getShaderInfoLog(f)); U.uRes.value.set(W, H);
const grab = async (name, ql = 0.95) => { const b = await new Promise(r => cv.toBlob(r, name.endsWith('png') ? 'image/png' : 'image/jpeg', ql)); await post('/frame?n=' + name, b); };
cv.addEventListener('webglcontextlost', () => post('/log', 'CONTEXT LOST')); const g = R.getContext(), dbg = g.getExtension('WEBGL_debug_renderer_info'); await post('/log', 'GPU ' + (dbg ? g.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : '?'));
if (q.mode === 'turn') await turnSheet(R, W, H, grab);
else { const { film } = await import('./scene_cake.js'); await film(R, W, H, grab, q, m => post('/log', m)); }
await post('/done', '1');
