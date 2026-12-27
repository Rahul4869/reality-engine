// PAINTED: a row whose picture is painted, not staged. "painted": {"file": "a.png"} or {"layers": [back, .., front with alpha]}, "move": hold | push | pull | parallax | shake | whip (one or a list), "from" / "to": [x, y, zoom] (x, y = the point of the picture looked at, 0 to 1),
// "hit": the second of the blow, "at": [x, y] where it lands, "lines": true = speed lines at the beginning too, "effects": false = nothing drawn on top, "note": {"text", "at": [x, y, w, h], "tilt": degrees} = our own words on its paper.
// The files lie in the folder STAGE_PAINTED names (draw.mjs hands them out), never in the repository. A file that is missing: the row's own stage picture is drawn and the notes say so. Pure in t: every browser draws the same frame.
import { fit, font } from './insert.js';
const INK = '#170f1c', GOLD = '#ffd21f', WHITE = '#fffdf2', PI = Math.PI, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, u) => a + (b - a) * u, rnd = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const MARGIN = 1.06, FAR = 0.45, WHIP_S = 0.2, WAYS = { hold: [[0.5, 0.5, 1], [0.5, 0.5, 1.05]], push: [[0.5, 0.5, 1], [0.5, 0.5, 1.28]], pull: [[0.5, 0.5, 1.3], [0.5, 0.5, 1]], parallax: [[0.42, 0.5, 1.12], [0.58, 0.5, 1.15]] };
export const files = p => p.layers || [p.file];
// the files of every painted row (get(name) = the picture or null); a row that has them all is no held or protected one: a painting never stands
export async function load(shots, get, lack) { const all = {}; return Promise.all(shots.map(async s => { if (!s.painted) return null; const L = [];
  for (const n of files(s.painted)) { const x = await (all[n] ||= get(n)); if (!x) { lack(`row ${s.row ?? shots.indexOf(s)}: ${n}`); delete s.painted; return null; } L.push(x); } delete s.held; delete s.protect; return L; })); }
export function draw(g, W, H, p, L, t, d, n = 0) {
  const moves = [].concat(p.move || 'push'), way = WAYS[moves.find(m => WAYS[m])] || WAYS.hold, a = p.from || way[0], b = p.to || way[1], fast = moves.includes('push') || moves.includes('pull');
  const u = clamp(t / Math.max(d, 0.04)), e = fast ? 0.75 * (1 - Math.exp(-t / 0.14)) + 0.25 * u : u, hit = Number.isFinite(p.hit) ? p.hit : moves.includes('shake') ? 0 : null, s = hit === null ? -1 : t - hit + 1e-6, on = s >= 0, small = Math.min(W, H) / 1080;
  const power = on ? Math.exp(-s / 0.12) * (moves.includes('shake') ? 1.4 : 1) : 0, sx = 34 * small * power * Math.cos(s * 58), sy = 24 * small * power * Math.cos(s * 47 + 0.9), z = lerp(a[2], b[2], e) + 0.07 * power, x = lerp(a[0], b[0], e), y = lerp(a[1], b[1], e);
  const in5 = moves.includes('whip') && t < WHIP_S - 1e-6 ? 1 - t / WHIP_S : 0, times = in5 ? 3 + Math.round(6 * in5) : 1; let front = null;
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.fillStyle = INK; g.fillRect(0, 0, W, H);
  L.forEach((im, i) => { const k = L.length > 1 ? lerp(FAR, 1, i / (L.length - 1)) : 1, c = Math.max(W / im.width, H / im.height) * MARGIN * Math.max(1, 1 + (z - 1) * k), w = im.width * c * (1 + 2.2 * in5), h = im.height * c;
    const left = clamp(W / 2 - (0.5 + (x - 0.5) * k) * w + sx * k, W - w, 0), top = clamp(H / 2 - (0.5 + (y - 0.5) * k) * h + sy * k, H - h, 0);
    for (let j = 0; j < times; j++) { g.globalAlpha = 1 / (j + 1); g.drawImage(im, times > 1 ? clamp(left + (j / (times - 1) - 0.5) * W * 0.5 * in5, W - w, 0) : left, top, w, h); } g.globalAlpha = 1; front = [left, top, w, h]; });
  const at = (px, py) => [front[0] + px * front[2], front[1] + py * front[3]];
  if (p.note?.text && !in5) { const q = p.note, [cx, cy] = at(q.at[0], q.at[1]), w = q.at[2] * L.at(-1).width, h = q.at[3] * L.at(-1).height, k = front[2] / L.at(-1).width; g.save(); g.translate(cx, cy); g.rotate((q.tilt || 0) * PI / 180); g.scale(k, k); const { px, lines: rows } = fit(g, q.text, w * 0.94, h * 0.94, h * 0.6); g.font = font(px); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = INK; rows.forEach((r, i) => g.fillText(r, 0, (i - (rows.length - 1) / 2) * px * 1.04)); g.restore(); }
  if (p.effects === false) return; const f = Math.round(t * 25), c = at(...(p.at || [0.5, 0.5])), wedge = (r0, r1, ang, wide, col) => { g.beginPath(); g.moveTo(c[0] + Math.cos(ang) * r0, c[1] + Math.sin(ang) * r0); for (const v of [-wide, wide]) g.lineTo(c[0] + Math.cos(ang + v) * r1, c[1] + Math.sin(ang + v) * r1); g.closePath(); g.fillStyle = col; g.fill(); };
  const far = Math.hypot(W, H), rays = (life, seed) => { for (let i = 0; i < 26; i++) { const r = rnd(seed + i * 3.7 + (f >> 1) * 11.3); wedge(far * lerp(0.3, 0.5, r) * (1 + 0.5 * life), far, (i + r) / 26 * 2 * PI, 0.006 + 0.012 * rnd(seed + i), i % 3 ? WHITE : INK); } };
  if (on && s < 0.28) rays(s / 0.28, n * 5 + 1); else if (p.lines && t < 0.32) rays(t / 0.32, n * 5 + 2);
  if (on && s < 0.4) { const q = s / 0.4, o = 1 - (1 - q) ** 3, R = lerp(50, 760, o) * small; g.globalAlpha = 1 - q * q;
    for (const [col, lw] of [[INK, 34], [GOLD, 22], [WHITE, 8]]) { g.beginPath(); g.arc(c[0], c[1], R, 0, 2 * PI); g.strokeStyle = col; g.lineWidth = lw * small * (1 - 0.7 * q); g.stroke(); }
    for (let i = 0; i < 14; i++) { const ang = (i + rnd(n * 9 + i)) / 14 * 2 * PI, r = lerp(40, 300 + 380 * rnd(n * 7 + i * 2.3), o) * small, l = (90 * (1 - q) + 14) * small, w = 9 * small * (1 - 0.6 * q); g.beginPath(); g.moveTo(c[0] + Math.cos(ang) * r, c[1] + Math.sin(ang) * r); g.lineTo(c[0] + Math.cos(ang) * (r + l), c[1] + Math.sin(ang) * (r + l)); g.lineCap = 'round'; g.strokeStyle = INK; g.lineWidth = w * 2; g.stroke(); g.strokeStyle = i % 2 ? GOLD : WHITE; g.lineWidth = w; g.stroke(); }
    g.globalAlpha = 1; }
  if (on && s < 0.04) { g.fillStyle = 'rgba(255,253,242,0.5)'; g.fillRect(0, 0, W, H); }
}
