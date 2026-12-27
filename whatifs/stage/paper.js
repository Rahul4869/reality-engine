// PAPER: draws one scene from its paper (/paper.json: whatifs/comicstage.py, whatifs/stagerows.py). Any row can be drawn: a deed, a person or a thing the library lacks gets a plain stand-in and is named once in the notes ("lacks").
// q: from, to (frames), at=12,40 (these frames only, as stills). The same frame is always the same picture, whichever browser draws it.
import * as THREE from 'three'; import { U } from './ink.js'; import { V } from './shapes.js'; import { mix, E, clamp, lerp } from './motion.js'; import * as ACT from './actions.js'; import * as FC from './face.js'; import { person, LOOKS, normWears } from './people.js'; import { talkFace, nod, listen, heardFor } from './mouth.js'; import { sun, aim } from './look.js'; import { split } from './split.js'; import { cardTurn, camera, moveCamera, turned, deeds, sentences, covers, picks, side, keyTo, SIZES, works, held as stands, once, outFrame, pushed, wider, reactionFor, stopBeside, GAZE_WORDS, gazeKey, gazePoint, whipCamera, leadWide, nearPlan, hitStand, goodSides, stepBack, BOW, paused, stilled, diveCamera, diveShare, diveCuts, DIVE_FRAMES, headBox } from './shot.js'; import * as DIVE from './dive.js'; import * as IN from './insert.js'; import { load } from './law.js'; import * as OWN from './own.js';
import { stageExtras, solidsOf, crowdNear } from './people_crowd.js';
import { lit } from './light.js'; import './people_more.js';
import * as FX from './effects.js'; import * as PAINT from './painted.js'; import * as SKIN from './skins.js'; import * as HEAD from './headbig.js'; import * as ALIVE from './alive.js'; import { hung } from './skinplan.js';
const maybe = async f => { try { return await import(f); } catch (e) { if (!/Failed to fetch|Importing|error loading/i.test(String(e))) throw e; return {}; } };
const NAMES = { hero: 'you', he: 'you', boss: 'grubb' }, INKED = { eyes: 7, face: 6, waist: 4.8, whole: 3.8, thing: 6, room: 3.2 };
// an old word is drawn by the new deed, and a two-person deed knows its parts: for comfort the first named is held
// and the second holds him (a lone hugger/comforter holds, his partner is held); for the others first is 'a'.
const ALIAS = { hug: 'comfort', pull: 'pull_resist', cry_c3: 'cry', laugh_c3: 'laugh' }, PAIRS = ['pull_resist', 'quarrel', 'comfort', 'stumble_into'];
export const TOPHELD = new Set(['keys', 'umbrella', 'umbrella_open', 'lanyard', 'lantern']);      // a thing held at its top (a badge cord is the lanyard): it swings round the hand, the grip stays in the palm
export const heldSw = (f, what, side = 'R') => f && TOPHELD.has(what) && f.lastLoose ? (what === 'lanyard' ? f.lastLoose.cord : f.lastLoose['top' + side]).map(v => v * Math.PI / 180) : null;
// HELD: how a held thing lies in the hand, by the class of the thing (hang below reads it; a name missing here keeps the hand's own axes).
// up: its own +y stands upright, the hand beside it. under: +y up, the palm under it. top: +y up, held at its top, the rest hangs below the fist.
// stick: the thing's axis (axis, in its own metres) lies along the thumb, the fingers round it. glass: a phone, its glass (+z) to the holder, or to the viewer when he gives or points.
// card: a flat thing facing the viewer (a tex thing already does: cardTurn). flatcard: a flat thing lying in its own xz plane, its face (+y) to the viewer. flat: +y up, its nose (+z) forward.
export const HELD = {
  cup: ['up', { face: '-hd' }], jamJar: 'up', tuba: ['up', { off: [0.19, 0.035, 0] }], washing_basket: 'up', ladder: ['up', { face: 'hd', off: [0.17, 0.03, 0] }],
  plate: 'under', bowl: 'under', cake: 'under', pad: 'under', paperStack: 'under', passport_open: 'under', coat: ['under', { off: [0.15, 0.03, 0.04] }],
  suitcase: ['top', { face: 'hd' }], briefcase: ['top', { face: 'hd', off: [0.18, 0.035, 0] }], paperBag: ['top', { face: 'hn' }], umbrella: ['top', { down: true }], umbrella_open: 'top',
  keys: ['top', { face: 'hd' }], lanyard: ['top', { face: 'hd' }], sock: ['top', { face: 'hd' }],
  magnet: ['top', { face: 'hd' }], stamp: ['top', { off: [0.16, 0.03, 0] }], kettle: ['top', { off: [0.135, 0.03, -0.06] }], moving_box: ['top', { face: '-hn', off: [0.18, 0.035, 0.01] }], foldingchair: ['top', { face: 'hd' }],
  pencil: ['stick', { axis: [0, 1, 0] }], broom: ['stick', { axis: [0, 1, 0] }], microphone: ['stick', { axis: [0, 1, 0] }],
  fork: ['stick', { axis: [0, 0, 1] }], spoon: ['stick', { axis: [0, 0, 1] }], strainer: ['stick', { axis: [1, 0, 0] }], guitar: ['stick', { axis: [0, 0, -1], off: [0.16, 0.035, 0] }],
  phone: 'glass', wristphone_case: ['glass', { off: [0.17, 0.02, 0] }],
  note: 'card', booklet: 'card', envelope: 'card', notebook_cover: 'card', photostrip: 'card', glasses: 'card',
  boardingpass: ['flatcard', { off: [0.18, 0.035, 0] }], ticket: ['flatcard', { off: [0.18, 0.035, 0] }], passport: ['flatcard', { off: [0.16, 0.03, 0] }],
  toyplane: ['flat', { off: [0.19, 0.04, 0.01] }], plane: ['flat', { off: [0.19, 0.04, 0.01] }],
  televisions: ['up', { face: 'hd', off: [0.30, 0.03, 0] }], television: ['up', { face: 'hd', off: [0.30, 0.03, 0] }],
  notepad: 'under', fishplate: 'under', alarmclock: ['top', { face: 'hd' }], captaincap: ['up', { face: 'hd' }], clippers: ['up', { face: 'hd' }]
};
// hang a thing in a hand: its grip point (o.grip, in its own metres) sits where the palm closes. Without a HELD class the thing's own
// axes lie along the hand's (x to the thumb, y along the fingers, z out of the palm) at wr + hd*0.08, as it always has, and a card with
// words (tex) turns to the viewer (cardTurn). With a class (HELD above) the thing lies so it is seen: upright vessels beside the fist,
// flat things on the open palm under them, a stick along the thumb with the fingers round it, a top-held thing hanging below the fist,
// a phone's glass to the holder (to the viewer when he gives or points), a card before the fingertips facing the viewer.
export function hang(o, J, eye, yaw, side = 'R', sw = null, act = null, name = null) {
  const a = J['arm' + side], hd = a.hd.clone(), hn = a.hn.clone(), lat = V().crossVectors(hn, hd).multiplyScalar(side === 'L' ? 1 : -1), UP = V(0, 1, 0);
  const cls = name ? HELD[name] : null, kind = Array.isArray(cls) ? cls[0] : cls, opt = (Array.isArray(cls) ? cls[1] : null) || {};
  const grip = o.grip || [0, 0, 0], basis = (X, Y, Z) => new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, Y, Z));
  const proj = (ref, off) => { const v = ref.clone(); return off ? v.addScaledVector(off, -v.dot(off)).normalize() : v.normalize(); };
  const gpAt = off => a.wr.clone().addScaledVector(hd, off[0]).addScaledVector(hn, off[1]).addScaledVector(lat, off[2] || 0);
  let Q = null, gp = null;
  if (kind === 'up' || kind === 'under' || kind === 'top') { const ref = opt.face === 'hd' ? hd : opt.face === '-hd' ? hd.clone().negate() : opt.face === '-hn' ? hn.clone().negate() : hn, Zw = proj(ref, UP), Yw = opt.down ? UP.clone().negate() : UP.clone(), Xw = V().crossVectors(Yw, Zw);      // down: a shut umbrella hangs from its crook, else it stands before the face
    Q = basis(Xw, Yw, Zw); gp = gpAt(opt.off || (kind === 'up' ? [0.14, 0.028, 0] : kind === 'under' ? [0.115, 0.03, 0.06] : [0.135, 0.03, 0])); }
  else if (kind === 'stick') { const ax = opt.axis || [0, 1, 0], i = ax.findIndex(v => v !== 0), W = [null, null, null];
    W[i] = lat.clone().multiplyScalar(Math.sign(ax[i])); W[(i + 1) % 3] = proj(hd, W[i]); W[(i + 2) % 3] = V().crossVectors(W[i], W[(i + 1) % 3]);
    Q = basis(W[0], W[1], W[2]); gp = gpAt(opt.off || [0.135, 0.032, 0]); }
  else if (kind === 'glass') { const gp0 = gpAt([0.1, 0.015, 0]), goal = (act === 'give' || act === 'point') ? eye.clone().sub(gp0) : J.headPos.clone().sub(gp0);
    let Zw = proj(goal, UP); if (!Number.isFinite(Zw.x) || Zw.lengthSq() < 0.5) Zw = proj(hn, UP); const Xw = V().crossVectors(UP, Zw);
    Q = basis(Xw, UP.clone(), Zw); gp = gpAt(opt.off || [0.12, 0.015, -0.01]); }
  else if (kind === 'flatcard') { const n = eye.clone().sub(gpAt([0.1, 0.02, 0])); n.y *= 0.2;
    if (n.lengthSq() > 1e-9 && n.clone().normalize().dot(hd) > -0.2) { const Yw = n.normalize(), Xw = proj(UP, Yw), Zw = V().crossVectors(Xw, Yw); Q = basis(Xw, Yw, Zw); gp = gpAt(opt.off || [0.1, 0.02, 0]); } }
  else if (kind === 'flat') { const Zw = proj(hd, UP), Xw = V().crossVectors(UP, Zw); Q = basis(Xw, UP.clone(), Zw); gp = gpAt(opt.off || [0.1, 0.02, 0]); }
  if (!Q) { const turn = o.tex || kind === 'card' ? cardTurn(a.wr, eye, yaw) : null;   // the hand's own axes; a card turns to the viewer, before the fingertips
    if (turn === null) { const x = hd.clone().cross(hn).normalize(); Q = basis(x, hd, hn); gp = a.wr.clone().addScaledVector(hd, 0.08); }
    else { Q = new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.08, turn, 0.05, 'YXZ')); gp = kind === 'card' ? (opt.off ? gpAt(opt.off) : a.wr.clone().addScaledVector(hd, 0.125)) : a.wr.clone().addScaledVector(hd, 0.08); } }
  o.root.quaternion.copy(Q); const gr = V(...grip).applyQuaternion(Q); o.root.position.copy(gp).sub(gr);
  if (sw) { const dq = J.q.clone().multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(sw[0], 0, sw[1]))).multiply(J.q.clone().invert()); o.root.position.sub(gp).applyQuaternion(dq).add(gp); o.root.quaternion.premultiply(dq); } o.root.visible = true; }
