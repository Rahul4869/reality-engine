// SHOT: the words of a paper's row (whatifs/stagerows.py) as sums: where the camera stands, which way a person turns, what he does when, when his mouth moves. No drawing here, so node alone can prove it (tests/test_stageshot.py).
export const clamp = (x, a = 0, b = 1) => Math.min(Math.max(x, a), b), turnTo = a => Math.atan2(Math.sin(a), Math.cos(a)), ease = k => { k = clamp(k); return k * k * (3 - 2 * k); };
// what a size shows: [height of the picture in metres, the height it looks at, lens]
export const SIZES = { eyes: [0.34, 1.51, 20], face: [0.72, 1.47, 24], waist: [1.2, 1.28, 30], whole: [2.1, 0.92, 34], thing: [0.55, null, 26] };
const flat = (a, b) => Math.hypot(a[0] - b[0], a[2] - b[2]), near = (p, a, b) => { const dx = b[0] - a[0], dz = b[2] - a[2], k = clamp(((p[0] - a[0]) * dx + (p[2] - a[2]) * dz) / (dx * dx + dz * dz || 1)); return Math.hypot(p[0] - a[0] - k * dx, p[2] - a[2] - k * dz); };
// cam = {view, on, size, move}; people = {name: {x, z, to: {x, z}}}; things = {name: [x, y, z]}; k = 0 to 1 of the shot; now = where the one it is on stands now (for "follow")
export function camera(cam, views, people, things, asp, k = 0, now = null) {
  const v = views[cam.view] || views.front, S = SIZES[cam.size], who = cam.on === 'all' ? Object.keys(people) : people[cam.on] ? [cam.on] : [], thing = !who.length && things[cam.on];
  if (!S || (!who.length && !thing)) return { p: [...v.p], look: [...v.look], fov: v.fov };
  let [h, y, fov] = who.length ? SIZES[cam.size === 'thing' ? 'waist' : cam.size] : SIZES.thing; if (thing) y = thing[1];
  const pts = thing ? [[thing[0], y, thing[2]]] : who.flatMap(n => { const m = people[n], a = [[m.x, y, m.z]]; if (m.to && cam.move !== 'follow') a.push([m.to.x, y, m.to.z]); return a; });
  const mid = i => (Math.min(...pts.map(p => p[i])) + Math.max(...pts.map(p => p[i]))) / 2, c = [mid(0), y, mid(2)], K = ease(k); let zoom = 1, swing = 0;
  if (cam.move === 'push_in') zoom = 1 - 0.28 * K; else if (cam.move === 'pull_back') zoom = 0.68 + 0.32 * K; else if (cam.move === 'round') swing = -0.3 + 0.6 * K;
  const base = Math.atan2(v.p[0] - c[0], v.p[2] - c[2]), P = Object.values(views).map(w => w.p), X = P.map(p => p[0]), box = [Math.min(...X) - 0.3, Math.max(...X) + 0.3, 0.3, Math.max(...P.map(p => p[2])) + 0.1];
  const others = Object.entries(people).filter(([n]) => !who.includes(n)).map(([, m]) => [m.x, 0, m.z]);
  const at = a => { const r = [Math.cos(a), -Math.sin(a)], wide = Math.max(...pts.map(p => Math.abs((p[0] - c[0]) * r[0] + (p[2] - c[2]) * r[1]))), deep = Math.max(...pts.map(p => (p[0] - c[0]) * Math.sin(a) + (p[2] - c[2]) * Math.cos(a)));
    const H = pts.length > 1 ? Math.max(h, (2 * wide + 0.7) / asp * 1.12) : h; let d = H * zoom / 2 / Math.tan(fov * Math.PI / 360) + (pts.length > 1 ? deep : 0);
    let m = d; for (const [i, s] of [[0, Math.sin(a)], [2, Math.cos(a)]]) { const lim = s > 0 ? box[i ? 3 : 1] : box[i ? 2 : 0]; if (Math.abs(s) > 1e-6) m = Math.min(m, Math.max((lim - c[i]) / s, 0.4)); }      // the room ends here: nearer, with a wider lens, the picture stays the same
    return { p: [c[0] + m * Math.sin(a), 0, c[2] + m * Math.cos(a)], fov: clamp(m < d ? 2 * Math.atan(H * zoom / 2 / Math.max(m - (pts.length > 1 ? deep : 0), 0.3)) * 180 / Math.PI : fov, 8, 75) }; };
  const beside = a => { let m = 9; who.forEach((n, i) => who.slice(i + 1).forEach(o => { m = Math.min(m, Math.abs((people[n].x - people[o].x) * Math.cos(a) - (people[n].z - people[o].z) * Math.sin(a))); })); return m; };      // how far two people of the picture stand apart across it
  let best = null; for (const o of [0, 0.3, -0.3, 0.6, -0.6, 0.9, -0.9, 1.2, -1.2]) { const q = at(base + o + swing), gap = Math.min(9, ...others.map(m => near(m, c, q.p))), score = Math.min(gap, 0.42) + Math.min(beside(base + o + swing), 0.75) - Math.abs(o) * 0.02; if (!best || score > best.score + 1e-9) best = { ...q, score }; }
  const high = thing ? y + 0.12 * flat(c, best.p) : cam.size === 'whole' ? 1.3 : cam.size === 'waist' ? 1.42 : y + 0.02, out = { p: [best.p[0], high, best.p[2]], look: c, fov: best.fov };
  if (who.length > 1) {      // no head is cut: the lens opens until the top of each is inside; where it can open no further the picture looks higher
    const f = [0, 1, 2].map(i => out.look[i] - out.p[i]), L = Math.hypot(f[0], f[2]), top = () => Math.max(...pts.map(p => { const u = ((p[0] - out.p[0]) * f[0] + (p[2] - out.p[2]) * f[2]) / L; return Math.atan2(1.88 - out.p[1], Math.max(u, 0.2)); })), up = Math.atan2(f[1], L);
    const need = top() - up, half = Math.min(37.5, Math.max(out.fov / 2, need * 180 / Math.PI * 1.04)); out.fov = 2 * half; const over = need - half * Math.PI / 180 * 0.97; if (over > 0) out.look = [c[0], out.p[1] + L * Math.tan(up + over), c[2]];
  }
  if (cam.move === 'follow' && now && who.length === 1) { const dx = now.x - c[0], dz = now.z - c[2]; out.look = [c[0] + dx, y, c[2] + dz]; out.p = [clamp(out.p[0] + dx, box[0], box[1]), high, clamp(out.p[2] + dz, box[2], box[3])]; }
  return out;
}
// How far a body may stand away from the camera before its face is lost; the wider the picture, the more
const AWAY = { eyes: 0.6, face: 0.7, waist: 1.15, whole: 2.0 }, SEEN = { eyes: 0.5, face: 0.9, waist: 1.25, whole: 2.4 };      // the body; the face itself
// s = {x, z, yaw} where he stands; faces = "you", null or a name whose place is target; returns {body, head, eyes}: turns in radians (head and eyes on top of the body's)
export function turned(s, faces, target, c, size) {
  const you = Math.atan2(c.p[0] - s.x, c.p[2] - s.z), most = SEEN[size] ?? Math.PI, lim = AWAY[size] ?? Math.PI, look = faces === 'you' ? you : target ? Math.atan2(target[0] - s.x, target[2] - s.z) : s.yaw, want = you + clamp(turnTo(look - you), -most, most);
  const from = faces === 'you' ? you + clamp(turnTo(s.yaw - you), -0.35, 0.35) : s.yaw + turnTo(want - s.yaw) * 0.85, body = you + clamp(turnTo(from - you), -lim, lim), rest = turnTo(want - body), head = clamp(rest, -1.05, 1.05);
  return { body, head: Math.abs(rest) > 2.2 ? 0 : head, eyes: Math.abs(rest) > 2.2 ? 0 : clamp(rest - head, -0.6, 0.6) };
}
// For each shot, for each of its people: the pieces of what he does, [{action, face, faces, target, holds, spot, to_spot, at: second of the scene from which it holds, t0: second the deed began, d: its seconds}]. A deed that goes on over a cut keeps its beginning.
export function deeds(shots, fps) {
  const S = shots.map(s => s.who.map((p, i) => { const a = s.from / fps, b = s.to / fps, out = [{ ...p, at: a, t0: a, end: b }];
    for (const x of (s.beats || []).filter(x => (x.who || 0) === i).sort((m, n) => m.at - n.at)) { const l = out[out.length - 1], at = a + x.at * (b - a), n = { ...l, face: x.face || l.face, faces: x.faces || l.faces, at };
      if (x.action && x.action !== l.action) { l.end = at; Object.assign(n, { action: x.action, t0: at, end: b, spot: l.to_spot || l.spot, to_spot: null }); } out.push(n); }
    return out; }));
  const same = (p, q) => p.person === q.person && p.action === q.action && p.spot === q.spot && (p.to_spot || null) === (q.to_spot || null) && (p.target || null) === (q.target || null);
  S.forEach((s, i) => s.forEach(g => { const l = i && S[i - 1].map(x => x[x.length - 1]).find(x => same(x, g[0])); if (l) { const old = g[0].t0; g.forEach(x => { if (x.t0 === old) x.t0 = l.t0; }); } }));
  const end = {}, id = p => [p.person, p.action, p.spot, p.to_spot, p.t0].join('|'); S.flat(2).forEach(p => { end[id(p)] = Math.max(end[id(p)] || 0, p.end); }); S.flat(2).forEach(p => { p.d = +(end[id(p)] - p.t0).toFixed(4); delete p.end; }); return S;
}
// 0 to 1 inside the word this person is saying at t, else null
export function word(said, person, t) { const w = said.find(w => w.who === person && t >= w.t0 && t < w.t1); return w ? (t - w.t0) / (w.t1 - w.t0) : null; }
