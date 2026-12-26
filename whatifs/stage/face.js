// FACE: brows, lids, pupils, mouth, stubble drawn flat and laid on the front of the head. Units: metres on the head.
import { mix } from './motion.js';
export const BOX = [-0.17, -0.02, 0.34, 0.38], SCALE = 2900;
// lid 0 open..1 shut, lo lower lid, wide = eye size, px/py pupil, pr pupil size, bh brow height, ba brow slope (+ = cross),
// mouth: w width, c corners up, s smirk (+ = his left corner), o open, t teeth, my mouth shift, ch cheek line
const e = (o = {}) => ({ lidL: 0.42, lidR: 0.42, lo: 0.06, wide: 1, px: 0, py: 0, pr: 1, bhL: 0, bhR: 0, baL: 0.05, baR: 0.05, w: 0.036, c: 0, s: 0, o: 0, t: 0, my: 0, ch: 0, puff: 0, ...o });
export const FACES = {
  deadpan: e(), sly: e({ lidL: 0.5, lidR: 0.38, bhR: 0.012, bhL: -0.006, baL: 0.25, baR: -0.05, s: 0.55, c: 0.1, w: 0.04 }),
  wide: e({ lidL: -0.12, lidR: -0.12, lo: -0.1, wide: 1.1, pr: 0.72, bhL: 0.026, bhR: 0.03, baL: -0.15, baR: -0.15, w: 0.017, o: 0.32, my: -0.004 }),
  grin: e({ lidL: 0.4, lidR: 0.34, lo: 0.2, bhL: 0.004, bhR: 0.02, baL: 0.15, baR: -0.1, w: 0.062, c: 0.85, s: 0.25, o: 0.42, t: 1, ch: 1, my: 0.004 }),
  smug: e({ lidL: 0.62, lidR: 0.55, lo: 0.12, bhL: 0.016, bhR: 0.004, baL: -0.2, baR: -0.05, w: 0.046, c: 0.5, s: 0.5, ch: 0.6 }),
  shut: e({ lidL: 1, lidR: 1, lo: 0, bhL: 0.012, bhR: 0.012, w: 0.044, c: 0.55, s: 0.3, ch: 0.5 }),
  squint: e({ lidL: 0.72, lidR: 0.78, lo: 0.24, bhL: -0.012, bhR: -0.014, baL: 0.3, baR: 0.3, w: 0.034, c: -0.35 }),
  alarm: e({ lidL: 0.05, lidR: 0.05, lo: 0, pr: 0.8, bhL: 0.02, bhR: 0.008, baL: 0.1, baR: 0.35, w: 0.03, c: -0.3, o: 0.12 }),
  effort: e({ lidL: 0.1, lidR: 0.1, lo: 0.12, pr: 0.8, bhL: -0.012, bhR: -0.012, baL: 0.6, baR: 0.6, w: 0.05, c: -0.4, o: 0.62, t: 1 }),
  stunned: e({ lidL: 0.3, lidR: 0.3, lo: 0.05, pr: 0.8, bhL: 0.014, bhR: 0.016, baL: -0.22, baR: -0.22, w: 0.03, c: -0.18 }),
};
export const face = (a, b, k) => mix(FACES[a] || a, FACES[b ?? a] || b, k ?? 0);
export function drawFace(g, W, H, f, L) {
  g.setTransform(SCALE, 0, 0, -SCALE, -BOX[0] * SCALE, H + BOX[1] * SCALE); g.lineCap = g.lineJoin = 'round';
  const ink = L.ink, skin = L.skin;
  g.fillStyle = skin; g.fillRect(-1, -1, 2, 2);
  // stubble: a flat darker area and a few ticks
  g.fillStyle = L.stubble; g.globalAlpha = 0.55; g.beginPath(); g.moveTo(-0.135, 0.135); g.quadraticCurveTo(-0.09, 0.112, -0.052, 0.108); g.quadraticCurveTo(0, 0.126, 0.052, 0.108); g.quadraticCurveTo(0.09, 0.112, 0.135, 0.135); g.lineTo(0.15, -0.03); g.lineTo(-0.15, -0.03); g.closePath(); g.fill(); g.globalAlpha = 1;
  g.strokeStyle = L.tick; g.lineWidth = 0.0028; g.beginPath();
  for (const s of [-1, 1]) for (const [x, y] of [[0.088, 0.080], [0.074, 0.062], [0.088, 0.054], [0.060, 0.046], [0.074, 0.038], [0.046, 0.030], [0.058, 0.020]]) { g.moveTo(s * x, y); g.lineTo(s * (x - 0.007), y - 0.012); } g.stroke();
  // eyes
  for (const s of [-1, 1]) { const lid = s > 0 ? f.lidL : f.lidR, cx = s * 0.0655, cy = 0.212, rx = 0.046 * f.wide, ry = 0.0455 * f.wide;
    g.save(); g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, 7); g.closePath(); g.fillStyle = L.white; g.fill(); g.clip();
    g.fillStyle = ink; g.beginPath(); g.ellipse(cx + f.px * 0.028, cy - 0.004 + f.py * 0.026, 0.0145 * f.pr, 0.0165 * f.pr, 0, 0, 7); g.fill();
    g.fillStyle = L.white; g.beginPath(); g.arc(cx + f.px * 0.028 + 0.005 * f.pr, cy + f.py * 0.026 + 0.004, 0.0035 * f.pr, 0, 7); g.fill();
    const yl = cy + ry - lid * 2 * ry, tilt = -s * (s > 0 ? f.baL : f.baR) * 0.012, sag = 0.007 * (lid > 0.8 ? -1.6 * (lid - 0.6) : 1);
    g.fillStyle = L.lid; g.beginPath(); g.moveTo(cx - 0.07, cy + 0.08); g.lineTo(cx - 0.07, yl - tilt * s * -1); g.quadraticCurveTo(cx, yl + sag, cx + 0.07, yl + tilt * s * -1); g.lineTo(cx + 0.07, cy + 0.08); g.fill();
    g.strokeStyle = ink; g.lineWidth = 0.0068; g.beginPath(); g.moveTo(cx - 0.07, yl - tilt * s * -1); g.quadraticCurveTo(cx, yl + sag, cx + 0.07, yl + tilt * s * -1); g.stroke();
    if (f.lo > 0.02 || lid > 0.95) { const y2 = cy - ry + Math.max(f.lo, lid > 0.95 ? 0.3 : 0) * 2 * ry; g.fillStyle = L.lid; g.beginPath(); g.moveTo(cx - 0.07, cy - 0.08); g.lineTo(cx - 0.07, y2 - 0.012); g.quadraticCurveTo(cx, y2 + 0.01, cx + 0.07, y2 - 0.012); g.lineTo(cx + 0.07, cy - 0.08); g.fill(); g.lineWidth = 0.0032; g.beginPath(); g.moveTo(cx - 0.07, y2 - 0.012); g.quadraticCurveTo(cx, y2 + 0.01, cx + 0.07, y2 - 0.012); g.stroke(); }
    g.restore(); g.strokeStyle = ink; g.lineWidth = 0.0042; g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, 7); g.stroke();
    // brow
    const bh = s > 0 ? f.bhL : f.bhR, ba = s > 0 ? f.baL : f.baR, yi = 0.279 + bh - ba * 0.028, yo = 0.277 + bh + ba * 0.012, xi = s * 0.021, xo = s * 0.118, ym = 0.297 + bh * 1.15;
    g.fillStyle = L.brow; g.beginPath(); g.moveTo(xi, yi + 0.010); g.quadraticCurveTo(s * 0.07, ym + 0.008, xo, yo); g.quadraticCurveTo(s * 0.07, ym - 0.012, xi + s * 0.002, yi - 0.011); g.closePath(); g.fill();
  }
  if (f.nose > 0.02) { g.globalAlpha = Math.min(1, f.nose); g.strokeStyle = ink; g.lineWidth = 0.0052; g.beginPath(); g.moveTo(-0.0085, 0.190); g.quadraticCurveTo(-0.013, 0.150, -0.029, 0.117); g.stroke(); g.globalAlpha = 1; } // seen from the front the nose needs its drawn side
  // mouth
  const y0 = 0.076 + f.my, w = f.w, yl = y0 + f.c * 0.014 - Math.max(f.s, 0) * 0.004 + Math.max(-f.s, 0) * 0.016, yr = y0 + f.c * 0.014 + Math.max(f.s, 0) * 0.018, mx = f.s * 0.012, xl = mx - w, xr = mx + w * (1 + 0.1 * f.s);
  g.strokeStyle = ink; g.lineWidth = 0.0064; const dip = y0 - f.c * 0.016;
  if (f.o > 0.04) { const h = f.o * 0.075; g.save(); const M = new Path2D(); if (w < 0.022) M.ellipse(mx, y0 - h * 0.3, w, h * 0.55, 0, 0, 7); else { M.moveTo(xl, yl); M.quadraticCurveTo(mx, dip - 0.002 + (f.c < 0.2 ? h * 0.5 : 0), xr, yr); M.bezierCurveTo(xr - w * 0.1, dip - h * 1.15, xl + w * 0.1, dip - h * 1.15, xl, yl); M.closePath(); } g.fillStyle = L.mouth; g.fill(M); g.clip(M);
    g.fillStyle = L.tongue; g.beginPath(); g.ellipse(mx + 0.004, w < 0.022 ? y0 - h * 0.8 : dip - h * 1.0, w * 0.6, h * 0.4, 0, 0, 7); g.fill();
    if (f.t > 0.3) { g.fillStyle = L.white; g.beginPath(); g.moveTo(xl - 0.01, yl + 0.02); g.lineTo(xl, yl - h * 0.12); g.quadraticCurveTo(mx, dip - 0.004 - h * (0.42) + (f.c < 0.2 ? h * 0.5 : 0), xr, yr - h * 0.12); g.lineTo(xr + 0.01, yr + 0.02); g.fill(); g.lineWidth = 0.003; g.stroke(); }
    g.restore(); g.strokeStyle = ink; g.lineWidth = 0.0058; g.stroke(M); }
  else { g.beginPath(); g.moveTo(xl, yl); g.quadraticCurveTo(mx, dip - (f.c < 0 ? f.c * 0.004 : 0), xr, yr); g.stroke(); }
  if (f.ch > 0.05) { g.lineWidth = 0.0046; g.globalAlpha = Math.min(1, f.ch * 1.6); g.beginPath(); g.moveTo(xr + 0.011, yr + 0.012); g.quadraticCurveTo(xr + 0.02, yr - 0.002, xr + 0.011, yr - 0.015); if (f.c > 0.6) { g.moveTo(xl - 0.011, yl + 0.012); g.quadraticCurveTo(xl - 0.02, yl - 0.002, xl - 0.011, yl - 0.015); } g.stroke(); g.globalAlpha = 1; }
}
