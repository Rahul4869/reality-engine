// MOTION4: deeds from KEY POSES picked out of recordings (mocap_keys.js). The solver: each key is reached by its own move; the moves are laid one on
// another (so nothing ever jumps): a held wind-up and a fast stroke, a small overshoot that settles, forearm / hand / head 1 to 3 frames late,
// planted feet that do not move at all, a lifted arc for a foot that does.  k(t) below: 0 = still at the old pose, 1 = at the new one.
import { KEYS } from './mocap_keys.js'; import { clamp, lerp, E } from './motion.js';
const f = n => n / 25, S = Math.sin, C = Math.cos, PI = Math.PI;
const io = x => E.io(clamp(x)), out3 = x => E.out3(clamp(x));
// o = how much of the overshoot this part takes (torso little, forearm much)
function moveK(t, key, prev, o) {
  const T = f(Math.max(key.mv, 1)), end = key.t, from = Math.max(end - T, prev.t), dur = Math.max(end - from, 1 / 50);
  if (key.e === 'hit') { const W = Math.max(from - f(6), prev.t - f(1)), back = from > W + 1e-6 ? -0.16 * io((t - W) / Math.min(f(4), from - W)) : 0;
    if (t < from) return back; const b = from > W + 1e-6 ? -0.16 : 0, top = 1 + 0.10 * o; if (t < end) return lerp(b, top, out3((t - from) / dur)); return lerp(top, 1, io((t - end) / f(5))); }
  if (key.e === 'stroke') { if (t < from) return 0; const top = 1 + 0.08 * o; if (t < end) return top * out3((t - from) / dur); return lerp(top, 1, io((t - end) / f(5))); }
  if (key.e === 'arrive') { if (t < from) return 0; if (t >= end) return 1; const x = (t - from) / dur - 1; return 1 + (1 + 1.4 * o) * x * x * x + (1.4 * o) * x * x; }
  const drift = from - prev.t > f(3) ? 0.04 : 0;                        // a moving hold: it creeps towards the next pose
  if (t < from) return drift * clamp((t - prev.t) / (from - prev.t || 1));
  const x = (t - from) / dur; return key.e === 'in' ? lerp(drift, 1, clamp(x) ** 2) : lerp(drift, 1, io(x)); }
function layer(keys, t, get, o = 1) {
  let v = get(keys[0]); v = Array.isArray(v) ? [...v] : v;
  for (let i = 1; i < keys.length; i++) { const k = moveK(t, keys[i], keys[i - 1], o); if (!k) continue; const a = get(keys[i - 1]), b = get(keys[i]); if (Array.isArray(v)) for (let j = 0; j < v.length; j++) v[j] += (b[j] - a[j]) * k; else v += (b - a) * k; }
  return v; }
const unit = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); };
// one arm from two directions in the chest's own axes (upper arm u, forearm w) to the figure's numbers
// A HAND never goes into the chest: where the two bones would put it inside, the forearm turns until it lies on the front of the coat
function clear(u, w, k) { for (let i = 0; i < 2; i++) { const E_ = [k * 0.144 + 0.265 * u[0], 0.201 + 0.265 * u[1], 0.265 * u[2]], h = [E_[0] + 0.295 * w[0], E_[1] + 0.295 * w[1], E_[2] + 0.295 * w[2]], x = h[0] / 0.165;
    const on = clamp((0.31 - h[1]) / 0.06) * clamp((h[1] + 0.06) / 0.06) * clamp((1 - Math.abs(x)) / 0.2), front = 0.135 * Math.sqrt(Math.max(1 - x * x, 0)); if (!on || h[2] >= front) return w; h[2] += (front - h[2]) * on; w = unit([h[0] - E_[0], h[1] - E_[1], h[2] - E_[2]]); } return w; }
function arm(u, w, k) { u = unit(u); w = unit(w); const least = 0.17 * clamp(1 - u[2] / 0.6); if (k * u[0] < least) u = unit([k * least, u[1], u[2]]); /* our coats are wider than a person: a hanging elbow stays outside */ w = clear(u, w, k); const o = Math.asin(clamp(k * u[0], -1, 1)), sw = Math.atan2(u[2], -u[1]), d = clamp(u[0] * w[0] + u[1] * w[1] + u[2] * w[2], -1, 1), el = Math.acos(d);
  const h = unit([w[0] - u[0] * d, w[1] - u[1] * d, w[2] - u[2] * d]); h[0] *= k; const m = clamp((el - 0.2) / 0.5) * clamp(((h[2] * 0.90 + h[1] * 0.31 - h[0] * 0.31) + 0.75) / 0.6) /* an elbow never bends backwards: the bend side cannot flip */, hint = unit([lerp(-0.35, h[0], m), lerp(0.35, h[1], m), lerp(1, h[2], m)]);
  return { sw, out: o, el: clamp(el, 0.34, 2.55), hint, palm: [-1, 0, 0.15] }; }
