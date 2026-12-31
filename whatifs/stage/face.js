// FACE: brows, lids, pupils, mouth, lines of age drawn flat and laid on the front of the head. Units: metres on the head.
import { mix, clamp, lerp } from './motion.js';
export const BOX = [-0.17, -0.02, 0.34, 0.38];
// apL apR APERTURE of the eye: 1 = his normal opening, 0 shut, 1.4 wide | sqL sqR SQUINT 0..1: the lower lid pushed up by the cheek
// biL biR boL boR BROW inner and outer end, metres up (+) or down (-) | px py pupil, pr pupil size, nx brows drawn together (m)
// mouth: w half width, c corners up, s one-sided (+ = his left), o open, t teeth, my lower, ch cheek up, tear 0..1, sweat 0..1
// a talking mouth also sets r (roundness 0..1), tg tongue, bite (teeth on the lip), w2 o2 (the same one frame ago: the late corner, the late cheek); see mouth.js
const e = (o = {}) => { const { ap, sq, bi, bo, ...r } = o, two = (v, d) => Array.isArray(v) ? v : [v ?? d, v ?? d], [apL, apR] = two(ap, 1), [sqL, sqR] = two(sq, 0.04), [biL, biR] = two(bi, -0.0014), [boL, boR] = two(bo, 0.0006); // pairs = [his left, his right]
  return { apL, apR, sqL, sqR, biL, biR, boL, boR, nx: 0, px: 0, py: 0, pr: 1, w: 0.036, c: 0, s: 0, o: 0, mp: 0, t: 0, my: 0, ch: 0, chs: 0, udL: 0, udR: 0, cuL: 0, cuR: 0, cwL: 0, cwR: 0, dim: 0, tear: 0, sweat: 0, cross: 0, ...r }; };
