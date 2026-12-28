// SHOT: the words of a paper's row (whatifs/stagerows.py) as sums: where the camera stands, which way a person turns, what he does when, when his mouth moves. No drawing here, so node alone can prove it (tests/test_stageshot.py).
import { fromText } from './mouth.js';
export const clamp = (x, a = 0, b = 1) => Math.min(Math.max(x, a), b), turnTo = a => Math.atan2(Math.sin(a), Math.cos(a)), ease = k => { k = clamp(k); return k * k * (3 - 2 * k); };
// what a size shows: [height of the picture in metres, the height it looks at, lens]
export const SIZES = { eyes: [0.34, 1.51, 20], face: [0.92, 1.457, 24], waist: [1.34, 1.27, 30], whole: [2.14, 0.93, 34], thing: [0.55, null, 26] };
// THE UPRIGHT PICTURE (9:16, a scene of a film drawn again as a Short): the same words, framed for a tall frame. UPRIGHT = the picture's height in metres (most: no picture of two is higher, above and below it the room ends); a head's top stands HEADROOM under the upper edge; the right UI_RIGHT stays free.
export const UPRIGHT = { face: 1.25, waist: 1.45, whole: 2.05, thing: 0.68, most: 2.65 }, HEADROOM = 0.15, UI_RIGHT = 120 / 1080, NEAR = 0.86;      // NEAR: so far apart, in metres, stand two who did not fit where the wide film has them
const HEAD = { chin: 1.33, top: 1.88, half: 0.21, eye: 1.493, mouth: 1.37, collar: 1.27 }, EDGE = 0.04, UP_MOST = 0.26, STEP = Math.PI / 12, CUT = Math.PI / 6;      // a standing head in metres (mouth and collar between chin and shoulders); the air at the picture's edges; the camera goes round by 15 degrees; the known 30 degrees between two pictures of one person
export const PLACES = ['low', 'high', 'eyes_of', 'past'];
// WORDS ON THE THING ITSELF (27 Dec 2026): [thing width, thing height, its words' width, its words' height] in metres, as the makers in things.js / things_big.js build them
export const WORD_SIZE = { note: [0.2, 0.15, 0.2, 0.15], pad: [0.15, 0.21, 0.15, 0.21], booklet: [0.105, 0.15, 0.09, 0.13], envelope: [0.24, 0.16, 0.16, 0.045],
  notebook_cover: [0.15, 0.2, 0.132, 0.05], paperStack: [0.21, 0.297, 0.2, 0.28], phone: [0.074, 0.152, 0.066, 0.142], wristphone_case: [0.074, 0.152, 0.066, 0.142],
  photostrip: [0.074, 0.29, 0.06, 0.018], photocamera: [0.44, 0.3, 0.24, 0.26], stopsign: [0.7, 0.7, 0.44, 0.165], sign: [0.5, 0.5, 0.44, 0.165] };
export const plateWhat = thing => ({ sign: 'sign', stopsign: 'sign', phone: 'phone', wristphone_case: 'phone', photostrip: 'photo', photocamera: 'photo', map: 'map', sheetline: 'map' }[thing] || 'note');      // a thing whose words fall back to a plate: the plate's what for it
// the picture that stands at frame n: inside a held stretch of the shot (a big moment) that of its beginning
export const held = (s, n) => { const h = (s.held || []).find(([a, b]) => n >= a && n < b); return h ? h[0] : n; };
// the pictures of held stretches, each drawn once: get(n) = the picture that already stands for frame n, or null; the drawing engine never lays the ink's edges twice alike, so a held picture drawn anew would tremble
export const once = shots => { const kept = {}, key = n => { const s = shots.find(x => n >= x.from && n < x.to), h = s && (s.held || []).find(([a, b]) => n >= a && n < b); return h ? h[0] : null; }; return { get: n => kept[key(n)] ?? null, set: (n, pic) => { const k = key(n); if (k !== null) kept[k] = pic; } }; };
// THE OUT PICTURES: the paper is counted at fps (25); the film is drawn at out a second. Picture k of the film (k counted from the film's first picture; out0 = this paper's first) stands at t = k/out seconds, and its paper frame is floor(t*fps + 1e-6): ref25 is this paper's frame 0 on the film's paper clock. Inside a held stretch the picture stands at the stretch's first frame for all its pictures. {n, t}: n = paper frame in this paper, t = its second in this paper
export const outFrame = (k, fps, out, ref25, out0, frames, shots) => {
  const K = out0 + k, n = Math.min(Math.max(Math.floor(K / out * fps + 1e-6) - ref25, 0), Math.max(frames - 1, 0));
  const s = shots.find(x => n >= x.from && n < x.to) || shots[shots.length - 1], h = s ? (s.held || []).find(([a, b]) => n >= a && n < b) : null;
  return { n, t: h ? h[0] / fps : Math.min(Math.max((K * fps - ref25 * out) / (out * fps), 0), frames / fps) };
};
// THE PROTECTED HOLD: s.protect = [[from frame, to frame, [names; none = everybody]]] in time order (comicstage.py). Inside one the camera's clock stands, and that of each it names; after it they go on from there, so nothing jumps. who = null: the camera
export const paused = (s, t, fps, who = null) => { let lost = 0, done = 0; for (const [a, b, names] of s.protect || []) { if (who && names.length && !names.includes(who)) continue; lost += Math.max(0, Math.min(t, b / fps) - Math.max(a / fps, done)); done = Math.max(done, b / fps); } return t - lost; };
export const stilled = (s, n, who) => (s.protect || []).some(([a, b, names]) => n >= a - 1e-6 && n < b - 1e-6 && (!names.length || names.includes(who)));      // is he held at frame n?
// A CARD IN THE HAND (a note): its words in up to three lines, and how far round it stands. It faces the viewer, upright, so no word is ever seen from behind; null = he has his back to us, then it lies as the hand holds it
export const folded = text => { const w = String(text || '').trim().split(/\s+/).filter(Boolean); if (!w.length) return []; const most = Math.max(...w.map(x => x.length), Math.ceil(w.join(' ').length / Math.min(3, w.length))), out = []; for (const x of w) { const l = out.length - 1; if (l >= 0 && (out[l].length + 1 + x.length <= most || out.length === 3)) out[l] += ' ' + x; else out.push(x); } return out; };
export const cardTurn = (hand, eye, yaw) => { const a = Math.atan2(eye.x - hand.x, eye.z - hand.z); return Math.cos(a - yaw) > -0.2 ? a : null; };
// the slow push in: the picture is so many times wider than its frame at frame n (push = [from, to, how much in all]); it eases in and out and ends on the frame the row names
export const pushed = (s, n) => s.push ? 1 + s.push[2] * (1 - ease((n - s.push[0]) / Math.max(s.push[1] - s.push[0], 1))) : 1;
export const wider = (c, f) => f === 1 ? c : { ...c, fov: 2 * Math.atan(Math.tan(c.fov * Math.PI / 360) * f) * 180 / Math.PI };
// THE WHIP PAN: off = frame from the cut (-4..-1 the last frames of the row before, 0..3 the first of this one); the turn speeds up from rest to the cut and slows to rest after it, eased either way
export const WHIP_FRAMES = 4, WHIP_TURN = 1.15;      // frames each side of the cut; the turn when the other shot stands in another place (its yaw says nothing here)
export function whipProgress(f) { const k = clamp((f + WHIP_FRAMES) / (2 * WHIP_FRAMES)); return k * k * (3 - 2 * k); }
export function whipSpeed(f) { return whipProgress(f + 1) - whipProgress(f); }      // share of the turn in the frame starting f frames from the cut: greatest at the cut, the same either side of it
const whipYaw = c => Math.atan2(c.look[0] - c.p[0], c.look[2] - c.p[2]);
// own = this side's camera (before the cut off < 0, after it off >= 0), other = the camera across the cut or null in another place; join null: own unchanged
export function whipCamera(own, other, off, join, asp = 16 / 9, width = 1920, step = 1) {
  if (!join || !own) return own;
  const sign = join === 'whip_left' ? -1 : 1, s = off + step / 2, yaw = whipYaw(own);
  let amt = WHIP_TURN;
  if (other) { const prev = off < 0 ? yaw : whipYaw(other), next = off < 0 ? whipYaw(other) : yaw; amt = ((sign * (next - prev)) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) || WHIP_TURN; }
  const delta = sign * amt * (off < 0 ? whipProgress(s) : whipProgress(s) - 1), dist = Math.hypot(own.look[0] - own.p[0], own.look[2] - own.p[2]), ny = yaw + delta;
  const speed = whipProgress(off + step) - whipProgress(off), smear = amt * speed / (2 * Math.atan(Math.tan(own.fov * Math.PI / 360) * asp)) * width;      // as long as the camera moves in one drawn picture (step paper frames), in pictures
  return { ...own, look: [own.p[0] + dist * Math.sin(ny), own.look[1], own.p[2] + dist * Math.cos(ny)], amt, speed, smear, whip: { off, sign, amt, speed, smear } };
}
// THE DIVE (camera.join "dive"): off = frame from the cut (-9..-1 the last frames of the row before, 0..8 the first of this one). share = how much of the way to the thing is gone: 0 = the
// row's own camera, 1 in the two frames beside the cut; it gains as whipProgress does, fastest at the cut and alike on both sides
export const DIVE_FRAMES = 9, DIVE_SWING = 12 * Math.PI / 180, DIVE_FILL = 1.3, DIVE_NEAR = 0.35, DIVE_LENS = 0.012;      // the look never swings further; the thing is so many pictures wide and high at the cut; no nearer in metres (a narrower lens does the rest, never under 1.4 degrees: a thing seen edge on is no target)
export function diveProgress(f) { const k = clamp((f + DIVE_FRAMES) / (2 * DIVE_FRAMES)); return k * k * (3 - 2 * k); }
export const diveShare = off => 2 * (off < 0 ? diveProgress(off + 1) : 1 - diveProgress(off));
const add3 = (a, b, k = 1) => [a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2]], dot3 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const axes = (yaw, pitch) => { const f = [Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)], r = [-Math.cos(yaw), 0, Math.sin(yaw)]; return { f, r, u: [-r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1]] }; };
const angles = d => [Math.atan2(d[0], d[2]), Math.atan2(d[1], Math.hypot(d[0], d[2]))];
// [yaw, pitch] the look turns by: these two, shortened to DIVE_SWING between the two directions
export function diveTurn(own, yaw, pitch) { const [y, p] = angles(add3(own.look, own.p, -1)), off = k => Math.acos(clamp(dot3(axes(y, p).f, axes(y + k * yaw, p + k * pitch).f), -1, 1)); let k = 1; while (off(k) > DIVE_SWING + 1e-12) k *= 0.97; return [k * yaw, k * pitch]; }
export function diveSwing(own, t) { const [y, p] = angles(add3(own.look, own.p, -1)), [ty, tp] = angles(add3(t.c, own.p, -1)); return diveTurn(own, turnTo(ty - y), tp - p); }
// t = the thing, a flat four-cornered face {c: its middle, a, b: from the middle to the middle of two sides}; swing = [yaw, pitch] (diveSwing). The thing goes from where it stands in the picture
// to its middle while distance and lens shrink evenly in proportion, so it grows by the same factor at every equal step of share. null = behind the camera or seen edge on
export function diveCamera(own, t, swing, share, asp = 16 / 9) {
  if (!(share > 0)) return own;
  const way = add3(own.look, own.p, -1), [y0, p0] = angles(way), A = axes(y0, p0), B = axes(y0 + swing[0], p0 + swing[1]), v = add3(t.c, own.p, -1), d0 = dot3(v, A.f), t0 = Math.tan(own.fov * Math.PI / 360);
  if (d0 < 0.1) return null;
  const half = (e, k) => Math.max(Math.abs(dot3(t.a, e)), Math.abs(dot3(t.b, e))) / k, K = Math.min(half(B.r, DIVE_FILL * asp), half(B.u, DIVE_FILL)), d1 = Math.min(d0, clamp(K / t0, DIVE_NEAR, Math.max(DIVE_NEAR, 0.6 * d0))), quad = [[1, 1], [-1, 1], [-1, -1], [1, -1]].map(([i, j]) => add3(add3(t.a.map(x => i * x), t.b, j), B.f, d1));
  const fills = tan => { const P = quad.map(q => { const z = dot3(q, B.f); return z > 0.02 ? [dot3(q, B.r) / z / tan / asp, dot3(q, B.u) / z / tan] : null; }); if (P.includes(null)) return false;      // the four corners of a picture of DIVE_FILL lie inside the thing's four
    return [[1, 1], [-1, 1], [-1, -1], [1, -1]].every(([x, y]) => { const s = P.map((a, i) => { const b = P[(i + 1) % 4]; return (b[0] - a[0]) * (y * DIVE_FILL - a[1]) - (b[1] - a[1]) * (x * DIVE_FILL - a[0]); }); return s.every(z => z >= 0) || s.every(z => z <= 0); }); };
  let t1 = Math.min(t0, K / d1); while (t1 > DIVE_LENS && !fills(t1)) t1 *= 0.96;
  if (!(t1 > DIVE_LENS)) return null;
  const s = Math.min(share, 1), d = d0 ** (1 - s) * d1 ** s, tan = t0 ** (1 - s) * t1 ** s, C = axes(y0 + s * swing[0], p0 + s * swing[1]), x = dot3(v, A.r) / d0 / t0 * (1 - s), y = dot3(v, A.u) / d0 / t0 * (1 - s);
  const p = add3(add3(add3(t.c, C.f, -d), C.r, -d * tan * x), C.u, -d * tan * y);      // x, y = where the thing's middle stands in the picture, as a share of half its height
  return { ...own, p, look: add3(p, C.f, Math.hypot(...way)), fov: Math.atan(tan) * 360 / Math.PI };
}
// the cuts of a paper that are dives: [{at: first frame of the row entered, into, out: the row before, in: the row entered}]; a row that lies in another scene file is null and "paper" is that file's paper (comicstage.py)
export function diveCuts(P) {
  const S = P.shots || [], out = S.flatMap((s, j) => s.camera?.join === 'dive' && (j || s.dive_in) ? [{ at: s.from, into: s.camera.into, out: j ? j - 1 : null, in: j, paper: j ? null : s.dive_in.paper || null }] : []), z = S[S.length - 1];
  if (z?.dive_out) out.push({ at: z.to, into: z.dive_out.into, out: S.length - 1, in: null, paper: z.dive_out.paper || null });
  return out;
}
const tall0 = m => (m && m.eye ? m.eye - HEAD.eye : 0);      // so much higher or lower than his are this one's eyes; hair = so much higher stands the hair (a bun)
const flat = (a, b) => Math.hypot(a[0] - b[0], a[2] - b[2]), near = (p, a, b) => { const dx = b[0] - a[0], dz = b[2] - a[2], k = clamp(((p[0] - a[0]) * dx + (p[2] - a[2]) * dz) / (dx * dx + dz * dz || 1)); return Math.hypot(p[0] - a[0] - k * dx, p[2] - a[2] - k * dz); };
const thingPt = t => !t ? null : Array.isArray(t) ? t : (t.middle || t.p || null);
const thingBox = t => !t || Array.isArray(t) ? null : (Number.isFinite(t.height) || Number.isFinite(t.width) ? t : null);
const largeThing = b => !!(b && (b.height || 0) > 0.35);      // up to 0.35 m high: framed as today, whatever its width
function boxMinMax(b) {
  if (b.min && b.max) return [b.min, b.max];
  const m = b.middle || [0, 0, 0], w = (b.width || 0.5) / 2, h = (b.height || 0.5) / 2, dp = (b.depth || b.width || 0.5) / 2;
  return [[m[0] - w, m[1] - h, m[2] - dp], [m[0] + w, m[1] + h, m[2] + dp]];
}
function distToBox(p, b) {
  const [mn, mx] = boxMinMax(b);
  const cx = clamp(p[0], mn[0], mx[0]), cy = clamp(p[1], mn[1], mx[1]), cz = clamp(p[2], mn[2], mx[2]);
  return Math.hypot(p[0] - cx, p[1] - cy, p[2] - cz);
}
// does a large thing in things sit inside the camera or across the line from c.p to pt?
export function thingBlocks(c, pt, things, skip = null) {
  const p = c.p, d = [pt[0] - p[0], pt[1] - p[1], pt[2] - p[2]];
  for (const [n, raw] of Object.entries(things || {})) {
    if (n === skip) continue;
    const b = thingBox(raw);
    if (!largeThing(b)) continue;
    const [mn, mx] = boxMinMax(b);
    const pad = 0.16;
    if (p[0] >= mn[0] - pad && p[0] <= mx[0] + pad && p[1] >= mn[1] - pad && p[1] <= mx[1] + pad && p[2] >= mn[2] - pad && p[2] <= mx[2] + pad) return true;
    let t0 = 0.02, t1 = 0.96, hit = true;
    for (let i = 0; i < 3; i++) {
      if (Math.abs(d[i]) < 1e-9) { if (p[i] < mn[i] || p[i] > mx[i]) { hit = false; break; } }
      else {
        let a = (mn[i] - p[i]) / d[i], e = (mx[i] - p[i]) / d[i];
        if (a > e) [a, e] = [e, a];
        t0 = Math.max(t0, a); t1 = Math.min(t1, e);
        if (t0 > t1) { hit = false; break; }
      }
    }
    if (hit) return true;
  }
  return false;
}
function projBox(c, b, asp) {
  const [mn, mx] = boxMinMax(b);
  const pts = [];
  for (const x of [mn[0], mx[0]]) for (const y of [mn[1], mx[1]]) for (const z of [mn[2], mx[2]]) pts.push([x, y, z]);
  const edges = [[0,1],[2,3],[4,5],[6,7],[0,2],[1,3],[4,6],[5,7],[0,4],[1,5],[2,6],[3,7]];
  const f = [0, 1, 2].map(i => c.look[i] - c.p[i]), fn = Math.hypot(...f) || 1;
  const F = f.map(v => v / fn), w = Math.hypot(F[0], F[2]) || 1e-9, r = [-F[2] / w, F[0] / w], u = [-r[1] * F[1], w, r[0] * F[1]];
  const t = Math.tan(c.fov * Math.PI / 360), nearZ = 0.05;
  const toCam = pt => { const dx = pt[0] - c.p[0], dy = pt[1] - c.p[1], dz = pt[2] - c.p[2]; return [dx * r[0] + dz * r[1], dx * u[0] + dy * u[1] + dz * u[2], dx * F[0] + dy * F[1] + dz * F[2]]; };
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const [i, j] of edges) {
    let a = toCam(pts[i]), e2 = toCam(pts[j]);
    if (a[2] < nearZ && e2[2] < nearZ) continue;
    if (a[2] < nearZ) { const k = (nearZ - a[2]) / (e2[2] - a[2]); a = [a[0] + k * (e2[0] - a[0]), a[1] + k * (e2[1] - a[1]), nearZ]; }
    else if (e2[2] < nearZ) { const k = (nearZ - e2[2]) / (a[2] - e2[2]); e2 = [e2[0] + k * (a[0] - e2[0]), e2[1] + k * (a[1] - e2[1]), nearZ]; }
    for (const q of [a, e2]) {
      const px = 0.5 + q[0] / (2 * q[2] * t * asp), py = 0.5 + q[1] / (2 * q[2] * t);
      if (px < x0) x0 = px; if (px > x1) x1 = px; if (py < y0) y0 = py; if (py > y1) y1 = py;
    }
  }
  return x0 < Infinity ? [x0, x1, y0, y1] : null;
}
function findDanger(who, people, things) {
  const ref = who.length ? [who.reduce((a, n) => a + people[n].x, 0) / who.length, 0, who.reduce((a, n) => a + people[n].z, 0) / who.length] : null;
  let best = null, bestScore = -Infinity;
  for (const [n, raw] of Object.entries(things || {})) {
    const bx = thingBox(raw);
    if (!bx || (bx.height || 0) < 1.5) continue;
    const d = ref ? distToBox(ref, bx) : 0;
    if (ref && d > 6.5) continue;
    const sc = bx.height - d * 0.4;
    if (sc > bestScore) { bestScore = sc; best = { name: n, box: bx }; }
  }
  return best;
}
const seat = (cam, people, things) => { const who = cam.on === 'all' ? Object.keys(people) : people[cam.on] ? [cam.on] : [], raw = !who.length && things[cam.on], thing = thingPt(raw), tbox = thingBox(raw); return { who, thing, tbox, open: !SIZES[cam.size] || (!who.length && !thing) }; };
function walkOut(e, names, people, asp) {      // does a far figure's whole walk leave this picture? his head at the start, the middle and the end of his way, with the usual edges
  for (const n of names) { const m = people[n]; if (!m || !m.to) continue;
    for (const f of [0, 0.5, 1]) { const b = headBox(e, { ...m, x: m.x + (m.to.x - m.x) * f, z: m.z + (m.to.z - m.z) * f }, asp);
      if (!b || b[0] < EDGE || b[1] > 1 - EDGE || b[3] > 1 - EDGE + 0.004 || b[2] < 0 || (asp < 1 && b[1] > 1 - UI_RIGHT + 0.004)) return true; } }
  return false; }