// the foot: it moves only inside its move; when it moves more than 3 cm it is lifted
function foot(keys, t, n, fr) {
  const v = [...keys[0][n]]; let lift = 0, tip = 0;
  for (let i = 1; i < keys.length; i++) { const a = keys[i - 1][n], b = keys[i][n], end = keys[i].t, from = Math.max(end - f(Math.max(keys[i].mv, 5)), keys[i - 1].t), x = clamp((t - from) / Math.max(end - from, 1 / 50)); if (x <= 0) continue; const k = E.io(x); for (let j = 0; j < 5; j++) v[j] += (b[j] - a[j]) * k;
    if (x < 1 && Math.hypot(b[0] - a[0], b[2] - a[2]) > 0.03) { lift += 0.065 * S(PI * x); tip += 0.35 * S(PI * x); } }
  return fr([v[0], Math.max(v[1], 0) + lift, v[2]], v[3], v[4] + tip); }
// keys are stored where the recording was stood in our room; a deed lays them from the person's own start
export const START = name => { const k = KEYS[name][0]; return { x: k.x, z: k.z, yaw: k.yaw }; };
export function player(set, c, shapes) {
  const keys = KEYS[set], k0 = keys[0], dyaw = c.from.yaw - k0.yaw, cs = C(dyaw), sn = S(dyaw);
  const place = (x, z) => { const dx = x - k0.x, dz = z - k0.z; return [c.from.x + dx * cs + dz * sn, c.from.z - dx * sn + dz * cs]; };
  const fr = (p, yaw, pitch) => { const [x, z] = place(p[0], p[2]); return { p: [x, p[1], z], yaw: yaw + dyaw, pitch, toe: pitch > 0 ? Math.min(pitch * 0.8, 0.7) : pitch }; };
  const parts = {}; for (const s of 'LR') parts[s] = [...keys].reverse().find(k => k.grab && k.grab[s])?.grab[s][0] || null;
  const fn = t => {
    const lag = n => t - f(n), num = (n, l = 0, o = 0.6) => layer(keys, lag(l), k => k[n] ?? 0, o), vec = (n, l, o) => layer(keys, lag(l), k => k[n], o);
    const jit = clamp(num('jit'), 0, 1.2), j = Math.abs(S(PI * 5.2 * t)) * (0.6 + 0.4 * S(t * 3.1 + 1));
    const [x, z] = place(num('x'), num('z'));
    const P = { x, z, yaw: num('yaw') + dyaw, dy: clamp(num('dy', 0, 1), -0.34, 0.05) - 0.008 * jit * j, lean: num('lean', 0, 1) + 0.04 * jit * (j - 0.5), side: num('side'), tw: num('tw'),
      hipYaw: num('hipYaw'), roll: num('roll'), hipP: num('hipP'), hp: num('hp', 2, 1.2) + 0.05 * jit * S(PI * 5.2 * (t - f(2))), hy: num('hy', 2, 1.2), hr: num('hr', 3, 1.4),
      shrug: num('shrug', 1, 1) + 0.3 * jit * j, neck: 0, jut: 0, sx: 0, shake: [0, 0], breath: 0,
      fL: foot(keys, t, 'ftL', fr), fR: foot(keys, t, 'ftR', fr) };
    for (const s of ['L', 'R']) { const k = s === 'L' ? 1 : -1, u = vec('u' + s, 0.5, 1), w = vec('f' + s, 1.5, 1.8), was = unit(vec('f' + s, 3.5, 1.8)), now = unit(w);
      P['a' + s] = arm(u, w, k); P['a' + s].wr = 0.3 * clamp(Math.hypot(now[0] - was[0], now[1] - was[1], now[2] - was[2]) * 1.6);
      const G = n => shapes[n] || shapes.relax; P['g' + s] = { curl: layer(keys, lag(2.5), key => G(key['g' + s]).curl, 0), spread: layer(keys, lag(2.5), key => G(key['g' + s]).spread, 0) };
      const w8 = clamp(layer(keys, t, key => (key.grab && key.grab[s] ? key.grab[s][1] : 0), 0)); if (parts[s] && w8 > 0.001) { (P.grab || (P.grab = {}))[s] = { part: parts[s], w: w8 }; } }
    return P; };
  fn.raw = 1; fn.total = keys[keys.length - 1].t + 0.3; return fn; }
// the walk's recorded upper body: 8 poses over two steps, smoothed round the loop
export function cycle(phase, get) { const K = KEYS.walk_rec.keys, n = K.length, i = Math.floor(phase), u = phase - i, at = j => get(K[((j % n) + n) % n]), a = at(i - 1), b = at(i), c = at(i + 1), d = at(i + 2);
  const cr = (p, q, r, s) => 0.5 * (2 * q + (r - p) * u + (2 * p - 5 * q + 4 * r - s) * u * u + (3 * q - p - 3 * r + s) * u * u * u); return Array.isArray(b) ? b.map((_, k) => cr(a[k], b[k], c[k], d[k])) : cr(a, b, c, d); }
export const armOf = arm; export { KEYS };
