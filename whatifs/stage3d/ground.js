// GROUND of the wide winter street. No import, so that bodies, things and checks can all stand on it.
// Metres; x across the street (his kerb -45, the friend's +45: a hundred yards), z along it (the end house with the rifle at +75), y up.
// THE CAMBER: the road is a low roof, CROWN metres higher in the middle (x = 0) than at either kerb, two in a hundred, as real streets are.
// It is a roof with a rounded ridge, not a bow: so a thing that stops SHORT of the middle really goes back, and one that is over it goes on.
export const KERB = 45, STEP = 0.16, CROWN = 0.90, ROUND = 2.2;      // STEP: how high the kerb and the pavement lie
const K0 = Math.sqrt(KERB * KERB + ROUND * ROUND) - ROUND;
const sm = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
const along = z => (1 - sm(50, 70, z)) * sm(-196, -170, z);          // flat again before the end house and at the far end
export const camber = (x, z = 0) => Math.abs(x) >= KERB ? 0 : CROWN * along(z) * (1 - (Math.sqrt(x * x + ROUND * ROUND) - ROUND) / K0);
// where a foot, a hand or a thing lies. Snow heaped up is not ground: see RIDGE and HEAPS in places_street.js
export const ground = (x, z = 0) => Math.abs(x) >= KERB ? STEP : camber(x, z);
// rise per metre towards +x: + = uphill going to the friend
export const slope = (x, z = 0) => Math.abs(x) >= KERB ? 0 : -CROWN * along(z) * x / Math.sqrt(x * x + ROUND * ROUND) / K0;
export const normal = (x, z = 0) => { const s = slope(x, z), l = Math.hypot(s, 1); return [-s / l, 1 / l, 0]; };
// ---------- what the camber does to a thing that is let go: boat (steel on ice), orange, a body on its back
// MU = how much the ice holds it back. Each is less than the slope, so what stops turns round by itself.
export const MU = { boat: 0.008, orange: 0.006, body: 0.10 };
const G = 9.81, DT = 1 / 240;
// coast({ x, v, mu, len }) -> { x(t), v(t), turn: [second, x] where it stood still, over: second it passed the middle, end: [second, x] }
// it is stopped by the kerbs (half = half its length) or when the ice holds it
export function coast({ x, v, mu = MU.boat, len = 60, half = 0, pull = null, z = 0 }) { const X = [x], Vv = [v]; let turn = null, over = null, end = null, n = Math.ceil(len / DT);
  for (let i = 1; i <= n; i++) { const t = i * DT; let a = -G * slope(x, z) + (pull ? pull(t, x, v) : 0); const hold = G * mu; if (Math.abs(v) < 1e-4 && Math.abs(a) <= hold) { v = 0; a = 0; if (!end) end = [t, x]; } else { const s = Math.abs(v) > 1e-4 ? Math.sign(v) : Math.sign(a), w = v + (a - s * hold) * DT; if (v !== 0 && Math.sign(w) !== Math.sign(v)) { if (!turn) turn = [t, x]; v = 0; } else v = w; }
    const x1 = x + v * DT; if (!over && Math.sign(x1) !== Math.sign(x) && x !== 0) over = t; x = x1; const lim = KERB - half; if (Math.abs(x) >= lim && Math.sign(v) === Math.sign(x)) { x = Math.sign(x) * lim; v = 0; if (!end) end = [t, x]; } X.push(x); Vv.push(v); }
  const at = (L, t) => { const k = Math.min(Math.max(t / DT, 0), n - 1e-6), i = k | 0; return L[i] + (L[i + 1] - L[i]) * (k - i); }; return { x: t => at(X, t), v: t => at(Vv, t), turn, over, end: end || [len, x] }; }
// the push that lets it stop exactly at `stop` (which lies before the middle on its own side)
export function push(from, stop, mu = MU.boat) { let a = 0, b = 20; for (let i = 0; i < 40; i++) { const v = (a + b) / 2, c = coast({ x: from, v: v * Math.sign(stop - from), mu, len: 40 }), e = c.over ? null : (c.turn || c.end)[1]; if (e === null || (stop - e) * Math.sign(stop - from) < 0) b = v; else a = v; } return a; }
