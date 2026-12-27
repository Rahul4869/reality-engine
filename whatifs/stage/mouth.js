// MOUTH: which shape the lips have at which second. Six open shapes and shut. fromText makes the list from the letters.
import { FACES, faceOf } from './face.js'; import { clamp, lerp } from './motion.js';
// THE MOUTH TABLE. Sizes are shares of the face, ink included: width of W (cheek to cheek, no ears), height of H (hairline to chin).
// In face numbers they are stored against a reference face of W 0.30 and H 0.36; drawFace lays them on each person's own W and H.
export const REF = { W: 0.30, H: 0.36, ink: 0.006 };
export const size = (W, H) => ({ w: (W * REF.W - REF.ink) / 2, o: H > 0.035 ? (H * REF.H - REF.ink) / 0.075 : 0, mp: H > 0.025 && H <= 0.035 ? 1 : 0 });
const shape = (W, H, r, t, tg, bite = 0) => ({ ...size(W, H), r, t, tg, bite });
export const SHAPES = {
  R: shape(0.24, 0.02, 0, 0, 0),       // closed, resting
  M: shape(0.27, 0.03, 0, 0, 0),       // m b p: pressed
  E: shape(0.31, 0.09, 0.10, 1.0, 0.3),  // ordinary speech: e i s z k g
  L: shape(0.31, 0.09, 0.20, 0.6, 1.2),  // ordinary speech: l n t d th r
  F: shape(0.29, 0.05, 0.15, 1.4, 0, 1), // f v: teeth on the lip
  A: shape(0.35, 0.16, 0.15, 0.7, 0.6),  // wide vowel
  Am: shape(0.33, 0.15, 0.15, 0.7, 0.6), Es: shape(0.32, 0.10, 0.10, 1.0, 0.3), // between the two
  O: shape(0.21, 0.14, 1.0, 0, 0.3),    // rounded O
  U: shape(0.21, 0.13, 1.0, 0, 0),      // u w q sh ch
};
// an angry speaker's mouth is stretched: 36 W, 11 H
const STRETCH = { E: shape(0.36, 0.11, 0.05, 1.0, 0.3), L: shape(0.36, 0.11, 0.10, 0.8, 1.0), F: shape(0.34, 0.05, 0.1, 1.4, 0, 1), A: shape(0.36, 0.16, 0.08, 0.8, 0.6), Am: shape(0.36, 0.15, 0.08, 0.8, 0.6), Es: shape(0.36, 0.11, 0.05, 1.0, 0.3), M: shape(0.30, 0.03, 0, 0, 0) };
const MAP = { a: 'A', e: 'E', i: 'E', o: 'O', u: 'U', y: 'E', m: 'M', b: 'M', p: 'M', f: 'F', v: 'F', w: 'U', q: 'U', l: 'L', n: 'L', t: 'L', d: 'L', r: 'L', s: 'E', z: 'E', x: 'E', c: 'E', k: 'E', g: 'E', h: 'A', j: 'U' };
// fromText('You hid my passport.', 0.2, 14) -> { list: [[seconds, shape], ...], words: [{ w, a, b, stress }], end }
// CAPITALS or *stars* mark a stressed word; with none marked the longest word of each clause is stressed
export function fromText(text, t0 = 0, rate = 14) {
  const list = [[t0 - 0.05, 'M']], words = []; let t = t0, i = 0, clause = [], last = ''; const dt = 1 / rate, close = () => { if (clause.length && !clause.some(w => w.stress)) { const m = clause.reduce((a, b) => (b.n >= a.n ? b : a)); m.stress = 1; } clause = []; };
  while (i < text.length) { const m = /^[\p{L}'\u2019*-]+/u.exec(text.slice(i)); if (!m) { const c = text[i++]; t += dt; if (/[.!?;:,]/.test(c)) { close(); list.push([t - dt, 'M']); t += c === ',' ? 0.12 : 0.22; } last = ''; continue; }
    const raw = m[0], w = raw.replace(/\*/g, ''), W = { w, a: t, n: w.length, stress: /\*/.test(raw) || (w.length > 1 && w === w.toUpperCase()) ? 1 : 0 }; const low = w.toLowerCase(); let j = 0;
    while (j < low.length) { const two = low.slice(j, j + 2); let s, n = 1; if (['oo', 'ou', 'ow'].includes(two)) { s = two === 'oo' ? 'U' : 'O'; n = 2; } else if (['sh', 'ch', 'qu'].includes(two)) { s = 'U'; n = 2; } else if (two === 'th') { s = 'L'; n = 2; } else if (['ee', 'ea', 'ai', 'ay', 'ey'].includes(two)) { s = two === 'ai' || two === 'ay' ? 'A' : 'E'; n = 2; } else if (low[j] === 'e' && j === low.length - 1 && low.length > 2) { s = null; } else s = MAP[low[j]] || (low[j].charCodeAt(0) > 127 ? 'A' : null);
      if (s && s !== last) { list.push([t, s]); last = s; } t += dt * n; j += n; }
    W.b = t; words.push(W); clause.push(W); i += raw.length; }
  close(); list.push([t, 'M']); return { list, words, end: t, t0 };
}
// the lips at time t: numbers to lay over a face. Two frames into a bigger shape, three out of it (less when the next one is nearer)
const smooth = k => k * k * (3 - 2 * k), LEAD = 0.03;
export function lips(list, t, angry = false) {
  const of = n => (angry && STRETCH[n]) || SHAPES[n] || SHAPES.M; if (!list.length || t + LEAD < list[0][0]) return null; if (t > list[list.length - 1][0] + 0.14) return null;
  let v = { ...of(list[0][1]) };
  for (let j = 1; j < list.length && list[j][0] - LEAD <= t; j++) { const to = of(list[j][1]), a = list[j][0] - LEAD, nx = j < list.length - 1 ? list[j + 1][0] - LEAD : 1e9, dur = Math.max(Math.min(to.o > v.o ? 2 / 25 : 3 / 25, nx - a), 0.02), k = smooth(clamp((Math.min(t, nx) - a) / dur)); for (const n in to) v[n] = lerp(v[n], to[n], k); }
  return v; }
// face while talking: lips over the mood, brows up and a nod on the stressed words
export function talkFace(f, said, t, loud = 0.8) {
  const b = faceOf(f), angry = b.c < -0.3 && b.biL < -0.012, m = lips(said.list, t, angry), s = stress(said, t), up = { biL: b.biL + 0.009 * s, boL: b.boL + 0.010 * s, biR: b.biR + 0.013 * s, boR: b.boR + 0.014 * s }; if (!m) return { ...b, ...up };
  const L = 0.92 + 0.10 * loud, q = lips(said.list, t - 0.04, angry) || SHAPES.M, op = v => v * L * (1 + 0.07 * s); // q: one frame ago, for the late corner and the cheek
  return { ...b, ...m, o: op(m.o), w2: q.w, o2: op(q.o), talk: 1, c: b.c * 0.5, s: b.s * 0.5, ch: b.ch * 0.6, my: 0, ...up, apL: b.apL * (1 + 0.10 * s), apR: b.apR * (1 + 0.10 * s) }; }
// A LISTENER'S MOUTH IS SHUT (27 Dec 2026: it stood open under another's words and he seemed to say them): for how long somebody else has been heard since this shot (from) and this face (since) began; 0 = nobody yet
export const heardFor = (SAID, who, t, from, since) => { let a = null; for (const n in SAID) if (n !== who) for (const s of SAID[n]) if (s.end > from && s.t0 <= t) a = a === null ? s.t0 : Math.min(a, s.t0); return a === null ? 0 : Math.max(0, t - Math.max(a, from, since)); };
// a gasp of 0.4 s is his, then the lips close in four frames; brows and eyes keep the mood
export function listen(f, heard) { const k = smooth(clamp((heard - 0.36) / 0.16)); return !k || !(f.o > 0.04) ? f : { ...f, o: lerp(f.o, 0, k), t: lerp(f.t || 0, 0, k), r: lerp(f.r || 0, 0, k) }; }
// 0..1: how much a stressed word is being hit now (up in 3 frames, down in 5)
export function stress(said, t) { let k = 0; for (const w of said.words) if (w.stress) { const x = t - w.a + 0.02; if (x > -0.12 && x < 0.34) k = Math.max(k, x < 0 ? 1 + x / 0.12 : x < 0.12 ? 1 : 1 - (x - 0.12) / 0.22); } return k * k * (3 - 2 * k); }
export const nod = (said, t) => 0.11 * stress(said, t - 0.03) - 0.035 * stress(said, t + 0.12);