export const FACES = {
  calm: e({ c: 0.05 }), deadpan: e({ ap: 0.90 }),
  happy: e({ ap: [1.0, 1.06], sq: 0.42, bi: [0.010, 0.016], bo: [0.007, 0.012], w: 0.054, c: 0.90, s: 0.15, ch: 0.85 }),
  laugh: e({ ap: 0, sq: 1, bi: [0.022, 0.018], bo: [0.014, 0.010], w: 0.052, c: 0.9, s: 0.1, o: 0.58, t: 1, ch: 1 }),
  grin: e({ ap: [0.98, 1.10], sq: [0.50, 0.34], bi: [-0.004, 0.020], bo: [0.006, 0.018], w: 0.056, c: 0.85, s: 0.25, o: 0.36, t: 1, ch: 1, my: 0.004 }),
  surprised: e({ ap: [1.46, 1.40], sq: 0, pr: 0.80, bi: [0.028, 0.034], bo: [0.021, 0.029], w: 0.0285, o: 0.59, r: 1, my: -0.004 }),
  sad: e({ ap: [0.78, 0.84], sq: 0.12, bi: [0.021, 0.023], bo: [-0.006, -0.004], nx: 0.003, w: 0.040, c: -0.62, s: -0.1 }),
  cry: e({ ap: [0.82, 0.86], sq: 0.12, pr: 0.9, bi: [0.024, 0.027], bo: [-0.006, -0.002], nx: 0.004, w: 0.048, c: -0.75, o: 0.34, t: 0.6, tear: 1 }),
  angry: e({ ap: [0.94, 0.88], sq: 0.34, pr: 0.92, bi: [-0.024, -0.021], bo: [0.006, 0.004], nx: 0.005, w: 0.049, c: -0.45, s: -0.15, mp: 1 }),
  scared: e({ ap: [1.40, 1.46], sq: 0, pr: 0.66, bi: [0.034, 0.038], bo: [0.012, 0.016], nx: 0.003, w: 0.047, c: -0.50, o: 0.56, r: 0.2, t: 0.8, sweat: 1 }),
  sly: e({ ap: [0.72, 0.98], sq: [0.30, 0.12], bi: [-0.012, 0.012], bo: [-0.002, 0.016], s: 0.65, c: 0.12, w: 0.043, ch: 0.35 }),
  proud: e({ ap: [0.60, 0.68], sq: 0.14, bi: [0.018, 0.011], bo: [0.013, 0.008], w: 0.045, c: 0.40, s: 0.45, ch: 0.5 }),
  tired: e({ ap: [0.50, 0.58], sq: 0.10, bi: [0.005, 0.008], bo: [-0.008, -0.002], w: 0.037, c: -0.22 }),
  blink: e({ ap: 0 }), shut: e({ ap: 0, sq: 0.1, bi: 0.012, bo: 0.012, w: 0.044, c: 0.55, s: 0.3, ch: 0.5 }),
  wide: e({ ap: 1.56, sq: 0, pr: 0.76, bi: [0.030, 0.034], bo: [0.024, 0.028], w: 0.0285, o: 0.69, r: 1, my: -0.004 }),
  doubt: e({ ap: [0.60, 0.90], sq: [0.30, 0.10], bi: [-0.017, 0.022], bo: [-0.004, 0.028], w: 0.036, c: -0.12, s: -0.55 }),
  squint: e({ ap: [0.46, 0.40], sq: 0.55, bi: [-0.018, -0.020], bo: [-0.007, -0.009], nx: 0.003, w: 0.040, c: -0.35 }),
  effort: e({ ap: [0.42, 0.35], sq: 0.60, pr: 0.9, bi: [-0.026, -0.026], bo: [-0.003, -0.003], nx: 0.006, w: 0.051, c: -0.35, o: 0.30, t: 1 }),
  stunned: e({ ap: [1.18, 1.12], sq: 0, pr: 0.84, bi: [0.021, 0.025], bo: [0.013, 0.017], w: 0.036, c: -0.18 }),
};
// faces written in the old words (lidL lidR lo bhL bhR baL baR) are turned into the new ones
export function modern(f) { if (!f || typeof f !== 'object') return f; const o = { ...f }; let base = {}; if (f.base) { base = FACES[f.base] || FACES.calm; delete o.base; } for (const s of 'LR') { if (o['lid' + s] !== undefined) o['ap' + s] = clamp((1 - o['lid' + s]) / 0.58, 0, 1.6); if (o.lo !== undefined && f['sq' + s] === undefined) o['sq' + s] = clamp(o.lo * 1.6); if (o['bh' + s] !== undefined || o['ba' + s] !== undefined) { const h = o['bh' + s] || 0, a = o['ba' + s] ?? 0.05; o['bi' + s] = h - a * 0.028; o['bo' + s] = h + a * 0.012; } for (const n of ['lid', 'bh', 'ba']) delete o[n + s]; } delete o.lo; delete o.wide; for (const n of ['sq', 'ap', 'bi', 'bo']) if (o[n] !== undefined) { o[n + 'L'] = o[n + 'R'] = o[n]; delete o[n]; } return { ...base, ...o }; }
const get = f => typeof f === 'string' ? FACES[f] || FACES.calm : modern(f);
export const faceOf = get;
// closure of a blink, frame by frame at 25 a second (0 = open, 1 = shut), smooth in between. x in frames since the start; it lasts 5: half, shut, shut, half (measured on 20 Shorts that broke out, 26 Dec 2026)
const BL = [0, 0.5, 1, 1, 0.5, 0], TA = [0.3, 0.5, 0, 0, -0.5, -0.3];
export const BLINK = 5 / 25;
export function closure(x) { if (!(x > 0 && x < 5)) return 0; const i = Math.floor(x), u = x - i, u2 = u * u, u3 = u2 * u; return clamp((2 * u3 - 3 * u2 + 1) * BL[i] + (u3 - 2 * u2 + u) * TA[i] + (3 * u2 - 2 * u3) * BL[i + 1] + (u3 - u2) * TA[i + 1]); }
export const face = (a, b, k) => mix(get(a), get(b ?? a), k ?? 0);
// the simple talking mouth: u 0..1 inside the word being said, loud 0..1. Letter by letter: mouth.js
// TEARS: in every face that carries tears the pupils stay there: the lids never shut past 0.85 of the usual opening, the cheek never pushes the lower lid above 0.12 and the pupil is never under 0.85 of its size. A face without tears is returned number for number as it was.
export function tearSafe(f) { const b = get(f); if (!(b.tear > 0.05)) return { ...b }; return { ...b, apL: Math.max(b.apL || 0, 0.85), apR: Math.max(b.apR || 0, 0.85), sqL: Math.min(b.sqL || 0, 0.12), sqR: Math.min(b.sqR || 0, 0.12), pr: Math.max(b.pr || 1, 0.85) }; }
// TEARS READ ON A PHONE (27 Dec 2026): at 640 px wide in a head-and-shoulders (waist) picture the drop is 7 to 11 px high and its track 1.5 to 2.5 px wide. Waist shows 1.34 m in 360 px at that width (shot.js SIZES.waist), so 360/1.34 px to a metre; the sizes below are that many metres (0.68 of an eye's half width, 0.16 for the track).
export const TEAR_LAG_S = 0.4, TEAR_DUR_S = 3.5, TEAR_PX_PER_M = 360 / 1.34;
// the tear of a crying deed laid over a face of its own: the feeling (its mouth, its smile) stands, the tears run down as u goes 0 to 1 over the deed (dur seconds; the second eye follows 0.4 s later, in tearDrop)
export function cryWith(base, u = 1, dur = TEAR_DUR_S) { const b = get(base), t = clamp(u ?? 1), d = dur > 0 ? dur : TEAR_DUR_S; return tearSafe({ ...b, tear: t, tearDur: d, nx: Math.max(b.nx || 0, (FACES.cry.nx || 0) * Math.min(1, t * 1.5)) }); }
// how much of the iris the two lids leave in sight at the pupil's place (the same sum drawFace marks): 1 = the whole iris, 0 = covered
export function pupilShare(f, F = {}, s = 1) { const b = tearSafe(f), FF = { ex: 0.0655, ey: 0.212, er: 1, eh: 1, pr: 1, cant: 0, ...F }, E = eyeShape(b, FF, s), { cx, cy, up, lo, k } = E; if (k >= 0.97) return 0;
  const er = FF.er || 1, ir = 0.0196 * er * lerp(1, (b.pr || 1) * (FF.pr || 1), 0.55), X = cx + (b.px || 0) * 0.0255 * er; let Y = cy - 0.0005 + (b.py || 0) * 0.0215 * er;
  const run = c => Array.from({ length: 17 }, (_, i) => at3(c, i / 16)), U = run(up), Lw = run(lo), lidAt = c => { for (let i = 1; i < c.length; i++) { const a = c[i - 1], q = c[i]; if ((X - a[0]) * (X - q[0]) <= 0) return lerp(a[1], q[1], (X - a[0]) / ((q[0] - a[0]) || 1)); } return c[8][1]; };
  const yu = lidAt(U) - 0.0064 * (FF.lash ? 1.32 : 1) * 0.4, yl = lidAt(Lw) + 0.0012;
  if (b.dn && k < 0.5) Y = lerp(Y, clamp(Y, yl - ir + 0.96 * ir, Math.max(yu + ir - 0.96 * ir, yl - 0.04 * ir)), b.dn);
  return clamp((Math.min(yu, Y + ir) - Math.max(yl, Y - ir)) / (2 * ir)); }