// a place's inside box [x0, x1, y0, y1, z0, z1] (place_NAME.js inside, tools/stage_places.mjs): the inner faces of its walls, its floor and its ceiling; the front at z1 is open
const boxOf = (views, inside) => inside || (views && Array.isArray(views.inside) ? views.inside : null);
const followNow = (cam, people, f) => { const m = people[cam.on]; return m && m.to ? { x: m.x + (m.to.x - m.x) * f, z: m.z + (m.to.z - m.z) * f } : null; };      // where the followed one stands at share f of the shot
// does a corner of this picture look past the end of the walls, the floor or the ceiling? the corner rays and the edge midpoints must each meet one of those faces (all but the open front) inside its edges (a corner may meet the ceiling while the edge's middle slips out of the open front)
export function leavesRoom(c, inside, asp) {
  if (!inside) return false;
  const [x0, x1, y0, y1, z0] = inside;
  let f = [0, 1, 2].map(i => c.look[i] - c.p[i]); const n = Math.hypot(...f) || 1; f = f.map(v => v / n);
  const w = Math.hypot(f[0], f[2]) || 1e-9, r = [-f[2] / w, f[0] / w], u = [-r[1] * f[1], w, r[0] * f[1]], r3 = [r[0], 0, r[1]], t = Math.tan(c.fov * Math.PI / 360);
  const faces = [[0, x0, [1, 2], [[y0, y1], [z0, inside[5]]]], [0, x1, [1, 2], [[y0, y1], [z0, inside[5]]]],
                 [1, y0, [0, 2], [[x0, x1], [z0, inside[5]]]], [1, y1, [0, 2], [[x0, x1], [z0, inside[5]]]],
                 [2, z0, [0, 1], [[x0, x1], [y0, y1]]]];
  for (const [sx, sy] of [[-1, -1], [-1, 1], [1, -1], [1, 1], [-1, 0], [1, 0], [0, -1], [0, 1]]) {
    const d = [0, 1, 2].map(i => f[i] + r3[i] * sx * t * asp + u[i] * sy * t); let ok = false;
    for (const [ax, val, others, ranges] of faces) {
      if (Math.abs(d[ax]) < 1e-12) continue;
      const tt = (val - c.p[ax]) / d[ax]; if (tt <= 1e-6) continue;
      const hit = [0, 1, 2].map(i => c.p[i] + d[i] * tt);
      if (others.every((o, j) => hit[o] >= ranges[j][0] - 1e-9 && hit[o] <= ranges[j][1] + 1e-9)) { ok = true; break; }
    }
    if (!ok) return true;
  }
  return false;
}
// LEADS: an establishing wide of the whole place is a shot with no subject framed (seat()'s open: a size SIZES does not know, like "room", or on nobody and nothing); anything else is on a person or a thing
export const leadWide = (cam, names, things) => { const who = cam.on === 'all' ? [...names] : names.has(cam.on) ? [cam.on] : []; return !SIZES[cam.size] || (!who.length && !things.has(cam.on)); };
// a picture of the whole room turns, no more than it must, until the head of the one it is about (m) is well inside: an upright picture is narrow and cut him in half
function kept(c, m, asp) {
  const b = m && headBox(c, m, asp); if (!b || (b[0] >= 0.06 && b[1] <= 0.94)) return c;
  const T = 2 * asp * Math.tan(c.fov * Math.PI / 360), [is, to] = b[1] > 0.94 ? [b[1], 0.88] : [b[0], 0.12], t = Math.atan((is - 0.5) * T) - Math.atan((to - 0.5) * T), x = c.look[0] - c.p[0], z = c.look[2] - c.p[2];
  return { ...c, look: [c.p[0] + x * Math.cos(t) - z * Math.sin(t), c.look[1], c.p[2] + z * Math.cos(t) + x * Math.sin(t)] };
}
// The camera of a shot. cam = {view, on, size, move}; people = {name: {x, z, to: {x, z}, look: the way he faces}}; things = {name: [x, y, z]}; k = 0 to 1 of the shot; now = where the one it is on stands now (for "follow"); pick = how far round and how far back it stands (picks), else it is chosen here
// PLACES (JOB g18, 27 Dec 2026): optional camera.from ("low", "high", "eyes_of" with whose, "past" with past).
// Rows without camera.from never enter here and stay byte-for-byte identical.
function placeCamera(cam, views, people, things, asp, k, now, pick, room) {
  const v = views[cam.view] || views.front, portrait = asp < 1, K = ease(k);
  const [round = 0, wide = 1, extra = {}] = pick || [0, 1, {}];
  const P = Object.values(views).map(w => w.p), X = P.map(p => p[0]);
  const cbox = [Math.min(...X) - 0.5, Math.max(...X) + 0.5, 0.3, Math.max(...P.map(p => p[2])) + 0.5];
  const allNames = Object.keys(people);

  if (cam.from === 'eyes_of') {
    const wName = cam.whose, viewer = wName && people[wName]; if (!viewer) return null;
    const tWho = cam.on === 'all' ? allNames.filter(n => n !== wName) : (cam.on && cam.on !== wName && people[cam.on]) ? [cam.on] : [];
    const tThing = !tWho.length && cam.on !== wName && thingPt(things[cam.on]);
    if (!tWho.length && !tThing && !Number.isFinite(viewer.look)) return null;
    const vPos = cam.move === 'follow' && now ? now : viewer;
    const pY = HEAD.eye + tall0(viewer) + (extra.dy || 0);
    let look;
    if (tWho.length) {
      const lift = tWho.reduce((a, n) => a + tall0(people[n]), 0) / tWho.length;
      const hair = tWho.length === 1 && (cam.size === 'face' || cam.size === 'eyes') ? (people[tWho[0]].hair || 0) * 0.5 : 0;
      const ly = (cam.size === 'whole' ? 1.15 : cam.size === 'waist' ? 1.32 : HEAD.eye + (portrait ? 0.02 : 0.06) + hair) + lift;
      const mx = (Math.min(...tWho.map(n => people[n].x)) + Math.max(...tWho.map(n => people[n].x))) / 2;
      const mz = (Math.min(...tWho.map(n => people[n].z)) + Math.max(...tWho.map(n => people[n].z))) / 2;
      look = [mx, ly, mz];
    } else if (tThing) {
      look = [tThing[0], tThing[1], tThing[2]];
    } else {
      look = [vPos.x + 2.5 * Math.sin(viewer.look), pY - 0.05, vPos.z + 2.5 * Math.cos(viewer.look)];
    }
    const dx = look[0] - vPos.x, dz = look[2] - vPos.z, d0 = Math.hypot(dx, dz) || 1;
    const fx = dx / d0, fz = dz / d0, rx = -fz, rz = fx;
    const fwd = extra.dist ?? 0.06, lat = Math.sin(round) * 0.16;
    const p = [vPos.x + fx * fwd + rx * lat, pY, vPos.z + fz * fwd + rz * lat];
    if (cam.move === 'round') {
      const sw = -0.22 + 0.44 * K, nx = look[0] - p[0], nz = look[2] - p[2];
      look = [p[0] + nx * Math.cos(sw) - nz * Math.sin(sw), look[1], p[2] + nz * Math.cos(sw) + nx * Math.sin(sw)];
    }
    let [h] = tWho.length ? SIZES[cam.size === 'thing' ? 'waist' : (SIZES[cam.size] ? cam.size : 'face')] : SIZES.thing;
    if (portrait) h = tWho.length ? (UPRIGHT[cam.size === 'thing' ? 'waist' : cam.size === 'eyes' ? 'face' : cam.size] || UPRIGHT.face) : UPRIGHT.thing;
    else if (tWho.length === 1 && cam.size === 'face') h = h * 0.84 + (people[tWho[0]].hair || 0);
    let zoom = wide;
    if (cam.move === 'push_in') zoom *= 1.25 * (1 - 0.24 * K);
    else if (cam.move === 'pull_back') zoom *= 1.25 * (0.76 + 0.24 * K);
    const D3 = Math.hypot(look[0] - p[0], look[1] - p[1], look[2] - p[2]);
    let fov = clamp(2 * Math.atan((h * zoom) / 2 / Math.max(D3, 0.35)) * 180 / Math.PI, 12, room ? 58 : 62);
    const out = { tall: h * zoom, p, look, fov };
    if (tWho.length) {
      const f = [0, 1, 2].map(i => out.look[i] - out.p[i]), L = Math.hypot(f[0], f[2]) || 1;
      const top = Math.max(...tWho.map(n => { const m = people[n]; return Math.atan2(HEAD.top + tall0(m) + (m.hair || 0) - p[1], Math.max(((m.x - p[0]) * f[0] + (m.z - p[2]) * f[2]) / L - 0.1, 0.25)); }));
      const up = Math.atan2(f[1], L), need = top - up;
      if (need > out.fov * Math.PI / 360 * 0.86) {
        const over0 = need - out.fov * Math.PI / 360 * 0.86;
        if (tWho.length === 1 && over0 < 0.14) {
          out.look = [out.look[0], p[1] + L * Math.tan(up + over0), out.look[2]];
        } else {
          const open = Math.min(room ? 29 : 31, Math.max(out.fov / 2, need * 180 / Math.PI * 1.15));
          out.fov = 2 * open;
          const over = need - open * Math.PI / 180 * 0.86;
          if (over > 0) out.look = [out.look[0], p[1] + L * Math.tan(up + over), out.look[2]];
        }
      }
    }
    return out;
  }

  if (cam.from === 'past') {
    const fgName = cam.past; if (!fgName) return null;
    const fgIsPerson = !!people[fgName], fgM = fgIsPerson ? people[fgName] : null, fgRaw = !fgIsPerson ? things[fgName] : null, fgT = !fgIsPerson ? thingPt(fgRaw) : null, fgBox = !fgIsPerson ? thingBox(fgRaw) : null;
    if (!fgM && !fgT) return null;
    const fgPt = fgIsPerson ? [fgM.x, HEAD.eye + tall0(fgM) - 0.08, fgM.z] : [fgT[0], fgT[1], fgT[2]];
    const fgR = fgIsPerson ? 0.21 : (fgBox ? clamp(Math.max(fgBox.width || 0, fgBox.height || 0) * 0.5, 0.08, 0.45) : 0.14);
    const bgWho = cam.on === 'all' ? allNames.filter(n => n !== fgName) : (cam.on && cam.on !== fgName && people[cam.on]) ? [cam.on] : [];
    const bgThing = !bgWho.length && cam.on !== fgName && thingPt(things[cam.on]);
    if (!bgWho.length && !bgThing) return null;
    const lift = bgWho.length ? bgWho.reduce((a, n) => a + tall0(people[n]), 0) / bgWho.length : 0;
    const bgY = bgThing ? bgThing[1] : (cam.size === 'whole' ? 1.05 : cam.size === 'waist' ? 1.28 : 1.45) + lift;
    const bgPt = bgThing ? [bgThing[0], bgThing[1], bgThing[2]] : [
      (Math.min(...bgWho.map(n => people[n].x)) + Math.max(...bgWho.map(n => people[n].x))) / 2,
      bgY,
      (Math.min(...bgWho.map(n => people[n].z)) + Math.max(...bgWho.map(n => people[n].z))) / 2,
    ];
    const vx = bgPt[0] - fgPt[0], vz = bgPt[2] - fgPt[2], sep = Math.hypot(vx, vz);
    if (sep < 0.25) return null;
    const swing = cam.move === 'round' ? -0.16 + 0.32 * K : 0;
    const s = extra.side || 1;
    let fov = (portrait ? 34 : 30) * wide;
    if (cam.move === 'push_in') fov *= (1 - 0.16 * K);
    else if (cam.move === 'pull_back') fov *= (0.84 + 0.16 * K);
    fov = clamp(fov, 20, room ? 58 : 62);
    const tx = Math.tan(fov * Math.PI / 360) * asp;
    // Exact camera-axis solve: fg cut off at one edge (~28% visible width), bg cleanly in the open side
    const dFg = clamp((fgR / (0.54 * tx)) * (extra.dist || 1.0), 0.28, 1.85);
    const dBg0 = dFg + sep;
    const dxNeed = s * tx * (0.26 * dBg0 + 0.96 * dFg);
    const dzNeed = Math.sqrt(Math.max(sep * sep - dxNeed * dxNeed, sep * sep * 0.25));
    const dBg = dFg + dzNeed;
    const beta = Math.atan2(dxNeed, dzNeed);
    const angFwd = Math.atan2(vx, vz) + beta + round * 0.22 + swing;
    const fx = Math.sin(angFwd), fz = Math.cos(angFwd), rx = -fz, rz = fx;
    const pY = clamp(fgPt[1] + (extra.dy || 0.04), 0.35, room ? room[3] - 0.25 : 2.6);
    const p = [fgPt[0] - fx * dFg + rx * (s * 0.96 * tx * dFg), pY, fgPt[2] - fz * dFg + rz * (s * 0.96 * tx * dFg)];
    const look = [p[0] + fx * dBg, bgPt[1], p[2] + fz * dBg];
    const out = { tall: 2 * Math.tan(fov * Math.PI / 360) * Math.hypot(look[0] - p[0], look[2] - p[2]), p, look, fov };
    if (bgWho.length) {
      const f = [0, 1, 2].map(i => out.look[i] - out.p[i]), L = Math.hypot(f[0], f[2]) || 1;
      const top = Math.max(...bgWho.map(n => { const m = people[n]; return Math.atan2(HEAD.top + tall0(m) + (m.hair || 0) - p[1], Math.max(((m.x - p[0]) * f[0] + (m.z - p[2]) * f[2]) / L - 0.1, 0.25)); }));
      const up = Math.atan2(f[1], L), need = top - up;
      if (need > out.fov * Math.PI / 360 * 0.86) {
        const over = need - out.fov * Math.PI / 360 * 0.86;
        out.look = [out.look[0], p[1] + L * Math.tan(up + over), out.look[2]];
      }
    }
    return out;
  }

  // "low" and "high"
  const st = seat(cam, people, things);
  const who = st.who.length ? st.who : (!st.thing && allNames.length ? allNames : []);
  const thing = st.thing;
  let [h, y, fov] = who.length ? SIZES[cam.size === 'thing' ? 'waist' : (SIZES[cam.size] ? cam.size : 'whole')] : SIZES.thing;
  if (thing) y = thing[1] + (portrait ? 0.06 : 0);
  const lift = who.length ? who.reduce((a, n) => a + tall0(people[n]), 0) / who.length : 0;
  const bun = who.length === 1 && cam.size === 'face' ? people[who[0]].hair || 0 : 0;
  if (who.length) { y += cam.size === 'whole' ? lift / 2 : lift; h += bun; y += bun / 2; }
  if (portrait) h = !who.length ? UPRIGHT.thing : (UPRIGHT[cam.size === 'thing' ? 'waist' : cam.size === 'eyes' ? 'face' : cam.size] || UPRIGHT.whole) + bun;
  const pts = thing ? [[thing[0], y, thing[2]]] : who.length ? who.flatMap(n => { const m = people[n], a = [[m.x, y, m.z, tall0(m) + (m.hair || 0)]]; if (m.to && cam.move !== 'follow') a.push([m.to.x, y, m.to.z, a[0][3]]); return a; }) : [[v.look[0], v.look[1], v.look[2], 0]];
  const mid = i => (Math.min(...pts.map(p => p[i])) + Math.max(...pts.map(p => p[i]))) / 2;
  const c = [mid(0), y, mid(2)];
  let zoom = wide, swing = 0;
  const far = who.length ? 1.35 : 1.15;
  if (cam.move === 'push_in') zoom *= far * (1 - 0.286 * K);
  else if (cam.move === 'pull_back') zoom *= far * (0.714 + 0.286 * K);
  else if (cam.move === 'round') swing = -0.3 + 0.6 * K;

  const isLow = cam.from === 'low';
  if (isLow) {
    const danger = findDanger(who, people, things);
    const pY = clamp(0.28 + (extra.dy || 0), 0.20, 0.40);
    const outFov = clamp(54 + (extra.dfov || 0), 48, 60);
    const pitchDeg = clamp(17 + (extra.dpitch || 0), 10, 21.95);
    const zoomMove = cam.move === 'push_in' ? (1.03 - 0.12 * K) : cam.move === 'pull_back' ? (0.91 + 0.12 * K) : 1;
    const baseDist = clamp((extra.dist || 1.42) * zoomMove, 0.82, 1.58);
    const a = Math.atan2(v.p[0] - c[0], v.p[2] - c[2]) + round + swing;
    let m = baseDist;
    for (const [i, s] of [[0, Math.sin(a)], [2, Math.cos(a)]]) {
      const lim = s > 0 ? cbox[i ? 3 : 1] : cbox[i ? 2 : 0];
      if (Math.abs(s) > 1e-6) m = Math.min(m, Math.max((lim - c[i]) / s, 0.85));
    }
    const at = [c[0] + m * Math.sin(a), pY, c[2] + m * Math.cos(a)];
    let lx = c[0], lz = c[2];
    if (danger && who.length) {
      const [mn, mx] = boxMinMax(danger.box);
      const nx = clamp(c[0], mn[0], mx[0]), nz = clamp(c[2], mn[2], mx[2]);
      const aimK = extra.aim ?? 0.22;
      lx = c[0] + (nx - c[0]) * aimK;
      lz = c[2] + (nz - c[2]) * aimK;
    }
    const flatD = Math.max(flat(at, [lx, 0, lz]), 0.5);
    const look = [lx, pY + flatD * Math.tan(pitchDeg * Math.PI / 180), lz];
    const out = { tall: 2 * flatD * Math.tan(outFov * Math.PI / 360), p: at, look, fov: outFov };
    if (cam.move === 'follow' && now && who.length === 1) {
      const dx = now.x - c[0], dz = now.z - c[2];
      out.look = [look[0] + dx, look[1], look[2] + dz];
      out.p = [clamp(out.p[0] + dx, cbox[0], cbox[1]), pY, clamp(out.p[2] + dz, cbox[2], cbox[3])];
    }
    return out;
  } else {
    if (who.length) c[1] = (cam.size === 'face' || cam.size === 'eyes' ? 1.38 : cam.size === 'waist' ? 1.12 : 0.85) + lift;
  }

  const a = Math.atan2(v.p[0] - c[0], v.p[2] - c[2]) + round + swing;
  const r = [Math.cos(a), -Math.sin(a)];
  const half = Math.max(...pts.map(p => Math.abs((p[0] - c[0]) * r[0] + (p[2] - c[2]) * r[1])));
  const deep = pts.length > 1 ? Math.max(...pts.map(p => (p[0] - c[0]) * Math.sin(a) + (p[2] - c[2]) * Math.cos(a))) : 0;
  const baseH = (pts.length > 1 ? Math.max(h, portrait ? (2 * half + 0.42) / asp : (2 * half + 0.7) / asp * 1.12) : h) * zoom;
  const H = isLow ? baseH * (extra.dist || 1.02) : baseH * (extra.dist || 1.05);
  const pY = isLow ? clamp(0.26 + (extra.dy || 0), 0.12, 0.45) : Math.min(clamp(4.2 + (extra.dy || 0), 2.8, 4.5), room ? room[3] - 0.25 : 4.5);

  const fov0 = isLow ? Math.max(fov, 34) : Math.max(fov, 44);
  const slantNeed = H / 2 / Math.tan(fov0 * Math.PI / 360) + deep;
  const dyH = Math.max(pY - c[1], 0.5);
  let d = isLow
    ? Math.max(1.45, slantNeed)
    : Math.max(1.55, Math.min(3.1, Math.sqrt(Math.max(slantNeed * slantNeed - dyH * dyH, (dyH * 0.68) * (dyH * 0.68)))));
  let m = d;
  for (const [i, s] of [[0, Math.sin(a)], [2, Math.cos(a)]]) {
    const lim = s > 0 ? cbox[i ? 3 : 1] : cbox[i ? 2 : 0];
    if (Math.abs(s) > 1e-6) m = Math.min(m, Math.max((lim - c[i]) / s, isLow ? 1.15 : 1.35));
  }
  const at = [c[0] + m * Math.sin(a), pY, c[2] + m * Math.cos(a)];
  const slant = Math.hypot(m, pY - c[1]);
  let outFov = clamp(m < d ? 2 * Math.atan(H / 2 / Math.max(slant - deep, 0.4)) * 180 / Math.PI : fov0, 18, room ? 62 : 70);
  const out = { tall: H, p: at, look: [...c], fov: outFov };

  if (who.length) {
    const f = [0, 1, 2].map(i => out.look[i] - out.p[i]), L = Math.hypot(f[0], f[2]) || 1;
    const top = Math.max(...pts.map(p => Math.atan2(HEAD.top + (p[3] || 0) - pY, Math.max(((p[0] - at[0]) * f[0] + (p[2] - at[2]) * f[2]) / L - 0.1, 0.25))));
    const up = Math.atan2(f[1], L), need = top - up;
    if (need > out.fov * Math.PI / 360 * 0.86) {
      const open = Math.min(room ? 31 : 35, Math.max(out.fov / 2, need * 180 / Math.PI * 1.12));
      out.fov = 2 * open;
      const over = need - open * Math.PI / 180 * 0.86;
      if (over > 0) out.look = [c[0], pY + L * Math.tan(up + over), c[2]];
    }
  }
  if (cam.move === 'follow' && now && who.length === 1) {
    const dx = now.x - c[0], dz = now.z - c[2];
    out.look = [out.look[0] + dx, out.look[1], out.look[2] + dz];
    out.p = [clamp(out.p[0] + dx, cbox[0], cbox[1]), pY, clamp(out.p[2] + dz, cbox[2], cbox[3])];
  }
  if (isLow && who.length) {      // a low push_in must not cut the feet at the bottom: look a little lower, or open the lens if the head would lose its top
    const picY = pt => { let f = [0, 1, 2].map(i => out.look[i] - out.p[i]); const n = Math.hypot(...f) || 1; f = f.map(v => v / n); const w = Math.hypot(f[0], f[2]) || 1e-9, r = [-f[2] / w, f[0] / w], u = [-r[1] * f[1], w, r[0] * f[1]], d = [pt[0] - out.p[0], pt[1] - out.p[1], pt[2] - out.p[2]], z = d[0] * f[0] + d[1] * f[1] + d[2] * f[2]; if (z < 0.05) return null; return 0.5 + (d[0] * u[0] + d[1] * u[1] + d[2] * u[2]) / z / Math.tan(out.fov * Math.PI / 360) / 2; };
    const feetY = () => Math.min(...who.map(n => { const m = people[n]; const y = picY([m.x, 0, m.z]); return y == null ? 1 : y; }));
    const headY = () => Math.max(...who.map(n => { const m = people[n]; const y = picY([m.x, HEAD.top + tall0(m) + (m.hair || 0), m.z]); return y == null ? 0 : y; }));
    for (let i = 0; i < 10 && feetY() < 0.06; i++) {
      if (headY() > 0.955) out.fov = Math.min(out.fov + 1.5, room ? 62 : 70);
      else out.look = [out.look[0], out.look[1] - 0.05, out.look[2]];
    }
  }
  return out;
}

