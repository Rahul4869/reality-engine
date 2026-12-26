// FACE: brows, lids, pupils, mouth, lines of age drawn flat and laid on the front of the head. Units: metres on the head.
import { mix, clamp, lerp } from './motion.js';
export const BOX = [-0.17, -0.02, 0.34, 0.38];
// lid 0 open..1 shut, lo lower lid, wide eye size, px/py pupil, pr pupil size, bh brow height, ba brow slope (+ = cross),
// mouth: w half width, c corners up, s one-sided (+ = his left), o open, t teeth, my lower, ch cheek line, tear 0..1, sweat 0..1
// a talking mouth also sets r (roundness 0..1), tg tongue, bite (teeth on the lip); see mouth.js
const e = (o = {}) => ({ lidL: 0.42, lidR: 0.42, lo: 0.06, wide: 1, px: 0, py: 0, pr: 1, bhL: 0, bhR: 0, baL: 0.05, baR: 0.05, w: 0.032, c: 0, s: 0, o: 0, t: 0, my: 0, ch: 0, tear: 0, sweat: 0, cross: 0, ...o });
export const FACES = {
  calm: e({ c: 0.05 }), deadpan: e(),
  happy: e({ lidL: 0.42, lidR: 0.36, lo: 0.20, bhL: 0.010, bhR: 0.016, baL: -0.12, baR: -0.10, w: 0.044, c: 0.75, s: 0.15, ch: 0.8 }),
  laugh: e({ lidL: 1, lidR: 1, lo: 0.30, bhL: 0.022, bhR: 0.018, baL: -0.15, baR: -0.12, w: 0.052, c: 0.9, s: 0.1, o: 0.58, t: 1, ch: 1 }),
  grin: e({ lidL: 0.4, lidR: 0.34, lo: 0.2, bhL: 0.004, bhR: 0.02, baL: 0.15, baR: -0.1, w: 0.056, c: 0.85, s: 0.25, o: 0.36, t: 1, ch: 1, my: 0.004 }),
  surprised: e({ lidL: 0.02, lidR: 0.06, lo: -0.05, wide: 1.06, pr: 0.76, bhL: 0.024, bhR: 0.032, baL: -0.15, baR: -0.12, w: 0.016, o: 0.24, my: -0.004 }),
  sad: e({ lidL: 0.52, lidR: 0.48, lo: 0.10, bhL: 0.008, bhR: 0.010, baL: -0.62, baR: -0.58, w: 0.030, c: -0.62, s: -0.1 }),
  cry: e({ lidL: 0.86, lidR: 0.80, lo: 0.26, bhL: 0.006, bhR: 0.010, baL: -0.75, baR: -0.70, w: 0.038, c: -0.75, o: 0.16, t: 0.6, tear: 1 }),
  angry: e({ lidL: 0.40, lidR: 0.46, lo: 0.18, pr: 0.9, bhL: -0.014, bhR: -0.010, baL: 0.72, baR: 0.62, w: 0.036, c: -0.45, s: -0.15 }),
  scared: e({ lidL: 0.06, lidR: 0.02, lo: 0.02, wide: 1.04, pr: 0.62, bhL: 0.022, bhR: 0.026, baL: -0.50, baR: -0.55, w: 0.034, c: -0.40, o: 0.13, t: 0.8, sweat: 1 }),
  sly: e({ lidL: 0.52, lidR: 0.38, lo: 0.10, bhR: 0.014, bhL: -0.006, baL: 0.25, baR: -0.05, s: 0.65, c: 0.12, w: 0.038 }),
  proud: e({ lidL: 0.62, lidR: 0.56, lo: 0.10, bhL: 0.016, bhR: 0.010, baL: -0.18, baR: -0.08, w: 0.040, c: 0.40, s: 0.45, ch: 0.5 }),
  tired: e({ lidL: 0.68, lidR: 0.62, lo: 0.14, bhL: -0.002, bhR: 0.004, baL: -0.28, baR: -0.22, w: 0.030, c: -0.22 }),
  blink: e({ lidL: 1, lidR: 1 }), shut: e({ lidL: 1, lidR: 1, lo: 0, bhL: 0.012, bhR: 0.012, w: 0.044, c: 0.55, s: 0.3, ch: 0.5 }),
  wide: e({ lidL: -0.12, lidR: -0.12, lo: -0.1, wide: 1.1, pr: 0.72, bhL: 0.026, bhR: 0.03, baL: -0.15, baR: -0.15, w: 0.017, o: 0.32, my: -0.004 }),
  doubt: e({ lidL: 0.56, lidR: 0.34, lo: 0.12, bhL: -0.010, bhR: 0.026, baL: 0.35, baR: -0.10, w: 0.026, c: -0.12, s: -0.55 }),
  squint: e({ lidL: 0.70, lidR: 0.76, lo: 0.24, bhL: -0.012, bhR: -0.014, baL: 0.3, baR: 0.3, w: 0.030, c: -0.35 }),
  effort: e({ lidL: 0.62, lidR: 0.70, lo: 0.26, pr: 0.8, bhL: -0.012, bhR: -0.012, baL: 0.6, baR: 0.6, w: 0.042, c: -0.35, o: 0.22, t: 1 }),
  stunned: e({ lidL: 0.24, lidR: 0.30, lo: 0.05, pr: 0.8, bhL: 0.016, bhR: 0.020, baL: -0.22, baR: -0.22, w: 0.026, c: -0.18 }),
};
export const face = (a, b, k) => mix(FACES[a] || a, FACES[b ?? a] || b, k ?? 0);
// the simple talking mouth: u 0..1 inside the word being said, loud 0..1. Letter by letter: mouth.js
export function speak(f, u, loud = 0.6) {
  if (!(u > 0 && u < 1) || loud <= 0) return f; const b = FACES[f] || f, n = Math.sin(Math.PI * u), k = clamp(n * 1.4) * loud, sh = 0.5 + 0.5 * Math.sin(u * 9.4 + 0.6);
  return { ...b, r: 0.25 + 0.5 * (1 - sh), o: 0.10 * k + 0.44 * k * (0.45 + 0.55 * sh), w: lerp(b.w, lerp(0.021, 0.036, sh), clamp(k * 1.6)), t: 0.8, tg: 0.4, bhL: b.bhL + 0.006 * n * loud, bhR: b.bhR + 0.009 * n * loud }; }