// one drop on each cheek: its top runs from under the lower lid down the cheek as its own tear goes 0 to 1, stopping 0.02 above the mouth so it never crosses it; never wider or taller than 0.35 of the eye's width. s>0 (his left) leads, the other eye follows TEAR_LAG_S later, so before that it is not on and has no track. track is the shining run from the lid (trackTop) to the drop's top, trackW its width.
export function tearDrop(f, F = {}, s = 1) { const b = tearSafe(f), FF = { ex: 0.0655, ey: 0.212, er: 1, eh: 1, ...F }, E = eyeShape(b, FF, s), { cx, cy, rx, D } = E;
  const dur = b.tearDur > 0 ? b.tearDur : (FF.tearDur > 0 ? FF.tearDur : TEAR_DUR_S), lagS = s < 0 ? TEAR_LAG_S : 0, t = Math.max(0, clamp(b.tear || 0) * dur - lagS), u = clamp(t / dur), h = 0.68 * rx, top0 = cy - D + 0.002, top1 = Math.min(top0, 0.076 + (FF.my || 0) + 0.02 + h), y0 = lerp(top0, top1, u);
  return { x: cx + s * rx * 0.25, y0, y1: y0 - h, w: 0.46 * rx, h, eye: 2 * rx, u, u0: clamp(b.tear || 0), on: u > 0, track: Math.max(0, top0 - y0), trackW: 0.16 * rx, trackTop: top0, lagS, dur, t }; }
export function speak(f, u, loud = 0.6) {
  if (!(u > 0 && u < 1) || loud <= 0) return f; const b = get(f), n = Math.sin(Math.PI * u), k = clamp(n * 1.4) * loud, sh = 0.5 + 0.5 * Math.sin(u * 9.4 + 0.6);
  return { ...b, r: 0.25 + 0.5 * (1 - sh), o: 0.10 * k + 0.44 * k * (0.45 + 0.55 * sh), w: lerp(b.w, lerp(0.021, 0.036, sh), clamp(k * 1.6)), t: 0.8, tg: 0.4, biL: b.biL + 0.006 * n * loud, boL: b.boL + 0.006 * n * loud, biR: b.biR + 0.009 * n * loud, boR: b.boR + 0.009 * n * loud }; }