export function camera(cam, views, people, things, asp, k = 0, now = null, pick = null, inside = null) {
  const room = boxOf(views, inside), v = views[cam.view] || views.front;
  if (cam.from && PLACES.includes(cam.from)) { if (!pick) pick = choose(cam, views, people, things, asp, {}, [], null, inside).pick; if (cam.from && PLACES.includes(cam.from)) { const pc = placeCamera(cam, views, people, things, asp, k, now, pick, room); if (pc) return pc; } }
  if (!pick && cam.over && people[cam.on] && people[cam.over]) pick = choose(cam, views, people, things, asp, {}, [], null, inside).pick;      // a shoulder shot may fall back (on "all", waist): chosen first, so this picture is the shot it became
  const { who, thing, tbox, open } = seat(cam, people, things); if (open) return kept({ p: [...v.p], look: [...v.look], fov: room ? Math.min(v.fov, 62) : v.fov }, people[cam.on], asp);
  pick ||= choose(cam, views, people, things, asp).pick; const [round, wide] = pick; const dy = typeof pick[2] === 'number' ? pick[2] : 0;      // a raised camera (choose's face-screen rescue): a plain number only, a from-place's extra object is not this
  const bigT = !who.length && thing && largeThing(tbox);
  let [h, y, fov] = who.length ? SIZES[cam.size === 'thing' ? 'waist' : cam.size] : SIZES.thing; if (thing) y = thing[1] + (bigT ? 0 : (asp < 1 ? 0.08 : 0)); const lift = who.length ? who.reduce((a, n) => a + tall0(people[n]), 0) / who.length : 0, bun = who.length === 1 && cam.size === 'face' ? people[who[0]].hair || 0 : 0; if (who.length) { y += cam.size === 'whole' ? lift / 2 : lift; h += bun; y += bun / 2; }
  const portrait = asp < 1; if (portrait) h = !who.length ? UPRIGHT.thing : (UPRIGHT[cam.size === 'thing' ? 'waist' : cam.size === 'eyes' ? 'face' : cam.size] || UPRIGHT.waist) + bun;
  if (bigT) { h = Math.max((tbox.height || 0.55) / 0.7, (tbox.width || 0.55) / (0.8 * asp)); fov = room ? 34 : 36; }
  const pts = thing ? [[thing[0], y, thing[2]]] : who.flatMap(n => { const m = people[n], a = [[m.x, y, m.z, tall0(m) + (m.hair || 0)]]; if (m.to && cam.move !== 'follow') a.push([m.to.x, y, m.to.z, a[0][3]]); return a; });
  const mid = i => (Math.min(...pts.map(p => p[i])) + Math.max(...pts.map(p => p[i]))) / 2, c = [mid(0), y, mid(2)], K = ease(k); let zoom = wide, swing = 0;
  const far = who.length ? 1.4 : 1; if (cam.move === 'push_in') zoom *= far * (1 - 0.286 * K); else if (cam.move === 'pull_back') zoom *= far * (0.714 + 0.286 * K);      // with a person in it the nearest point of a move is the size its row names: no hair is cut on the way
  else if (cam.move === 'round') swing = -0.3 + 0.6 * K;
  const P = Object.values(views).map(w => w.p), X = P.map(p => p[0]), box = [Math.min(...X) - 0.3, Math.max(...X) + 0.3, 0.3, Math.max(...P.map(p => p[2])) + 0.1];
  const a = Math.atan2(v.p[0] - c[0], v.p[2] - c[2]) + round + swing, r = [Math.cos(a), -Math.sin(a)], half = Math.max(...pts.map(p => Math.abs((p[0] - c[0]) * r[0] + (p[2] - c[2]) * r[1]))), deep = pts.length > 1 ? Math.max(...pts.map(p => (p[0] - c[0]) * Math.sin(a) + (p[2] - c[2]) * Math.cos(a))) : (bigT ? (tbox.depth || 0) / 2 : 0);
  const H = (pts.length > 1 ? Math.max(h, portrait ? (2 * half + 0.42) / asp : (2 * half + 0.7) / asp * 1.12) : h) * zoom; if (portrait && who.length) c[1] = HEAD.top + Math.max(...who.map(n => tall0(people[n]) + (people[n].hair || 0))) + (HEADROOM - 0.5) * H; const d = H / 2 / Math.tan(fov * Math.PI / 360) + deep; let m = d;
  for (const [i, s] of [[0, Math.sin(a)], [2, Math.cos(a)]]) { const lim = s > 0 ? box[i ? 3 : 1] : box[i ? 2 : 0]; if (Math.abs(s) > 1e-6) m = Math.min(m, Math.max((lim - c[i]) / s, 0.4)); }      // the room ends here: nearer, with a wider lens, the picture stays the same
  const at = [c[0] + m * Math.sin(a), 0, c[2] + m * Math.cos(a)], high = (thing ? y + (portrait ? 0.02 : 0.12) * flat(c, at) : portrait ? c[1] + 0.08 : cam.size === 'whole' ? 1.3 : cam.size === 'waist' ? 1.42 + lift : y + 0.02) + dy;
  const out = { tall: H, p: [at[0], high, at[2]], look: c, fov: clamp(m < d ? 2 * Math.atan(H / 2 / Math.max(m - deep, 0.3)) * 180 / Math.PI : fov, 8, room ? 62 : 75) };      // in a room the lens is never wider than 62 degrees
  if (who.length > 1) {      // no head is cut: the lens opens until the top of each is inside; where it can open no further the picture looks higher
    const f = [0, 1, 2].map(i => out.look[i] - out.p[i]), L = Math.hypot(f[0], f[2]), top = Math.max(...pts.map((p, i) => Math.atan2(HEAD.top + (p[3] || 0) - high, Math.max(((p[0] - at[0]) * f[0] + (p[2] - at[2]) * f[2]) / L - 0.1, 0.2)))), up = Math.atan2(f[1], L);
    const need = top - up, open = Math.min(room ? 31 : 37.5, Math.max(out.fov / 2, need * 180 / Math.PI * 1.1)); out.fov = 2 * open; const over = need - open * Math.PI / 180 * 0.9; if (over > 0) out.look = [c[0], high + L * Math.tan(up + over), c[2]];
  }
  if (!portrait && who.length === 1 && (cam.size === 'waist' || cam.size === 'whole') && cam.move === 'still' && !people[who[0]].to && !cam.over) {      // somebody stands beside him: the two of them fill the picture, he himself stays between 0.3 and 0.7 of its width (a shoulder shot keeps him where choose put him: the listener is meant to stand in the outer third)
    const own = headBox(out, people[who[0]], asp), B = Object.entries(people).filter(([n, m]) => n !== who[0] && !m.to).map(([, m]) => headBox(out, m, asp)).filter(b => b && b[1] > 0 && b[0] < 1);
    if (own && B.length) { const me = (own[0] + own[1]) / 2, off = clamp((Math.min(own[0], ...B.map(b => b[0])) + Math.max(own[1], ...B.map(b => b[1]))) / 2 - 0.5, me - 0.7, me - 0.3), t = Math.atan(2 * off * asp * Math.tan(out.fov * Math.PI / 360)), x = out.look[0] - out.p[0], z = out.look[2] - out.p[2]; out.look = [out.p[0] + x * Math.cos(t) - z * Math.sin(t), out.look[1], out.p[2] + z * Math.cos(t) + x * Math.sin(t)]; }
  }
  if (cam.move === 'follow' && now && who.length === 1) { const dx = now.x - c[0], dz = now.z - c[2]; out.look = [c[0] + dx, c[1], c[2] + dz]; out.p = [clamp(out.p[0] + dx, box[0], box[1]), high, clamp(out.p[2] + dz, box[2], box[3])]; }
  return thing && things[cam.on]?.text ? adjustRead(out, people, things, asp, cam.on, zoom) : out;      // words read on the thing itself (below): framed to the law, or marked read.ok false for picks() to fall back from; a thing without words is untouched
}
// The box of a head in the picture, 0 to 1 from the left and from below; null = behind the camera
export function headBox(c, m, asp) {
  let f = [0, 1, 2].map(i => c.look[i] - c.p[i]); const n = Math.hypot(...f); f = f.map(v => v / n); const w = Math.hypot(f[0], f[2]), r = [-f[2] / w, f[0] / w], u = [-r[1] * f[1], w, r[0] * f[1]], t = Math.tan(c.fov * Math.PI / 360), X = [], Y = [];
  for (const s of [-1, 1]) for (const y of [HEAD.chin + tall0(m), HEAD.top + tall0(m)]) { const d = [m.x + s * HEAD.half * r[0] - c.p[0], y - c.p[1], m.z + s * HEAD.half * r[1] - c.p[2]], z = d[0] * f[0] + d[1] * f[1] + d[2] * f[2]; if (z < 0.2) return null; X.push(0.5 + (d[0] * r[0] + d[2] * r[1]) / z / t / asp / 2); Y.push(0.5 + (d[0] * u[0] + d[1] * u[1] + d[2] * u[2]) / z / t / 2); }
  return [Math.min(...X), Math.max(...X), Math.min(...Y), Math.max(...Y)];
}
// Where a point of the room lies in the picture, -1..1 across and up; null = behind the camera (the sums headBox uses, for one point)
export function project(c, pt, asp) {
  let f = [0, 1, 2].map(i => c.look[i] - c.p[i]); const n = Math.hypot(...f) || 1; f = f.map(v => v / n);
  const w = Math.hypot(f[0], f[2]) || 1e-9, r = [-f[2] / w, f[0] / w], u = [-r[1] * f[1], w, r[0] * f[1]], t = Math.tan(c.fov * Math.PI / 360), d = [0, 1, 2].map(i => pt[i] - c.p[i]), z = d[0] * f[0] + d[1] * f[1] + d[2] * f[2];
  if (z < 0.05) return null;
  return [(d[0] * r[0] + d[2] * r[1]) / z / t / asp, (d[0] * u[0] + d[1] * u[1] + d[2] * u[2]) / z / t];
}
// a head's heights in metres for one of the people dict (his eye, else the standing head's), as headBox reckons them
export const headLandmarks = m => ({ eye: HEAD.eye + tall0(m), mouth: HEAD.mouth + tall0(m), collar: HEAD.collar + tall0(m), chin: HEAD.chin + tall0(m), top: HEAD.top + tall0(m) });
// WORDS READ ON THE THING ITSELF (27 Dec 2026): things[on] = [x, y, z] of the thing's middle (y; T.cy where paper gives the hand's own height for a held thing), with .text its words, .heldBy who holds it (or none: it hangs on a wall/door, .yaw its wall's turn).
// Held: the picture's top edge lies between mouth and collar (never through eyes or forehead: the eyes stand above the frame), the thing fills 45-60% of the width (60-75% upright), its top edge level within 6 degrees, and the grip with two fingers inside the frame.
// On a wall/door: its words fill 45-70% of the width and no head is cut through the eyes (a head cropped at the top with its eyes inside).
// {words:false} where the thing carries no words. ok = the law held for this camera.
export function readFrame(c, people, things, asp, on) {
  const T = things[on]; if (!T || !T.text) return { words: false };
  const holder = T.heldBy && people[T.heldBy] ? T.heldBy : null, held = !!holder, [tw, th, ww, wh] = WORD_SIZE[on] || WORD_SIZE.note, w = held ? tw : ww, h = held ? th : wh;
  const pt = thingPt(T) || T, C = [pt[0], T.cy ?? pt[1], pt[2]], portrait = asp < 1;
  let f = [0, 1, 2].map(i => c.look[i] - c.p[i]); const fn = Math.hypot(...f) || 1; f = f.map(v => v / fn);
  const hw = Math.hypot(f[0], f[2]) || 1e-9, r3 = [-f[2] / hw, 0, f[0] / hw];      // the camera's right, horizontal
  let R, U;      // the thing's own right and up in the room: a held card faces the viewer with its hang's roll (paper.js hang: Euler z 0.05); a wall thing lies on its wall
  if (held) { const s = Math.sin(0.05), co = Math.cos(0.05); R = [r3[0] * co, s, r3[2] * co]; U = [-r3[0] * s, co, -r3[2] * s]; }
  else { const yaw = T.yaw || 0; R = [Math.cos(yaw), 0, -Math.sin(yaw)]; U = [0, 1, 0]; }
  const at = (a, b) => [C[0] + R[0] * a + U[0] * b, C[1] + R[1] * a + U[1] * b, C[2] + R[2] * a + U[2] * b];
  const P = (a, b) => project(c, at(a, b), asp), inside = q => !!q && Math.abs(q[0]) < 1 && Math.abs(q[1]) < 1;
  const tl = P(-w / 2, h / 2), tr = P(w / 2, h / 2), bl = P(-w / 2, -h / 2), br = P(w / 2, -h / 2);
  const share = tl && tr ? Math.abs(tr[0] - tl[0]) / 2 : null, tilt = tl && tr ? Math.atan2(tr[1] - tl[1], (tr[0] - tl[0]) * asp) * 180 / Math.PI : null;
  const [lo, hi] = held ? (portrait ? [0.60, 0.75] : [0.45, 0.60]) : [0.45, 0.70];
  const lm = holder ? headLandmarks(people[holder]) : null;
  const py = y => { const q = holder ? project(c, [people[holder].x, y, people[holder].z], asp) : null; return q ? q[1] : null; };
  const grip = P(-w / 2, -h / 2), f1 = P(-w / 2 + w * 0.18, -h / 2 - 0.015), f2 = P(-w / 2 + w * 0.36, -h / 2 - 0.015);
  const eyeCut = Object.entries(people).filter(([, m]) => { const b = m.x !== undefined && headBox(c, m, asp), e = b && project(c, [m.x, headLandmarks(m).eye, m.z], asp); return b && b[1] > 0 && b[0] < 1 && b[3] > 1 && e && e[1] < 1; }).map(([n]) => n);
  const facing = !holder || !Number.isFinite(people[holder].look) || Math.cos(turnTo(Math.atan2(c.p[0] - people[holder].x, c.p[2] - people[holder].z) - people[holder].look)) > -0.2;      // cardTurn's own test: he has not his back to us
  const topBetween = !!(lm && py(lm.mouth) > 1 && py(lm.collar) < 1), eyesAbove = !!(lm && py(lm.eye) > 1);
  const ok = !!(share !== null && share >= lo && share <= hi && [tl, tr, bl, br].every(inside) && tilt !== null && Math.abs(tilt) <= 6 &&
    (held ? topBetween && eyesAbove && facing && inside(grip) && inside(f1) && inside(f2) : !eyeCut.length));
  return { words: true, ok, held, holder, share, tilt, centre: C, topTargetY: lm ? (lm.mouth + lm.collar) / 2 : null, eyeCut, landmarks: lm };
}
// frame a thing-with-words camera to the law above: the distance for its share, and (held) the height for its top edge, by the sums themselves; the result carries read = readFrame of it, ok or not
function adjustRead(out, people, things, asp, on, zoom = 1) {
  let c = { ...out, p: [...out.p], look: [...out.look] }, fr = readFrame(c, people, things, asp, on);
  const portrait = asp < 1, target = (fr.held ? (portrait ? 0.675 : 0.525) : 0.575) / clamp(zoom || 1, 0.5, 2);
  for (let it = 0; it < 4; it++) {
    fr = readFrame(c, people, things, asp, on);
    if (fr.share) { const dir = [0, 1, 2].map(i => c.p[i] - c.look[i]), dist = Math.hypot(...dir) || 1, nd = clamp(dist * fr.share / target, 0.28, 8); c.p = [0, 1, 2].map(i => c.look[i] + dir[i] * nd / dist); c.tall = 2 * Math.tan(c.fov * Math.PI / 360) * nd; }
    const pt = fr.held ? [people[fr.holder].x, fr.topTargetY, people[fr.holder].z] : fr.centre, want = fr.held ? 1 : 0, q = pt && project(c, pt, asp);
    if (q) { let f = [0, 1, 2].map(i => c.look[i] - c.p[i]); const n = Math.hypot(...f) || 1; f = f.map(v => v / n); const z = Math.max((pt[0] - c.p[0]) * f[0] + (pt[1] - c.p[1]) * f[1] + (pt[2] - c.p[2]) * f[2], 0.1), dy = (q[1] - want) * z * Math.tan(c.fov * Math.PI / 360); c.p[1] += dy; c.look[1] += dy; }
  }
  c.read = readFrame(c, people, things, asp, on);
  return c;
}
// The box of a standing person in the picture, 0 to 1 from the left and from below; m = {x, z, k, y}. part 'head' is the head alone. null = behind the camera.
export function personBox(c, m, asp, part = 'body') {
  let f = [0, 1, 2].map(i => c.look[i] - c.p[i]); const n = Math.hypot(...f) || 1; f = f.map(v => v / n);
  const k = m.k || 1, y = m.y || 0, cen = [m.x - c.p[0], y + 1.2 * k - c.p[1], m.z - c.p[2]];
  if (cen[0] * f[0] + cen[1] * f[1] + cen[2] * f[2] < 0.2) return null;
  const w = Math.hypot(f[0], f[2]) || 1e-9, r = [-f[2] / w, f[0] / w], u = [-r[1] * f[1], w, r[0] * f[1]], fh = [f[0] / w, f[2] / w], t = Math.tan(c.fov * Math.PI / 360), X = [], Y = [];
  const [ya, yb, hw, hd] = part === 'head' ? [y + 1.30 * k, y + 1.86 * k, 0.14 * k, 0.12 * k] : [y, y + 1.82 * k, 0.26 * k, 0.18 * k];
  for (const yy of [ya, yb]) for (const sr of [-1, 1]) for (const sf of [-1, 1]) {
    const p = [m.x + r[0] * sr * hw + fh[0] * sf * hd, yy, m.z + r[1] * sr * hw + fh[1] * sf * hd], d = [p[0] - c.p[0], p[1] - c.p[1], p[2] - c.p[2]];
    const z = Math.max(d[0] * f[0] + d[1] * f[1] + d[2] * f[2], 0.05);
    X.push(0.5 + (d[0] * r[0] + d[2] * r[1]) / z / t / asp / 2); Y.push(0.5 + (d[0] * u[0] + d[1] * u[1] + d[2] * u[2]) / z / t / 2);
  }
  return [Math.min(...X), Math.max(...X), Math.min(...Y), Math.max(...Y)];
}
// CROWD LAW (27 Dec 2026, revised; bars lowered 28 Dec): a crowd figure (people_crowd.js: simple, no ink line) is made for far away;
// near the camera it looks like a dummy beside the drawn cast (a near person is a figure of the cast). So he is never nearer the camera
// than the nearest figure of the cast in the picture, and never taller in the picture than CROWD_CAST_FACTOR times the tallest cast
// figure in it, his full height counted (m.h metres, else a standing 1.82k), soles to the top of the head, even where an edge cuts
// him. With no cast figure in the picture he is at most CROWD_NO_CAST_TALLEST of the picture's height; in no case over
// CROWD_ABSOLUTE_TALLEST. Behind the camera or wholly past a side edge he is not in the picture: 0. A centre nearer than 0.2 m:
// Infinity (past the lens).
export const CROWD_CAST_FACTOR = 0.62;
export const CROWD_NO_CAST_TALLEST = 0.40;
export const CROWD_ABSOLUTE_TALLEST = 0.55;
export function crowdDepth(c, m) {        // along the line of sight to his centre, metres in front of the camera
  const k = m.k || 1, y0 = m.y || 0, h = m.h ?? 1.82 * k;
  let f = [0, 1, 2].map(i => c.look[i] - c.p[i]); const n = Math.hypot(...f) || 1; f = f.map(v => v / n);
  return [m.x - c.p[0], y0 + h / 2 - c.p[1], m.z - c.p[2]].reduce((a, v, i) => a + v * f[i], 0);
}
export function crowdShare(c, m, asp = 16 / 9) {
  const k = m.k || 1, y0 = m.y || 0, y1 = y0 + (m.h ?? 1.82 * k);
  let f = [0, 1, 2].map(i => c.look[i] - c.p[i]); const n = Math.hypot(...f) || 1; f = f.map(v => v / n);
  const dOf = yy => [m.x - c.p[0], yy - c.p[1], m.z - c.p[2]], cen = dOf((y0 + y1) / 2), zc = cen[0] * f[0] + cen[1] * f[1] + cen[2] * f[2];
  if (zc <= 0) return 0; if (zc < 0.2) return Infinity;
  const w = Math.hypot(f[0], f[2]) || 1e-9, r = [-f[2] / w, f[0] / w], u = [-r[1] * f[1], w, r[0] * f[1]], t = Math.tan(c.fov * Math.PI / 360);
  const xy = yy => { const d = dOf(yy), z = Math.max(d[0] * f[0] + d[1] * f[1] + d[2] * f[2], 0.05); return [0.5 + (d[0] * r[0] + d[2] * r[1]) / z / t / asp / 2, 0.5 + (d[0] * u[0] + d[1] * u[1] + d[2] * u[2]) / z / t / 2]; };
  const [xb, yb] = xy(y0), [ , yt] = xy(y1), half = 0.26 * k / zc / t / asp / 2;
  return xb < -half || xb > 1 + half ? 0 : yt - yb;
}
// the box in the picture of a small thing at pt, half metres round it
export function pointBox(c, pt, asp, half = 0.14) {
  let f = [0, 1, 2].map(i => c.look[i] - c.p[i]); const n = Math.hypot(...f) || 1; f = f.map(v => v / n);
  const d0 = [pt[0] - c.p[0], pt[1] - c.p[1], pt[2] - c.p[2]];
  if (d0[0] * f[0] + d0[1] * f[1] + d0[2] * f[2] < 0.2) return null;
  const w = Math.hypot(f[0], f[2]) || 1e-9, r = [-f[2] / w, f[0] / w], u = [-r[1] * f[1], w, r[0] * f[1]], t = Math.tan(c.fov * Math.PI / 360), X = [], Y = [];
  for (const a of [-half, half]) for (const b of [-half, half]) {
    const p = [pt[0] + r[0] * a + u[0] * b, pt[1] + u[1] * b, pt[2] + r[1] * a + u[2] * b], d = [p[0] - c.p[0], p[1] - c.p[1], p[2] - c.p[2]];
    const z = Math.max(d[0] * f[0] + d[1] * f[1] + d[2] * f[2], 0.05);
    X.push(0.5 + (d[0] * r[0] + d[2] * r[1]) / z / t / asp / 2); Y.push(0.5 + (d[0] * u[0] + d[1] * u[1] + d[2] * u[2]) / z / t / 2);
  }
  return [Math.min(...X), Math.max(...X), Math.min(...Y), Math.max(...Y)];
}
// does he hide the thing at pt from this camera? He may stand where he is or, when it lies within his reach, half a metre from it (he leans over to it); and no camera stands in a body, nor right behind it
export function screens(c, m, pt, asp) {
  const t = pointBox(c, pt, asp, 0.05), far = Math.hypot(...pt.map((v, i) => v - c.p[i])), d = Math.hypot(m.x - pt[0], m.z - pt[2]), near = d > 0.5 && d < 1.6 ? [{ ...m, x: pt[0] + (m.x - pt[0]) * 0.5 / d, z: pt[2] + (m.z - pt[2]) * 0.5 / d }] : [];
  return [m, ...near].some(q => { if (Math.hypot(q.x - c.p[0], q.z - c.p[2]) < 0.6) return true; const b = dTo(c, q) < far - 0.05 && personBox(c, q, asp); return !!(b && t && b[0] < t[1] && t[0] < b[1] && b[2] < t[3] && t[2] < b[3]); });
}
// is this head box cut by the frame (partly in, partly past an edge)?
export const headCutBox = b => !!(b && b[1] > 0 && b[0] < 1 && b[3] > 0 && b[2] < 1 && (b[0] < 0 || b[1] > 1 || b[2] < 0 || b[3] > 1));
const dTo = (c, m) => Math.hypot(m.x - c.p[0], (m.y || 0) + 1.2 * (m.k || 1) - c.p[1], m.z - c.p[2]);
// PASSERS-BY (people_crowd.js sieves each shot once): instants = [{cam, asp, size, crowd: [m], part: [m of who has a part], boxes: [boxes of the thing the camera is on and of hands' targets], faces: [the face boxes of who speaks], onDist}] at the start, middle and end of the shot.
// A person of a crowd no row asked for (asked = false) is hidden when, at any instant: (a) he is nearer than the farthest person with a part and his box, grown by 4 per cent of the width, touches a part's box or one of boxes, or he is nearer than such a box's own thing (box.dist); (b) his head is cut by the frame and he is nearer than 1.3 times onDist; or (c) the size is face, eyes or waist and he is nearer than onDist. A crowd a row asked for (asked = true) obeys (a) only against faces. Returns one boolean per crowd person.
export function passersHidden(instants, asked = false) {
  const out = Array(instants[0]?.crowd.length || 0).fill(false);
  const touch = (a, b) => a && b && a[0] <= b[1] && b[0] <= a[1] && a[2] <= b[3] && b[2] <= a[3];
  for (const I of instants) {
    const c = I.cam, asp = I.asp || 16 / 9, far = I.part?.length ? Math.max(...I.part.map(m => dTo(c, m))) : null;
    const partBoxes = (I.part || []).map(m => personBox(c, m, asp)), faces = I.faces || [];
    I.crowd.forEach((m, j) => {
      if (out[j] || !m) return;
      const d = dTo(c, m), b = personBox(c, m, asp), grown = b && [b[0] - 0.04, b[1] + 0.04, b[2] - 0.04, b[3] + 0.04];
      if (asked) { if (grown && far !== null && d < far && faces.some(x => touch(grown, x))) out[j] = true; return; }
      if (grown && far !== null && d < far && [...partBoxes, ...(I.boxes || [])].some(x => touch(grown, x))) out[j] = true;
      else if (grown && (I.boxes || []).some(x => x && d < x.dist && touch(grown, x))) out[j] = true;      // he is farther than all with a part and still before the thing
      else if (I.onDist != null && d < 1.3 * I.onDist && headCutBox(personBox(c, m, asp, 'head'))) out[j] = true;
      else if (I.onDist != null && ['face', 'eyes', 'waist'].includes(I.size) && d < I.onDist) out[j] = true;
    });
  }
  return out;
}
// does one of these hands lie before the mouth, seen from the camera (a hand is 9 cm round its middle)?
export function covers(c, mouth, hands) { const d = q => [q[0] - c.p[0], q[1] - c.p[1], q[2] - c.p[2]], m = d(mouth), far = Math.hypot(...m), u = m.map(v => v / far); return hands.some(h => { const v = d(h), a = v[0] * u[0] + v[1] * u[1] + v[2] * u[2]; return a > 0.05 && a < far - 0.03 && Math.hypot(v[0] - a * u[0], v[1] - a * u[1], v[2] - a * u[2]) < 0.09 * a / far + 0.02; }); }
const round = (c, m) => Math.atan2(c.p[0] - m.x, c.p[2] - m.z), tall = (c, m) => 2 * Math.tan(c.fov * Math.PI / 360) * Math.hypot(c.p[0] - m.x, c.p[2] - m.z);
// which side of the line between two people the camera stands on, for each two who both stay where they are: {"their places": true or false}
function sides(c, people) { const out = {}, N = Object.keys(people).filter(n => !people[n].to).sort(); N.forEach((a, i) => N.slice(i + 1).forEach(b => { const p = people[a], q = people[b]; out[[a, p.x, p.z, b, q.x, q.z].join('|')] = (q.x - p.x) * (c.p[2] - p.z) - (q.z - p.z) * (c.p[0] - p.x) > 0; })); return out; }
// The side of the room the camera really stands on (the name of a view): that wall is opened, whatever word the row gave
export function side(c, views) { const a = Math.atan2(c.p[0] - c.look[0], c.p[2] - c.look[2]), off = v => Math.abs(turnTo(Math.atan2(v.p[0] - v.look[0], v.p[2] - v.look[2]) - a)); return Object.keys(views).reduce((m, n) => off(views[n]) < off(views[m]) ? n : m); }
// Where the camera of a shot stands: round by steps of 15 degrees from the side its row names, further back when that is not enough, until the picture is right. before = {one, m, end, sides}: the shot before and the sides kept so far; say = who speaks; blocks(camera, from, to) = does something of the room stand between these two points.
function choosePlace(cam, views, people, things, asp, before, say, blocks, box) {
  const place = cam.from, portrait = asp < 1, { who: rawWho, thing } = seat(cam, people, things);
  const allNames = Object.keys(people);
  const who = place === 'eyes_of' ? (cam.on === 'all' ? allNames.filter(n => n !== cam.whose) : (cam.on !== cam.whose && people[cam.on] ? [cam.on] : []))
            : place === 'past' ? (cam.on === 'all' ? allNames.filter(n => n !== cam.past) : (cam.on !== cam.past && people[cam.on] ? [cam.on] : []))
            : (rawWho.length ? rawWho : (!thing && allNames.length ? allNames : []));
  const cands = [];
  const danger = place === 'low' ? findDanger(who, people, things) : null;
  if (place === 'low') {
    const lensPairs = [[6, 5], [4, 3], [0, -2]];
    const aims = danger ? [0.55, 0.35, 0.18, 0.0] : [0];
    for (const aim of aims) for (const dy of [0, 0.11]) for (const dist of [1.56, 1.42, 1.20]) for (const [dfov, dpitch] of lensPairs) for (const o of [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6]) cands.push([o * STEP, 1, { dy, dist, dfov, dpitch, aim }]);
  } else if (place === 'high') {
    for (const dy of [0, 0.3, -0.5, -1.0]) for (const dist of [1.05, 1.20, 1.38]) for (const o of [0, 1, -1, 2, -2, 3, -3, 4, -4]) cands.push([o * STEP, 1, { dy, dist }]);
  } else if (place === 'eyes_of') {
    for (const dy of [0, 0.05, -0.05]) for (const dist of [0.06, 0.16, 0.0]) for (const o of [0, 1, -1, 2, -2]) cands.push([o * STEP, 1, { dy, dist }]);
  } else if (place === 'past') {
    for (const wide of [1, 1.35, 1.7]) for (const side of [1, -1]) for (const dist of [1.0, 0.9, 1.15]) for (const dy of [0.04, -0.04, 0.12]) for (const o of [0, 1, -1, 2, -2]) cands.push([o * STEP, wide, { side, dist, dy }]);      // a wider lens first (the far walk must stay in, scored at line of walkOut below), else no past shot at all
  }
  const ks = cam.move === 'still' ? [0] : [0, 0.5, 1];
  const all = [];
  for (const pick of cands) {
    const fs = cam.move === 'follow' ? [0, 0.5, 1] : ks;
    const ends = cam.move === 'follow'
      ? fs.map(f => placeCamera(cam, views, people, things, asp, f, followNow(cam, people, f), pick, box))
      : fs.map(k => placeCamera(cam, views, people, things, asp, k, null, pick, box));
    if (ends.some(e => !e)) continue;
    let bad = 0, nice = 0, why = '';
    const fail = (w, msg) => { bad += w; if (!why) why = msg; };
    for (let ei = 0; ei < ends.length; ei++) {
      const e = ends[ei], fNow = cam.move === 'follow' ? followNow(cam, people, fs[ei]) : null;
      if (box && leavesRoom(e, box, asp)) fail(4, 'wall or room edge');
      if (place !== 'eyes_of' && e.p[2] - e.look[2] < 0.05 * flat(e.p, e.look)) fail(3, 'unbuilt side');
      if (place === 'low') {
        if (e.p[1] < 0.2 - 1e-6 || e.p[1] > 0.4 + 1e-6) fail(2, 'height out of range');
        if (e.fov < 48 - 1e-6 || e.fov > 60 + 1e-6) fail(2, 'lens not 48-60 deg');
        const pitchDeg = Math.atan2(e.look[1] - e.p[1], flat(e.look, e.p)) * 180 / Math.PI;
        if (pitchDeg < 10 - 1e-6 || pitchDeg > 22 + 1e-6) fail(2, 'pitch not 10-22 deg');
        const dFeet = who.length ? Math.min(...who.flatMap(n => { const m = fNow && n === cam.on ? fNow : people[n]; const pts = [[m.x, m.z]]; if (m.to && cam.move !== 'follow') pts.push([(m.x + m.to.x) / 2, (m.z + m.to.z) / 2]); return pts.map(([px, pz]) => Math.hypot(e.p[0] - px, e.p[1], e.p[2] - pz)); })) : Infinity;
        const dDanger = danger ? distToBox(e.p, danger.box) : Infinity;
        const dNear = Math.min(dFeet, dDanger);
        if (dNear < 0.8 - 1e-6 || dNear > 1.6 + 1e-6) fail(2, 'not near 0.8-1.6m');
        for (const [, m] of Object.entries(people)) if (Math.hypot(m.x - e.p[0], m.z - e.p[2]) < 0.72) fail(3, 'too close to feet');
      }
      if (place === 'high') {
        if (e.p[1] - e.look[1] < 0.8) fail(2, 'not high enough');
      }
      const seen = [];
      for (const [n, m] of Object.entries(people)) {
        if (place === 'eyes_of' && n === cam.whose) continue;
        const isPastFg = place === 'past' && n === cam.past;
        const mine = who.includes(n);
        const mAt = fNow && n === cam.on ? { ...m, x: fNow.x, z: fNow.z } : m;
        const b = headBox(e, mAt, asp);
        if (isPastFg) continue;
        if (!b || b[1] <= 0 || b[0] >= 1 || b[3] <= 0 || b[2] >= 1) { if (mine) fail(2, 'nobody in sight'); continue; }
        if (mine && (b[0] < EDGE || b[1] > 1 - EDGE || b[3] > 1 - EDGE + 0.004 || b[2] < 0)) fail(1, 'cut head');
        if (portrait && mine && b[1] > 1 - UI_RIGHT + 0.004) fail(1, 'cut head');
        seen.push(b);
      }
      seen.forEach((a, i) => seen.slice(i + 1).forEach(b => {
        const w = (Math.min(a[1], b[1]) - Math.max(a[0], b[0])) / Math.min(a[1] - a[0], b[1] - b[0]);
        if (w > (portrait ? -0.06 : 0.1)) fail(1, 'heads overlap');
      }));
      if (place === 'low') {
        if (danger) {
          for (const n of who) {
            const m = people[n];
            if (m && m.to && cam.move !== 'follow') {
              const bm = headBox(e, { ...m, x: (m.x + m.to.x) / 2, z: (m.z + m.to.z) / 2 }, asp);
              if (!bm || bm[0] < EDGE || bm[1] > 1 - EDGE || bm[3] > 1 - EDGE + 0.004 || bm[2] < 0) fail(1, 'cut head');
              else seen.push(bm);
            }
          }
          const db = projBox(e, danger.box, asp);
          const visH = db ? Math.min(1, db[3]) - Math.max(0, db[2]) : 0;
          const visW = db ? Math.min(1, db[1]) - Math.max(0, db[0]) : 0;
          if (!db || visH < 0.60) fail(2, 'danger under 60% height');
          if (!db || visW < 0.25) fail(2, 'danger cut at edge');
          const maxHead = seen.length ? Math.max(...seen.map(b => b[3])) : 0;
          if (!db || (seen.length && db[3] <= maxHead)) fail(2, 'danger not higher than person');
          nice += visH * 0.5 + visW * 0.4;
        } else if (who.length) {
          const pbs = who.map(n => personBox(e, fNow && n === cam.on ? { ...people[n], x: fNow.x, z: fNow.z } : people[n], asp)).filter(Boolean);
          const visH = pbs.length ? Math.max(...pbs.map(b => Math.min(1, b[3]) - Math.max(0, b[2]))) : 0;
          if (visH < 0.60) fail(2, 'person does not tower');
          nice += visH * 0.4;
        }
      }
      if (place === 'past') {
        const fgIsPerson = !!people[cam.past], fgBox = !fgIsPerson ? thingBox(things[cam.past]) : null;
        const fgR = fgIsPerson ? 0.21 : (fgBox ? clamp(Math.max(fgBox.width || 0, fgBox.height || 0) * 0.5, 0.08, 0.45) : 0.14);
        const fgB = fgIsPerson ? personBox(e, people[cam.past], asp, 'head') : pointBox(e, thingPt(things[cam.past]), asp, fgR);
        if (!fgB) fail(2, 'foreground out of view');
        else {
          const leftOk = fgB[0] < 0 && fgB[1] >= 0.18 && fgB[1] <= 0.38;
          const rightOk = fgB[1] > 1 && fgB[0] >= 0.62 && fgB[0] <= 0.82;
          if (!leftOk && !rightOk) fail(2, 'foreground not 20-35% at edge');
          for (const hb of seen) if (fgB[0] < hb[1] && hb[0] < fgB[1] && fgB[2] < hb[3] && hb[2] < fgB[3]) fail(2, 'foreground covers subject');
        }
        if (walkOut(e, who, people, asp)) fail(2, 'walk out of the picture');      // the far figure's whole walk stays in: a wider place first (scored), else no past shot at all (below)
      }
      if (thing && Object.entries(people).some(([n, m]) => !(place === 'eyes_of' && n === cam.whose) && !(place === 'past' && n === cam.past) && screens(e, m, thing, asp))) fail(3, 'person in the way');
      if (who.length) for (const [n, m] of Object.entries(people)) {
        if (who.includes(n) || (place === 'eyes_of' && n === cam.whose) || (place === 'past' && n === cam.past)) continue;
        if (who.some(w => { const q = people[w]; return screens(e, m, [q.x, HEAD.eye + tall0(q), q.z], asp); })) fail(3, 'person in the way');
      }
      if (who.length && who.some(w => { const q = fNow && w === cam.on ? { ...people[w], x: fNow.x, z: fNow.z } : people[w]; return thingBlocks(e, [q.x, HEAD.eye + tall0(q), q.z], things, place === 'past' ? cam.past : null); })) fail(4, 'thing in the way');
    }
    const score = nice - Math.abs(pick[0]) * 0.02 - 10 * bad;
    all.push({ pick, bad, score, ends, why });
  }
  all.sort((a, b) => b.score - a.score || Math.abs(a.pick[0]) - Math.abs(b.pick[0]));
  let best = all[0] || { pick: [0, 1], bad: 5, score: -50, ends: [], why: 'nobody in sight' };
  if (blocks && all.length) {
    const hides = e => who.filter(n => { const m = people[n], w = flat(e.p, [m.x, 0, m.z]) || 1, r = [(m.z - e.p[2]) / w * 0.12, (e.p[0] - m.x) / w * 0.12], y = HEAD.eye + tall0(m); return [[0, 0], [1, 0], [-1, 0]].some(([s, d]) => blocks(e, e.p, [m.x + s * r[0], y + d, m.z + s * r[1]])); }).length;
    best = null;
    for (const a of all) {
      if (a.bad >= 1) { if (!best) best = a; break; }
      if (best && best.score >= a.score) break;
      const n = Math.max(...a.ends.map(e => hides(e)));
      const score = a.score - 20 * n, bad = a.bad + 2 * n;
      if (!best || score > best.score) best = { ...a, bad, score, why: n ? 'blocked' : a.why };
    }
  }
  if (!best || best.bad >= 1) {
    const det = place === 'eyes_of' ? ` (${cam.whose})` : place === 'past' ? ` (${cam.past})` : '';
    delete cam.from; delete cam.whose; delete cam.past;
    cam.fromNote = `no ${place} shot${det}: fell back to ordinary camera (${best?.why || 'framing fault'})`;
    return choose(cam, views, people, things, asp, before, say, blocks, box);
  }
  return best;
}