export function drawFace(g, W, H, f, L, F) {
  const ink = L.ink, S = W / BOX[2]; g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = L.skin; g.fillRect(0, 0, W, H); g.setTransform(S, 0, 0, -S, -BOX[0] * S, H + BOX[1] * S); g.lineCap = g.lineJoin = 'round';
  const old = F.age || 0, line = (w, a, ...p) => { g.strokeStyle = ink; g.lineWidth = w; g.globalAlpha = a; g.beginPath(); for (const c of p) { g.moveTo(c[0], c[1]); g.quadraticCurveTo(c[2], c[3], c[4], c[5]); } g.stroke(); g.globalAlpha = 1; }, my0 = 0.076 + (F.my || 0);
  if (L.stubble) { g.fillStyle = L.stubble; g.globalAlpha = 0.55; g.beginPath(); g.moveTo(-0.135, 0.135); g.quadraticCurveTo(-0.09, 0.112, -0.052, 0.108); g.quadraticCurveTo(0, 0.126, 0.052, 0.108); g.quadraticCurveTo(0.09, 0.112, 0.135, 0.135); g.lineTo(0.17, -0.05); g.lineTo(-0.17, -0.05); g.closePath(); g.fill(); g.globalAlpha = 1;
    g.strokeStyle = L.tick || ink; g.lineWidth = 0.0028; g.beginPath(); for (const s of [-1, 1]) for (const [x, y] of [[0.088, 0.080], [0.074, 0.062], [0.088, 0.054], [0.060, 0.046], [0.074, 0.038], [0.046, 0.030], [0.058, 0.020]]) { g.moveTo(s * x, y); g.lineTo(s * (x - 0.007), y - 0.012); } g.stroke(); }
  if (L.blush) { g.fillStyle = L.blush; g.globalAlpha = 0.5; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(s * 0.094, 0.128, 0.024, 0.012, s * 0.35, 0, 7); g.fill(); } g.globalAlpha = 1; }
  for (const s of [-1, 1]) { const lid = s > 0 ? f.lidL : f.lidR, cx = s * F.ex, cy = F.ey, rx = 0.046 * f.wide * F.er, ry = 0.0455 * f.wide * F.er * (F.eh || 1), pxx = f.px - s * (f.cross || 0), ps = f.pr * (F.pr || 1);
    g.save(); g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, 7); g.closePath(); g.fillStyle = L.white; g.fill(); g.clip(); const X = cx + pxx * 0.029 * F.er, Y = cy - 0.002 + f.py * 0.026 * F.er;
    g.fillStyle = ink; g.beginPath(); g.ellipse(X, Y, 0.0145 * ps, 0.0165 * ps, 0, 0, 7); g.fill(); g.fillStyle = L.white; g.beginPath(); g.arc(X + 0.005 * ps, Y + 0.006, 0.0035 * ps, 0, 7); g.fill();
    const yl = cy + ry - lid * 2 * ry, tilt = -s * (s > 0 ? f.baL : f.baR) * 0.012, sag = 0.007 * (lid > 0.8 ? -1.6 * (lid - 0.6) : 1), a = yl - tilt * s * -1, b = yl + tilt * s * -1;
    g.fillStyle = L.lid; g.beginPath(); g.moveTo(cx - 0.07, cy + 0.08); g.lineTo(cx - 0.07, a); g.quadraticCurveTo(cx, yl + sag, cx + 0.07, b); g.lineTo(cx + 0.07, cy + 0.08); g.fill();
    g.strokeStyle = ink; g.lineWidth = 0.0066 * (F.lash ? 1.25 : 1); g.beginPath(); g.moveTo(cx - 0.07, a); g.quadraticCurveTo(cx, yl + sag, cx + 0.07, b); g.stroke();
    if (f.lo > 0.02 || lid > 0.95) { const y2 = cy - ry + Math.max(f.lo, lid > 0.95 ? 0.3 : 0) * 2 * ry; g.fillStyle = L.lid; g.beginPath(); g.moveTo(cx - 0.07, cy - 0.08); g.lineTo(cx - 0.07, y2 - 0.012); g.quadraticCurveTo(cx, y2 + 0.01, cx + 0.07, y2 - 0.012); g.lineTo(cx + 0.07, cy - 0.08); g.fill(); g.lineWidth = 0.0032; g.beginPath(); g.moveTo(cx - 0.07, y2 - 0.012); g.quadraticCurveTo(cx, y2 + 0.01, cx + 0.07, y2 - 0.012); g.stroke(); }
    g.restore(); g.strokeStyle = ink; g.lineWidth = 0.0040; g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, 7); g.stroke();
    if (F.lash) { const yo = clamp(lerp(cy + ry * 0.55, cy - ry * 0.45, clamp(lid)), cy - ry, cy + ry), xo = cx + s * rx * Math.sqrt(Math.max(1 - ((yo - cy) / ry) ** 2, 0)); g.lineWidth = 0.0062; g.beginPath(); g.moveTo(xo - s * 0.006, yo + 0.003); g.quadraticCurveTo(xo + s * 0.005, yo + 0.003, xo + s * 0.013, yo + 0.011); g.stroke(); }
    const bag = 0.35 + 0.65 * old; if (old > 0.1) line(0.0026, bag, [cx - s * rx * 0.7, cy - ry - 0.010, cx + s * 0.004, cy - ry - 0.019, cx + s * rx * 0.75, cy - ry - 0.006]); if (old > 0.5) line(0.0024, 0.8, [cx + s * (rx + 0.006), cy + 0.002, cx + s * (rx + 0.012), cy + 0.004, cx + s * (rx + 0.019), cy + 0.009], [cx + s * (rx + 0.005), cy - 0.010, cx + s * (rx + 0.012), cy - 0.013, cx + s * (rx + 0.018), cy - 0.017]);
    // brow
    const bh = (s > 0 ? f.bhL : f.bhR) + (F.by || 0), ba = s > 0 ? f.baL : f.baR, bt = F.brow, yi = 0.279 + bh - ba * 0.028, yo = 0.277 + bh + ba * 0.012, xi = s * 0.021, xo = s * (F.bx || 0.118), ym = 0.297 + bh * 1.15;
    g.fillStyle = L.brow; g.beginPath(); g.moveTo(xi, yi + 0.010 * bt); g.quadraticCurveTo(s * 0.07, ym - 0.002 + 0.010 * bt, xo, yo); g.quadraticCurveTo(s * 0.07, ym - 0.002 - 0.010 * bt, xi + s * 0.002, yi - 0.011 * bt); g.closePath(); g.fill();
    if (ba > 0.45) line(0.0034, clamp((ba - 0.45) * 4), [s * 0.010, 0.262, s * 0.006, 0.274, s * 0.009, 0.289]);
    if (f.tear > 0.05) { g.fillStyle = '#8fd8ff'; g.strokeStyle = ink; g.lineWidth = 0.0026; const y1 = cy - ry * 0.8, y2 = lerp(y1, my0 - 0.005, clamp(f.tear)), x = cx + s * 0.012; g.beginPath(); g.moveTo(x - 0.008, y1); g.quadraticCurveTo(x - 0.004, (y1 + y2) / 2, x - 0.009, y2 + 0.006); g.quadraticCurveTo(x, y2 - 0.009, x + 0.009, y2 + 0.006); g.quadraticCurveTo(x + 0.004, (y1 + y2) / 2, x + 0.008, y1); g.closePath(); g.fill(); g.stroke(); }
    if (old > 0.3) line(0.0032, 0.35 + 0.5 * old, [s * 0.036, 0.118, s * 0.054, 0.104, s * 0.056, 0.082 + (F.my || 0) * 0.5]); }
  if (old > 0.6) line(0.0026, 0.6, [-0.05, 0.318, 0, 0.324, 0.05, 0.317], [-0.035, 0.331, 0, 0.336, 0.038, 0.330]);
  if (f.sweat > 0.05) { g.globalAlpha = clamp(f.sweat); g.fillStyle = '#bfe9ff'; g.strokeStyle = ink; g.lineWidth = 0.0026; const x = 0.128, y = 0.268; g.beginPath(); g.moveTo(x, y + 0.020); g.quadraticCurveTo(x + 0.013, y, x, y - 0.006); g.quadraticCurveTo(x - 0.013, y, x, y + 0.020); g.fill(); g.stroke(); g.globalAlpha = 1; }
  if (f.nose > 0.02) { const nw = F.nw || 1, nd = F.nd || 0; g.globalAlpha = Math.min(1, f.nose); g.strokeStyle = ink; g.lineWidth = 0.0050; g.beginPath(); if (!F.bulb) { g.moveTo(-0.0085 * nw, 0.190); g.quadraticCurveTo(-0.013 * nw, 0.150 - nd * 0.5, -0.029 * nw, 0.117 - nd * 0.6); } g.stroke(); g.globalAlpha = 1; } // seen from the front the nose needs its drawn side
  // mouth
  const mk = F.mw || 1, y0 = my0 + f.my, w = f.w * mk, c = f.c, yl = y0 + c * 0.014 - Math.max(f.s, 0) * 0.004 + Math.max(-f.s, 0) * 0.016, yr = y0 + c * 0.014 + Math.max(f.s, 0) * 0.018, mx = f.s * 0.012, xl = mx - w, xr = mx + w * (1 + 0.1 * f.s), dip = y0 - c * 0.016; let P = null;
  if (f.r !== undefined && f.o > 0.03) { // talking: the six shapes come from w, o, r, t, tg, bite
    const h = f.o * 0.075 * mk, q = 1 - f.r, U = h * (0.10 + 0.30 * f.r) - c * 0.010, D = h * (0.95 - 0.25 * f.r) + c * 0.012; P = new Path2D(); P.moveTo(xl, yl); P.bezierCurveTo(xl + q * w * 0.55, y0 + U * 1.33 + c * 0.004, xr - q * w * 0.55, y0 + U * 1.33 + c * 0.004, xr, yr); P.bezierCurveTo(xr - q * w * 0.18, y0 - D * 1.33, xl + q * w * 0.18, y0 - D * 1.33, xl, yl); P.closePath();
    g.save(); g.fillStyle = L.mouth; g.fill(P); g.clip(P); if (f.tg > 0.1) { g.fillStyle = L.tongue; g.beginPath(); g.ellipse(mx, y0 - D * (1.05 - 0.35 * f.tg), w * 0.62, h * (0.26 + 0.22 * f.tg), 0, 0, 7); g.fill(); }
    if (f.t > 0.15) { const th = U + h * 0.30 * f.t; g.fillStyle = L.white; g.fillRect(xl - 0.01, y0 + U - th + 0.004, w * 2.4, 0.04); g.strokeStyle = ink; g.lineWidth = 0.0024; g.beginPath(); g.moveTo(xl, y0 + U - th + 0.004); g.lineTo(xr, y0 + U - th + 0.004); g.stroke(); } if (f.bite > 0.3) { g.fillStyle = L.lip || L.skin; g.beginPath(); g.ellipse(mx, y0 - D - 0.002, w * 0.85, D * 0.75, 0, 0, 7); g.fill(); g.stroke(); } g.restore(); }
  else if (f.o > 0.04) { const h = f.o * 0.075 * mk; g.save(); P = new Path2D(); if (w < 0.022) P.ellipse(mx, y0 - h * 0.3, w, h * 0.55, 0, 0, 7); else { P.moveTo(xl, yl); P.quadraticCurveTo(mx, dip - 0.002 + (c < 0.2 ? h * 0.5 : 0), xr, yr); P.bezierCurveTo(xr - w * 0.1, dip - h * 1.15, xl + w * 0.1, dip - h * 1.15, xl, yl); P.closePath(); } g.fillStyle = L.mouth; g.fill(P); g.clip(P);
    g.fillStyle = L.tongue; g.beginPath(); g.ellipse(mx + 0.004, w < 0.022 ? y0 - h * 0.8 : dip - h * 1.0, w * 0.6, h * 0.4, 0, 0, 7); g.fill();
    if (f.t > 0.3) { g.fillStyle = L.white; g.beginPath(); g.moveTo(xl - 0.01, yl + 0.02); g.lineTo(xl, yl - h * 0.12); g.quadraticCurveTo(mx, dip - 0.004 - h * 0.42 + (c < 0.2 ? h * 0.5 : 0), xr, yr - h * 0.12); g.lineTo(xr + 0.01, yr + 0.02); g.fill(); g.strokeStyle = ink; g.lineWidth = 0.003; g.stroke(); } g.restore(); }
  g.strokeStyle = ink; if (P) { if (L.lip) { g.strokeStyle = L.lip; g.lineWidth = 0.0125; g.stroke(P); g.strokeStyle = ink; } g.lineWidth = 0.0054; g.stroke(P); }
  else { if (L.lip) { g.fillStyle = L.lip; g.beginPath(); g.moveTo(xl + 0.004, yl); g.quadraticCurveTo(mx - w * 0.35, dip + 0.013, mx, dip + 0.008); g.quadraticCurveTo(mx + w * 0.35, dip + 0.013, xr - 0.004, yr); g.quadraticCurveTo(mx, dip - 0.021, xl + 0.004, yl); g.fill(); } g.lineWidth = 0.0060; g.beginPath(); g.moveTo(xl, yl); g.quadraticCurveTo(mx, dip - (c < 0 ? c * 0.004 : 0), xr, yr); g.stroke(); }
  if (!L.lip && !F.tache && f.o < 0.5) line(0.0030, 0.55, [mx - 0.012, y0 - 0.020 - f.o * 0.062 * mk, mx, y0 - 0.024 - f.o * 0.062 * mk, mx + 0.012, y0 - 0.020 - f.o * 0.062 * mk]); // under the lip
  if (f.ch > 0.05) line(0.0042, Math.min(1, f.ch * 1.6), [xr + 0.011, yr + 0.012, xr + 0.02, yr - 0.002, xr + 0.011, yr - 0.015], ...(c > 0.6 ? [[xl - 0.011, yl + 0.012, xl - 0.02, yl - 0.002, xl - 0.011, yl - 0.015]] : []));
}
