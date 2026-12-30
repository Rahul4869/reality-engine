// OWN: a moment typed by hand. A row that carries "own": "<name>" is drawn by own_<name>.js: its scene(c) says for each second where the row's people, things and camera are. It draws nothing itself, so every check sees the same people as in any shot.
// The row stays a whole row: when the file is missing or fails in any frame, the row's own deed is drawn and the notes say why. The form, with an example: own_example.js.
import { wider } from './shot.js';
const TALLER = 1.5;      // so much more of the height an upright picture shows when the scene gives no camera of its own for it
// Besides people, things, camera and upright it may give hide: names of parts of the place that stand before its camera (K.<name> or K.things.<name>, with a root); nobody of the street walks through a moment unless it gives life: true. key: [x, y, z] is the way its light comes from (a direction, not a place), when it looks out of the house and the street's own light would fall on every back.
// all rows of one name inside one scene are ONE moment: its clock starts with the first and runs on, also over a card between them
export function moments(shots, fps) { const M = {}; shots.forEach((s, i) => { if (!s.own) return; const m = M[s.own] ||= { name: s.own, t0: s.from / fps, dur: 0, rows: [] }; m.rows.push(i); m.dur = s.to / fps - m.t0; }); return M; }
// flash: 1 = this one picture is kept in black and white. Right on a hit, for one picture of 25 or two of 60; at most one a second, only the biggest hits
export const flash = (t, hit) => t > hit - 0.001 && t < hit + 0.038 ? 1 : 0;
const three = v => Array.isArray(v) && v.length === 3 && v.every(Number.isFinite);
function numbers(v, at) { if (typeof v === 'number' && !Number.isFinite(v)) throw new Error(`${at} is no number`); if (v && typeof v === 'object') for (const [k, x] of Object.entries(v)) numbers(x, `${at}.${k}`); }
// what scene(c) gave back, or an error that names the wrong word
export function read(r) {
  if (!r || typeof r !== 'object') throw new Error('it gave nothing back'); const o = { ...r, people: r.people || {}, things: r.things || {} };
  for (const [n, p] of Object.entries(o.people)) { if (!p || typeof p !== 'object') throw new Error(`people.${n} is no pose`); numbers(p, `people.${n}`); }
  for (const [n, v] of Object.entries(o.things)) for (const k of ['at', 'turn']) if (v?.[k] !== undefined && !three(v[k])) throw new Error(`things.${n}.${k} is not three numbers`);
  if (o.key && !three(o.key)) throw new Error('key is not three numbers'); if (o.flash !== undefined && !(o.flash === 0 || o.flash === 1)) throw new Error('flash is not 0 or 1');
  for (const n of ['camera', 'upright']) { const c = o[n]; if (!c) continue; if (!three(c.p) || !three(c.look)) throw new Error(`${n} needs p and look, three numbers each`); if (!(c.fov >= 8 && c.fov <= 80)) throw new Error(`${n}.fov is not between 8 and 80`); }
  return o; }
// a whole body carried to another place: its feet and the hands that hold a point of the world go with it (to = {x, z, y, yaw}, what is left out stays)
export function carry(P, to) {
  const x = to.x ?? P.x, z = to.z ?? P.z, yaw = to.yaw ?? P.yaw, y = to.y ?? P.y ?? 0, d = yaw - P.yaw, c = Math.cos(d), s = Math.sin(d), up = y - (P.y || 0), go = p => [x + (p[0] - P.x) * c + (p[2] - P.z) * s, p[1] + up, z - (p[0] - P.x) * s + (p[2] - P.z) * c], way = v => v && [v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c], Q = { ...P, x, z, y, yaw };
  for (const f of ['fL', 'fR']) if (P[f]) Q[f] = { ...P[f], p: go(P[f].p), yaw: (P[f].yaw || 0) + d };
  for (const h of ['hL', 'hR']) if (P[h]) Q[h] = [].concat(P[h]).map(a => a.rel ? a : { ...a, p: go(a.p), ...(a.dir ? { dir: way(a.dir) } : {}), ...(a.nor ? { nor: way(a.nor) } : {}) });
  return Q; }
// every frame is asked for once before the first is drawn: '' or why the moment is not used. So each browser that draws a part of the scene decides the same
export function trial(m, shots, fps, at) { try { for (const s of shots) for (let n = s.from; n < s.to; n++) at(n / fps); return ''; } catch (e) { return String(e.message || e).slice(0, 160); } }
// the camera of the picture: the moment's own, or the row's (c). An upright picture has no room at its sides: without a camera of its own for it the same one turns to the person the row is on
export function eye(r, asp, c, on = '') { const o = r?.camera; if (!o) return c; if (asp >= 1) return { ...c, ...o }; const P = r.people?.[on]; return { ...c, ...(r.upright || wider(P && Number.isFinite(P.x + P.z) ? { ...o, look: [P.x, o.look[1], P.z] } : o, TALLER)) }; }
// the mouth of a line is laid over the face that speaks it; its look to the side stays. A face made by hand may name none: then the one of the speaking face stands (an unknown one drew the eyes white)
export const spoken = (face, talking) => face.px === undefined ? talking : { ...talking, px: face.px };
// a hand-made scene that says how far the lids are shut is obeyed: in a world that stands still nobody blinks
export const lids = (hand, natural) => hand && typeof hand.blink === 'number' ? hand.blink : natural;
