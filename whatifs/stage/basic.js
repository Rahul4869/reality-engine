// BASIC: plain stand-ins for the deeds and people the library does not have yet, so that a paper can always be drawn. DEEDS of actions.js and person of people.js take their place name by name (paper.js).
import { Figure, HERO } from './figure.js'; import { stand, walking, fingers } from './actions.js'; import { E, clamp, seg } from './motion.js';
const still = c => stand(c.from.x, c.from.z, c.from.yaw), arms = { aL: { sw: 0.06, out: 0.16, el: 0.32 }, aR: { sw: 0, out: 0.16, el: 0.4 }, hr: 0.03 };
const base = c => { const S = still(c); return { ...S, ...arms, dy: -0.012, roll: 0.03, side: -0.02, lean: 0.03 }; };
const go = style => c => { const to = c.to || { x: c.from.x + 1.2 * Math.sin(c.from.yaw), z: c.from.z + 1.2 * Math.cos(c.from.yaw) }, yaw = Math.atan2(to.x - c.from.x, to.z - c.from.z); return t => { const P = walking(t, { from: c.from, to, style }); return P.w.done ? { ...base({ from: { ...to, yaw } }), yaw } : P; }; };
const hand = (c, k) => c.target ? { p: c.target, w: k, pole: [-0.5, -0.6, -0.4] } : null;
const touch = (c, a, b) => t => { const k = seg(t, 0.1, 0.55) * (1 - b * seg(t, c.d - 0.6, c.d - 0.1)), P = base(c); return { ...P, aR: { sw: 1.25 * k, out: 0.14, el: 0.4 + a * k }, hR: hand(c, k), lean: 0.03 + 0.14 * k, gR: fingers(0.5) }; };
const up = o => c => t => { const P = base(c), k = E.out(clamp(t / 0.3)), b = Math.sin(t * 9); return { ...P, aL: { sw: o.sw * k + 0.1 * b, out: o.out, el: o.el }, aR: { sw: o.sw * k - 0.1 * b, out: o.out, el: o.el }, dy: P.dy - (o.dip || 0) * k + (o.hop || 0) * Math.abs(b), lean: P.lean + (o.lean || 0) * k, gL: fingers(o.fist ?? 0.2), gR: fingers(o.fist ?? 0.2) }; };
export const DEEDS = {
  idle: c => () => base(c), listen: c => t => ({ ...base(c), hr: 0.09, lean: 0.06 + 0.01 * Math.sin(t * 2) }),
  talk: c => t => { const P = base(c), a = Math.sin(t * 3.1 + (c.seed || 0)), b = Math.sin(t * 2.3 + 1); return { ...P, aR: { sw: 0.5 + 0.22 * a, out: 0.2, el: 1.3 + 0.25 * b, palm: [0, 0.4, 1] }, aL: { sw: 0.25 + 0.12 * b, out: 0.2, el: 0.9 }, hr: 0.04 * b, lean: 0.05 + 0.03 * a, gR: fingers(0.25), gL: fingers(0.3) }; },
  walk: go('strut'), sneak: go('sneak'), run: go('strut'), reach: c => touch(c, 0.1, 0), take: c => touch(c, 0.1, 1), give: c => touch(c, 0.3, 0), stick: c => touch(c, 0.1, 1), point: c => touch({ ...c, target: null }, -0.25, 0),
  hold: c => t => ({ ...base(c), aR: { sw: 0.75, out: 0.16, el: 1.35, palm: [0.3, 0.3, 1] }, gR: fingers(0.6), lean: 0.04 + 0.01 * Math.sin(t * 2) }),
  shrug: c => t => { const k = Math.sin(Math.PI * clamp(t / 1.1)); return { ...base(c), shrug: 0.35 * k, aL: { sw: 0.3 * k, out: 0.16 + 0.4 * k, el: 0.3 + 1.2 * k, palm: [0, 1, 0.4] }, aR: { sw: 0.3 * k, out: 0.16 + 0.4 * k, el: 0.4 + 1.1 * k, palm: [0, 1, 0.4] }, hr: 0.12 * k }; },
  panic: up({ sw: 1.9, out: 0.5, el: 1.2, hop: 0.02 }), celebrate: up({ sw: 2.7, out: 0.35, el: 0.25, hop: 0.05, fist: 1.2 }), hug: up({ sw: 1.2, out: 0.3, el: 0.9, lean: 0.12 }),
};
const COATS = [['#c2563a', '#8f3a25'], ['#3f6fa8', '#2c4d78'], ['#8a5aa0', '#623f74'], ['#d09a2e', '#9c7020'], ['#2f8f83', '#206359']];
export function person(name) { let n = 7; for (const c of name) n = (n * 31 + c.charCodeAt(0)) >>> 0; const [card, cardSh] = COATS[n % COATS.length]; const f = new Figure(name === 'hero' ? HERO : { ...HERO, card, cardSh, band: cardSh, bandLine: card, hair: n % 2 ? '#6b3f22' : '#2a2430', hairSh: n % 2 ? '#7a4a2a' : '#352c3c', stubble: HERO.skin, tick: HERO.skin }); f.eyeY = 1.5; return f; }