// THE EYE: two curves between two corners. up = upper lid, lo = lower lid (cubic, four points each); shut = both are the same curve
const at3 = (c, u) => { const v = 1 - u, a = v * v * v, b = 3 * v * v * u, d = 3 * v * u * u, e = u * u * u; return [a * c[0][0] + b * c[1][0] + d * c[2][0] + e * c[3][0], a * c[0][1] + b * c[1][1] + d * c[2][1] + e * c[3][1]]; };
export function eyeShape(f, F, s) {
  const n = s > 0 ? 'L' : 'R', eh = F.eh || 1, er = F.er, ap = Math.max(f['ap' + n], 0), bi = f['bi' + n], bo = f['bo' + n], sq = clamp(f['sq' + n] + 0.22 * clamp(f.ch) + 0.10 * clamp(f.o2 ?? f.o)), sl = bo - bi, av = (bi + bo) / 2;
  const cx = s * F.ex, cy = F.ey - 0.003, rx = 0.0470 * er * (1 + 0.05 * clamp(ap - 1, 0, 1)), over = Math.max(ap, 1), k = clamp(1 - ap), U = 0.0315 * er * eh * over * (1 + 3.5 * clamp(av, -0.03, 0.03)), D0 = 0.0235 * er * eh * (1 + 0.45 * (over - 1)), D = D0 * (1 - 0.80 * sq);
  const Z = lerp(-D0 + 0.22 * (U + D0), 0.010 * er, clamp((sq - 0.35) / 0.65)), hl = lerp(-D, Z, k), hu = lerp(lerp(U, Z, k), hl, clamp(f['ud' + n] || 0)); // shut: the line hangs a little; a cheek pushed right up turns it into an arch
  const ci = lerp(clamp(1 - 20 * sl, 0.30, 1.32), 1, k), co = lerp(clamp(1 + 11 * sl, 0.62, 1.22), 1, k), xi = cx - s * rx, xo = cx + s * rx, yi = cy - 0.0045 - 0.09 * clamp(sl, -0.03, 0.03), yo = cy + 0.0015 + (F.cant || 0) + 0.10 * clamp(sl, -0.03, 0.03), X = u => lerp(xi, xo, u);
  return { cx, cy, rx, k, U, D: Math.max(D, 0.004), up: [[xi, yi], [X(0.20), yi + hu * ci / 0.75], [X(0.76), yo + hu * co / 0.75], [xo, yo]], lo: [[xi, yi], [X(0.24), yi + hl / 0.75], [X(0.80), yo + hl / 0.75], [xo, yo]] }; }
