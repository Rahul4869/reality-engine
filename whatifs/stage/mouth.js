// MOUTH: which shape the lips have at which second. Six open shapes and shut. fromText makes the list from the letters.
import { FACES, faceOf } from './face.js'; import { clamp, lerp } from './motion.js';
export const SHAPES = { // half width, open, roundness, upper teeth, tongue, teeth on the lip
  M: { w: 0.029, o: 0, r: 0, t: 0, tg: 0, bite: 0 },        // m b p, silence
  A: { w: 0.031, o: 0.60, r: 0.30, t: 0.7, tg: 0.6, bite: 0 }, // a i(ce)
  E: { w: 0.040, o: 0.30, r: 0.10, t: 1.2, tg: 0.2, bite: 0 }, // e i s z k g
  O: { w: 0.022, o: 0.50, r: 0.95, t: 0.2, tg: 0.3, bite: 0 }, // o
  U: { w: 0.013, o: 0.26, r: 1.00, t: 0, tg: 0, bite: 0 },    // u w q sh ch
  F: { w: 0.031, o: 0.22, r: 0.15, t: 1.4, tg: 0, bite: 1 },  // f v
  L: { w: 0.030, o: 0.34, r: 0.30, t: 0.8, tg: 1.2, bite: 0 }, // l n t d th r
};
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
// the lips at time t: numbers to lay over a face. Shapes last at least 70 ms; each opens in 50 ms; m b p really shut
export function lips(list, t) {
  let i = -1; while (i < list.length - 1 && list[i + 1][0] <= t + 0.03) i++; if (i < 0) return null; if (i === list.length - 1 && t > list[i][0] + 0.12) return null;
  const a = SHAPES[list[Math.max(i - 1, 0)][1]] || SHAPES.M, b = SHAPES[list[i][1]] || SHAPES.M, k0 = clamp((t + 0.03 - list[i][0]) / 0.055), k = b.o > a.o ? 1 - (1 - k0) ** 3 : k0 * k0 * (3 - 2 * k0), o = {}; for (const n in b) o[n] = lerp(a[n], b[n], k); return o; }
// face while talking: lips over the mood, brows up and a nod on the stressed words
export function talkFace(f, said, t, loud = 0.8) {
  const b = faceOf(f), m = lips(said.list, t), s = stress(said, t), up = { biL: b.biL + 0.009 * s, boL: b.boL + 0.010 * s, biR: b.biR + 0.013 * s, boR: b.boR + 0.014 * s }; if (!m) return { ...b, ...up };
  const L = 0.62 + 0.45 * loud, W = 0.86 + 0.14 * b.w / 0.032, q = lips(said.list, t - 0.04) || SHAPES.M, op = v => v * L * (1 + 0.25 * s); // q: one frame ago, for the late corner and the cheek
  return { ...b, ...m, o: op(m.o), w: m.w * W, w2: q.w * W, o2: op(q.o), c: b.c * 0.55, s: b.s * 0.5, ch: b.ch * 0.6, my: 0, ...up, apL: b.apL * (1 + 0.10 * s), apR: b.apR * (1 + 0.10 * s) }; }
// 0..1: how much a stressed word is being hit now (up in 3 frames, down in 5)
export function stress(said, t) { let k = 0; for (const w of said.words) if (w.stress) { const x = t - w.a + 0.02; if (x > -0.12 && x < 0.34) k = Math.max(k, x < 0 ? 1 + x / 0.12 : x < 0.12 ? 1 : 1 - (x - 0.12) / 0.22); } return k * k * (3 - 2 * k); }
export const nod = (said, t) => 0.11 * stress(said, t - 0.03) - 0.035 * stress(said, t + 0.12);
