// MEASURE: mouth width and height as a share of the face, read on the drawn picture. The mouth is drawn magenta, its pixels are boxed; the face is projected:
// W = the skull from cheek to cheek (no ears, no hair), H = hairline to chin. mode=measure who=nina t=1.2,11.1   |   faces mode: measure=1
import { V } from './shapes.js';
export function faceSize(fig, cam, w, h) { // pixels
  fig.root.updateMatrixWorld(true); const main = fig.skull.obj.main, p = main.geometry.getAttribute('position'), v = V(); let a = 1e9, b = -1e9;
  for (let i = 0; i < p.count; i++) { const y = p.getY(i); if (y < 0.07 || y > 0.30) continue; v.fromBufferAttribute(p, i).applyMatrix4(main.matrixWorld).project(cam); a = Math.min(a, v.x); b = Math.max(b, v.x); }
  const at = (y, z) => { v.set(0, y, z).applyMatrix4(main.matrixWorld).project(cam); return [v.x * w / 2, v.y * h / 2]; }, t = at(fig.F.hairline, 0.133), c = at(fig.F.chinY, 0.125);
  return { W: (b - a) * w / 2, H: Math.hypot(t[0] - c[0], t[1] - c[1]) }; }
export function mouthBox(canvas, x, y, w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(canvas, x, y, w, h, 0, 0, w, h); const d = g.getImageData(0, 0, w, h).data; let x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const k = (j * w + i) * 4; if (d[k] > 70 && d[k + 2] > 70 && d[k + 1] < d[k] * 0.35 && d[k + 2] > d[k] * 0.7) { x0 = Math.min(x0, i); x1 = Math.max(x1, i); y0 = Math.min(y0, j); y1 = Math.max(y1, j); } }
  return x1 < 0 ? null : { w: x1 - x0 + 1, h: y1 - y0 + 1 }; }
export const share = (m, f) => m ? `${(100 * m.w / f.W).toFixed(0)}x${(100 * m.h / f.H).toFixed(0)}` : 'hidden';