export function drawFace(g, W, H, f, L, F) { f = tearSafe(f);
  const ink = L.ink, S = W / BOX[2]; g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = L.skin; g.fillRect(0, 0, W, H); g.setTransform(S, 0, 0, -S, -BOX[0] * S, H + BOX[1] * S); g.lineCap = g.lineJoin = 'round';
  const old = F.age || 0, line = (w, a, ...p) => { g.strokeStyle = ink; g.lineWidth = w; g.globalAlpha = a; g.beginPath(); for (const c of p) { g.moveTo(c[0], c[1]); g.quadraticCurveTo(c[2], c[3], c[4], c[5]); } g.stroke(); g.globalAlpha = 1; }, my0 = 0.076 + (F.my || 0);
  if (L.stubble) { g.fillStyle = L.stubble; g.globalAlpha = 0.55; g.beginPath(); g.moveTo(-0.135, 0.135); g.quadraticCurveTo(-0.09, 0.112, -0.052, 0.108); g.quadraticCurveTo(0, 0.126, 0.052, 0.108); g.quadraticCurveTo(0.09, 0.112, 0.135, 0.135); g.lineTo(0.17, -0.05); g.lineTo(-0.17, -0.05); g.closePath(); g.fill(); g.globalAlpha = 1;
    g.strokeStyle = L.tick || ink; g.lineWidth = 0.0028; g.beginPath(); for (const s of [-1, 1]) for (const [x, y] of [[0.088, 0.080], [0.074, 0.062], [0.088, 0.054], [0.060, 0.046], [0.074, 0.038], [0.046, 0.030], [0.058, 0.020]]) { g.moveTo(s * x, y); g.lineTo(s * (x - 0.007), y - 0.012); } g.stroke(); }
  if (L.tone2) { // narrow shadows that belong to the face: under the nose, under the rims
    const nw = F.nw || 1, nd = F.nd || 0; g.fillStyle = L.tone2; g.beginPath(); g.moveTo(-0.022 * nw, 0.1165 - nd); g.quadraticCurveTo(0, 0.119 - nd, 0.022 * nw, 0.1165 - nd); g.quadraticCurveTo(0.004, 0.100 - nd, -0.022 * nw, 0.1165 - nd); g.fill();
    if (L.glasses) { const r = L.glasses.r || 0.0565; for (const s of [-1, 1]) { g.fillStyle = L.tone1; g.beginPath(); g.arc(s * F.ex, F.ey - 0.001, r, Math.PI * 1.08, Math.PI * 1.92); g.arc(s * F.ex, F.ey - 0.0095, r, Math.PI * 1.92, Math.PI * 1.08, true); g.fill(); } } }
  if (L.blush) { g.fillStyle = L.blush; g.globalAlpha = 0.5; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(s * 0.094, 0.128, 0.024, 0.012, s * 0.35, 0, 7); g.fill(); } g.globalAlpha = 1; }
  if (L.plaster) { g.save(); g.translate(0.026, 0.034); g.rotate(-0.16); g.fillStyle = '#efc99b'; g.strokeStyle = ink; g.lineWidth = 0.0030; g.beginPath(); g.roundRect(-0.029, -0.011, 0.058, 0.022, 0.007); g.fill(); g.stroke(); g.fillStyle = '#fbe6c8'; g.fillRect(-0.011, -0.008, 0.022, 0.016); g.restore(); }
  for (const s of [-1, 1]) { const S2 = s > 0 ? 'L' : 'R', E = eyeShape(f, F, s), { cx, cy, rx, up, lo, k, D } = E, pxx = f.px - s * (f.cross || 0), ps = f.pr * (F.pr || 1), bi = f['bi' + S2] + (F.by || 0), bo = f['bo' + S2] + (F.by || 0), sq = f['sq' + S2];
    const run = (c, a = 0, b = 1, n = 16) => Array.from({ length: n + 1 }, (_, i) => at3(c, a + (b - a) * i / n)), trace = p => p.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]));
    // a line that swells: pts, width at a place 0..1
    const brush = (p, w, col = ink) => { const A = [], B = []; p.forEach((q, i) => { const a = p[Math.max(i - 1, 0)], b = p[Math.min(i + 1, p.length - 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, r = w(i / (p.length - 1)) / 2; A.push([q[0] - dy / l * r, q[1] + dx / l * r]); B.push([q[0] + dy / l * r, q[1] - dx / l * r]); }); g.fillStyle = col; g.beginPath(); trace([...A, ...B.reverse()]); g.closePath(); g.fill(); };
    const U = run(up), Lw = run(lo), lashW = 0.0064 * (F.lash ? 1.32 : 1), ir = 0.0196 * F.er * lerp(1, ps, 0.55), X = cx + (f.dn ? (s * pxx < -0.22 * f.dn - (1 - f.dn) ? -s * (0.22 * f.dn + (1 - f.dn)) : pxx) : pxx) * 0.0255 * F.er; let Y = cy - 0.0005 + f.py * 0.0215 * F.er; // looking down the eye does not turn in more than 6 % of its width
    const lidAt = c => { for (let i = 1; i < c.length; i++) { const a = c[i - 1], b = c[i]; if ((X - a[0]) * (X - b[0]) <= 0) return lerp(a[1], b[1], (X - a[0]) / ((b[0] - a[0]) || 1)); } return c[8][1]; }, yu = lidAt(U) - lashW * 0.4, yl = lidAt(Lw) + 0.0012;
    if (f.dn && k < 0.5) Y = lerp(Y, clamp(Y, yl - ir + 0.96 * ir, Math.max(yu + ir - 0.96 * ir, yl - 0.04 * ir)), f.dn); // at least 45 % of the iris stays in sight
    if (globalThis.MARK && k < 0.5) (globalThis.IRIS ||= []).push(clamp((Math.min(yu, Y + ir) - Math.max(yl, Y - ir)) / (2 * ir)));
    if (k < 0.97) { g.save(); g.beginPath(); trace([...U, ...Lw.slice().reverse()]); g.closePath(); g.fillStyle = L.white; g.fill(); g.clip(); // everything inside is cut by the two lids
      const pu = 0.0118 * F.er * ps; g.fillStyle = L.iris || '#7b4526'; g.beginPath(); g.arc(X, Y, ir, 0, 7); g.fill(); g.strokeStyle = ink; g.lineWidth = 0.0030; g.stroke(); g.fillStyle = ink; g.beginPath(); g.arc(X, Y, pu, 0, 7); g.fill();
      g.fillStyle = 'rgba(70,34,44,0.30)'; g.beginPath(); trace([...U.map(q => [q[0], q[1] + 0.01]), ...U.map(q => [q[0], q[1] - 0.0066]).reverse()]); g.closePath(); g.fill(); // the lid's own shadow on the white
      g.fillStyle = L.white; g.beginPath(); g.arc(X + 0.0062 * F.er, Y + 0.0070 * F.er, 0.0040 * F.er * Math.sqrt(1 - clamp(f.dim || 0)), 0, 7); g.fill(); g.restore(); }
    brush(Lw, u => (0.0022 + 0.0018 * u) * (1 - 0.0 * k)); brush(U, u => lashW * (0.42 + 0.68 * (u < 0.7 ? u / 0.7 : 1) ** 0.8));
    if (F.lash) { const o = U[16], q = U[13], dn = k * 0.010; brush([[q[0], q[1]], [o[0], o[1]], [o[0] + s * 0.008, o[1] + 0.0035 - dn * 0.6], [o[0] + s * 0.0145, o[1] + 0.0105 - dn * 1.5]], u => 0.0074 * (1 - 0.72 * u)); }
    { const lift = 0.0085 + 0.004 * clamp(f['ap' + S2] - 1), a = (1 - k) ** 1.4 * 0.75; if (a > 0.05) { g.globalAlpha = a; brush(run(up, 0.16, 0.93, 12).map(q => [q[0], q[1] + lift]), u => 0.0030 * Math.sin(Math.PI * clamp(0.12 + 0.80 * u)), L.tone3 || ink); g.globalAlpha = 1; } } // the fold of the lid
    if (sq > 0.22) { const a = clamp((sq - 0.22) * 3.2); g.globalAlpha = a; brush(run(lo, 0.14, 0.86, 12).map((q, i) => [q[0], q[1] - 0.0105 - 0.0035 * Math.sin(Math.PI * i / 12)]), u => 0.0034 * Math.sin(Math.PI * clamp(0.1 + 0.8 * u))); g.globalAlpha = 1; } // the cheek pushes up
    const bag = 0.35 + 0.65 * old, yb = cy - D; if (old > 0.1 && sq < 0.5) line(0.0026, bag * (1 - 2 * sq), [cx - s * rx * 0.6, yb - 0.008, cx + s * 0.004, yb - 0.017, cx + s * rx * 0.72, yb - 0.004]); if (old > 0.5) line(0.0024, 0.8, [cx + s * (rx + 0.008), cy + 0.002, cx + s * (rx + 0.013), cy + 0.004, cx + s * (rx + 0.020), cy + 0.009], [cx + s * (rx + 0.007), cy - 0.010, cx + s * (rx + 0.013), cy - 0.013, cx + s * (rx + 0.019), cy - 0.017]);
    // brow: its two ends go by themselves
    const bt = F.brow, edy = F.ey - 0.212, yi = 0.2785 + edy + bi, yo = 0.277 + edy + bo, xi = s * ((F.bxi || 0.021) - (f.nx || 0)), xo = s * (F.bx || 0.118), xm = (xi + xo) * 0.5, ym = 0.297 + edy + (bi * 0.45 + bo * 0.55) * 1.12, slope = bo - bi;
    g.fillStyle = L.brow; g.beginPath(); g.moveTo(xi, yi + 0.010 * bt); g.quadraticCurveTo(xm, ym - 0.002 + 0.010 * bt, xo, yo); g.quadraticCurveTo(xm, ym - 0.002 - 0.010 * bt, xi + s * 0.002, yi - 0.011 * bt); g.closePath(); g.fill();
    if (slope > 0.020) line(0.0034, clamp((slope - 0.020) * 90), [s * 0.010, 0.262, s * 0.006, 0.274, s * 0.009, 0.289]); const ry = D;
    if (f.tear > 0.05) { const td = tearDrop(f, F, s); if (td.on) { const x = td.x, y1 = td.y0, y2 = td.y1, hw = td.w / 2;
      if (td.track > 0) { g.strokeStyle = '#dff4ff'; g.lineWidth = td.trackW; g.lineCap = 'round'; g.beginPath(); g.moveTo(x, td.trackTop); g.lineTo(x, y1); g.stroke(); }      // the thin shining track from the lid to the drop: none before a drop, and a line, never a block
      g.fillStyle = '#8fd8ff'; g.strokeStyle = ink; g.lineWidth = 0.0028; g.beginPath(); g.moveTo(x, y1); g.quadraticCurveTo(x - hw * 0.55, (y1 + y2) / 2, x - hw, y2 + td.h * 0.28); g.quadraticCurveTo(x, y2 - td.h * 0.12, x + hw, y2 + td.h * 0.28); g.quadraticCurveTo(x + hw * 0.55, (y1 + y2) / 2, x, y1); g.closePath(); g.fill(); g.stroke();
      g.fillStyle = 'rgba(255,255,255,0.85)'; g.beginPath(); g.ellipse(x - hw * 0.28, (y1 + y2) / 2 + td.h * 0.08, hw * 0.22, td.h * 0.16, 0.3, 0, 7); g.fill(); } }      // one drop with an ink edge and a shine, running down the cheek
    if (old > 0.3) line(0.0032, 0.35 + 0.5 * old, [s * 0.036, 0.118, s * 0.054, 0.104, s * 0.056, 0.082 + (F.my || 0) * 0.5]); }
  if (old > 0.6) line(0.0026, 0.6, [-0.05, 0.318, 0, 0.324, 0.05, 0.317], [-0.035, 0.331, 0, 0.336, 0.038, 0.330]);
  if (f.sweat > 0.05) { g.globalAlpha = clamp(f.sweat); g.fillStyle = '#bfe9ff'; g.strokeStyle = ink; g.lineWidth = 0.0026; const x = 0.128, y = 0.268; g.beginPath(); g.moveTo(x, y + 0.020); g.quadraticCurveTo(x + 0.013, y, x, y - 0.006); g.quadraticCurveTo(x - 0.013, y, x, y + 0.020); g.fill(); g.stroke(); g.globalAlpha = 1; }
  if (f.nose > 0.02) { const nw = F.nw || 1, nd = F.nd || 0; g.globalAlpha = Math.min(1, f.nose); g.strokeStyle = ink; g.lineWidth = 0.0050; g.beginPath(); if (!F.bulb) { g.moveTo(-0.0085 * nw, 0.190); g.quadraticCurveTo(-0.013 * nw, 0.150 - nd * 0.5, -0.029 * nw, 0.117 - nd * 0.6); } g.stroke(); g.globalAlpha = 1; } // seen from the front the nose needs its drawn side
  // mouth: f.w and f.o are on the reference face (W 0.30, H 0.36); here they go on this person's own face. vk: a mouth seen from the side keeps its width
  const MK = globalThis.MARK ? '#ff00ff' : null, lk = F.fw ? F.fw / 0.30 : 1, hk = F.fh ? F.fh / 0.36 : 1, vk = f.vk || 1, lipw = L.lip ? 0.0066 : 0, pen = MK || ink;
  const ms = F.mscale || 1, talking = f.r !== undefined && f.o > 0.03, y0 = my0 + f.my, w = Math.max(f.w * lk * vk * ms - (talking && L.lip ? lipw / 2 : 0), 0.012), c = f.c, ck = (F.crook || 0) * (1 + 0.9 * clamp(f.o * 1.6)), wR = Math.max((f.w2 ?? f.w) * lk * vk * ms - (talking && L.lip ? lipw / 2 : 0), 0.012), cy = talking ? 0.008 : 0.014;
  const yl = y0 + c * cy - Math.min(ck, 0) - Math.max(f.s, 0) * 0.004 + Math.max(-f.s, 0) * 0.016 + (f.cuR || 0), yr = y0 + c * cy + Math.max(ck, 0) + Math.max(f.s, 0) * 0.018 + (f.cuL || 0), mx = f.s * 0.012, xl = mx - w - (f.cwR || 0), xr = mx + wR * (1 + 0.1 * f.s) + (f.cwL || 0), dip = y0 - c * 0.016; let P = null, low = 0.010;
  if (talking) { // the shapes of the table: a quarter of the opening above the lip line, three quarters below
    const h = Math.max(f.o * 0.075 * hk - lipw, 0.006), q = 1 - f.r, U = h * 0.25, D = h * 0.75; low = D + 0.004; const st = L.lip ? 0.0063 : 0.0027, tt = y0 - D + st + 0.24 * Math.max(h - 2 * st, 0.004); P = new Path2D(); P.moveTo(xl, yl); P.bezierCurveTo(xl + q * w * 0.45, y0 + U * 1.33, xr - q * w * 0.45, y0 + U * 1.33, xr, yr); P.bezierCurveTo(xr - q * w * 0.30, y0 - D * 1.33, xl + q * w * 0.30, y0 - D * 1.33, xl, yl); P.closePath();
    g.save(); g.fillStyle = MK || '#481c25'; g.fill(P); g.clip(P);
    if (f.r < 0.9 || f.tg > 0.1) { g.fillStyle = MK || '#c46161'; g.beginPath(); g.ellipse(mx, tt - h * 0.30, w * 0.74, h * 0.30, 0, 0, 7); g.fill(); } // the tongue
    if (f.t > 0.15 && h > 0.016) { const yt = y0 + U - st - h * 0.18 * Math.min(f.t, 1.2); g.fillStyle = MK || L.white; g.fillRect(xl - 0.01, yt, (xr - xl) + 0.02, 0.05); g.strokeStyle = pen; g.lineWidth = 0.0022; g.beginPath(); g.moveTo(xl, yt); g.lineTo(xr, yt); g.stroke(); }
    if (f.bite > 0.3) { g.fillStyle = MK || L.lip || L.skin; g.beginPath(); g.ellipse(mx, y0 - D - 0.002, w * 0.85, D * 0.75, 0, 0, 7); g.fill(); g.stroke(); } g.restore(); }
  else if (f.o > 0.04) { const h = f.o * 0.075 * hk; low = h * 0.9; g.save(); P = new Path2D(); if (w < 0.022) P.ellipse(mx, y0 - h * 0.3, w, h * 0.55, 0, 0, 7); else { P.moveTo(xl, yl); P.quadraticCurveTo(mx, dip - 0.002 + (c < 0.2 ? h * 0.5 : 0), xr, yr); P.bezierCurveTo(xr - w * 0.1, dip - h * 1.15, xl + w * 0.1, dip - h * 1.15, xl, yl); P.closePath(); } g.fillStyle = MK || '#481c25'; g.fill(P); g.clip(P);
    if (f.t > 0.9 && f.o < 0.36 && c < 0.2) { g.fillStyle = MK || L.white; g.fill(P); g.strokeStyle = pen; g.lineWidth = 0.0026; g.beginPath(); g.moveTo(xl, (yl + dip) / 2 - h * 0.30); g.quadraticCurveTo(mx, dip - h * 0.22, xr, (yr + dip) / 2 - h * 0.30); for (const u of [-0.5, 0, 0.5]) { g.moveTo(mx + u * w, dip + h * 0.6); g.lineTo(mx + u * w * 0.96, dip - h * 1.2); } g.stroke(); } else { g.fillStyle = MK || '#c46161'; g.beginPath(); g.ellipse(mx + 0.004, w < 0.022 ? y0 - h * 0.8 : dip - h * 1.0, w * 0.6, h * 0.4, 0, 0, 7); g.fill();
    if (f.t > 0.3) { g.fillStyle = MK || L.white; g.beginPath(); g.moveTo(xl - 0.01, yl + 0.02); g.lineTo(xl, yl - h * 0.12); g.quadraticCurveTo(mx, dip - 0.004 - h * 0.42 + (c < 0.2 ? h * 0.5 : 0), xr, yr - h * 0.12); g.lineTo(xr + 0.01, yr + 0.02); g.fill(); g.strokeStyle = pen; g.lineWidth = 0.003; g.stroke(); } } g.restore(); }
  g.strokeStyle = pen; if (P) { if (L.lip) { g.strokeStyle = MK || L.lip; g.lineWidth = 0.0125; g.stroke(P); g.strokeStyle = pen; } g.lineWidth = 0.0054; g.stroke(P); }
  else { if (L.lip) { g.fillStyle = MK || L.lip; g.beginPath(); g.moveTo(xl + 0.004, yl); g.quadraticCurveTo(mx - w * 0.35, dip + 0.013, mx, dip + 0.008); g.quadraticCurveTo(mx + w * 0.35, dip + 0.013, xr - 0.004, yr); g.quadraticCurveTo(mx, dip - 0.021, xl + 0.004, yl); g.fill(); } g.lineWidth = 0.0060 + 0.0042 * clamp(f.mp || 0); g.beginPath(); g.moveTo(xl, yl); g.quadraticCurveTo(mx, dip - (c < 0 ? c * 0.004 : 0), xr, yr); g.stroke(); }
  if (!L.lip && !F.tache && f.o < 0.5) line(0.0030, 0.55, [mx - 0.012, y0 - low - 0.010, mx, y0 - low - 0.014, mx + 0.012, y0 - low - 0.010]); // under the lip
  if (Math.abs(f.chs || 0) > 0.05) { const d = f.chs > 0 ? 1 : -1, x = d > 0 ? xr : xl, y = (d > 0 ? yr : yl) + 0.009 * Math.abs(f.chs); line(0.0046, Math.min(1, Math.abs(f.chs) * 1.4), [x + d * 0.010, y + 0.016, x + d * 0.023, y, x + d * 0.011, y - 0.017]); } // one cheek pushed up
  if (f.ch > 0.05) line(0.0042, Math.min(1, f.ch * 1.6), [xr + 0.011, yr + 0.012, xr + 0.02, yr - 0.002, xr + 0.011, yr - 0.015], ...(c > 0.6 ? [[xl - 0.011, yl + 0.012, xl - 0.02, yl - 0.002, xl - 0.011, yl - 0.015]] : []));
}
