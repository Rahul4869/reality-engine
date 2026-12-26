// FILM: the page. Sets up the renderer, runs the asked mode, sends frames back.
import * as THREE from 'three';
import { U } from './ink.js';
const q = Object.fromEntries(new URLSearchParams(location.search)), W = +q.w || 1920, H = +q.h || 1080, post = (p, b) => fetch(p, { method: 'POST', body: b });
addEventListener('error', e => post('/err', e.message + ' ' + (e.error?.stack || ''))); addEventListener('unhandledrejection', e => post('/err', String(e.reason?.stack || e.reason)));
const cv = document.createElement('canvas'); document.body.append(cv);
const R = new THREE.WebGLRenderer({ canvas: cv, antialias: q.aa !== '0', preserveDrawingBuffer: true, powerPreference: 'high-performance' }); R.setPixelRatio(1); R.setSize(W, H, false); R.outputColorSpace = THREE.LinearSRGBColorSpace; R.toneMapping = THREE.NoToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.debug.onShaderError = (gl, p, v, f) => post('/err', 'SHADER ' + gl.getShaderInfoLog(v) + ' | ' + gl.getShaderInfoLog(f)); U.uRes.value.set(W, H);
const grab = async (name, ql = 0.95) => { const b = await new Promise(r => cv.toBlob(r, name.endsWith('png') ? 'image/png' : 'image/jpeg', ql)); await post('/frame?n=' + name, b); }, log = m => post('/log', m);
const g = R.getContext(), dbg = g.getExtension('WEBGL_debug_renderer_info'); await log('GPU ' + (dbg ? g.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : '?'));
if (q.mode === 'sheet') await (await import('./sheet.js')).personSheet(R, W, H, grab, q, log);
else if (q.mode === 'faces') await (await import('./faces.js')).faceSheet(R, W, H, grab, q, log);
else if (q.mode === 'deeds') await (await import('./faces.js')).deedSheet(R, W, H, grab, q, log);
else if (q.mode === 'line') await (await import('./sheet.js')).lineUp(R, W, H, grab, q, log);
else if (q.mode === 'check') await (await import('./check.js')).check(log, q);
else if (q.mode === 'jumps') await (await import('./check.js')).jumps(log, q);
else if (q.mode === 'twice') { /* THE SAME SECOND DRAWN TWICE: once after every picture before it, once on a fresh stage; the pixels must match */
  const { scene } = await import('./' + (q.scene || 'scene_test') + '.js'), { stage } = await import('./player.js'), pix = () => { const b = new Uint8Array(W * H * 4); g.readPixels(0, 0, W, H, g.RGBA, g.UNSIGNED_BYTE, b); return b; }; let total = 0;
  for (const t of (q.t || '0.6,1.4,2.2').split(',').map(Number)) { const A = stage({ R, W, H, q, scene }), at = Math.round(t * 25); for (let i = 0; i <= at; i++) A.draw(i / 25); const a = pix(); const B = stage({ R, W, H, q, scene }); B.draw(at / 25); const b = pix(); let d = 0; for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) d++; total += d; await log(`twice n=${q.n} v=${q.v} t=${(at / 25).toFixed(2)}: ${d} bytes differ`); }
  await log(total ? 'TWICE FAILED' : 'TWICE OK'); }
else if (q.mode === 'strip') await (await import('./strip.js')).strips(R, W, H, grab, q, log);
else await (await import('./player.js')).play({ R, W, H, grab, q, log, scene: (await import('./' + (q.scene || 'scene_test') + '.js')).scene });
await post('/done', '1');
