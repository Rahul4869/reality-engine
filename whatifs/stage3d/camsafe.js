// THE CAMERA NEVER STANDS IN OR BEHIND A WALL, A THING OR A BODY. Every shot's camera, old move or new, is walked along its whole path with rays. A clean path is left exactly as it was. Where
// something is in the way, the nearest free side (turn, then higher, then nearer with a wider lens) is taken, one way for the whole shot. What is still not to be seen is counted: S.hidden (seconds).
import * as THREE from 'three';
import { Solids, bigThings } from './upright.js';
const V = (...a) => new THREE.Vector3(...a), R = Math.PI / 180, cl = (x, a, b) => Math.max(a, Math.min(b, x));
const SIX = [V(0.16, 0, 0), V(-0.16, 0, 0), V(0, 0.16, 0), V(0, -0.16, 0), V(0, 0, 0.16), V(0, 0, -0.16)];
const TURNS = [0, 22, -22, 45, -45, 70, -70, 100, -100, 135, -135, 180], LIFTS = [0, 12, 25], NEAR = [1, 0.75, 0.55, 0.38];
const WAYS = TURNS.flatMap(d => LIFTS.flatMap(e => NEAR.map(k => ({ d, e, k, cost: Math.abs(d) / 60 + e / 14 + (1 - k) * 3 })))).sort((a, b) => a.cost - b.cost).slice(1);
// how near x comes to the piece a-b, and where along it
const off = (x, a, b) => { const d = b.clone().sub(a), k = cl(x.clone().sub(a).dot(d) / (d.lengthSq() || 1), 0, 1); return [x.distanceTo(a.clone().addScaledVector(d, k)), k]; };

export function safeCam(w, S, cam, members) {
  S.hidden = 0; if (S.cam?.move === 'scope') return cam;
  const name = o => String(o).split('.')[0], on = [S.cam?.on ?? S.people?.[0]].flat().filter(Boolean);
  const walls = (w.walls ||= {})[S.pl] ||= new Solids(w.place(S.pl).group), things = bigThings(w, S);
  const G = w.place(S.pl).ground || (() => 0), T = S.b - S.a, n = cl(Math.ceil(T / 0.1), 4, 60), step = T / n;
  const who = m => w.items?.[m] ? m : null, body = (m, t) => { const P = w.pose(m, t); return P && { head: w.head(P), hip: V(...P.hip) }; };
  // what the lens must see at each moment: the person or the thing of "on" (a travel or a whip goes from the first to the second)
  const ways = {}, shots = [];
  for (let i = 0; i <= n; i++) {
    const t = Math.min(S.b - 1 / 30, S.a + i * step + 0.01), u = i / n, o = on.length > 1 ? (u < 0.35 ? on[0] : u > 0.65 ? on[1] : null) : on[0];
    let tg = null, man = null, thing = null;
    if (o) { const m = name(members(name(o))[0] ?? o); if (who(m)) { man = m; tg = body(m, t)?.head; } else { thing = name(o); try { tg = (ways[o] ||= w.way(S, o, 'full', 0.3))(t); } catch { tg = null; } } }
    const others = (S.people || []).filter(k => k !== man && who(k)).map(k => body(k, t)).filter(Boolean);
    // a thing that holds his head (the car he sits in, the boat) never counts as standing before him
    const before = things.filter(x => x.n !== thing && !(man && tg && x.box.containsPoint(tg)));
    shots.push({ t, tg, man, others, before });
  }
  const look = (q, c, prev) => {
    const p = V(...c.p); let hard = 0, hid = 0;
    if (prev && !walls.free(prev, p, 0.02)) hard += 4;                                   // through a wall
    if (SIX.some(d => !walls.free(p, p.clone().add(d), 0.001))) hard += 1;                // in or against something
    for (const o of q.others) { const feet = o.hip.clone().add(V(0, -0.85, 0)); if (off(p, feet, o.head)[0] < 0.32) hard += 4; }
    if (q.tg) {
      const skip = q.man ? 0.30 : 0.6;
      if (!walls.free(q.tg, p, skip) || q.before.some(x => !x.s.free(q.tg, p, skip))) { hard += 3; hid = 1; }
      else if (q.man) for (const o of q.others) for (const [x, r] of [[o.head, 0.17], [o.hip.clone().lerp(o.head, 0.5), 0.22]]) { const [d, k] = off(x, p, q.tg); if (k > 0.08 && k < 0.92 && d < r) { hid = 1; break; } }
    }
    return { hard, hid, p };
  };
  const moved = (c, q, way) => {
    const l = V(...c.l), r = V(...c.p).sub(l), D = r.length() || 1e-3, az = Math.atan2(r.x, r.z) + way.d * R, el = cl(Math.asin(cl(r.y / D, -1, 1)) + way.e * R, -1.4, 1.45), far = Math.max(0.45, D * way.k), k = far / D;
    const p = V(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)).multiplyScalar(far).add(l), fov = k < 0.999 ? Math.min(Math.max(c.fov, 60), 2 * Math.atan(Math.tan(c.fov * R / 2) / k) / R) : c.fov;
    const was = w.S; w.S = S; const out = w.safe({ ...c, p, l, fov }, G); w.S = was; return out;
  };
  const walk = (way, stop) => {
    let hard = 0, hidden = 0, prev = null;
    for (const q of shots) { const c = way ? moved(cam(q.t), q, way) : cam(q.t), r = look(q, c, prev); hard += r.hard; hidden += r.hid; prev = r.p; if (hard + hidden >= stop) break; }
    return { hard, hidden: hidden * step };
  };
  const first = walk(null, Infinity);
  if (!first.hard && first.hidden <= 0.3) { S.hidden = first.hidden; return cam; }
  let best = { way: null, score: first.hard + first.hidden / step, hidden: first.hidden };
  for (const way of WAYS) { const r = walk(way, best.score), score = r.hard + r.hidden / step; if (score < best.score) { best = { way, score, hidden: r.hidden }; if (!r.hard && r.hidden <= 0.3) break; } }
  S.hidden = best.hidden; if (!best.way) return cam;
  S.camMoved = best.way; return t => moved(cam(t), null, best.way);
}