export async function film(R, W, H, grab, q, log, note = () => {}) {
  const P = await (await fetch('/paper.json')).json(), pass = !(q.pass === '0' || q.pass === 0 || P.pass === 0 || P.pass === '0'), FPS = P.fps, OUT = P.out_fps || FPS, PREF = P.t_ref ?? P.t0 ?? 0, OUT0 = P.out0 || 0, OUTN = P.out_frames ?? P.frames, asp = W / H, sc = new THREE.Scene(), L = sun(sc, +q.sm || 2048), cam = new THREE.PerspectiveCamera(35, asp, 0.05, 200), lacks = {}, lack = (k, n) => { lacks[`${k} ${n}`] = 1; };
  const mod = P.place ? await maybe(`./place_${String(P.place).toLowerCase().replace(/[^a-z_]/g, '')}.js`) : {}, K = load(mod.place || (lack('place', P.place), (await import('./place_kitchen.js')).place), { weather: P.shots.some(s => s.light === 'rain') ? 'wet' : 'dry' });      // rain falls on the whole scene or on none of it
  const PAINTED = n => fetch(`/painted/${n}`).then(r => r.ok ? r.blob().then(createImageBitmap) : null).catch(() => null);
  split(THREE, K.root); sc.add(K.root); await SKIN.dress(K, P.place, P.shots.map(s => s.light === 'rain' ? 'day' : s.light), PAINTED); const EX = await stageExtras(P, K, sc);      // people behind the actors and animals, when the paper asks (crowd, animals)
  const leadsOn = !(q.leads === '0' || q.leads === 0 || q.leads === 'false' || P.leads === 0 || P.leads === '0' || P.leads === false); U.uLeadOn.value = leadsOn ? 1 : 0;   // LIGHT_LEADS_ON, handed by the paper (comicstage.py) or the drawer query; absent = on
  const effectsOn = !(q.effects === '0' || q.effects === 0 || q.effects === 'false' || P.effects === 0 || P.effects === '0' || P.effects === false);   // STAGE_EFFECTS_ON, handed the same way; absent = on. Off: no pool is made and the veil stays 0, so every frame is drawn exactly as before
  if (!effectsOn) U.uVeilOn.value = 0;
  const fxPool = effectsOn ? FX.makePool() : null; if (fxPool) sc.add(fxPool.root);
  const veilFar = effectsOn ? FX.veilFarFor(P.place, K) : 0;
  U.uPlain.value = (q.plain === '1' || q.plain === 1) ? 1 : 0;   // PLAIN (proof.py): plain=1 draws the same frame as a flat grey drawing with no ink line, colour or light; absent or 0 the finished picture is drawn exactly as before, and nothing on the paid road passes plain=1
  const THINGS = await maybe('./things.js'), DEED = n => ACT.DEEDS[n] || (lack('deed', n), ACT.DEEDS.idle), FACE = n => FC.FACES[n] || (lack('face', n), FC.FACES.calm);
  const all = [...new Set(P.shots.flatMap(s => s.who.map(p => p.person)))], F = {}, VAR = {};
  const variant = (n, wears) => { const key = n + '|' + wears.join(','), lk = NAMES[n] || n; if (!LOOKS[String(lk || '').toLowerCase()]) lack('person', n);
    if (!VAR[key]) { const f = VAR[key] = person(lk, wears.length ? wears : undefined); f.seed = all.indexOf(n) * 1.7 + 0.4; f.rest = f.eyeY; f.root.visible = false; sc.add(f.root);
      if (wears.includes('shaved_stripe') && LOOKS[String(lk || '').toLowerCase()]?.hairKind === 'bald') lack('wears', `${n}: shaved_stripe on a bald head, nothing to shave`); }
    return VAR[key]; };
  for (const n of all) F[n] = variant(n, []);
  for (const s of P.shots) for (const p of s.who || []) { const w = normWears(p.wears); if (w.length) variant(p.person, w); }      // one figure a person and the clothes of his row: made only where a row asks, so a scene without wears is drawn by the very figures it always had
  const made = {}, thingOpts = x => { const o = {}; for (const k of ['size', 'on', 'wide', 'wind', 'rate', 'tongues', 'col']) if (x && x[k] !== undefined) o[k] = x[k]; return Object.keys(o).length ? o : null; },   // a row's own numbers for a living thing (fire's size and on, smoke's wind and rate)
    thing = (what, text = '', copy = '', opts = null) => { const key = what + '|' + text + copy + '|' + (opts ? JSON.stringify(opts) : ''); if (!(key in made)) { const f = THINGS[what]; made[key] = typeof f === 'function' ? f({ text, ...(opts || {}) }) : null; if (!made[key]) lack('thing', what); else sc.add(made[key].root); } return made[key]; };
  const PLAN = deeds(P.shots, FPS), flat = document.createElement('canvas'); flat.width = W; flat.height = H; const g2 = flat.getContext('2d'), ftex = new THREE.CanvasTexture(flat); ftex.colorSpace = THREE.NoColorSpace; const fsc = new THREE.Scene(), fcam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); fsc.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({ map: ftex, toneMapped: false, depthTest: false }))); const over = new THREE.MeshBasicMaterial({ map: ftex, transparent: true, premultipliedAlpha: true, toneMapped: false, depthTest: false, depthWrite: false }), osc = new THREE.Scene(); osc.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), over)); ftex.premultiplyAlpha = true;
  const pv = document.createElement('canvas'); pv.width = W; pv.height = H; const pg = pv.getContext('2d'), ptex = new THREE.CanvasTexture(pv); ptex.colorSpace = THREE.NoColorSpace; const psc = new THREE.Scene(), pcam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); psc.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({ map: ptex, transparent: true, toneMapped: false, depthTest: false, depthWrite: false })));      // a plate's own transparent ground, laid over the finished 3D picture (frame() below); a shot with no plate never touches it
  const PIX = await PAINT.load(P.shots, PAINTED, x => lack('painted', x));      // before the plans of the shots are laid: a painted row is not held
  try { const f = new FontFace('Stage', 'url(/font)'); await f.load(); document.fonts.add(f); } catch { lack('font', 'Anton'); }
  const spot = n => K.spots[n] || (lack('spot', n), K.spots.back || Object.values(K.spots)[0]), eyeY = n => F[n]?.eyeY || 1.5;
  // where a name is in this shot: a person, a thing lying or hanging there, a thing of the room, a spot
  // TWO THINGS AT ONE PLACE (27 Dec 2026): each has its own room there for the whole scene, beside the other as the front view sees them and on the same top, so no mug stands over the key a picture is about
  const SLOT = {}; { const at = {}, f = K.views?.front, fx = f ? f.look[0] - f.p[0] : 0, fz = f ? f.look[2] - f.p[2] : -1, l = Math.hypot(fx, fz) || 1, R0 = [-fz / l, fx / l], F0 = [-fx / l, -fz / l], down = new THREE.Raycaster();
    for (const s of P.shots) for (const x of s.things || []) if (K.put?.[x.at] && !K.things?.[x.what]) (at[x.at] ||= new Set()).add(x.what);
    for (const [a, names] of Object.entries(at)) if (names.size > 1) { const c = K.put[a], used = [[0, 0]], led = n => +P.shots.some(s => s.camera?.on === n); K.root.updateMatrixWorld(true);
      const top = (x, z) => { down.set(V(x, c[1] + 0.35, z), V(0, -1, 0)); const h = down.intersectObject(K.root, true).find(q => q.object.isMesh && !q.object.material.transparent); return !!h && Math.abs(h.point.y - c[1]) < 0.03; };
      [...names].sort((p, q) => led(q) - led(p)).slice(1).forEach(n => { const to = [[0.26, 0], [-0.26, 0], [0.18, 0.12], [-0.18, 0.12], [0.18, 0], [-0.18, 0], [0, 0.2], [0.4, 0], [-0.4, 0]].find(([r, b]) => used.every(u => Math.hypot(u[0] - r, u[1] - b) > 0.15) && top(c[0] + R0[0] * r + F0[0] * b, c[2] + R0[1] * r + F0[1] * b));
        if (to) { used.push(to); SLOT[a + '|' + n] = [R0[0] * to[0] + F0[0] * to[1], R0[1] * to[0] + F0[1] * to[1]]; } else lack('room', `${n} beside the other at ${a}`); }); } }
  const lies = (s, w) => { const r = (s.things || []).find(x => x.what === w), a = r?.at; if (!r) return null; if (K.put?.[a]) { const o = SLOT[a + '|' + w]; return { p: o ? [K.put[a][0] + o[0], K.put[a][1], K.put[a][2] + o[1]] : K.put[a], yaw: 0 }; } if (K.walls?.[a]) { const m = K.walls[a]; return { p: [m.x, m.y, m.z], yaw: m.yaw, wall: 1 }; } const z = spot(a); return { p: [z.x + 0.5, 0, z.z - 0.15], yaw: z.yaw }; };
  const where = (s, i, n, not) => { if (!n || n === 'you') return null; const w = s.who.find(p => p.person === n && n !== not); if (w) { const z = w.to_spot && w.to_spot !== w.spot ? spot(w.to_spot) : placed(s, w); return [z.x, eyeY(n), z.z]; } const h = s.who.find(p => p.holds === n && p.person !== not); if (h) { const z = placed(s, h), tg = s.who.find(q => q.person === (h.target || h.faces) && q.person !== h.person), yaw = tg ? Math.atan2(placed(s, tg).x - z.x, placed(s, tg).z - z.z) : (z.yaw || 0); return [z.x + 0.38 * Math.sin(yaw), 1.32, z.z + 0.38 * Math.cos(yaw)]; } const l = lies(s, n); if (l) return l.p; if (K.things?.[n]) return K.things[n].at; if (K.walls?.[n]) return [K.walls[n].x, K.walls[n].y, K.walls[n].z]; if (K.spots[n]) return [K.spots[n].x, 1.3, K.spots[n].z]; if (K.put?.[n]) return K.put[n];
    const o = P.shots.map((x, j) => [x, Math.abs(j - i)]).filter(([x]) => x.who?.some(p => p.person === n)).sort((a, b) => a[1] - b[1])[0]; if (o && n !== not) { const z = placed(o[0], o[0].who.find(p => p.person === n)); return [z.x, eyeY(n), z.z]; }      // somebody of the scene who is not in this picture: where he stood last or will stand next (27 Dec 2026: else the eyes went to us)
    lack('target', n); return null; };
  // the new gaze words as a place (away/down/up; shut and you have none): turned() below turns towards it as towards any person or thing, its limits kept
  const gazeWhere = (s, p, word) => GAZE_WORDS.includes(word) && word !== 'shut' ? gazePoint(word, placed(s, p), s.who.filter(q => q.person !== p.person).map(q => placed(s, q)), eyeY(p.person)) : null,
    lookOf = (s, i, p) => { const word = p.faces || null; if (word === 'shut') return null; const pt = gazeWhere(s, p, word); if (pt) return pt;
      const tg = p.target ? where(s, i, p.target, p.person) : null; return word === 'you' ? null : where(s, i, word || (tg ? p.target : null), p.person); };
  // what each one says, as sentences for the lips: the measured words, joined where no pause lies between them; the letters of a word fill its own time
  const SAID = sentences(P.said || []);
  const says = (n, t) => (SAID[n] || []).find(s => t > s.t0 - 0.12 && t < s.end + 0.15) || null, from0 = (s, d) => s && { t0: s.t0 - d, end: s.end - d, list: s.list.map(([a, b]) => [a - d, b]), words: s.words.map(w => ({ ...w, a: w.a - d, b: w.b - d })) };
  const OPEN_DEEDS = ['laugh', 'cry', 'sing', 'eat', 'panic', 'celebrate', 'scared'];      // the open mouth is the deed itself
  const talks = s => s.says ||= [...new Set((P.said || []).filter(w => w.t1 > s.from / FPS && w.t0 < s.to / FPS).map(w => w.who))];      // who speaks in this shot
  const eff = (s, p) => { let act = ALIAS[p.action] || p.action, role = p.role; const same = s.who.filter(q => (ALIAS[q.action] || q.action) === act).map(q => q.person);
    const asker = s.who.find(q => q.person !== p.person && q.target === p.person && PAIRS.includes(ALIAS[q.action] || q.action));
    const both = act === 'comfort' && asker && p.target === asker.person && (ALIAS[asker.action] || asker.action) === 'comfort';      // two who name each other: the first is held, the other holds, or the hug never closes
    if (act === 'comfort') { if (both) role = same[0] === p.person ? 'a' : 'b'; else if (p.action === 'hug') role = 'b'; else if (asker && (ALIAS[asker.action] || asker.action) === 'comfort') role = 'a'; else if (same.length > 1) role = same[0] === p.person ? 'a' : 'b'; else role = 'b'; }
    else if (PAIRS.includes(act)) role = same.indexOf(p.person) === 0 ? 'a' : 'b';
    if (asker && ['idle', 'listen', 'sit', 'talk', undefined, null].includes(act)) { const aa = ALIAS[asker.action] || asker.action; if (PAIRS.includes(aa) && !same.includes(p.person)) { act = aa; role = aa === 'comfort' ? 'a' : 'b'; } }
    if (act === 'sit' && K.seated && placed(s, p).seat) act = 'idle';      // in a car everybody sits from the first frame on
    return { act, role }; };
  const pose = (s, i, c, piece, t, before = null, immPrev = null, effPrev = null) => { const p = piece, a = placed(s, p); let to = p.to_spot && p.to_spot !== p.spot ? spot(p.to_spot) : null, beside = null; const ef = eff(s, p);
    if (to && ['walk', 'run', 'sneak', 'walk_rec'].includes(ef.act) && p.target && p.target !== p.person && s.who.some(q => q.person === p.target)) {      // who walks up to another stops beside him, as the camera sees it (shot.js stopBeside)
      const o = placed(s, s.who.find(q => q.person === p.target)), fx = c.look[0] - c.p[0], fz = c.look[2] - c.p[2], fl = Math.hypot(fx, fz) || 1, axis = [-fz / fl, fx / fl];
      const adj = stopBeside({ ...to, k: F[p.person]?.k || 1 }, { x: o.x, z: o.z, k: F[p.target]?.k || 1 }, axis, s.who.filter(q => q.person !== p.person).map(q => placed(s, q)), a);
      if (adj.moved) { to = { x: adj.x, z: adj.z, yaw: adj.yaw }; beside = { x: o.x, z: o.z, k: F[p.target]?.k || 1, axis, sign: adj.sign }; } }
    const povEye = s.camera?.from === 'eyes_of' && s.camera?.whose && p.person !== s.camera.whose && (p.faces === s.camera.whose || s.camera.on === p.person || s.camera.on === 'all'), tg = where(s, i, p.target, p.person), look = povEye ? null : lookOf(s, i, p), speaks = talks(s).includes(p.person), tr = turned(a, (p.faces === 'you' || povEye) ? 'you' : null, look, c, s.camera.size, speaks);
    // a beat that changes what he faces: the turn plays over time between the two turned() states either side of it
    // (actions.js gazeTurn: eyes first, head next, chest last, shut's lids in 3 frames and out in 4). A deed that
    // owns the gaze, a frozen or sleeping figure and a hand-typed moment (s.own) keep the old instant turn, and
    // with no predecessor piece he is at rest from the first frame (plain() passes the same deed's piece over a cut)
    const curWord = p.faces || null, immWord = immPrev?.faces || null, trans = !!immPrev && !!effPrev && !s.own && gazeKey(immPrev) !== gazeKey(p),
      el = trans ? Math.max(t - (p.gazeAt ?? p.at), 0) : 0, ea = trans ? placed(s, effPrev) : a,
      effTr = trans ? turned(ea, effPrev.faces === 'you' ? 'you' : null, lookOf(s, i, effPrev), c, s.camera.size, speaks) : null,
      effPt = trans ? gazeWhere(s, effPrev, effPrev.faces || null) : null, curPt = gazeWhere(s, p, curWord),
      effPitch = effPt ? ACT.hpTo(effPt, [ea.x, eyeY(effPrev.person), ea.z]) : 0, curPitch = curPt ? ACT.hpTo(curPt, [a.x, eyeY(p.person), a.z]) : 0,
      effBody = trans && !to ? effTr.body : tr.body;
    const o = (ef.act === 'stop_short' || ef.act === 'miss') && s.who.find(q => q.person === p.target && q.person !== p.person), z = o && placed(s, o), k1 = o && (F[o.person].k || 1), them = o ? { x: z.x, z: z.z, k: k1, y: z.seat ? (z.seat[1] + 0.52) * k1 : F[o.person].at('shL', { x: 0, z: 0, yaw: 0 }).y - (ef.act === 'miss' ? 0.24 * k1 : 0) } : undefined;
    const from = { x: a.x, z: a.z, yaw: effBody }, make = p.make ||= {}, key = `${i}|${effBody.toFixed(3)}|${ef.act}|${ef.role || ''}`, fn = make[key] ||= DEED(ef.act)({ fig: F[p.person], from, to, tight: ef.act === 'sit' && s.who.some(q => { if (q === p) return false; const b = placed(s, q); return Math.hypot(b.x - a.x, b.z - a.z) < 1.65; }), target: ef.act === 'sit' && a.seat ? a.seat : ef.act === 'hit' && tg && s.who.some(q => q.person === p.target && q !== p) ? [tg[0], tg[1] - 0.45, tg[2]] : tg, seat: a.seat || null, holds: p.holds || null, d: p.d, seed: F[p.person].seed, prev: before, role: ef.role, beside, body: !!(p.target && p.target !== p.person && s.who.some(q => q.person === p.target)), said: from0((SAID[p.person] || []).find(x => x.end > p.t0 && x.t0 < p.t0 + p.d), p.t0) || undefined, them, ...(speaks && s.camera.size === 'face' ? { gesture: 'none' } : {}) }), Q = { ...fn(Math.max(t - p.t0, 0)) };
    if (fn.lack) lack('reach', `${p.person} to ${p.target}: ${Math.ceil(fn.lack / 10) * 10} cm beyond the arm`);
    let tu = tr; if (to) { const yaw = Q.yaw ?? tr.body; tu = turned({ x: Q.x, z: Q.z, yaw }, p.faces === 'you' ? 'you' : null, look, c, 'room'); tu = { head: clamp(tu.head + Math.atan2(Math.sin(tu.body - yaw), Math.cos(tu.body - yaw)), -1, 1), eyes: tu.eyes }; }
    const deedHy = Q.hy || 0, skip = Q.gaze === false || Q.frozen || Q.asleep || !!s.own; let gaze = null;
    if (trans && !skip) { const yaw = Q.yaw ?? tr.body;
      const prevSt = to ? { body: yaw, head: clamp(effTr.head + Math.atan2(Math.sin(effTr.body - yaw), Math.cos(effTr.body - yaw)), -1, 1), eyes: effTr.eyes, pitch: effPitch, word: immWord }
        : { body: effTr.body, head: effTr.head, eyes: effTr.eyes, pitch: effPitch, word: immWord };
      const curSt = curWord === 'shut' ? { ...prevSt, word: 'shut' } : to ? { body: yaw, head: tu.head, eyes: tu.eyes, pitch: curPitch, word: curWord }
        : { body: tr.body, head: tr.head, eyes: tr.eyes, pitch: curPitch, word: curWord };
      gaze = ACT.gazeTurn(prevSt, curSt, el);
      if (!to && Q.yaw !== undefined) Q.yaw += Math.atan2(Math.sin(gaze.body - effTr.body), Math.cos(gaze.body - effTr.body));      // the chest last: the root turns with it, from where he faced
      Q.hy = deedHy + gaze.head; Q.hp = (Q.hp || 0) + gaze.pitch;
      if (curWord === 'shut') Q.shut = Math.max(Q.shut || 0, gaze.shut); else if (immWord === 'shut') Q.shut = gaze.shut;
    } else {
      if (Q.gaze !== false) Q.hy = deedHy + tu.head;
      if (!skip && curPt) Q.hp = (Q.hp || 0) + curPitch;      // away/down/up from the first frame: the pitch is there at rest
      else if (!skip && look && Math.abs(look[1] - eyeY(p.person)) > 0.14) { Q.hp = (Q.hp || 0) + ACT.hpTo(look, [a.x, eyeY(p.person), a.z]); Q.eyes = look; Q.eyesK = 1; }
      if (!skip && curWord === 'shut') Q.shut = Math.max(Q.shut || 0, 1);
    }
    let f = FACE(p.face); if (p.action === 'sly_look') f = ACT.slyFace(f, p.side || (F[p.person].seed % 2 ? 'R' : 'L'), Math.max(t - p.t0, 0) * 25); if (ef.act === 'cry') f = FC.cryWith(f, clamp((t - p.t0) / Math.max(p.d || 1, 1e-3)), p.d || FC.TEAR_DUR_S); Q.face = { ...f, px: (f.px || 0) + (Q.gaze === false ? 0 : (gaze ? clamp(gaze.eyes, -1.1, 1.1) : tu.eyes) * 0.9) }; return Q; };
  const plain = (s, i, j, c, t) => { const g = PLAN[i][j]; let k = g.length - 1; while (k && g[k].at > t) k--; const at = (h, u) => { let imm = null, eff = null;
    if (h) { imm = g[h - 1]; eff = imm; while ((eff.faces || null) === 'shut' && g.indexOf(eff) > 0) eff = g[g.indexOf(eff) - 1]; }      // over a shut piece the head stays as it was before it: eff is that piece, imm the shut one itself
    else if (g[h].gazeFrom) { const pi = i ? (PLAN[i - 1] || []).findIndex(x => x[0] && x[0].person === g[h].person) : -1;
      if (pi >= 0) { const list = PLAN[i - 1][pi]; imm = list[list.length - 1]; eff = imm; while ((eff.faces || null) === 'shut' && list.indexOf(eff) > 0) eff = list[list.indexOf(eff) - 1]; } }
    return pose(s, i, c, g[h], u, h && g[h].t0 !== g[h - 1].t0 ? () => at(h - 1, g[h].at) : null, imm, eff); }, Q = at(k, t), n0 = k && g[k].at - t > -0.16 ? FACE(g[k - 1].face) : null;      // the deed before goes over into this one by itself (prev); a new face comes in four frames
    if (n0) Q.face = { ...mix(n0, Q.face, E.io(clamp((t - g[k].at) / 0.16))), px: Q.face.px }; return { Q, g, k, n0 }; };
  // nobody is a picture (alive.js): over the deed lies his acting. A pose typed by hand may ask for more or none of it: alive (0..1.5)
  const lively = (Q, s, i, n, t, action, cam) => { const L = ALIVE.lives(s.own, n); if (P.alive === false || !L.may || !F[n] || Q.alive === 0) return Q; const a = s.own && Number.isFinite(HAND[s.own]?.t0) ? HAND[s.own].t0 : s.from / FPS, b = s.to / FPS; return ALIVE.act(Q, t, { a, b, words: (SAID[n] || []).flatMap(x => x.words), seed: F[n].seed * 10 | 0, action: ALIAS[action] || action, key: `${i}|${n}|${a}`, free: L.free, k: (Q.alive ?? 1) * ALIVE.size(cam, [Q.x || 0, (Q.y || 0) + 1.2, Q.z || 0]) }); };
  const body = (s, i, j, c, t, now = t) => { const Q = body0(s, i, j, c, t, now), n = s.who[j].person, g = PLAN[i][j]; let k = g.length - 1; while (k && g[k].at > t) k--; return lively(Q, s, i, n, t, g[k].action, byHand(s, i, t)?.camera || c); };
  const body0 = (s, i, j, c, t, now = t) => { const { Q, g, k, n0 } = plain(s, i, j, c, t), n = g[k].person, f = F[n], said = says(n, t), lips = says(n, now), hand = byHand(s, i, t)?.people[n]; posed(Q, hand);
    // NOBODY IS A STATUE (shot.js reactionFor): with no deed of his own he reacts once to another's hit, then stays
    // there. A held stretch of this paper (s.held), a frozen or still figure, a speaker and a hand-made moment are exempt.
    const heldNow = (s.held || []).some(([a, b]) => t * FPS >= a && t * FPS < b);
    const stillW = !!s.still_world && (s.still_free ? s.still_free.includes(n) : !((s.who[j].to_spot && s.who[j].to_spot !== s.who[j].spot) || !['idle', 'listen', 'sit', null, undefined].includes(ALIAS[s.who[j].action] || s.who[j].action) || (s.beats || []).some(b => (b.who || 0) === j && b.action && !['idle', 'listen', 'sit'].includes(ALIAS[b.action] || b.action)))) && t >= (s.still_at ?? s.from) / FPS && t < s.to / FPS; if (stillW) { Q.still = 1; Q.breath = 0; }      // a still world: he holds the run's moment, hair and cloth with him
    if (!hand && !said && !heldNow && !Q.frozen && !(Q.still > 0.5) && Q.gaze !== false) {
      const pieceHit = p => { if (p._hit === undefined) { let ev = null; try { ev = ACT.eventOf(ALIAS[p.action] || p.action, { d: p.d, seed: 0, from: { x: 0, z: 0, yaw: 0 } }); } catch (e) {} p._hit = ev === null || ev === undefined ? p.t0 + clamp(0.45 * (p.d || 1), 4 / FPS, Math.max(4 / FPS, (p.d || 1) - 4 / FPS)) : p.t0 + ev; } return p._hit; };
      const R = reactionFor(PLAN, j, t, { seed: f.seed, held: heldNow, hitOf: pieceHit, aimOf: (ai, piece) => { const tg = piece.target ? where(s, ai, piece.target, piece.person) : null; if (tg) return tg; const w = (PLAN[i][ai] || []).find(x => x.t0 <= t && t < x.t0 + x.d) || piece, sp = w && w.to_spot && t > w.t0 + (w.d || 0) / 2 ? spot(w.to_spot) : placed(s, w || s.who[ai]); return [sp.x, 1.32 * (F[s.who[ai]?.person]?.k || 1), sp.z]; } });
      if (R) { const aim = R.aim, dx = aim[0] - Q.x, dz = aim[2] - Q.z, dist = Math.hypot(dx, dz) || 1, kk = R.k, amt = R.amount, rel = Math.atan2(dx, dz) - (Q.yaw || 0) - (Q.tw || 0);
        Q.hy = lerp(Q.hy || 0, clamp(Math.atan2(Math.sin(rel), Math.cos(rel)) * 0.72, -1, 1), clamp(kk * 1.3));
        Q.hp = lerp(Q.hp || 0, clamp(-Math.atan2(aim[1] - (f.eyeY || 1.49), dist) * 0.6, -0.45, 0.6), kk * 0.8);
        if (kk > 0) { Q.eyes = aim; Q.eyesK = Math.max(Q.eyesK || 0, kk); }
        const loc = clamp((dx * Math.cos(Q.yaw || 0) - dz * Math.sin(Q.yaw || 0)) / dist, -1, 1);
        Q.side = (Q.side || 0) + loc * 0.055 * kk * amt; Q.sx = (Q.sx || 0) + loc * 0.035 * kk * amt; Q.roll = (Q.roll || 0) - loc * 0.03 * kk; Q.shrug = (Q.shrug || 0) + 0.28 * kk * amt;
        if (!Q['h' + R.hand]) Q['a' + R.hand] = mix(Q['a' + R.hand] || { sw: 0.05, out: 0.13, el: 0.34 }, { sw: 0.5, out: 0.34, el: 1.15 }, clamp(0.45 * kk * amt)); } }
    Q.blink = Q.asleep ? 1 : Math.max(Q.shut || 0, ACT.blinkAt(t + P.t0, f.seed), n0 && g[k].face !== g[k - 1].face ? FC.closure((t - g[k].at + 0.04) * 25) : 0);      // and one over each change of expression
    if (stilled(s, now * FPS, n)) Q.blink = Q.asleep ? 1 : Q.shut || 0;      // a held one never stands in the middle of a blink
    Q.blink = OWN.lids(hand, Q.blink);
    if (said && !stillW && g[k].action !== 'talk' && Q.gaze !== false) Q.hp = (Q.hp || 0) + nod(said, t); if (lips && !stillW) Q.face = OWN.spoken(Q.face, talkFace(Q.face, lips, now)); else if (!stillW && !hand && !OPEN_DEEDS.includes(ALIAS[g[k].action] || g[k].action)) Q.face = listen(Q.face, heardFor(SAID, n, now, s.from / FPS, g[k].at)); Q.held = heldNow; return Q; };
  // NEAR (27 Dec 2026): before the first frame, one place for every run of rows with the same near pair (shot.js nearPlan/besidePlace):
  // the same place in every shot of the run, 1.15 m from the other, across the run's first view, clear of the room's things (the solids
  // solidsOf knows, as the crowd is kept out of them) and of a third person; no place fits: he stays at his own spot and it is lacked.
  // Both then face each other (their yaws here, turned() as far as it allows in pose). Who walks (to_spot) walks as today that row.
  const FLOOR = { inside: K.inside || null, solids: solidsOf(K.root).boxes.map(b => ({ min: { x: b.min.x, z: b.min.z }, max: { x: b.max.x, z: b.max.z } })) };
  const placed = (s, p) => ({ ...spot(p.spot), ...s.nearAt?.[p.person], ...s.up?.[p.person] });      // where he is drawn: beside his near other (above), an upright picture may have two stand closer (shot.js upright, over that)
  const stand = shots => {      // where the people of these rows are drawn: the near places of their views, then room to bend
    const NEAR = nearPlan(shots, K.spots, K.views, FLOOR);
    shots.forEach((s, i) => { s.nearAt = NEAR.at[i] || undefined; });
    for (const s of shots) s.who.forEach((p, k) => {      // who laughs or cries has room to bend (shot.js stepBack)
      if (s.own || p.to_spot && p.to_spot !== p.spot || ![p.action, ...(s.beats || []).filter(b => (b.who || 0) === k).map(b => b.action)].some(x => BOW.includes(ALIAS[x] || x))) return;
      const a = placed(s, p); if (a.seat) return; const b = stepBack(a, s.who.filter(q => q !== p).map(q => placed(s, q)), FLOOR); if (b) s.nearAt = { ...s.nearAt, [p.person]: { ...s.nearAt?.[p.person], ...b } }; });
    hitStand(shots, (s, p) => p.to_spot && p.to_spot !== p.spot ? spot(p.to_spot) : placed(s, p), FLOOR);      // who hits stands an arm's length from the struck one (shot.js)
    for (const s of shots) if (s.noHit && s.cam_move?.move === 'punch') s.cam_move = undefined;      // a hit that cannot reach: the camera does not jump at it either
    return NEAR; };
  const marks = s => Object.fromEntries(s.who.map(p => { const a = placed(s, p), b = p.to_spot && p.to_spot !== p.spot && spot(p.to_spot); return [p.person, { x: a.seat && !b ? a.seat[0] : a.x, z: a.seat && !b ? a.seat[2] : a.z, k: F[p.person]?.k || 1, fixed: !!(a.seat || p.action === 'sit'), eye: s.protect && F[p.person] ? F[p.person].rest : eyeY(p.person), hair: F[p.person]?.look?.hairKind === 'curls_up' ? 0.16 : 0, ...(b ? { to: { x: b.x, z: b.z } } : {}) }]; }));
  const boxOfRoot = root => {
    if (!root) return null;
    root.updateMatrixWorld(true);
    const b = new THREE.Box3(), mb = new THREE.Box3();
    root.traverse(o => {
      if (!o.isMesh || !o.geometry) return;
      for (let p = o; p; p = p.parent) if (p.visible === false) return;
      if (o.userData?.smoke || /smoke|steam|puff|mist/i.test(o.name || '')) return;
      const mats = [].concat(o.material || []);
      if (mats.length && mats.every(m => m && m.transparent && m.depthWrite === false)) return;
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
      mb.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld);
      if (!mb.isEmpty()) b.union(mb);
    });
    if (b.isEmpty()) return null;
    const sz = b.getSize(V()), mid = b.getCenter(V());
    return { height: sz.y, width: Math.max(sz.x, sz.z), depth: Math.min(sz.x, sz.z), middle: [mid.x, mid.y, mid.z], min: [b.min.x, b.min.y, b.min.z], max: [b.max.x, b.max.y, b.max.z] };
  };
  const placeRoomThing = (s, rt, sp) => {
    rt.position.set(sp.x, 0, sp.z);
    let bx = boxOfRoot(rt);
    if (!bx || bx.height <= 0.35 || !s.who?.length) return bx;
    const pts = s.who.map(p => placed(s, p));
    const pad = 0.65;
    const hits = b => pts.some(q => q.x >= b.min[0] - pad && q.x <= b.max[0] + pad && q.z >= b.min[2] - pad && q.z <= b.max[2] + pad);
    if (!hits(bx)) return bx;
    const cx = pts.reduce((a, q) => a + q.x, 0) / pts.length, cz = pts.reduce((a, q) => a + q.z, 0) / pts.length;
    const sx = (sp.x - cx) >= 0 ? 1 : -1;
    const needX = sx > 0 ? Math.max(...pts.map(q => q.x)) + pad - bx.min[0] : Math.min(...pts.map(q => q.x)) - pad - bx.max[0];
    rt.position.set(sp.x + needX, 0, sp.z);
    return boxOfRoot(rt);
  };
  const thingBoxAt = (s, n) => {
    s._tbox ||= {};
    if (n in s._tbox) return s._tbox[n];
    const rec = (s.things || []).find(x => x.what === n);
    if (K.things?.[n]?.root) {
      if (rec && rec.at && K.spots?.[rec.at]) {
        const rt = K.things[n].root, sp = spot(rec.at), op = rt.position.clone();
        const bx = placeRoomThing(s, rt, sp);
        rt.position.copy(op);
        return s._tbox[n] = bx;
      }
      return s._tbox[n] = boxOfRoot(K.things[n].root);
    }
    if (rec) {
      const o = thing(rec.what, rec.text || ''), l = lies(s, rec.what);
      if (o && l) {
        const was = o.root.visible;
        o.root.visible = true; o.root.position.set(...l.p); o.root.rotation.set(0, l.yaw || 0, 0);
        const bx = boxOfRoot(o.root);
        o.root.visible = was;
        return s._tbox[n] = bx;
      }
    }
    return s._tbox[n] = null;
  };
  const seen = (s, i) => { const c = s.camera, M = marks(s), T = {}; if (!M[c.on] && c.on && c.on !== 'all') { const holder = (s.who || []).find(p => p.holds === c.on)?.person || null, ent = (s.things || []).find(x => x.what === c.on), txt = ent?.text || (holder ? s.shown || '' : ''); const bx = thingBoxAt(s, c.on), w = where(s, i, c.on); if (bx && !(holder && txt && w)) T[c.on] = bx; else if (w) T[c.on] = w; if (T[c.on] && txt) { T[c.on].text = txt;      // words on the thing itself (shot.js readFrame): its text, who holds it (his hand's own height for the note's middle: carried at the chest's -0.30, by his size) or its wall and turn
        if (holder) { T[c.on].heldBy = holder; T[c.on].cy = (M[holder]?.eye ?? eyeY(holder)) - 0.523 * (F[holder]?.k || M[holder]?.k || 1) + 0.095; } else { const l = lies(s, c.on); if (l) { T[c.on].yaw = l.yaw || 0; T[c.on].wall = !!l.wall; } } } } for (const x of s.things || []) if (!T[x.what]) { const bx = thingBoxAt(s, x.what); if (bx && (c.from === 'low' || bx.height > 0.35)) T[x.what] = bx; } if (c.from === 'low') { for (const [k, v] of Object.entries(K.things || {})) if (!T[k] && v?.root) { const bx = thingBoxAt(s, k); if (bx && bx.height >= 1.5) T[k] = bx; } } if (c.past && !M[c.past]) { const hIdx = s.who.findIndex(p => p.holds === c.past); if (hIdx >= 0) { const h = s.who[hIdx], v0 = K.views[c.view] || K.views.front, { Q } = plain(s, i, hIdx, v0, (s.from + s.to) / 2 / FPS), f = F[h.person]; f.apply(Q); f.root.updateMatrixWorld(true); const o = thing(c.past, (s.things || []).find(x => x.what === c.past)?.text || s.shown || ''); if (o && f.J) { const was = o.root.visible; o.root.visible = true; hang(o, f.J, V(...v0.p), Q.yaw ?? 0, 'R', heldSw(f, c.past), h.action || null, c.past); const bx = boxOfRoot(o.root); o.root.visible = was; if (bx) T[c.past] = bx; } } if (!T[c.past]) { const bx = thingBoxAt(s, c.past), w = where(s, i, c.past); if (bx) T[c.past] = bx; else if (w) T[c.past] = w; } } for (const p of s.who) { const z = lookOf(s, i, p), m = M[p.person]; if (m.to) m.look = Math.atan2(m.to.x - m.x, m.to.z - m.z); else if (z && p.faces !== 'you') m.look = Math.atan2(z[0] - m.x, z[2] - m.z); } const act = s.who.find(p => !['idle', 'listen', 'sit', 'talk', undefined, null].includes(p.action)); return { row: s, cam: c, people: M, things: T, say: talks(s), lead: talks(s).find(n => M[n]) || act?.person || null }; };      // lead: whom an upright shot goes on when it cannot hold them all
  const pieces = m => {      // a large mesh is asked by the ray piece by piece, each with its own bounds: the same triangles and the same answer, in a tenth of the time (the good side asks thousands of times)
    const g = m.geometry, P = g.attributes.position, I = g.index, n = I ? I.count : P.count; if (m.isInstancedMesh || m.isSkinnedMesh || Array.isArray(m.material) || g.drawRange.count !== Infinity || n <= 96) return [m];
    return Array.from({ length: Math.ceil(n / 96) }, (_, k) => { const at = Float32Array.from({ length: 3 * Math.min(96, n - 96 * k) }, (_, j) => { const i = 96 * k + (j / 3 | 0); return P.getComponent(I ? I.getX(i) : i, j % 3); }), o = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(at, 3)), m.material); o.geometry.computeBoundingBox(); o.matrixWorld.copy(m.matrixWorld); return o; }); };
  const ray = new THREE.Raycaster(), solid = {}, asked = new Map(), blocks = (c, a, b) => {      // the room as it stands open for this camera: rain, glass and light are no hindrance, nor is what he himself stands or sits at (the last 45 cm)
    const n = side(c, K.views), key = `${n}|${a}|${b}`; if (asked.has(key)) return asked.get(key);      // the same line through the same room is asked once: the good side's search asks many again
    if (!solid[n]) { K.see(n); K.root.updateMatrixWorld(true); solid[n] = []; K.root.traverseVisible(m => { if (m.isMesh && !m.material.transparent && m.material.depthWrite !== false && m.material.side !== THREE.BackSide) solid[n].push(...pieces(m)); }); }
    const d = V(...b).sub(V(...a)), far = d.length(); ray.set(V(...a), d.normalize()); ray.near = 0; ray.far = Math.max(far - 0.45, 0); const hit = ray.intersectObjects(solid[n], false).length > 0; asked.set(key, hit); return hit; };
  // THE GOOD SIDE (K12, shot.js goodSides): first of all, a run of rows that is filmed with a fault gets the view of the place with the fewest; its rows change together.
  const look = (rows, a) => rows.map((s, i) => s.kind === 'insert' && s.insert ? null : seen(s, a + i)), t0 = performance.now(), GOOD = goodSides(P.shots, K.spots, K.views, (rows, a) => { stand(rows); return look(rows, a); }, asp, blocks, K.inside || null);
  log(`good side: ${GOOD.runs} runs, ${GOOD.moved.length} given another view, ${((performance.now() - t0) / 1000).toFixed(2)} s`);
  for (const m of GOOD.moved) note({ [m.row]: { side: `rows ${P.shots[m.row].row ?? m.row}-${P.shots[m.last].row ?? m.last}: ${m.to} instead of ${m.from}` } });
  if (GOOD.faulty) lack('side', `${P.place}: no view without a fault`);
  const NEAR = stand(P.shots);
  EX.clear(NEAR.at.flatMap(a => Object.values(a || {})).map(a => ({ x: a.x, z: a.z, room: 1.4 })));      // two who talk have the floor around them
  for (const w of NEAR.lacks) lack('near', w);
  // DRAWN EFFECTS (effects.js): each shot's events planned once for the whole scene, from the deeds, things, crowd and sound of the row, so a part of the scene drawn alone by another browser fits exactly
  const wetScene = P.shots.some(x => x.light === 'rain');
  const fxPlans = effectsOn ? P.shots.map((s, i) => { const things = (s.things || []).map(x => { const l = lies(s, x.what); return { what: x.what, text: x.text || '', at: l ? l.p : (K.things?.[x.what]?.at || K.put?.[x.what] || (K.walls?.[x.what] ? [K.walls[x.what].x, K.walls[x.what].y, K.walls[x.what].z] : null)) }; });
    return FX.planShot({ fps: FPS, row: s.row ?? i, fromF: s.from, toF: s.to, light: s.light, sound: s.sound, own: s.own, effects: s.effects, kind: s.kind, insert: s.insert, wet: wetScene, place: P.place, things,
      who: PLAN[i].flatMap(pieces => pieces.map(p => { const a = placed(s, p), ef = eff(s, p); let tg = p.target ? where(s, i, p.target, p.person) : null; if (tg && s.who.some(q => q.person === p.target)) tg = [tg[0], Math.min(tg[1], eyeY(p.target) - 0.45), tg[2]];   // the chest, not the neck: at eye-0.25 the burst's box always touched the head box and no hit on a person was ever drawn
        const toP = p.to_spot && p.to_spot !== p.spot ? spot(p.to_spot) : null;
        return { person: p.person, action: ef.act, t0: p.t0, d: p.d, from: [a.x, a.z, a.yaw], to: toP ? [toP.x, toP.z] : null, target: tg, on: p.target && p.target !== p.person && s.who.some(q => q.person === p.target) ? p.target : null, reach: !s.noHit?.includes(p.person), holds: p.holds || null, holdPos: p.holds ? [a.x + Math.sin(a.yaw) * 0.32, a.seat ? a.seat[1] + 0.55 : 1.08, a.z + Math.cos(a.yaw) * 0.32] : null, k: F[p.person]?.k || 1, mood: p.mood || 'calm' }; })),
      crowd: (s.crowd?.length ? s.crowd : (P.crowd || [])).map(c => ({ deed: c.deed || c.action, t0: s.crowd?.length ? c.t0 : (c.t0 ?? 0) })),
      steamAt: FX.ROOM_HOT[P.place] || [], deskAt: things.find(t => /desk|counter|table/.test(t.what))?.at || K.put?.desk || K.put?.counter || null }) }) : null;
  const PICK = picks(look(P.shots, 0), K.views, asp, blocks, K.inside || null);      // chosen once for the whole scene, so each browser that draws a part of it stands in the same place
  for (const s of P.shots) if (s.camera?.overNote) lack('over', s.camera.overNote);
  for (const s of P.shots) if (s.camera?.fromNote) lack('from', s.camera.fromNote);      // a shoulder shot that could not stand became the two together (shot.js choose): said in the lacks, never a fault
  for (const s of P.shots) if (s.camera?.faceNote) lack('face', s.camera.faceNote);      // no side, nearer or higher camera left the filmed face uncovered: the two side by side (shot.js choose)
  P.shots.forEach(s => { const rp = s.camera?.readPlate; if (!rp) return; if (s.corner) { delete s.camera.readPlate; return; } delete s.camera.readPlate;      // its words could not be read on the thing itself (shot.js picks): they stand as a plate on the shot as it stands
    s.plate = [...(s.plate ? [].concat(s.plate) : []), { ...rp, from: s.from, to: Math.min(s.to, s.from + Math.round(3.5 * FPS)) }];
    lack('readplate', `'${rp.text}': read as a plate, not on the thing itself`); });
  // A MOMENT TYPED BY HAND (own.js): what own_<name>.js says of second t, laid over the row's own people; null = the row is drawn as it is written
  const posed = (Q, P) => { if (!P) return Q; const px = Q.face?.px || 0; Object.assign(Q, P); if (typeof P.face === 'string') Q.face = { ...FACE(P.face), px }; return Q; }, HAND = OWN.moments(P.shots, FPS), OK = {}, last = {}, said0 = {}, lib = {}, own0 = {};
  const HEADS = await HEAD.load(Object.keys(F), PAINTED, n => fetch(`/painted/${n}`).then(r => r.ok ? r.json() : null).catch(() => null)), wearHeads = Object.keys(HEADS).length ? HEAD.dresser(HEADS, sc) : null;      // painted faces, where there are any
  for (const m of Object.values(HAND)) { try { const o = await import(`./own_${m.name}.js`); if (typeof o.scene !== 'function') throw new Error('it exports no scene'); OK[m.name] = o.scene; for (const [n, x] of Object.entries(await o.make?.() || {})) { x.root.visible = false; sc.add(x.root); made[`own|${m.name}|${n}`] = x; } const have = []; for (const [n, p] of Object.entries(o.pictures || {})) { const im = await PAINTED(`painted_${p.file}.png`); if (!im) continue; const x = SKIN.picture(im, p); x.root.visible = false; sc.add(x.root); made[`own|${m.name}|pic_${n}`] = x; have.push(n); } if (have.length) OK[m.name] = c => hung(o.scene(c), o.pictures, have); } catch (e) { OK[m.name] = null; lack('own', `${m.name}: ${/Failed to fetch|Importing/i.test(String(e)) ? 'there is no such file' : String(e.message || e).slice(0, 160)}`); } said0[m.name] = (P.said || []).filter(w => w.t1 > m.t0 && w.t0 < m.t0 + m.dur).map(w => ({ who: w.who, w: w.w, t0: +(w.t0 - m.t0).toFixed(3), t1: +(w.t1 - m.t0).toFixed(3) })); }
  const deedOf = (n, who, o) => { const key = JSON.stringify([n, who, o]); return lib[key] ||= DEED(n)({ fig: body2(who), seed: body2(who).seed, target: null, to: null, holds: null, ...o }); };
  // one more body of somebody of the cast, by "name#2": a reflection, a twin
  const body2 = n => { if (F[n]) return F[n]; const f = F[n] = person(NAMES[n.split('#')[0]] || n.split('#')[0]); f.seed = Object.keys(F).length * 1.7 + 0.4; sc.add(f.root); f.root.visible = false; return f; };
  const byHand = (s, i, t) => { const fn = s.own && OK[s.own]; if (!fn) return null; const m = HAND[s.own], l = last[s.own]; if (l && l.i === i && l.t === t) return l.r; const c = row0(s, i, paused(s, t, FPS)), base = {}; s.who.forEach((p, j) => { base[p.person] = plain(s, i, j, c, t).Q; });
    const r = OWN.read(fn({ t: t - m.t0, dur: m.dur, row: m.rows.indexOf(i), rowAt: s.from / FPS - m.t0, rowEnd: s.to / FPS - m.t0, moods: Object.fromEntries(s.who.map(w => [w.person, w.face])), base, camera: { p: [...c.p], look: [...c.look], fov: c.fov }, upright: asp < 1, painted: !!K.painted, spots: K.spots, at: own0.at ||= { ...K.put, ...Object.fromEntries(Object.entries({ ...K.walls, ...K.things }).map(([n, w]) => [n, w.at || [w.x, w.y, w.z]])) }, says: said0[s.own], words: (s.things || []).map(x => x.text).filter(Boolean), deed: deedOf, carry: OWN.carry })); for (const n of Object.keys(r.people)) body2(n); last[s.own] = { i, t, r }; return r; };
  const row0 = (s, i, t, now = t) => { if (s.cam_move) { const f = clamp(t * FPS - s.from, 0, Math.max(s.to - s.from, 1)), se = seen(s, i); let at = null; if (s.cam_move.move === 'follow' && se.people[s.cam_move.who]) { const j = s.who.findIndex(p => p.person === s.cam_move.who), lag = (s.cam_move.lag || 5) / FPS, tCam = clamp(t - lag, s.from / FPS, s.to / FPS), b0 = camera(se.cam, K.views, se.people, se.things, asp, 0, null, PICK[i], K.inside || null); if (j >= 0) { const { Q } = plain(s, i, j, b0, tCam); at = { x: Q.x, z: Q.z }; } } return moveCamera(se, K.views, asp, PICK[i], K.inside || null, f, at); } return wider(stood(s, i, t), pushed(s, now * FPS)); }, lens = (s, i, now) => { const t = paused(s, now, FPS), r = byHand(s, i, t); return r?.camera ? OWN.eye(r, asp, stood(s, i, t), s.camera.on) : row0(s, i, t, now); }, stood = (s, i, t) => { const k = (t - s.from / FPS) / Math.max((s.to - s.from) / FPS, 1e-3), { cam: c, people: M, things: T } = seen(s, i), one = camera(c, K.views, M, T, asp, k, null, PICK[i], K.inside || null); if (c.move !== 'follow' || !M[c.on]) return one; const j = s.who.findIndex(p => p.person === c.on), { Q } = plain(s, i, j, one, t - 0.12); return camera(c, K.views, M, T, asp, k, { x: Q.x, z: Q.z }, PICK[i], K.inside || null); };
  // where the face looks that this shot is about: the speaker's, else that of the one the camera is on, else towards the camera; the light of the whole shot goes by it
  const faced = (s, i) => { if (s.want !== undefined) return s.want; const c = lens(s, i, s.from / FPS), say = talks(s), j = [s.who.findIndex(p => say.includes(p.person) && (s.camera.on === 'all' || p.person === s.camera.on)), s.who.findIndex(p => p.person === s.camera.on)].find(x => x >= 0), p = s.who[j], you = Math.atan2(c.p[0] - c.look[0], c.p[2] - c.look[2]); if (!p || (p.to_spot && p.to_spot !== p.spot)) return s.want = you;
    const tr = turned(placed(s, p), p.faces === 'you' ? 'you' : null, lookOf(s, i, p), c, s.camera.size, say.includes(p.person)); return s.want = tr.body + tr.head; };

  // where a hand-made moment has a thing: of its own (make), of the room (what can move there), or of the library ("cup#2" = one more cup)
  const home = [], away = [], laid = (s, n, v) => { const mine = made[`own|${s.own}|${n}`], room = !mine && K.things?.[n.split('#')[0]]; if (room) { if (v.open !== undefined) room.open?.(v.open); if (!room.root) return; home.push([room.root, room.root.position.clone(), room.root.rotation.clone()]); } const o = mine || room || thing(n.split('#')[0], v.text || '', n.includes('#') ? n : '', thingOpts(v)); if (!o) return;
    if (v.show === false) { o.root.visible = false; return; } o.root.visible = true; if (!room && v.open !== undefined) o.open?.(v.open); if (v.set !== undefined) o.set?.(v.set); if (v.t !== undefined) o.update?.(v.t); if (v.hand) { const f = F[v.hand[0]]; if (f?.J) hang(o, f.J, f.eye, f.P.yaw ?? 0, v.hand[1] || 'R', heldSw(f, n.split('#')[0], v.hand[1] || 'R'), null, n.split('#')[0]); } if (v.at) o.root.position.set(...v.at); if (v.turn) o.root.rotation.set(...v.turn, 'YXZ'); };
  for (const m of Object.values(HAND)) if (OK[m.name]) { const why = OWN.trial(m, m.rows.map(i => P.shots[i]), FPS, t => { const i = m.rows.find(i => t * FPS < P.shots[i].to - 0.5); byHand(P.shots[i], i, t); }); if (why) { OK[m.name] = null; lack('own', `${m.name}: ${why}`); } }
  // LEADS at a shot's beginning (constant within the shot, the same picture for the same row twice): how much the room steps back, and which materials keep their colour: the people of the shot, the thing the camera is on, a thing held or named in this row's things (insert cards are flat 2D and never touched). Everything else, passers-by included, steps back with the room.
  let leadShot = -1;
  const applyLeads = (s, by) => { const names = new Set(s.who.map(p => p.person)), things = new Set([...(s.things || []).map(x => x.what), ...Object.keys(K.things || {}), ...Object.keys(K.walls || {})]);
    U.uLead.value = leadWide(s.camera, names, things) || (K.kind === 'outside' && K.state === 'night') ? 0 : 1;   // a night street keeps its full light: there the brighter picture stopped the thumb
    sc.traverse(o => { for (const m of [].concat(o.material || [])) { if (!m.uniforms?.uKeep) continue; const oo = m.userData.o || {}; m.uniforms.uKeep.value = oo.keep !== undefined ? (oo.keep ? 1 : 0) : (oo.fig ? 1 : 0); } });
    const keepRoot = r => { if (r) r.traverse(o => { for (const m of [].concat(o.material || [])) if (m.uniforms?.uKeep) m.uniforms.uKeep.value = 1; }); };
    const keepThing = n => { const room = K.things?.[n]; if (room?.root) keepRoot(room.root); for (const [k, v] of Object.entries(made)) if (v?.root && (k.split('|')[0] === n || k.endsWith('|' + n))) keepRoot(v.root); };
    for (const p of s.who) { keepRoot(F[p.person]?.root); if (p.holds) keepThing(p.holds); }
    for (const x of s.things || []) keepThing(x.what);
    if (s.camera?.on && s.camera.on !== 'all' && !names.has(s.camera.on)) keepThing(s.camera.on);
    if (by) { for (const n of Object.keys(by.people || {})) keepRoot(F[n]?.root); for (const n of Object.keys(by.things || {})) keepThing(n.split('#')[0]); } };
  let cur = -1; const DT = 0.01, simT = {};
  // THE DIVE (shot.js diveCamera): the 9 frames either side of such a cut. A side is planned once, on its frame at the cut; the other side's picture is a still draw.mjs made (none = its way is not clear: a plain cut)
  const CUTS = diveCuts(P), STILL = {}, PLANS = {}; if (!q.bare) for (const c of CUTS) for (const side of ['from', 'to']) STILL[c.at + side] = await fetch(`/still/s${c.at}_${side}.jpg`).then(r => r.ok ? r.blob().then(createImageBitmap) : null);
  const planOf = (c, side) => { const key = c.at + side; if (!(key in PLANS)) { const i = side === 'from' ? c.out : c.in, s = P.shots[i], own = frame(side === 'from' ? s.to - 1 : s.from, null, null, true).c;
      const lead = talks(s).find(n => s.who.some(p => p.person === n)) || s.who[0]?.person, on = s.camera.on === 'all' ? lead : s.camera.on, what = side === 'from' ? c.into : on;      // into the thing named; out of the new row's own subject
      PLANS[key] = own ? DIVE.flight(sc, own, DIVE.targets(what, s, F, made, K, own.p), asp) : { why: 'no camera' };
      if (PLANS[key].why) lack('dive', `row ${s.row} ${side === 'from' ? 'into' : 'out of'} ${what}: ${PLANS[key].why}, a plain cut`); } return PLANS[key]; };
  const diving = (i, n, t = null) => { const here = (t ?? n / FPS) * FPS, c = CUTS.find(c => { const off = here - c.at; return c.out === i && off >= -DIVE_FRAMES && off < 0 || c.in === i && off >= 0 && off < DIVE_FRAMES; }); if (!c) return null;
    const off = here - c.at, side = off < 0 ? 'from' : 'to', other = off < 0 ? 'to' : 'from';
    if (!q.bare && !STILL[c.at + side]) { lack('dive', `row ${P.shots[i].row}: no way for the camera on this side of the cut, a plain cut`); return null; }      // its own still was not kept: no planning here (planning draws another picture and leaves its mark on the living stage)
    const plan = planOf(c, side); if (q.bare) note({ dive: { [Math.round((PREF + (t ?? n / FPS)) * OUT) - OUT0]: !plan.why } });
    if (!q.bare && !STILL[c.at + other]) { lack('dive', `row ${P.shots[i].row}: no way on the other side of the cut, a plain cut`); return null; }
    return plan.why ? null : { off, plan, other: q.bare ? null : STILL[c.at + other] }; };
  // a blow of one person at another: its star stands on the fist; a fist that ends further than 0.45 m from the struck body shows none
  const landed = (plan, i, n) => plan.flatMap(e => { if (!e.on || !F[e.by] || !F[e.on]) return [e]; const body = F[e.on].at('chest'), fist = ['handL', 'handR'].map(k => F[e.by].at(k)).sort((a, b) => a.distanceTo(body) - b.distanceTo(body))[0], far = fist.distanceTo(body);
    if (n === Math.round(e.t0 * FPS) + 1) note({ [i]: { hit: { fist: +far.toFixed(3), nose: +F[e.by].at('mouth').distanceTo(F[e.on].at('mouth')).toFixed(3) } } }); return far > 0.45 ? [] : [{ ...e, at: fist.toArray() }]; });
  // the picture of second t; hold = the camera of another second (does anybody live while it stands?); plain = the row's own camera, no dive
  const frame = (n, t = null, hold = null, plain = false) => { const i = Math.max(0, P.shots.findIndex(s => n >= s.from && n < s.to)), s = P.shots[i]; t ??= stands(s, n) / FPS; const a = s.from / FPS, d = (s.to - s.from) / FPS;
    const dive = hold || plain || s.kind === 'insert' || PIX[i] ? null : diving(i, n, t);      // before anything is laid for this frame: planning draws another one
    globalThis.__whipPx = 0; globalThis.__dive = null;
    if (s.kind === 'insert' && s.insert) { s.px = IN.draw(g2, W, H, s.insert, t - a, d, s.row); ftex.needsUpdate = true; R.render(fsc, fcam); return { s, i }; }
    if (PIX[i]) { PAINT.draw(g2, W, H, s.painted, PIX[i], t - a, d, s.row); ftex.needsUpdate = true; R.render(fsc, fcam); corner(s, t - a); return { s, i }; }
    const c0 = hold || lens(s, i, t); let c = c0;      // a whip (shot.js): the last 4 paper frames before and the first 4 after are one turn, taken in broken frames at the out rate; words and sound keep their clock
    if (!hold && stands(s, n) === n) { const nxt = P.shots[i + 1], here = t * FPS, step = FPS / OUT;
      const whip = x => x?.camera?.join && x.camera.join !== 'dive';
      if (whip(s) && here - s.from > -4 && here - s.from < 4) c = whipCamera(c, i > 0 ? lens(P.shots[i - 1], i - 1, (P.shots[i - 1].to - 1) / FPS) : null, here - s.from, s.camera.join, asp, W, step);
      else if (here >= s.to - 4 && here < s.to && whip(nxt)) c = whipCamera(c, lens(nxt, i + 1, nxt.from / FPS), here - s.to, nxt.camera.join, asp, W, step);
      else if (here >= s.to - 4 && here < s.to && s.whip_out) c = whipCamera(c, null, here - s.to, s.whip_out, asp, W, step); }
    if (c.smear) globalThis.__whipPx = c.smear;
    while (home.length) { const [o, p, q] = home.pop(); o.position.copy(p); o.rotation.copy(q); } K.reset(); const by = byHand(s, i, t); globalThis.__flash = by?.flash || 0; const light = K.light(s.light === 'rain' ? 'day' : s.light); if (leadsOn && i !== leadShot) { leadShot = i; applyLeads(s, by); } for (const o of Object.values(made)) if (o) o.root.visible = false;
    while (away.length) away.pop().visible = true; for (const n of by?.hide || []) { const o = (K[n] || K.things?.[n])?.root; if (o) { o.visible = false; away.push(o); } }      // a moment may leave out a part of the place that stands before its camera
    for (const x of s.things || []) { if (by && x.text) continue; if (K.things?.[x.what]) { if (/open/.test(x.state)) K.things[x.what].open?.(1); if (x.at && K.spots?.[x.at] && K.things[x.what].root) { const rt = K.things[x.what].root, sp = spot(x.at); home.push([rt, rt.position.clone(), rt.rotation.clone()]); placeRoomThing(s, rt, sp); } continue; } const o = thing(x.what, x.text || '', '', thingOpts(x)), l = lies(s, x.what); if (o) { o.root.visible = true; o.root.position.set(...l.p); o.root.rotation.set(0, l.yaw || 0, 0); } }
    K.see(side(c0, K.views), !SIZES[s.camera.size]); K.update((s.still_world && s.still_at !== undefined ? s.still_at / FPS : t) + P.t0);
    for (const [k2, o2] of Object.entries(made)) if (o2?.update && !k2.startsWith('own|') && o2.root.visible) o2.update(paused(s, t, FPS, 'a thing') + P.t0);      // things that live by the paper's second (fire, smoke): inside a held stretch t already stands, and a protected hold stops their clock too
    sc.background = new THREE.Color(light.back); const lead = by?.people[s.camera.on]?.yaw; aim(L, by?.key ? by.key : Number.isFinite(lead) ? keyTo(light.key, lead) : s.who.length ? keyTo(light.key, faced(s, i)) : light.key, c, asp); U.uPx.value = INKED[s.camera.size] || 3.8; U.uPxRoom.value = U.uPx.value * 0.55;
    for (const p of s.who) { const v = VAR[p.person + '|' + normWears(p.wears).join(',')]; if (v && v !== F[p.person]) { F[p.person].root.visible = false; F[p.person] = v; } }      // the clothes of this row: he keeps them for the whole row, and the same person in a row without the word is the plain figure again
    if (cur !== i) { cur = i; for (const n in F) { F[n].reset(); simT[n] = a - 0.4; } } for (const n in F) F[n].root.visible = false; const a0 = by ? HAND[s.own].t0 : a;      // a moment runs on over its cuts, and so does the hair
    const cs = s.protect ? lens(s, i, a) : c;      // a shot with a hold swings them by one camera, so a held one is the same whatever was drawn before
    s.who.forEach((p, j) => { const f = F[p.person]; let u = paused(s, t, FPS, p.person); if (s.still_world && s.still_free?.includes(p.person) && s.still_at !== undefined) u = s.still_at / FPS; f.eye = V(...c.p); if (s.protect) f.eye = V(...cs.p); if (simT[p.person] > u + 1e-6) { f.reset(); simT[p.person] = a - 0.4; } while (simT[p.person] < u - 1e-6) { simT[p.person] += DT; f.sim(body(s, i, j, cs, Math.max(simT[p.person], a0)), DT); } if (s.protect) f.eye = V(...c.p); const hidePov = s.camera?.from === 'eyes_of' && s.camera?.whose === p.person; f.root.visible = !hidePov; const Q = body(s, i, j, c, u, t); f.apply(Q); if (p.holds && !by?.people[p.person]?.empty) { const o = thing(p.holds, (s.things || []).find(x => x.what === p.holds)?.text || s.shown || ''); if (o) hang(o, f.J, f.eye, Q.yaw ?? 0, 'R', heldSw(f, p.holds), p.action || null, p.holds); } });
    if (by) { for (const n in by.people) if (!s.who.some(p => p.person === n)) { const f = F[n], at = u => { const q = posed({ x: 0, z: 0, yaw: 0, face: { ...FACE('calm') } }, byHand(s, i, u).people[n]); q.blink = OWN.lids(byHand(s, i, u).people[n], ACT.blinkAt(u + P.t0, f.seed)); return lively(q, s, i, n, u, 'idle', byHand(s, i, u).camera || c); }; f.eye = V(...c.p); if (simT[n] > t + 1e-6) { f.reset(); simT[n] = a - 0.4; } while (simT[n] < t - 1e-6) { simT[n] += DT; f.sim(at(Math.max(simT[n], a0)), DT); } f.root.visible = true; f.apply(at(t)); } for (const [n, v] of Object.entries(by.things)) laid(s, n, v || { show: false }); }
    const v = dive ? diveCamera(c, dive.plan.t, dive.plan.swing, diveShare(dive.off), asp) || c : c;      // only the camera dives: light, faces and passers-by stay the row's own
    if (dive?.other && dive.off >= -2 && dive.off < 2) globalThis.__dive = dive.other;
    EX.frame(s, i, t, c, F, f => lens(s, i, (s.from + f * (s.to - s.from)) / FPS), asp, !!by && !by.life); cam.position.set(...v.p); cam.fov = v.fov; cam.updateProjectionMatrix(); cam.lookAt(...v.look); wearHeads?.(F, cam.position, n => by?.people?.[n]?.card || ''); if (fxPool) FX.update(fxPool, landed(fxPlans[i], i, n), t, c, asp, Object.values(marks(s)), { sky: light.back, far: veilFar });   /* no clouds asked here: a scene gets none in front of its roofs */ (pass ? lit(R, sc, cam, { state: K.state, on: true }) : R.render(sc, cam));
    s.platePx = null; s.plateText = '';
    const allPls = (s.plate && !s.corner ? [].concat(s.plate) : []).map(pl => ({ pl, from: pl.from ?? s.from, to: pl.to ?? Math.min(s.to, (pl.from ?? s.from) + Math.round(3.5 * FPS)) })).filter(x => n >= x.from && n < x.to);      // a row with a corner shows no plate
    const cd = allPls.find(x => IN.isCountdown(x.pl)), pls = cd ? [cd] : allPls;      // a shot with a countdown shows no other plate
    if (pls.length) {      // plates over the finished picture: the side is chosen once for this shot, from the faces at its first camera (the same in every browser that draws a part of it)
      const cStart = lens(s, i, s.from / FPS), heads = Object.values(marks(s)).map(m => headBox(cStart, m, asp)).filter(Boolean);
      s._plateSide ||= {}; pg.clearRect(0, 0, W, H);
      for (const { pl, from, to } of pls) { const key = `${pl.what}|${pl.text}|${from}`; if (!(key in s._plateSide)) s._plateSide[key] = IN.plateBox(W, H, pl, heads, null).side;
        const shotT = t - s.from / FPS, got = IN.isCountdown(pl)      // a countdown runs with the shot's seconds, from its own text; its pop-in waits for its window (plateT0)
          ? IN.drawPlate(pg, W, H, { ...pl, plateT0: (from - s.from) / FPS }, shotT, Math.max((to - from) / FPS, 0.1), heads, s._plateSide[key])
          : IN.drawPlate(pg, W, H, pl, t - from / FPS, Math.max((to - from) / FPS, 0.1), heads, s._plateSide[key]);
        if (!s.platePx) { s.platePx = got.px; s.plateText = got.text ?? pl.text ?? ''; } }
      ptex.needsUpdate = true; const ac = R.autoClear; R.autoClear = false; R.render(psc, pcam); R.autoClear = ac; }
    corner(s, t - a); return { s, i, c: dive ? undefined : c }; };      // no c for a dive's frame: the checks of a row's picture do not judge it
  // a clock or a few words small in the upper corner of the moving picture (a row's "corner"): the picture goes on, no card throws the viewer out of it
  const corner = (s, u) => { const x = IN.cornerText(s.corner, u); if (!x) return; IN.corner(g2, W, H, x); ftex.needsUpdate = true; over.map = ftex; const was = R.autoClear; R.autoClear = false; R.render(osc, fcam); R.autoClear = was; };
  const tiny = document.createElement('canvas'); tiny.width = asp < 1 ? 270 : 480; tiny.height = asp < 1 ? 480 : 270; const g3 = tiny.getContext('2d', { willReadFrequently: true }), small = () => { g3.drawImage(R.domElement, 0, 0, tiny.width, tiny.height); return g3.getImageData(0, 0, tiny.width, tiny.height).data; };
  // what the checks need to know of a shot, taken at its middle: does anybody live while the camera stands, is the face inside the picture, how large are the words
  const live = (s, k) => !(s.protect || []).some(([a, b]) => k + 6 >= a && k < b), freeAt = n => { const s = P.shots.find(x => n >= x.from && n < x.to); return !s || live(s, n) ? n : [s.from, ...s.protect.map(h => h[1])].find(k => k + 6 < s.to && live(s, k)) ?? n; };      // nor is it asked inside a hold, where everybody may rightly stand
  const tell = at => { const n = freeAt(at), { s, i, c } = frame(n, null, null, true), o = {}; if (c) { const on = F[s.camera.on]?.root.visible ? [s.camera.on] : Object.keys(F).filter(k => F[k].root.visible), near = crowdNear(c, on.filter(k => F[k].J).map(k => ({ x: F[k].J.headPos.x, z: F[k].J.headPos.z, y: F[k].P?.y || 0, k: F[k].k || 1 })), asp); if (near) o.crowd_near = near; } if (!c && PIX[i]) o.painted = true; else if (!c) o.texts = { text: s.insert.text || '', px: s.px }; else if (s.who.length) { const A = small(); frame(n, Math.min(n + 6, s.to - 1) / FPS, c); const Z = small(); let m = 0; for (let k = 0; k < A.length; k += 4) if (Math.abs(A[k] - Z[k]) + Math.abs(A[k + 1] - Z[k + 1]) + Math.abs(A[k + 2] - Z[k + 2]) > 24) m++; if (live(s, n)) o.life = +(m / (A.length / 4)).toFixed(4);
      o.inside = {}; s.who.forEach(p => { if (s.camera?.from === 'eyes_of' && s.camera?.whose === p.person) return; const J = F[p.person].J; if (!J) return; const pts = [[-0.12, 0.05, 0.1], [0.12, 0.05, 0.1], [-0.12, 0.33, 0.1], [0.12, 0.33, 0.1]].map(v => V(...v).applyQuaternion(J.qH).add(J.headPos)); if (works(p)) pts.push(J.armR.wr.clone()); o.inside[p.person] = pts.filter(v => { v.project(cam); return Math.abs(v.x) < 1 && Math.abs(v.y) < 1; }).length / pts.length; }); } if (c && s.platePx) o.texts = { text: s.plateText || '', px: s.platePx }; note({ [i]: o }); };
  const A = +q.from || 0, Z = q.to ? +q.to : OUTN, list = q.at ? q.at.split(',').map(Number) : Array.from({ length: Z - A }, (_, k) => A + k), mids = new Set(P.shots.map(s => Math.floor((s.from + s.to) / 2))); let most = [0, 0];
  const shut = {}, hides = ({ s, i, c }, t) => { if (!c) return; const hands = s.who.flatMap(p => { const J = F[p.person].J; return J ? ['L', 'R'].map(k => J['arm' + k].wr.clone().addScaledVector(J['arm' + k].hd, 0.08).toArray()) : []; }); for (const p of s.who) if (says(p.person, t) && covers(c, F[p.person].at('mouth').toArray(), hands)) shut[i] = (shut[i] || 0) + 1; };      // pictures of a shot in which a hand lies before a speaking mouth
  const K1 = once(P.shots); for (const k of list) { const { n, t } = outFrame(k, FPS, OUT, Math.round(PREF * FPS), OUT0, P.frames, P.shots), pic = K1.get(n); if (pic) { await grab(`f${String(k).padStart(5, '0')}.jpg`, 0.95, pic); if (mids.has(n)) { tell(n); cur = -1; } continue; } hides(frame(n, t), t); most = [Math.max(most[0], R.info.render.calls), Math.max(most[1], R.info.render.triangles)]; K1.set(n, await grab(`f${String(k).padStart(5, '0')}.jpg`, 0.95)); if (mids.has(n)) { tell(n); cur = -1; } }
  for (const [i, n] of Object.entries(shut)) note({ [i]: { hand_on_mouth: n } });
  for (const [i, t] of Object.entries(EX.tall || {})) if (t.moved || t.out) { note({ [i]: { crowd_moved: t.moved, crowd_out: t.out } }); lack(`crowd_tall shot ${i}`, `moved ${t.moved}, left out ${t.out}`); }      // CROWD LAW (people_crowd.js sieve): how many crowd figures this shot moved back, and how many it left out
  if (Object.keys(lacks).length) note({ lacks }); log(`${P.place}: most draw calls ${most[0]}, triangles ${most[1]}; lacks: ${Object.keys(lacks).join(', ') || 'nothing'}`);
}
