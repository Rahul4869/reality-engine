// HEADPLAN: which painted face a head wears, and when it may be worn. Numbers only, no drawing (headcard.js draws).
export const FACES9 = ['sly', 'joy', 'angry', 'shocked', 'worried', 'tender', 'strain', 'tired', 'closed'];
export const FRONT = 0.62, THREE_Q = 1.15, KEEP = 0.08;      // radians between the way the face points and the way to the camera: up to FRONT the front picture, up to THREE_Q the three-quarter one, beyond it our own head; KEEP: so far past a border the picture of the frame before still stands
export const fileOf = (person, side, face) => `head_${person}_${side}_${face}.png`, listOf = (person, side) => `heads_${person}_${side}.json`;
// the numbers of a face (face.js) -> one of the nine. A scene may name one: face.card or pose.card
export function which(f = {}, blink = 0) {
  if (f.card && FACES9.includes(f.card)) return f.card; if (blink > 0.55) return 'closed'; const m = (a, b) => ((f[a] ?? 0) + (f[b] ?? 0)) / 2, k = f.talk ? 2 : 1, ap = m('apL', 'apR'), bi = m('biL', 'biR'), sq = m('sqL', 'sqR'), c = (f.c ?? 0) * k, s = (f.s ?? 0) * k;
  if (bi < -0.012 && c < 0.1) return sq > 0.55 ? 'strain' : 'angry'; if (ap > 1.3) return 'shocked'; if (c > 0.6) return 'joy'; if (s > 0.35) return 'sly'; if (ap < 0.68) return 'tired'; if (bi > 0.014 && c < 0.1) return 'worried'; return 'tender'; }
// th: angle to the camera (0 = he looks into the lens; + = to his left). was = the side worn a frame ago, '' = none; have = the sides that are painted
export function side(th, was, have) { const a = Math.abs(th), lim = have.includes('three') ? THREE_Q : FRONT + (have.includes('front') ? 0.1 : 0); if (a > lim + (was ? KEEP : 0)) return ''; if (!have.includes('three')) return have.includes('front') ? 'front' : ''; if (!have.includes('front')) return 'three'; return a > FRONT + (was === 'front' ? KEEP : was === 'three' ? -KEEP : 0) ? 'three' : 'front'; }
// where the picture stands on the head: the painted eye line on the head's eyes, the painted chin on its chin. box = the numbers of the painting (shares of its width and height)
export function place(box, ey, chin = 0, bigger = 1.12) { const eye = (box.eyes[1] + box.eyes[3]) / 2, low = box.chin ?? 0.8, h = (ey - chin) / (low - eye) * bigger; return { h, w: h * box.w / box.h, up: ey - (0.5 - eye) * h }; }      // up: the middle of the picture above the head's joint
