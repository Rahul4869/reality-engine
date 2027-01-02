// A CROWD as a thing of the paper: "things":{"stands":{"is":"crowd","at":"SPOT","kind":"fans","n":80,"rise":0.34}} and in a shot "things":{"stands":["cheer","goal"]}.
// kind: street fans court soldiers; size: times man-size (12 = as tall as a church tower); n: 1 to 1200; rise: each row higher (m, a stand); wide: how many in a row; act: what they do until told (stand); colours: {"top":["#c4242b",..]}; near: nearer than this (m) they get the finer body.
import { Crowd, MAXB, MAXN } from './crowd.js';
import { U } from './paint.js';
export const ACTS = ['stand', 'lower', 'cheer', 'clap', 'talk', 'shout', 'fear', 'sit', 'kneel', 'bow', 'guard', 'walk'];
let seed = 0, bodies = 0; // bodies already given to the crowds of this paper: one picture bears only so many
export const THINGS = { crowd: (a = {}) => { const n = Math.max(1, Math.round(a.n || 40)), full = Math.max(0, Math.min(n, MAXN, MAXB - bodies)); bodies += full; const C = new Crowd({ n, full, size: a.size, spears: a.spears, kind: a.kind, looks: a.looks, act: a.act, acts: ACTS, rise: a.rise, wide: a.wide, gap: a.gap, near: a.near, colours: a.colours, seed: a.seed || 11 + 7 * ++seed }), base = a.act || 'stand', late = C.p.map(p => p.late);
  const DO = Object.fromEntries(ACTS.map(n => [n, q => ({ len: 1e4, at: t => ({ state: { act: n, u: t, prev: q?.state?.act || base } }) })]));
  let T = 0; return { group: C.o, C, DO, mid: [0, 1.2, -1.5], set(t, s) { T = t; C.p.forEach((p, i) => { p.acts = s?.act ? [[-1e9, s.prev || base], [t - s.u + late[i], s.act]] : [[-1e9, base]]; }); C.step(t, this.eye || U.uEye.value); }, see(cam) { this.eye = cam.position; C.step(T, cam.position); } }; } };