export function choose(cam, views, people, things, asp, before = {}, say = [], blocks = null, inside = null) {
  const box = boxOf(views, inside), { who, thing, open } = seat(cam, people, things), one = who.length === 1 ? who[0] : '', portrait = asp < 1;
  if (cam.from && PLACES.includes(cam.from)) return choosePlace(cam, views, people, things, asp, before, say, blocks, box);
  if (open) return { pick: [0, 1], bad: 0 };
  // OVER (27 Dec 2026): cam.over = the listener in this row: the camera looks at cam.on over his shoulder. Right only when (scored below, each a bad of 1)
  // the speaker's face is three quarters front, his whole head inside with the usual edges, the listener's head in the outer third, at least 1.25 times
  // as high, covering nothing of the speaker's head (he may be cut by the edge or the bottom: the edge rules do not count for him), seen from behind or
  // beside (the camera behind the line of his shoulders). No candidate (bad 1 or more): the shot falls back to on "all", size waist, without over (below).
  const overOn = cam.over && people[cam.on] && people[cam.over] && cam.over !== cam.on ? cam.on : '', overWho = overOn ? cam.over : '';
  // two beside each other (1.0 to 1.35 m apart, the beside distances) in a waist picture of both: their middles at a third and two thirds (scored below)
  const twoNear = cam.on === 'all' && cam.size === 'waist' && who.length === 2 && !people[who[0]].to && !people[who[1]].to && Math.hypot(people[who[1]].x - people[who[0]].x, people[who[1]].z - people[who[0]].z) >= 0.99 && Math.hypot(people[who[1]].x - people[who[0]].x, people[who[1]].z - people[who[0]].z) <= 1.36;
  const run = (withBox, cands) => {      // the candidates scored one way: with the room's law (withBox) or as they were scored before it; cands = extra picks (the face-screen rescue below), else both sides 7 steps round at each width
    const list = cands || (Object.keys(people).length > 1 ? [1, 1.15, 1.35] : [1]).flatMap(wide => [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7].map(o => [o * STEP, wide]));
    const all = []; for (const pick of list) { const o = Math.round(pick[0] / STEP), wide = pick[1];
      const ks = cam.move === 'still' || cam.move === 'follow' ? [0] : withBox ? [0, 0.5, 1] : [0, 1], ends = withBox && cam.move === 'follow' ? [0, 0.5, 1].map(f => camera(cam, views, people, things, asp, f, followNow(cam, people, f), pick, box)) : ks.map(k => camera(cam, views, people, things, asp, k, null, pick, withBox ? box : null)), c = ends[0]; let bad = c.p[2] - c.look[2] < 0.05 * flat(c.p, c.look) ? 3 : 0, nice = 0;      // a room is open to the front: nobody looks out of the set
      if (withBox) for (const e of ends) if (leavesRoom(e, box, asp)) bad += 4;      // no corner of the picture looks past the end of the walls, the floor or the ceiling, at the start, middle or end of the camera's way
      for (const e of ends) if (e.look[1] - e.p[1] > UP_MOST * flat(e.look, e.p)) bad += 3;      // nobody is looked at from the floor: so near that the lens had to turn up at the ceiling (the bus, 27 Dec 2026)
      for (const e of ends) { const seen = [], late = []; let spB = null, liB = null;
        for (const [n, m] of Object.entries(people)) for (const q of m.to && cam.move !== 'follow' ? [m, m.to] : [m]) { const b = headBox(e, q, asp), mine = who.includes(n), overMe = overWho && n === overWho && q === m;
          if (q === m && n === overOn) spB = b; if (overMe) liB = b;
          if (!b || b[1] <= 0 || b[0] >= 1 || b[3] <= 0 || b[2] >= 1) { if (!overMe && mine) bad += 2; else if (!overMe && b && (b[0] >= 1 ? b[0] - 1 : b[1] <= 0 ? -b[1] : 9) < 0.6 * (b[1] - b[0])) bad += 0.5; continue; }      // his head is out and his shoulder is not: a sleeve at the edge (the listener of a shoulder shot may be cut by the edge or the bottom)
          if (!overMe && (cam.size !== 'eyes' || !mine)) bad += (b[0] < EDGE || b[1] > 1 - EDGE ? (portrait && !mine ? 2.5 : 1) : 0) + (b[3] > 1 - EDGE + 0.004 ? 1 : 0); if (portrait && mine && b[1] > 1 - UI_RIGHT + 0.004) bad += 1; if (q === m) seen.push(b); if (q !== m || !m.to) late.push(b); }
        for (const S of [seen, late]) S.forEach((a, i) => S.slice(i + 1).forEach(b => { const w = (Math.min(a[1], b[1]) - Math.max(a[0], b[0])) / Math.min(a[1] - a[0], b[1] - b[0]); if (w > (portrait ? -0.06 : 0.1)) bad += (portrait ? 2 : 1) + Math.max(0, w); }));
        if (overWho) { const sp = people[overOn], li = people[overWho], faceOf = (m, t) => Number.isFinite(m.look) ? m.look : Number.isFinite(m.yaw) ? m.yaw : Math.atan2(t.x - m.x, t.z - m.z);
          if (!spB || Math.abs(turnTo(round(e, sp) - faceOf(sp, li))) > SPEAKS || spB[2] < 0) bad += 1;      // the speaker three quarters front, his whole head in (the usual x/top edges are the generic bad above)
          if (!liB || liB[1] <= 0 || liB[0] >= 1 || liB[3] <= 0 || liB[2] >= 1) bad += 1; else { const mid = (liB[0] + liB[1]) / 2;
            if (!(mid < 0.33 || mid > 0.67)) bad += 1;
            if (spB && liB[3] - liB[2] < 1.25 * (spB[3] - spB[2])) bad += 1;
            if (spB && liB[0] < spB[1] && spB[0] < liB[1] && liB[2] < spB[3] && spB[2] < liB[3]) bad += 1; }
          if (walkOut(e, [overOn], people, asp)) bad += 2;      // the far figure's whole walk stays in, at its start, middle and end: a wider candidate first (scored), else no shoulder shot (below)
          if (Math.cos(turnTo(round(e, li) - faceOf(li, sp))) > 0) bad += 1; }      // the camera behind the line of his shoulders: behind or beside him
        if (twoNear && e === ends[0] && seen.length === 2) { const ms = seen.map(b => (b[0] + b[1]) / 2).sort((a, b) => a - b);
          if (ms[0] < 0.30 || ms[0] > 0.40) bad += 1; if (ms[1] < 0.60 || ms[1] > 0.70) bad += 1; } }      // two beside each other at a third and two thirds across (where the room allows: the best candidate at least gets closest)
      if (thing) for (const e of ends) if (Object.values(people).some(m => (m.to && cam.move !== 'follow' ? [m, m.to] : [m]).some(q => screens(e, q, thing, asp)))) bad += 3;
      if (thing && things[cam.on]?.text) for (const e of ends) if (e.read && !e.read.ok) bad += 2;      // words to be read on the thing itself: a view that cannot give the law (readFrame) is a fault, however pretty
      if (!overWho && who.length) for (const e of ends) if (Object.entries(people).some(([n, m]) => !who.includes(n) && who.some(w => { const q = people[w]; if (screens(e, m, [q.x, HEAD.eye + tall0(q), q.z], asp)) return true;      // a person in front never covers the face of the one filmed (screens, in either picture): a nearer body over his head is the same fault, beside him with heads apart is a two-shot
        if (portrait || cam.size === 'face' || Math.hypot(m.x - q.x, m.z - q.z) >= 1.45) return false; const pb = personBox(e, m, asp), hb = headBox(e, q, asp); return !!(pb && hb && dTo(e, m) < dTo(e, q) - 0.05 && pb[0] < hb[1] && hb[0] < pb[1] && pb[2] < hb[3] && hb[2] < pb[3]); }))) bad += 4;
      if (who.length) for (const e of ends) if (who.some(w => { const q = people[w]; return thingBlocks(e, [q.x, HEAD.eye + tall0(q), q.z], things); })) bad += 4;
      if (one) { const m = people[one]; if (before.m && Math.hypot(before.m.x - m.x, before.m.z - m.z) < 0.8 && cam.move !== 'follow') { const s = tall(c, m) / tall(before.end, before.m); if (s < 4 / 3 && s > 0.75 && Math.abs(turnTo(round(c, m) - round(before.end, before.m))) < CUT) bad += 1; } }
      const now = sides(c, people); for (const [n, s] of Object.entries(before.sides || {})) if (n in now && now[n] !== s) bad += overWho ? 4 : 1.5;      // the sides law above every other: in a shoulder shot a camera that crossed the line between the two is the worst candidate there is
      for (const n of who) { const m = people[n]; if (m.to && Number.isFinite(m.look)) nice -= 0.3 * Math.max(0, Math.abs(turnTo(m.look - round(c, m))) - 1.2); }      // who walks is seen from before him
      for (const n of say) { const m = people[n]; if (m && Number.isFinite(m.look)) nice -= 0.5 * Math.max(0, Math.abs(turnTo(m.look - round(c, m))) - SPEAKS); }
      if (who.length > 1) { const a = Math.atan2(c.p[0] - c.look[0], c.p[2] - c.look[2]); let m = 0.75; who.forEach((n, i) => who.slice(i + 1).forEach(q => { m = Math.min(m, Math.abs((people[n].x - people[q].x) * Math.cos(a) - (people[n].z - people[q].z) * Math.sin(a))); })); nice += m; }      // two people stand well apart across the picture
      if (portrait && who.length > 1) nice -= 0.5 * Math.max(...who.map(n => tall(c, people[n])));      // upright: they fill the height, one a little before the other
      const at = thing || [people[who[0]].x, 0, people[who[0]].z], gap = Math.min(0.42, ...Object.entries(people).filter(([n]) => !who.includes(n)).map(([, m]) => near([m.x, 0, m.z], who.length > 1 ? c.look : at, c.p)));
      const score = gap + nice - Math.abs(o) * 0.006 - (wide - 1) * 0.4 - Math.max(0, c.fov - 50) * 0.01 - 10 * bad; all.push({ pick, bad, score, ends }); }
    all.sort((a, b) => b.score - a.score || Math.abs(a.pick[0]) - Math.abs(b.pick[0])); if (!blocks) return all[0];
    // what stands between the camera and a head that must be seen (a post, a cupboard, a lamp): asked of the best places first, until none of the rest can be better
    const hides = e => who.flatMap(n => people[n].to && cam.move !== 'follow' ? [people[n], people[n].to] : [people[n]]).filter(m => { const w = flat(e.p, [m.x, 0, m.z]) || 1, r = [(m.z - e.p[2]) / w * 0.12, (e.p[0] - m.x) / w * 0.12], y = HEAD.eye + tall0(m); return [[0, 0], [1, 0], [-1, 0], [0, -0.25]].some(([s, d]) => blocks(e, e.p, [m.x + s * r[0], y + d, m.z + s * r[1]])); }).length;
    const veiled = e => { if (!thing) return 0; const w = flat(e.p, thing) || 1, r = [(thing[2] - e.p[2]) / w * 0.08, (e.p[0] - thing[0]) / w * 0.08]; return [[0, 0], [1, 0], [-1, 0], [0, 0.06]].some(([s, d]) => blocks(e, e.p, [thing[0] + s * r[0], thing[1] + d, thing[2] + s * r[1]])) ? 1 : 0; };      // nor a chair before the thing one is to see
    let best = null; for (const a of all) { if (best && best.score >= a.score) break; const n = Math.max(...a.ends.map(e => hides(e) + veiled(e))), score = a.score - 20 * n; if (!best || score > best.score) best = { ...a, bad: a.bad + 2 * n, score }; }
    return best;
  };
  let got;
  if (!box) got = run(false); else {
    const before2 = run(false);      // as the cameras were scored before the room's law: kept exactly where that camera breaks no law
    const ks = cam.move === 'still' || cam.move === 'follow' ? [0] : [0, 0.5, 1];
    const okA = cam.move === 'follow' ? [0, 0.5, 1].every(f => { const e = camera(cam, views, people, things, asp, f, followNow(cam, people, f), before2.pick, null); return e.fov <= 62 && !leavesRoom(e, box, asp); })
                                      : ks.every(k => { const e = camera(cam, views, people, things, asp, k, null, before2.pick, null); return e.fov <= 62 && !leavesRoom(e, box, asp); });
    got = okA ? before2 : run(true);
  }
  if (!overWho && who.length) {      // THE FACE-SCREEN RESCUE (27 Dec 2026): a person in front covering a filmed face (screens) is never the chosen picture. The sides above (7 steps either way) come first; still covered: nearer (a smaller width, past him), then higher (pick[2] metres up); still covered and the shot is of one of two: the two side by side, on "all", waist (a third person or a shot already of all keeps the best there was)
    const atEnds = pk => cam.move === 'follow' ? [0, 0.5, 1].map(f => [camera(cam, views, people, things, asp, f, followNow(cam, people, f), pk, box), followNow(cam, people, f)])
      : (cam.move === 'still' ? [0] : [0, 0.5, 1]).map(k => [camera(cam, views, people, things, asp, k, null, pk, box), null]);
    const screened = pk => atEnds(pk).some(([e, now]) => who.some(w => { const q0 = people[w], q = now && w === cam.on ? { ...q0, x: now.x, z: now.z } : q0, eyes = [[q.x, HEAD.eye + tall0(q), q.z]]; if (q.to && cam.move !== 'follow') eyes.push([q.to.x, HEAD.eye + tall0(q), q.to.z]); return eyes.some(pt => Object.entries(people).some(([n, m]) => !who.includes(n) && screens(e, m, pt, asp))); }));
    if (screened(got.pick)) {
      const steps = [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7]; let free = null;
      for (const tries of [[0.85, 0.7].flatMap(wide => steps.map(o => [o * STEP, wide])), [0.35, 0.7, 1.05].flatMap(dy => steps.map(o => [o * STEP, 1, dy]))]) {
        const cand = run(!!box, tries); if (cand && !screened(cand.pick)) { free = cand; break; }
      }
      if (free) got = free;
      else if (who.length === 1 && Object.keys(people).length === 2) {
        Object.assign(cam, { on: 'all', size: 'waist' }); delete cam.over; cam.faceNote = `no free side for ${who[0]}: both together, waist`;
        return choose(cam, views, people, things, asp, before, say, blocks, inside);
      }
    }
  }
  if (overWho && got.bad >= 1) {      // no candidate is a shoulder shot: the shot becomes the two together, and the note on it says so (paper.js lacks it)
    Object.assign(cam, { on: 'all', size: 'waist' }); delete cam.over; cam.overNote = `no shoulder shot of ${overOn} over ${overWho}: both together, waist`;
    return choose(cam, views, people, things, asp, before, say, blocks, inside);
  }
  return got;
}
// UPRIGHT: the best place for this shot's camera; a shot that cannot be made upright becomes a closer one of the same person (the row's words are changed), never black bars and never a cut head
export function upright(s, views, asp, before = {}, blocks = null, inside = null) {
  const box = boxOf(views, inside), c = s.cam; delete c.over; const ask = () => { const g = choose(c, views, s.people, s.things, asp, before, s.say || [], blocks, box); return seat(c, s.people, s.things).who.length > 1 && camera(c, views, s.people, s.things, asp, 0, null, g.pick, box).tall > UPRIGHT.most ? { ...g, bad: Math.max(g.bad, 1) } : g; }; if (c.size === 'eyes') c.size = 'face';
  let { who } = seat(c, s.people, s.things); if (who.length === 1 && s.people[who[0]].to) c.move = 'follow';      // who walks is followed: the picture is not opened to hold the whole way
  let got = ask();
  const tooSmall = who.length === 2 && camera(c, views, s.people, s.things, asp, 0, null, got.pick, box).tall > 2.25;
  if ((got.bad >= 1 || tooSmall) && who.length === 2 && who.every(n => !s.people[n].to && !s.people[n].fixed)) {      // two stand closer, drawn so in the upright picture alone (row.up); nobody who walks or sits is moved
    const [a, b] = who.map(n => s.people[n]), d = Math.hypot(b.x - a.x, b.z - a.z), kept = [{ ...a }, { ...b }], mx = (a.x + b.x) / 2, mz = (a.z + b.z) / 2;
    if (d > NEAR) { for (const m of [a, b]) { m.x = mx + (m.x - mx) * NEAR / d; m.z = mz + (m.z - mz) * NEAR / d; } got = ask();
      if (got.bad >= 1) [a, b].forEach((m, i) => Object.assign(m, kept[i])); else if (s.row) s.row.up = Object.fromEntries(who.map(n => [n, { x: s.people[n].x, z: s.people[n].z }])); }
  }
  if (got.bad >= 1 && who.length > 1) { const one = who.includes(s.lead) ? s.lead : who[0]; Object.assign(c, { on: one, size: 'waist', move: s.people[one].to ? 'follow' : 'still' }); who = [one]; got = ask(); }
  if (got.bad >= 1 && who.length === 1 && c.size !== 'face') { c.size = 'face'; got = ask(); }
  return got;
}
// THE CAMERA LAW (27 Dec 2026): follow (lag + lead air), punch (7% nearer in 3 frames), draw_back (1.2-2s pull back from face/thing), turn_round (10-16 deg arc), each guarded at start, middle and end.
export function moveCamera(s, views, asp, pick, inside = null, f = 0, now = null) {
  const box = boxOf(views, inside), mv = s.row?.cam_move, base = camera(s.cam, views, s.people, s.things, asp, 0, null, pick, box);
  if (!mv) return base;
  const dur = Math.max((s.row?.to ?? 1) - (s.row?.from ?? 0), 1);
  if (mv.move === 'follow') {
    const w = mv.who, m = s.people[w]; if (!m || !m.to) return base;
    const fCam = { ...s.cam, on: w, size: s.cam.size === 'room' ? 'whole' : s.cam.size, move: 'follow' };
    const fBase = camera(fCam, views, s.people, s.things, asp, 0, null, pick, box);
    const lag = mv.lag || 5, u = clamp((f - lag) / Math.max(dur - lag, 1));
    const at = now || { x: m.x + (m.to.x - m.x) * u, z: m.z + (m.to.z - m.z) * u };
    const dx = m.to.x - m.x, dz = m.to.z - m.z, len = Math.hypot(dx, dz) || 1, dir = [dx / len, dz / len];
    const lead = clamp((mv.lead || 0.14) * fBase.tall * asp, 0.14, 0.48);
    const P = Object.values(views).map(v => v.p), X = P.map(p => p[0]), cbox = [Math.min(...X) - 0.3, Math.max(...X) + 0.3, 0.3, Math.max(...P.map(p => p[2])) + 0.1];
    const sx = at.x - m.x, sz = at.z - m.z;
    return { ...fBase, look: [fBase.look[0] + sx + dir[0] * lead, fBase.look[1], fBase.look[2] + sz + dir[1] * lead], p: [clamp(fBase.p[0] + sx + dir[0] * lead * 0.45, cbox[0], cbox[1]), fBase.p[1], clamp(fBase.p[2] + sz + dir[1] * lead * 0.45, cbox[2], cbox[3])] };
  }
  if (mv.move === 'punch') {
    const u = ease(clamp((f - (mv.at ?? 10)) / Math.max(mv.frames || 3, 1))), sc = 1 - (mv.near || 0.07) * u;
    const look = [base.look[0], base.look[1] + 0.04 * u, base.look[2]];
    return { ...base, p: [0, 1, 2].map(i => look[i] + (base.p[i] - look[i]) * sc), look, tall: base.tall * sc };
  }
  if (mv.move === 'draw_back') {
    const foc = mv.focus, isThing = !s.people[foc] && !!s.things[foc], isPerson = !!s.people[foc];
    let startCam = isPerson || isThing ? camera({ ...s.cam, on: foc, size: isThing ? 'thing' : 'face', move: 'still' }, views, s.people, s.things, asp, 0, null, [pick[0], 1], box) : wider(base, 0.65);
    if (isPerson && Object.entries(s.people).some(([n, o]) => n !== foc && headCutBox(headBox(startCam, o, asp)))) startCam = wider(startCam, 0.80);
    const u = ease(clamp((f - (mv.from ?? 10)) / Math.max((mv.to ?? 50) - (mv.from ?? 10), 1)));
    return { p: [0, 1, 2].map(i => startCam.p[i] + (base.p[i] - startCam.p[i]) * u), look: [0, 1, 2].map(i => startCam.look[i] + (base.look[i] - startCam.look[i]) * u), fov: startCam.fov + (base.fov - startCam.fov) * u, tall: startCam.tall + (base.tall - startCam.tall) * u };
  }
  if (mv.move === 'turn_round') {
    const rad = (mv.deg || 13) * Math.PI / 180, u = ease(clamp((f - (mv.from ?? 10)) / Math.max((mv.to ?? dur) - (mv.from ?? 10), 1)));
    const swing = (mv.bias || 0) + (-0.5 + u) * rad;
    return camera(s.cam, views, s.people, s.things, asp, 0, null, [pick[0] + swing, pick[1]], box);
  }
  return base;
}
export function moveOk(s, views, asp, pick, inside = null, blocks = null) {
  const box = boxOf(views, inside), mv = s.row?.cam_move; if (!mv) return true;
  const dur = Math.max((s.row?.to ?? 1) - (s.row?.from ?? 0), 1), portrait = asp < 1, maxR = 1 - EDGE - (portrait ? UI_RIGHT : 0);
  const { who, thing } = seat(s.cam, s.people, s.things);
  const pts = mv.move === 'follow' ? [0, dur * 0.25, dur * 0.5, dur * 0.75, dur] : [0, dur / 2, dur];
  const cams = pts.map(f => moveCamera(s, views, asp, pick, box, f, null));
  const headIn = (e, q) => { const b = headBox(e, q, asp); return !!(b && b[0] >= 0.02 && b[1] <= (portrait ? 0.94 : 0.98) && b[2] >= 0.02 && b[3] <= 0.985); };
  const blocked = (e, pt) => { if (!blocks) return false; const w = flat(e.p, pt) || 1, r = [(pt[2] - e.p[2]) / w * 0.12, (e.p[0] - pt[0]) / w * 0.12]; return [[0, 0], [1, 0], [-1, 0], [0, -0.25]].some(([k, d]) => blocks(e, e.p, [pt[0] + k * r[0], pt[1] + d, pt[2] + k * r[1]])); };
  for (let idx = 0; idx < pts.length; idx++) {
    const e = cams[idx];
    if (e.p[2] - e.look[2] < 0.05 * flat(e.p, e.look)) return false;
    if (e.look[1] - e.p[1] > UP_MOST * flat(e.look, e.p)) return false;
    if (box && (e.fov > 62 || leavesRoom(e, box, asp))) return false;
    if (mv.move === 'follow') {
      const w = mv.who, m = s.people[w]; if (!m || !m.to) return false;
      const lag = mv.lag || 5, u = clamp((pts[idx] - lag) / Math.max(dur - lag, 1));
      const q = { ...m, x: m.x + (m.to.x - m.x) * u, z: m.z + (m.to.z - m.z) * u };
      if (!headIn(e, q)) return false;
      const hpt = [q.x, HEAD.eye + tall0(q), q.z], cpt = [q.x, 1.0 * (q.k || 1), q.z];
      if (Object.entries(s.people).some(([n, o]) => n !== w && (Math.hypot(o.x - e.p[0], o.z - e.p[2]) < 1.0 || screens(e, o, hpt, asp) || screens(e, o, cpt, asp)))) return false;
      if (blocked(e, hpt) || blocked(e, cpt)) return false;
    } else if (mv.move === 'draw_back') {
      const foc = mv.focus;
      if (idx === 0) {
        if (s.people[foc] && !headIn(e, s.people[foc])) return false;
        const pt = s.people[foc] ? [s.people[foc].x, HEAD.eye + tall0(s.people[foc]), s.people[foc].z] : thingPt(s.things[foc]);
        if (pt && Object.entries(s.people).some(([n, o]) => n !== foc && screens(e, o, pt, asp))) return false;
        if (pt && blocked(e, pt)) return false;
      } else if (idx === 2) {
        for (const n of who) { const q = s.people[n]; if (!headIn(e, q)) return false; const hpt = [q.x, HEAD.eye + tall0(q), q.z]; if (Object.entries(s.people).some(([k, o]) => !who.includes(k) && screens(e, o, hpt, asp))) return false; if (blocked(e, hpt)) return false; }
      }
    } else {
      for (const n of who) { const q = s.people[n]; if (!headIn(e, q)) return false; const hpt = [q.x, HEAD.eye + tall0(q), q.z]; if (Object.entries(s.people).some(([k, o]) => !who.includes(k) && screens(e, o, hpt, asp))) return false; if (blocked(e, hpt)) return false; }
      if (thing && Object.values(s.people).some(o => screens(e, o, thing, asp))) return false;
    }
  }
  if (mv.move === 'draw_back') {
    const d0 = Math.hypot(cams[0].p[0] - cams[0].look[0], cams[0].p[1] - cams[0].look[1], cams[0].p[2] - cams[0].look[2]);
    const d1 = Math.hypot(cams[2].p[0] - cams[2].look[0], cams[2].p[1] - cams[2].look[1], cams[2].p[2] - cams[2].look[2]);
    if (!(d1 > d0 * 1.05)) return false;
  }
  return true;
}
// The picks of shots in a row, [{cam, people, things, say}] (null = a flat insert): each knows the picture before it, so a cut changes the size or the angle, and two people keep their sides until somebody walks
// With the picks come, for goodSides: bad and score, the sums over the shots, flips, how often two changed sides, and before, what a list that goes on from here is given.
export function picks(list, views, asp, blocks = null, inside = null, before = {}) {
  const box = boxOf(views, inside), told = { bad: 0, score: 0, flips: 0 };
  const out = list.map(s => { if (!s) { before = { sides: before.sides }; return null; }
    let got = asp < 1 ? upright(s, views, asp, before, blocks, box) : choose(s.cam, views, s.people, s.things, asp, before, s.say || [], blocks, box), { pick } = got;
    if (box && asp >= 1) {      // no camera holds them all inside the room: come nearer with the one who matters (who speaks or acts), as upright does
      const leaves = pk => [0, 0.5, 1].some(f => {      // the camera as it is drawn: followed where he walks, widened by the slow push in where code laid one
        let e = camera(s.cam, views, s.people, s.things, asp, f, s.cam.move === 'follow' ? followNow(s.cam, s.people, f) : null, pk, box);
        const row = s.row; if (row?.push && row.from != null) e = wider(e, pushed(row, row.from + f * (row.to - row.from)));
        return leavesRoom(e, box, asp);
      });
      let who = seat(s.cam, s.people, s.things).who;
      if (who.length > 1 && leaves(pick)) { const one = who.includes(s.lead) ? s.lead : (s.say || []).find(n => who.includes(n)) || who[0];
        Object.assign(s.cam, { on: one, size: 'waist', move: s.people[one].to ? 'follow' : 'still' }); who = [one]; pick = (got = choose(s.cam, views, s.people, s.things, asp, before, s.say || [], blocks, box)).pick; }
      if (who.length === 1 && s.cam.size !== 'face' && s.cam.size !== 'thing' && !s.people[s.cam.on]?.to && leaves(pick)) { s.cam.size = 'face'; pick = (got = choose(s.cam, views, s.people, s.things, asp, before, s.say || [], blocks, box)).pick; }
    }
    { const c0 = camera(s.cam, views, s.people, s.things, asp, 0, null, pick, box);      // WORDS ON THE THING ITSELF: no view gave the law (readFrame): the words stand as a plate (cam.readPlate, taken by paper.js) and the shot stays as it was: a waist shot of the holder (of all where none holds it); with nobody in it the thing shot stands as written, plate over it
      if (c0.read && !c0.read.ok) {
        s.cam.readPlate = { what: plateWhat(s.cam.on), text: s.things[s.cam.on]?.text || '' };
        if (c0.read.holder) Object.assign(s.cam, { on: c0.read.holder, size: 'waist', move: 'still' });
        else if (Object.keys(s.people).length) Object.assign(s.cam, { on: 'all', size: 'waist', move: 'still' });
        delete s.cam.over;
        pick = (got = asp < 1 ? upright(s, views, asp, before, blocks, box) : choose(s.cam, views, s.people, s.things, asp, before, s.say || [], blocks, box)).pick;
      } }
    if (s.row?.cam_move) {
      const mv = s.row.cam_move;
      if (mv.move === 'follow' && s.people[mv.who]) {
        const fCam = { ...s.cam, on: mv.who, size: s.cam.size === 'room' ? 'whole' : s.cam.size, move: 'follow' };
        const fp = choose(fCam, views, s.people, s.things, asp, before, s.say || [], blocks, box).pick;
        const okP = [fp, pick, [0, 1], [-STEP, 1], [STEP, 1], [-2 * STEP, 1], [2 * STEP, 1], [-3 * STEP, 1], [3 * STEP, 1], [0, 1.15]].find(pk => moveOk(s, views, asp, pk, box, blocks));
        if (okP) pick = okP; else s.row.cam_move = null;
      } else if (mv.move === 'turn_round') {
        const rad = (mv.deg || 13) * Math.PI / 180;
        const okBias = [0, rad / 2, -rad / 2].find(b => { mv.bias = b; return moveOk(s, views, asp, pick, box, blocks); });
        if (okBias === undefined) { delete mv.bias; s.row.cam_move = null; } else mv.bias = okBias;
      } else if (mv.move === 'draw_back') {
        const okP = [pick, [0, 1], [-STEP, 1], [STEP, 1], [-2 * STEP, 1], [2 * STEP, 1]].find(pk => moveOk(s, views, asp, pk, box, blocks));
        if (okP) pick = okP; else s.row.cam_move = null;
      } else if (!moveOk(s, views, asp, pick, box, blocks)) s.row.cam_move = null;
    }
    const c = camera(s.cam, views, s.people, s.things, asp, 0, null, pick, box), one = s.cam.on !== 'all' && SIZES[s.cam.size] && s.people[s.cam.on], still = s.cam.move === 'still';
    const now = sides(c, s.people); told.bad += got.bad; told.score += got.score || 0; told.flips += Object.keys(now).filter(n => before.sides && n in before.sides && before.sides[n] !== now[n]).length;
    before = { m: one && !(one.to) ? one : null, end: still ? c : camera(s.cam, views, s.people, s.things, asp, 1, null, pick, box), sides: { ...before.sides, ...now } }; return pick; });
  return Object.assign(out, told, { before });
}
// THE GOOD SIDE (K12, 27 Dec 2026): the view a run of rows is filmed from is picked, not taken as it comes. A run = rows one after the other in one place and set that keep one side: the same near pair, or somebody who was in the
// row before; a card or a row with nobody neither ends it nor is changed. Each view of GENERAL is tried on the whole run (look(rows, index of the first) lays their places for it and gives what picks() takes): the fewest changes of
// side, then the least bad, then the higher score; the writer's own wins a tie, and without a fault no other is tried. Left as they are: a row with camera.keep, a moment typed by hand, a view a place names for one purpose (every
// name not in GENERAL), and the whole of a run with a walk from or to a door (a spot whose name or words say door: it is on one side only). Writes camera.view into shots; returns {runs, faulty: runs with no view without fault, moved}.
export const GENERAL = ['front', 'left', 'right'];      // the views a row may name (stagerows.WORDS); a place's others are for one purpose: mirror, counter, over, back, low, top
export function goodSides(shots, spots, views, look, asp, blocks = null, inside = null) {
  const card = s => s.kind === 'insert' && s.insert, who = s => (s.who || []).map(p => p.person), near = s => s.near && JSON.stringify(Object.entries(s.near).sort()), view = s => s.camera?.view || 'front', door = n => /door/i.test(`${n} ${spots[n]?.what || ''}`);
  const free = s => !card(s) && who(s).length > 0 && !s.own && !s.camera?.keep && GENERAL.includes(view(s));
  const starts = [0], moved = []; let last = null, before = {}, faulty = 0;
  shots.forEach((s, i) => { if (card(s) || !who(s).length) return; if (last && (s.place !== last.place || s.set !== last.set || !who(s).some(n => who(last).includes(n)) && !(near(s) && near(s) === near(last)))) starts.push(i); last = s; });
  starts.forEach((a, k) => {
    const rows = shots.slice(a, starts[k + 1]), mine = rows.filter(free);
    const tried = (v, best) => { let t = { view: v, flips: 0, bad: 0, score: 0, before };      // copies: nothing that is only tried is written into the rows; shot by shot, and left as soon as it can no longer beat best
      for (const x of look(rows.map(s => ({ ...s, camera: { ...s.camera, ...(v && free(s) ? { view: v } : {}) } })), a)) { const P = picks([x], views, asp, blocks, inside, t.before); t = { view: v, flips: t.flips + P.flips, bad: t.bad + P.bad, score: t.score + P.score, before: P.before }; if (best && (t.flips - best.flips || t.bad - best.bad) > 0) break; }
      return t; };
    let best = tried(null);
    if (best.bad > 0 && mine.length && !rows.some(s => (s.who || []).some(p => p.to_spot && p.to_spot !== p.spot && (door(p.spot) || door(p.to_spot))))) {
      for (const v of GENERAL) if (views[v] && mine.some(s => view(s) !== v)) { const t = tried(v, best); if ((t.flips - best.flips || t.bad - best.bad || best.score - t.score) < 0) best = t; }
      if (best.bad > 0) faulty++;
    }
    if (best.view) { moved.push({ row: a, last: a + rows.length - 1, from: [...new Set(mine.map(view))].join('/'), to: best.view }); for (const s of mine) s.camera = { ...s.camera, view: best.view }; }
    before = best.before;
  });
  return { runs: starts.length, faulty, moved };
}
// The key light of a shot: the room's own, brought round to the face one looks at (want = where that face looks) until it falls on it from at most 35 degrees beside; never from behind the back wall. Its height stays.
export function keyTo(key, want) { const a = Math.atan2(key[0], key[2]), off = turnTo(a - want), n = clamp(want + clamp(off, -0.61, 0.61), -1.3, 1.3), r = Math.hypot(key[0], key[2]); return Math.abs(turnTo(n - a)) < 1e-9 ? [...key] : [r * Math.sin(n), key[1], r * Math.cos(n)]; }
// How far a body may stand away from the camera before its face is lost; the wider the picture, the more
const AWAY = { eyes: 0.6, face: 0.7, waist: 1.15, whole: 2.0 }, SEEN = { eyes: 0.5, face: 0.9, waist: 1.25, whole: 2.4 }, SPEAKS = 0.65;      // the body; the face itself; whoever speaks is seen three quarters from the front
// s = {x, z, yaw} where he stands; faces = "you", null or a name whose place is target; returns {body, head, eyes}: turns in radians (head and eyes on top of the body's)
export function turned(s, faces, target, c, size, speaks = false) {
  const you = Math.atan2(c.p[0] - s.x, c.p[2] - s.z), most = Math.min(SEEN[size] ?? Math.PI, speaks ? SPEAKS : 9), lim = Math.min(AWAY[size] ?? Math.PI, speaks ? SPEAKS : 9), look = faces === 'you' ? you : target ? Math.atan2(target[0] - s.x, target[2] - s.z) : s.yaw, want = you + clamp(turnTo(look - you), -most, most);
  const from = faces === 'you' ? you + clamp(turnTo(s.yaw - you), -0.35, 0.35) : s.yaw + turnTo(want - s.yaw) * 0.85, body = you + clamp(turnTo(from - you), -lim, lim), rest = turnTo(want - body), head = clamp(rest, -1.05, 1.05);
  return { body, head: Math.abs(rest) > 2.2 ? 0 : head, eyes: Math.abs(rest) > 2.2 ? 0 : clamp(rest - head, -0.6, 0.6) };
}
// the new words of "faces": a place to look that is no person and no thing (paper.js turns towards it through turned(), as towards any person or thing)
export const GAZE_WORDS = ['away', 'down', 'up', 'shut'];
export const gazeKey = p => (p && (p.faces || p.target)) || null;      // what a piece looks at, as paper.js pose resolves it (faces, else its target)
export function gazePoint(word, me, others = [], eyeY = 1.49) {
  if (word === 'down') return [me.x + Math.sin(me.yaw) * 0.5, 0, me.z + Math.cos(me.yaw) * 0.5];      // the floor half a metre before his feet
  if (word === 'up') return [me.x + Math.sin(me.yaw), eyeY + 0.55, me.z + Math.cos(me.yaw)];      // over the heads, a metre on
  if (word !== 'away') return null;      // shut has no place: the head stays, the lids close (gazeTurn in actions.js)
  const rel = a => Math.atan2(Math.sin(a), Math.cos(a)), dirs = others.map(o => rel(Math.atan2(o.x - me.x, o.z - me.z) - me.yaw)).filter(a => Math.abs(a) > 1e-6);
  const s = dirs.filter(a => a < 0).length < dirs.filter(a => a > 0).length ? -1 : 1;      // the side with fewer people on it
  let best = null;
  for (let k = 11; k <= 25; k++) { const off = s * k * 0.05, far = dirs.length ? Math.min(...dirs.map(a => Math.abs(rel(off - a)))) : 9 - Math.abs(Math.abs(off) - 0.9) * 5, score = far - Math.abs(Math.abs(off) - 0.9) * 0.05;
    if (!best || score > best.score) best = { off, score }; }
  return [me.x + Math.sin(me.yaw + best.off), eyeY - 0.32, me.z + Math.cos(me.yaw + best.off)];      // to that side, a little down, at nobody there
}
export const wearsKey = p => (p && p.wears ? [].concat(p.wears).join(',') : '');      // what he wears in this row (stagerows.WEARS): a piece carries it (it spreads {...p}); a change of clothes ends a piece as a change of deed does
// For each shot, for each of its people: the pieces of what he does, [{action, face, faces, target, holds, spot, to_spot, at: second of the scene from which it holds, t0: second the deed began, d: its seconds}]. A deed that goes on over a cut keeps its beginning.
export function deeds(shots, fps) {
  const S = shots.map(s => s.who.map((p, i) => { const a = s.from / fps, b = s.to / fps, out = [{ ...p, at: a, t0: a, end: b }];
    for (const x of (s.beats || []).filter(x => (x.who || 0) === i && !(x.hold && !x.action && !x.face && !x.faces)).sort((m, n) => m.at - n.at)) { const l = out[out.length - 1], at = a + x.at * (b - a), n = { ...l, face: x.face || l.face, faces: x.faces || l.faces, at };
      if (x.action && x.action !== l.action) { l.end = at; Object.assign(n, { action: x.action, t0: at, end: b, spot: l.to_spot || l.spot, to_spot: null }); } out.push(n); }
    return out; }));
  const same = (p, q) => p.person === q.person && p.action === q.action && p.spot === q.spot && (p.to_spot || null) === (q.to_spot || null) && (p.target || null) === (q.target || null) && wearsKey(p) === wearsKey(q);
  S.forEach((s, i) => s.forEach(g => { const l = i && S[i - 1].map(x => x[x.length - 1]).find(x => same(x, g[0])); if (l) { const old = g[0].t0; g.forEach(x => { if (x.t0 === old) x.t0 = l.t0; }); } }));
  // where a piece's look begins turning: at its beat, from the piece before it in the same shot. A shot's first
  // piece is at rest (gazeFrom null), unless the same deed goes on over the cut: then the look that began in the
  // shot before goes on, and gazeAt is that beat's second (long past, so the first frame is at rest, unless the
  // beat fell in the shot's last frames, when the turn is still going over the cut)
  S.forEach(s => s.forEach(g => g.forEach((x, k) => { x.gazeFrom = k && gazeKey(g[k - 1]) !== gazeKey(x) ? gazeKey(g[k - 1]) : null; x.gazeAt = x.at; })));
  S.forEach((s, i) => { if (!i) return; s.forEach(g => { const prevs = S[i - 1].find(h => h[0] && h[0].person === g[0].person), l = prevs && prevs[prevs.length - 1];
    if (l && same(l, g[0]) && gazeKey(l) && gazeKey(l) !== gazeKey(g[0])) { g[0].gazeFrom = gazeKey(l); g[0].gazeAt = l.at; } }); });
  const end = {}, id = p => [p.person, p.action, p.spot, p.to_spot, p.t0, wearsKey(p)].join('|'); S.flat(2).forEach(p => { end[id(p)] = Math.max(end[id(p)] || 0, p.end); }); S.flat(2).forEach(p => { p.d = +(end[id(p)] - p.t0).toFixed(4); delete p.end; }); return S;
}
// what each one says, as sentences for the lips (mouth.js): the words as the voice's clock has them, joined where no pause lies between them, the letters of a word spread over its own time
export function sentences(said) {
  const out = {}; for (const { who, w, t0, t1 } of said) { const text = /\p{L}/u.test(w || '') ? w.replace(/[^\p{L}'-]/gu, '') : 'lalala', L = out[who] ||= [], last = L[L.length - 1], one = fromText(text, t0, text.length / Math.max(t1 - t0, 0.08)), list = one.list.slice(1).filter(([t]) => t < t1 - 0.01), words = one.words.map(x => ({ ...x, b: t1 }));
    if (last && t0 - last.end < 0.3) { last.list.push(...list); last.words.push(...words); last.end = t1; } else L.push({ list: [[t0 - 0.05, 'M'], ...list], words, t0, end: t1 }); }
  for (const s of Object.values(out).flat()) { s.list.push([s.end, 'M']); const m = s.words.reduce((a, b) => (b.n >= a.n ? b : a)); s.words.forEach(w => { w.stress = w === m || w.n > 6 ? 1 : 0; }); }      // the longest word of a sentence is the one that is hit
  return out; }
// Is a hand of theirs at work? Then the picture must show it too, not only the head.
export const works = p => !!(p.holds || /reach|take|give|hold|stick|write|point|hit|throw|push|eat|comfort|quarrel|pull_resist|stumble_into|cry|laugh|scared|stop_short|miss/.test(p.action || ''));
// NOBODY IS A STATUE: whoever is in the picture with no deed of his own at that moment reacts ONCE to what another
// does, at its hit (o.hitOf) or its fastest moment: 4 to 10 frames after it, by his seed, different for each
// person, and then he stays there (k rises over 5 frames and never falls). plan = deeds()'s plan (pieces per
// person, with at/t0/d/action); o = {seed, held, frozen, still, hitOf(piece, who), aimOf(who, piece)}.
// A held stretch of the paper, a frozen or still figure, and a watcher busy with his own deed get nothing.
const hashR = (n, s = 0) => { const v = Math.sin(n * 91.7 + s * 37.3) * 4373.1; return v - Math.floor(v); };
const WATCHING = ['idle', 'listen', 'sit'], NOT_DEED = ['sleep', 'sly_look', 'last_look'];
export function reactionFor(plan, j, t, o = {}) {
  if (o.held || o.frozen || o.still) return null;
  const mine = plan[j] || [], at = tt => { let p = null; for (const x of mine) if (x.at <= tt) p = x; return p; }, cur = at(t);
  if (!cur || !WATCHING.includes(cur.action)) return null;
  let best = null;
  plan.forEach((pieces, i) => { if (i === j) return; for (const p of pieces || []) {
    if (!p.action || WATCHING.includes(p.action) || NOT_DEED.includes(p.action)) continue;
    const hit = o.hitOf ? o.hitOf(p, i) : p.t0 + 0.45 * (p.d || 1);
    if (hit > t || hit < cur.at) continue;
    const then = at(hit); if (!then || !WATCHING.includes(then.action)) continue;
    if (!best || hit > best.hit) best = { hit, actor: i, piece: p }; } });
  if (!best) return null;
  const hf = Math.round(best.hit * 25), seed = o.seed || 0, delayF = 4 + Math.floor(hashR(hf, seed * 13.7) * 7), start = best.hit + delayF / 25;
  if (t < start) return null;
  const u = clamp((t - start) * 25 / 5), k = u * u * (3 - 2 * u);
  return { k, start, hit: best.hit, delayF, hand: hashR(hf * 3 + 1, seed * 7.1) > 0.5 ? 'L' : 'R', amount: 0.7 + 0.45 * hashR(hf * 5 + 2, seed * 3.3), aim: o.aimOf ? o.aimOf(best.actor, best.piece) : [0, 1.3, 0], actor: best.actor };
}
// WHO WALKS UP TO ANOTHER STOPS BESIDE HIM: to, adjusted so he neither ends on the other nor covers him as the
// camera (axis = its right across the picture) sees it: an arm's length across the picture (they face each other), on the side he comes from
// (from = where he starts: he never walks through him), unless a third one stands there (others = the third ones' places);
// without from the side with the most room. A destination already beside him stands.
export function stopBeside(to, other, axis, others = [], from = null) {
  const al = Math.hypot(axis[0], axis[1]) || 1, ax = [axis[0] / al, axis[1] / al], fw = [-ax[1], ax[0]], ok = other.k || 1, wk = to.k || 1, gap = 0.37 * ok + 0.37 * wk + 0.04;
  const rel = [to.x - other.x, to.z - other.z], lat = rel[0] * ax[0] + rel[1] * ax[1], fwd = clamp(rel[0] * fw[0] + rel[1] * fw[1], -0.18, 0.18);
  if (Math.hypot(...rel) > gap + 0.35 || Math.abs(lat) >= gap * 0.92) return { ...to, sign: lat < 0 ? -1 : 1, moved: false };
  const at = sign => ({ x: other.x + ax[0] * sign * gap + fw[0] * fwd, z: other.z + ax[1] * sign * gap + fw[1] * fwd });
  const room = sign => { const p = at(sign), near = others.filter(m => Math.hypot(m.x - other.x, m.z - other.z) > 1e-6); return near.length ? Math.min(...near.map(m => Math.hypot(p.x - m.x, p.z - m.z))) : 9; };
  const came = from ? (from.x - other.x) * ax[0] + (from.z - other.z) * ax[1] : 0, near = came < 0 ? -1 : 1;
  const sign = Math.abs(came) > 0.05 ? (room(near) > gap * 0.9 || room(-near) <= gap * 0.9 ? near : -near) : room(1) === room(-1) ? (lat < 0 ? -1 : 1) : (room(1) > room(-1) ? 1 : -1), p = at(sign);
  return { ...p, yaw: Math.atan2(other.x - p.x, other.z - p.z), sign, moved: true };
}
// BESIDE: where one stands beside another (a row's "near": {near: other}): 1.15 m from other's place, across the
// view (the line between them within 25 degrees of across the picture), inside the room's box with 0.4 m to spare,
// at least 0.45 m clear of the room's things (o.solids: boxes {min:{x,z},max:{x,z}} or [x0,z0,x1,z1], as solidsOf
// gives them in paper.js; o.clear(x,z) may say the same by other means) and not nearer than 0.7 m to a third one
// (o.others). other = {x,z} (or [x,z]); view = a camera/view {p, look}, a forward [dx,dz], or a yaw angle.
// Tried: both sides and turns 0, 12, -12, 25, -25 degrees at 1.15 m, then at 1.0 and 1.35 m. {x, z, d, side, turn}
// for the first place that fits, else null: he then stays at his own spot (paper.js lacks it, never a fault).
export function besidePlace(other, view, o = {}) {
  const A = Array.isArray(other) ? { x: other[0], z: other[1] } : other;
  let f = typeof view === 'number' ? [Math.sin(view), Math.cos(view)] : Array.isArray(view) ? [view[0], view[1]] : view && view.look ? [view.look[0] - (view.p?.[0] || 0), view.look[2] - (view.p?.[2] || 0)] : view && Number.isFinite(view.x) ? [view.x, view.z] : [0, -1];
  const n = Math.hypot(...f) || 1; f = f.map(v => v / n);
  const r = [-f[1], f[0]], ins0 = o.inside, ins = !ins0 ? null : Array.isArray(ins0) ? [ins0[0], ins0[1], ins0[4], ins0[5]] : [ins0.min.x, ins0.max.x, ins0.min.z, ins0.max.z];
  const plain = b => Array.isArray(b) && b.length >= 4 && !b.min ? [Math.min(b[0], b[2]), Math.min(b[1], b[3]), Math.max(b[0], b[2]), Math.max(b[1], b[3])] : b && b.min ? [Math.min(b.min.x, b.max.x), Math.min(b.min.z, b.max.z), Math.max(b.min.x, b.max.x), Math.max(b.min.z, b.max.z)] : b && b.x0 !== undefined ? [Math.min(b.x0, b.x1), Math.min(b.z0, b.z1), Math.max(b.x0, b.x1), Math.max(b.z0, b.z1)] : null;
  const solids = (o.solids || o.boxes || []).map(plain).filter(Boolean);
  const others = (o.others || o.third || []).map(q => Array.isArray(q) ? { x: q[0], z: q[1] } : q);
  for (const d of o.dists || [1.15, 1.0, 1.35]) for (const deg of o.turns || [0, 12, -12, 25, -25]) {
    const t = deg * Math.PI / 180, ct = Math.cos(t), st = Math.sin(t);
    for (const side of [1, -1]) {
      const dx = r[0] * side, dz = r[1] * side, x = A.x + (dx * ct + dz * st) * d, z = A.z + (dz * ct - dx * st) * d;
      if (ins && !(ins[0] + 0.4 <= x && x <= ins[1] - 0.4 && ins[2] + 0.4 <= z && z <= ins[3] - 0.4)) continue;
      if (o.clear && !o.clear(x, z)) continue;
      if (solids.some(([x0, z0, x1, z1]) => Math.hypot(Math.max(x0 - x, 0, x - x1), Math.max(z0 - z, 0, z - z1)) < 0.45)) continue;
      if (others.some(q => Math.hypot(q.x - x, q.z - z) < 0.7)) continue;
      return { x, z, d, side, turn: deg };
    }
  }
  return null;
}
// The beside places of a paper's rows: shots = the rows (each may carry "near": {near: other}, camera.view and
// who[{person, spot, to_spot}]); spots = the set's places by name; views = its views. A run is a stretch of rows
// with the same near pair: ONE place for the whole run (from the run's first shot's view and the other's spot),
// the same in every row, in at[i] = {near: {x, z, yaw to the other}, other: {yaw to the near}} or null. Who has a
// to_spot in a row walks as today (no entry for him that row); from the next row he stands at the near place.
// o = besidePlace's options (inside, solids), plus o.others. Returns {at, lacks: ["<near> beside <other>", ...]}.
export function nearPlan(shots, spots, views, o = {}) {
  const at = Array(shots.length).fill(null), lacks = [], keyOf = s => s.near && typeof s.near === 'object' ? JSON.stringify(Object.entries(s.near).sort()) : null;
  for (let i = 0; i < shots.length;) {
    const key = keyOf(shots[i]); if (!key || key === '[]') { i++; continue; }
    let j = i + 1; while (j < shots.length && keyOf(shots[j]) === key) j++;
    const rows = shots.slice(i, j), pair = new Set(Object.values(shots[i].near).concat(Object.keys(shots[i].near))), thirds = [...(o.others || [])];
    for (const s of rows) for (const p of s.who || []) if (!pair.has(p.person)) for (const nm of [p.spot, p.to_spot]) if (nm && spots[nm]) thirds.push({ x: spots[nm].x, z: spots[nm].z });
    const view = views[shots[i].camera?.view] || views.front;
    const walks = (s, n) => (s.who || []).some(p => p.person === n && p.to_spot && p.to_spot !== p.spot);
    for (const [nm, anc] of Object.entries(shots[i].near)) {
      const aRow = rows.find(s => (s.who || []).some(p => p.person === anc)), aSpot = aRow && spots[(aRow.who.find(p => p.person === anc) || {}).spot];
      const place = aSpot && view && rows.some(s => (s.who || []).some(p => p.person === nm)) ? besidePlace(aSpot, view, { ...o, others: thirds }) : null;
      if (!place) { lacks.push(`${nm} beside ${anc}`); continue; }
      rows.forEach((s, k) => { const ent = at[i + k] ||= {};
        if ((s.who || []).some(p => p.person === nm) && !walks(s, nm)) ent[nm] = { x: place.x, z: place.z, yaw: Math.atan2(aSpot.x - place.x, aSpot.z - place.z) };
        if ((s.who || []).some(p => p.person === anc) && !walks(s, anc)) ent[anc] = { yaw: Math.atan2(place.x - aSpot.x, place.z - aSpot.z) }; });
    }
    for (let k = i; k < j; k++) if (at[k] && !Object.keys(at[k]).length) at[k] = null;
    i = j;
  }
  return { at, lacks };
}

// A HIT LANDS (27 Dec 2026): who hits another of the picture stands an arm's length from him (HIT_GAP, root to root: the fist
// reaches the body and the two noses stay 0.55 m apart), in every shot of the run in which both keep their spots. Where he cannot
// (he sits, he walks, no floor) and they stand further than HIT_FAR apart, the shot gets noHit: no star, no punch of the camera.
export const HIT_GAP = 1.17, HIT_FAR = 1.4;
const hits = (s, p, k) => [p.action, ...(s.beats || []).filter(b => (b.who || 0) === k).map(b => b.action || b.pose)].some(x => x === 'hit' || x === 'slap');
export function hitStand(shots, placed, { inside = null, solids = [] } = {}) {
  const r = 0.22, free = (x, z) => !(inside && (x < inside[0] + r || x > inside[1] - r || z < inside[4] + r || z > inside[5] - r)) && !solids.some(b => x > b.min.x - r && x < b.max.x + r && z > b.min.z - r && z < b.max.z + r);
  const of = (s, n) => (s.who || []).find(p => p.person === n), walks = p => !!p.to_spot && p.to_spot !== p.spot;
  for (const s of shots) s.noHit = undefined;
  shots.forEach((s, i) => (s.who || []).forEach((p, k) => {
    const o = p.target && p.target !== p.person && of(s, p.target); if (s.own || !o || !hits(s, p, k)) return;
    const same = x => { const a = x && !x.own && of(x, p.person), b = a && of(x, p.target); return !!b && a.spot === p.spot && b.spot === o.spot && !walks(a) && !walks(b); };
    let from = i, to = i; if (same(s)) { while (same(shots[from - 1])) from--; while (same(shots[to + 1])) to++; }
    const a = placed(s, p), b = placed(s, o), d = Math.hypot(a.x - b.x, a.z - b.z);
    let at = null;
    if (same(s) && !a.seat && Math.abs(d - HIT_GAP) > 0.02) {
      const way = Math.atan2(a.x - b.x, a.z - b.z), others = shots.slice(from, to + 1).flatMap(x => x.who.filter(q => q.person !== p.person && q.person !== p.target).map(q => placed(x, q)));
      for (const turn of [0, 0.5, -0.5, 1, -1]) { const x = b.x + Math.sin(way + turn) * HIT_GAP, z = b.z + Math.cos(way + turn) * HIT_GAP; if (free(x, z) && !others.some(q => Math.hypot(x - q.x, z - q.z) < 0.5)) { at = { x, z, yaw: Math.atan2(b.x - x, b.z - z) }; break; } } }
    if (at) for (let j = from; j <= to; j++) shots[j].nearAt = { ...shots[j].nearAt, [p.person]: { ...shots[j].nearAt?.[p.person], ...at } };
    else if (d > HIT_FAR) s.noHit = [...(s.noHit || []), p.person];
  }));
}

// BOW (27 Dec 2026): who laughs or cries bends far forward (recorded deeds): with somebody 1.15 m before him his head went into the other's face.
// He takes a step straight back from everybody nearer than BOW_M; where the room has no floor for it he stays. {x, z} or null.
export const BOW = ['laugh', 'cry'], BOW_M = 1.65;
export function stepBack(a, others, { inside = null, solids = [] } = {}) {
  let x = a.x, z = a.z; const r = 0.26;
  for (const o of others) { const dx = x - o.x, dz = z - o.z, d = Math.hypot(dx, dz) || 1; if (d < BOW_M) { x = o.x + dx / d * BOW_M; z = o.z + dz / d * BOW_M; } }
  if (Math.hypot(x - a.x, z - a.z) < 0.02 || others.some(o => Math.hypot(x - o.x, z - o.z) < BOW_M - 0.02)) return null;
  if (inside && (x < inside[0] + r || x > inside[1] - r || z < inside[4] + r || z > inside[5] - r)) return null;
  return solids.some(b => x > b.min.x - r && x < b.max.x + r && z > b.min.z - r && z < b.max.z + r) ? null : { x, z };
}
