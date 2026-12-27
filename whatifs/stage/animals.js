// ANIMALS: a dog (middle size; breed: 'terrier' for the other one), a cat, a pigeon, drawn grown-up: small dark eyes, true legs, no big round eyes.
// Built like people_crowd.js: rigid parts on bones, all animals of a scene in ONE mesh, ONE ink hull, ONE shadow pass. Feet are put down and stay down;
// tails and ears follow the body 2 to 3 pictures later (they take the body's turn of 0.1 s before). Things: a leash, a ball, a bowl.
// animals(list, o) -> {root, at(t), items}; an item: {kind: 'dog'|'cat'|'pigeon', breed, x, z, y, yaw, deed, from, to, target, barks:[t], at, until, ...}
import * as THREE from 'three';
import { tone } from './ink.js'; import { dark } from './stock.js';
import { Rig, Skin, rod, ell, lathe, disc, M4, limb, fromQ, ik, hide, ease, clamp, hash, blinkAt, pathAt, pathLen } from './people_crowd.js';
const PI = Math.PI, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), qa = (ax, a) => Q().setFromAxisAngle(ax, a), AX = V(1, 0, 0), AY = V(0, 1, 0), AZ = V(0, 0, 1);
const fwdOf = yaw => V(Math.sin(yaw), 0, Math.cos(yaw)), sideOf = yaw => V(Math.cos(yaw), 0, -Math.sin(yaw));
const D = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b));

// ---- the four-legged ones ---------------------------------------------------------------------------------------------------------------
// bones: 0 hind, 1 chest, 2 neck, 3 head, 4 jaw, 5 eyes, 6 ear L, 7 ear R, 8 tail 1, 9 tail 2, front L 10-11, front R 12-13, hind L 14-16, hind R 17-19
export const QB = { hind: 0, chest: 1, neck: 2, head: 3, jaw: 4, eyes: 5, earL: 6, earR: 7, t1: 8, t2: 9, fLu: 10, fLl: 11, fRu: 12, fRl: 13, hLt: 14, hLs: 15, hLm: 16, hRt: 17, hRs: 18, hRm: 19, ball: 20 };
export const KINDS = {
  dog: { len: 0.46, hipH: 0.5, chH: 0.52, w: 0.075, fu: 0.21, fl: 0.27, ht: 0.21, hs: 0.2, hm: 0.12, girth: 0.105, neck: 0.17, neckA: 0.75, skull: [0.062, 0.062, 0.075], muz: 0.10, muzR: 0.034, tail: 0.17, tailR: 0.022, ear: 'flop', col: '#94643f', sh: '#6a4429', belly: '#c9a47c', nose: '#1d1416', paw: 0.032, walk: { T: 0.78, duty: 0.64, v: 0.85, ph: [0.0, 0.5, 0.25, 0.75] }, trot: { T: 0.4, duty: 0.42, v: 2.4, ph: [0, 0.5, 0.5, 0] }, run: { T: 0.36, duty: 0.3, v: 4.2, ph: [0.55, 0.65, 0.0, 0.1] } },
  terrier: { len: 0.32, hipH: 0.33, chH: 0.35, w: 0.06, fu: 0.14, fl: 0.18, ht: 0.14, hs: 0.13, hm: 0.08, girth: 0.08, neck: 0.11, neckA: 0.95, skull: [0.048, 0.05, 0.058], muz: 0.07, muzR: 0.027, tail: 0.11, tailR: 0.017, ear: 'up', col: '#e3dccd', sh: '#b5ac9c', belly: '#ece6da', patch: '#8a5a38', nose: '#1d1416', paw: 0.024, walk: { T: 0.6, duty: 0.64, v: 0.75, ph: [0.0, 0.5, 0.25, 0.75] }, trot: { T: 0.32, duty: 0.42, v: 2.0, ph: [0, 0.5, 0.5, 0] }, run: { T: 0.3, duty: 0.3, v: 3.4, ph: [0.55, 0.65, 0.0, 0.1] } },
  cat: { len: 0.27, hipH: 0.24, chH: 0.23, w: 0.045, fu: 0.11, fl: 0.13, ht: 0.11, hs: 0.12, hm: 0.075, girth: 0.062, neck: 0.07, neckA: 1.05, skull: [0.042, 0.04, 0.046], muz: 0.03, muzR: 0.022, tail: 0.15, tailR: 0.011, ear: 'cat', col: '#7d7672', sh: '#58524f', belly: '#c9c2b8', nose: '#a8686a', paw: 0.018, stripes: '#4e4845', walk: { T: 0.7, duty: 0.66, v: 0.5, ph: [0.0, 0.5, 0.25, 0.75] }, trot: { T: 0.36, duty: 0.42, v: 1.5, ph: [0, 0.5, 0.5, 0] }, run: { T: 0.3, duty: 0.3, v: 3.0, ph: [0.55, 0.65, 0.0, 0.1] } },
};
function buildQuad(kind, breed) {
  const S = KINDS[kind === 'dog' && breed === 'terrier' ? 'terrier' : kind], R = new Rig(21), c = S.col, s = S.sh, g = S.girth, ink = '#170f1c';
  // body: chest half and hind half along +z, so the back can bend
  R.add(lathe([[0, -0.03], [g * 0.82, 0.0], [g * 0.92, 0.12], [g * 0.95, 0.26], [g * 0.7, 0.32], [0, 0.34]].map(([r, y]) => [r, y * S.len / 0.46 * 1.0]), 8).applyMatrix4(M4(0, 0, 0, PI / 2)).scale(1, 1.18, 1), QB.hind, c, s);
  R.add(lathe([[0, -0.30], [g * 0.75, -0.27], [g * 1.05, -0.14], [g * 1.1, -0.02], [g * 0.85, 0.07], [0, 0.09]].map(([r, y]) => [r, y * S.len / 0.46]), 8).applyMatrix4(M4(0, 0, 0, PI / 2)).scale(1, 1.25, 1), QB.chest, c, s);
  R.add(ell(g * 0.7, g * 0.5, S.len * 0.3, 6, 3, PI * 0.55, PI * 0.45), QB.chest, S.belly, dark(S.belly, 0.8), { m: M4(0, -g * 0.55, -S.len * 0.12) });
  if (S.stripes) for (let i = 0; i < 4; i++) R.add(new THREE.BoxGeometry(g * 1.1, 0.008, 0.016), i < 2 ? QB.chest : QB.hind, S.stripes, S.stripes, { m: M4(0, g * 1.12 - 0.004, i < 2 ? -0.06 - i * 0.07 : 0.05 + (i - 2) * 0.07), hull: false });
  // neck, head (skull, muzzle, jaw, nose, small eyes, ears)
  R.add(rod(g * 0.62, g * 0.5, S.neck, 7, 0.5, 0.3), QB.neck, c, s, { m: M4(0, 0, 0, PI) });
  const [sx, sy, sz] = S.skull; R.add(ell(sx, sy, sz, 8, 6), QB.head, S.patch || c, S.patch ? dark(S.patch) : s);
  R.add(rod(S.muzR, S.muzR * 0.8, S.muz, 7, 0.3, 0.6), QB.head, S.patch && kind === 'dog' ? S.belly : c, s, { m: M4(0, -sy * 0.25, sz * 0.5, -PI / 2) });
  R.add(ell(S.muzR * 0.55, S.muzR * 0.45, S.muzR * 0.45, 5, 4), QB.head, S.nose, S.nose, { m: M4(0, -sy * 0.18, sz * 0.5 + S.muz + S.muzR * 0.35) });
  R.add(rod(S.muzR * 0.75, S.muzR * 0.6, S.muz * 0.9, 6, 0.3, 0.5), QB.jaw, S.belly, dark(S.belly, 0.8), { m: M4(0, 0, 0, -PI / 2) });
  if (kind === 'dog') R.add(disc(S.muzR * 0.6, S.muz * 0.4, 6), QB.jaw, '#c26a6c', '#9a4a50', { m: M4(0, S.muzR * 0.5, S.muz * 0.45, -PI / 2), hull: false });
  for (const sg of [-1, 1]) R.add(disc(sx * 0.17, sx * 0.13, 6), QB.eyes, ink, ink, { m: M4(sg * sx * 0.55, sy * 0.25, sz * 0.78, -0.2, sg * 0.6, 0), hull: false });
  for (const [b, sg] of [[QB.earL, 1], [QB.earR, -1]]) { const e = S.ear === 'flop' ? new THREE.ConeGeometry(0.03, 0.09, 4) : new THREE.ConeGeometry(S.ear === 'cat' ? 0.022 : 0.024, S.ear === 'cat' ? 0.045 : 0.05, 4); e.scale(1, 1, 0.35); if (S.ear === 'flop') e.rotateX(PI); R.add(e, b, S.patch || c, dark(S.patch || c, 0.8), { m: M4(0, S.ear === 'flop' ? -0.045 : 0.02, 0) }); }
  R.add(rod(S.tailR, S.tailR * 0.8, S.tail, 6, 0.4, 0.4), QB.t1, c, s); R.add(rod(S.tailR * 0.8, S.tailR * 0.45, S.tail, 6, 0.4, 0.8), QB.t2, c, s);
  // legs with small paws at their ends
  for (const [u, l] of [[QB.fLu, QB.fLl], [QB.fRu, QB.fRl]]) { R.add(rod(g * 0.42, g * 0.3, S.fu, 6), u, c, s); R.add(rod(g * 0.28, g * 0.24, S.fl, 6, 0.3, 0.3), l, c, s); R.add(ell(S.paw, S.paw * 0.6, S.paw * 1.3, 6, 3), l, S.patch ? S.col : c, s, { m: M4(0, -S.fl + S.paw * 0.2, S.paw * 0.5), floor: -S.fl - S.paw * 0.38 }); }
  for (const [t, sh, m] of [[QB.hLt, QB.hLs, QB.hLm], [QB.hRt, QB.hRs, QB.hRm]]) { R.add(rod(g * 0.55, g * 0.36, S.ht, 6), t, c, s); R.add(rod(g * 0.33, g * 0.24, S.hs, 6), sh, c, s); R.add(rod(g * 0.23, g * 0.22, S.hm, 6, 0.3, 0.3), m, c, s); R.add(ell(S.paw, S.paw * 0.6, S.paw * 1.3, 6, 3), m, c, s, { m: M4(0, -S.hm + S.paw * 0.2, S.paw * 0.5), floor: -S.hm - S.paw * 0.38 }); }
  R.add(ell(0.033, 0.033, 0.033, 8, 6), QB.ball, '#c8d24a', '#97a035');
  R.shadow(g * 1.9, g * 2.1, S.len * 0.5, QB.hind, 0, 0, S.len * 0.2).shadow(g * 2, g * 2.3, S.len * 0.5, QB.chest, 0, 0, -S.len * 0.15).shadow(sx * 2, sy * 2, sz * 2 + S.muz, QB.head, 0, 0, S.muz * 0.4).shadow(S.tailR * 2, S.tail, S.tailR * 2, QB.t1, 0, -S.tail / 2, 0);
  for (const b of [QB.fLl, QB.fRl]) R.shadow(g * 0.5, S.fl, g * 0.5, b, 0, -S.fl / 2, 0); for (const b of [QB.hLs, QB.hRs]) R.shadow(g * 0.5, S.hs, g * 0.5, b, 0, -S.hs / 2, 0);
  R.spec = S; R.kind = kind; return R;
}
// P: {x, y, z, yaw, hip, chest (heights of hip and shoulder line), flex, roll, hy, hp, jaw, feet: [FL, FR, HL, HR] {x,y,z}, tail: [yaw, pitch], ears, blink, ball: [x,y,z] | 'mouth' | null}
function poseQuad(out, R, P, lag) {
  const S = R.spec, m = i => out.subarray(i * 16, i * 16 + 16), y0 = P.y || 0, f = fwdOf(P.yaw), qy = qa(AY, P.yaw);
  const hip = V(P.x, y0 + P.hip, P.z), pitch = Math.atan2(P.chest - P.hip, S.len), qb = qy.clone().multiply(qa(AX, -pitch)).multiply(qa(AZ, P.roll || 0)), sh = hip.clone().add(V(0, 0, S.len).applyQuaternion(qb));
  fromQ(m(QB.hind), hip, qb.clone().multiply(qa(AX, (P.flex || 0) * 0.5))); fromQ(m(QB.chest), sh, qb.clone().multiply(qa(AX, -(P.flex || 0) * 0.5)));
  const qn = qb.clone().multiply(qa(AY, (P.hy || 0) * 0.4)).multiply(qa(AX, S.neckA - (P.neckUp || 0))), nb = sh.clone().add(V(0, S.girth * 0.55, S.girth * 0.35).applyQuaternion(qb)), ne = nb.clone().add(V(0, S.neck, 0).applyQuaternion(qn));
  limb(m(QB.neck), ne, nb, V(0, 0, 1).applyQuaternion(qn)); // its parts are built pointing down from the top; the matrix flips them up
  fromQ(m(QB.neck), nb, qn);      // the neck is built pointing up from its base
  const qh = qy.clone().multiply(qa(AY, P.hy || 0)).multiply(qa(AX, (P.hp || 0))).multiply(qa(AZ, P.hr || 0)), hc = ne.clone().add(V(0, S.skull[1] * 0.4, S.skull[2] * 0.3).applyQuaternion(qh)); fromQ(m(QB.head), hc, qh);
  const jaw = hc.clone().add(V(0, -S.skull[1] * 0.55, S.skull[2] * 0.45).applyQuaternion(qh)); fromQ(m(QB.jaw), jaw, qh.clone().multiply(qa(AX, (P.jaw || 0) * 0.55)));
  { const ec = hc.clone().add(V(0, S.skull[1] * 0.25, 0).applyQuaternion(qh)), b = 1 - 0.9 * clamp(P.blink || 0), mm = new THREE.Matrix4().compose(ec, qh, V(1, b, 1)).multiply(new THREE.Matrix4().makeTranslation(0, -S.skull[1] * 0.25, 0)); m(QB.eyes).set(mm.elements); }
  // ears and tail: put on the body as it stood 0.1 s before (lag), so they follow
  const lq = lag || { qh, qb }, ear = sg => { const p = hc.clone().add(V(sg * S.skull[0] * (S.ear === 'flop' ? 0.92 : 0.6), S.skull[1] * (S.ear === 'flop' ? 0.5 : 0.75), -S.skull[2] * 0.2).applyQuaternion(qh)), q = lq.qh.clone().multiply(qa(AZ, sg * (S.ear === 'flop' ? 0.25 : -0.2) - sg * (P.ears || 0))).multiply(qa(AX, S.ear === 'flop' ? 0.2 : -0.1)); return fromQ(m(sg > 0 ? QB.earL : QB.earR), p, q); };
  ear(1); ear(-1);
  const tb = hip.clone().add(V(0, S.girth * 0.75, -S.len * 0.06).applyQuaternion(qb)), [ty, tp] = P.tail || [0, 0.6], tq1 = lq.qb.clone().multiply(qa(AY, ty)).multiply(qa(AX, PI + 0.0 - tp)), tq2 = tq1.clone().multiply(qa(AY, (P.tail2 ?? ty) * 0.6)).multiply(qa(AX, P.tailCurl || 0.25));
  fromQ(m(QB.t1), tb, tq1); const t1e = tb.clone().add(V(0, -S.tail, 0).applyQuaternion(tq1)); fromQ(m(QB.t2), t1e, tq2);
  // legs: the paws stay where they are put
  const J = { hip, sh, head: hc, jaw, qh, qb };
  const feet = P.feet; [[0, 1, QB.fLu, QB.fLl], [1, -1, QB.fRu, QB.fRl]].forEach(([i, sg, u, l]) => { const a = sh.clone().add(V(sg * S.w, -S.girth * 0.25, S.girth * 0.1).applyQuaternion(qb)), ft = feet[i], T = V(ft.x, ft.y + S.fl * 0 + S.paw * 0.38, ft.z), r = ik(a, T, S.fu, S.fl, f.clone().multiplyScalar(-1).add(V(0, -0.2, 0))); limb(m(u), a, r.mid, f); limb(m(l), r.mid, r.end, f); J['short' + i] = r.short; });
  [[2, 1, QB.hLt, QB.hLs, QB.hLm], [3, -1, QB.hRt, QB.hRs, QB.hRm]].forEach(([i, sg, t, s2, mt]) => { const a = hip.clone().add(V(sg * S.w, -S.girth * 0.2, -S.girth * 0.1).applyQuaternion(qb)), ft = feet[i], paw = V(ft.x, ft.y + S.paw * 0.38, ft.z), hock = paw.clone().add(V(0, S.hm * Math.cos(ft.mt || 0.2), 0)).addScaledVector(f, -S.hm * Math.sin(ft.mt || 0.2)), r = ik(a, hock, S.ht, S.hs, f.clone().add(V(0, 0.1, 0)));
    limb(m(t), a, r.mid, f); limb(m(s2), r.mid, r.end, f); limb(m(mt), r.end, paw, f); J['short' + i] = r.short; });
  if (P.ball === 'mouth') fromQ(m(QB.ball), jaw.clone().add(V(0, S.muzR * 0.3, S.muz * 0.75).applyQuaternion(qh)), qh); else if (P.ball) fromQ(m(QB.ball), V(...P.ball), Q()); else hide(m(QB.ball));
  return J;
}
// legs at rest under the body: FL, FR, HL, HR as body-local [side, along] offsets from the hip
const restOf = S => [[S.w, S.len + 0.02], [-S.w, S.len + 0.02], [S.w, 0.02], [-S.w, 0.02]];
const at2 = (x, z, yaw, side, along) => { const f = fwdOf(yaw), s = sideOf(yaw); return { x: x + s.x * side + f.x * along, z: z + s.z * side + f.z * along }; };
// a gait along a path: d(t) from 0 at t0 to L at t1 at the gait's speed; each foot lifts at (j + phase) T and lands where the body will be at mid-stance
function gaitFeet(S, path, t0, t1, g, t, y0) { const L = pathLen(path), T = g.T, sw = (1 - g.duty) * T, dOf = u => clamp((u - t0) / Math.max(t1 - t0, 1e-6)) * L, rest = restOf(S), out = [];
  for (let i = 0; i < 4; i++) { const [sd, al] = rest[i], put = u => { const c = pathAt(path, dOf(u)); return { ...at2(c.x, c.z, c.yaw, sd, al), yaw: c.yaw }; }; let cur = put(t0), lift = 0, mt = 0.2;
    for (let j = 0; ; j++) { const a = t0 + (j + g.ph[i]) * T; if (a > t1 + 1e-6 || a > t) break; const b = a + sw, land = put(Math.min(b + g.duty * T / 2, t1 + 1e-6)), from = cur;
      if (t >= b) cur = land; else { const u = (t - a) / sw, e = ease(u); cur = { x: from.x + (land.x - from.x) * e, z: from.z + (land.z - from.z) * e, yaw: land.yaw }; lift = Math.sin(PI * u) * (0.05 + 0.05 * (g.v > 2 ? 1 : 0)) * (S.len / 0.46); mt = 0.2 + 0.9 * Math.sin(PI * u); break; } }
    out.push({ x: cur.x, z: cur.z, y: y0 + lift, mt }); }
  return out; }
function standFeet(S, x, z, yaw, y0) { return restOf(S).map(([s, a]) => ({ ...at2(x, z, yaw, s, a), y: y0, mt: 0.2 })); }

export function quadPose(a, t) {
  const S = a.R.spec, o = a.o, y0 = o.y || 0, k = S.len / 0.46;
  let x = o.x ?? 0, z = o.z ?? 0, yaw = o.yaw ?? 0, feet, hip = S.hipH, ch = S.chH, moving = 0, sp = 0;
  const deed = o.deed || 'stand';
  if (a.path) { const g = S[a.gait], L = pathLen(a.path), t0 = o.t0 || 0, t1 = t0 + L / g.v, c = pathAt(a.path, clamp((t - t0) / (t1 - t0)) * L); x = c.x; z = c.z; yaw = c.yaw; feet = gaitFeet(S, a.path, t0, t1, g, t, y0); moving = t > t0 && t < t1 ? 1 : 0; sp = g.v; }
  else feet = standFeet(S, x, z, yaw, y0);
  const P = { x, z, y: y0, yaw, hip, chest: ch, feet, hy: 0, hp: 0, jaw: 0, tail: [0, R_TAIL[a.kind] ?? 0.5], blink: blinkAt(t, a.seed), ears: 0 };
  // the body rides on the feet: low enough that each leg reaches its paw
  if (moving) { const ph = (t * 2 * PI) / S[a.gait].T; P.hip += 0.012 * k * Math.sin(ph * 2); P.chest += 0.012 * k * Math.sin(ph * 2 + 1); if (a.gait === 'run') { P.flex = 0.25 * Math.sin(ph); P.hip -= 0.04 * k; P.chest -= 0.03 * k; P.hp = 0.15; P.ears = 0.4; P.tail = [0, 0.15]; } P.hp = (P.hp || 0) + 0.1 * Math.sin(ph * 2) * 0.3; }
  const T = t - (o.t0 || 0);
  if (deed === 'sit') { P.hip = S.hipH * 0.36; P.chest = S.chH * 1.02; P.feet[2] = { ...P.feet[2], ...at2(x, z, yaw, S.w + 0.01, 0.12 * k), mt: 1.35 }; P.feet[3] = { ...P.feet[3], ...at2(x, z, yaw, -S.w - 0.01, 0.12 * k), mt: 1.35 }; P.feet[0] = { ...P.feet[0], ...at2(x, z, yaw, S.w * 0.8, S.len * 0.92) }; P.feet[1] = { ...P.feet[1], ...at2(x, z, yaw, -S.w * 0.8, S.len * 0.92) }; P.tail = [0.9, -0.3]; P.hp = -0.15; }
  if (deed === 'bark' || o.barks) { const bs = o.barks || [0.5, 1.4, 1.75]; let b = 0; for (const s of bs) { const u = (t - s) / 0.22; if (u > 0 && u < 1) b = Math.max(b, Math.sin(PI * u)); } P.jaw = b; P.hp = (P.hp || 0) - 0.25 * b; P.chest -= 0.02 * k * b; P.hip += 0.006 * b; P.ears += 0.25 * b; }
  if (deed === 'wag' || o.wag) { const w = Math.sin(t * 2 * PI * 5); P.tail = [0.7 * w, 0.75]; P.tail2 = 0.7 * Math.sin((t - 0.1) * 2 * PI * 5); P.roll = 0.03 * w; }
  if (deed === 'sniff') { const u = ease(T / 0.5); P.hp = 0.95 * u; P.neckUp = -0.65 * u; P.chest -= 0.06 * k * u; P.jaw = 0.08 * Math.abs(Math.sin(t * 2 * PI * 4)) * u; P.hy = 0.15 * Math.sin(t * 1.3); }
  if (deed === 'look_at' && o.target) { const want = Math.atan2(o.target[0] - x, o.target[2] - z), u = ease((T - (o.delay || 0)) / 0.4); P.hy = clamp(D(want, yaw), -1.2, 1.2) * u; P.hp = -0.15 * u; if (a.kind === 'cat') { const s = (t - (o.delay || 0) - 1.0) % 3.0; P.blink = Math.max(P.blink, s > 0 && s < 0.9 ? Math.sin(PI * s / 0.9) : 0); } }
  if (deed === 'shake') { const u = clamp(T / 1.1), on = Math.sin(PI * u), sw = Math.sin(t * 2 * PI * 6.5); P.roll = 0.35 * sw * on; P.hr = 0.6 * sw * on; P.ears = 0.9 * Math.abs(Math.sin((t - 0.1) * 2 * PI * 6.5)) * on; P.tail = [0.8 * Math.sin((t - 0.1) * 2 * PI * 6.5) * on, 0.5]; }
  if (deed === 'jump' || deed === 'jump_after') { const tj = o.t0 ?? 0.6, up = 0.45, dur = 0.56, fwd = (o.reach ?? 0.9) * k, u = (t - tj) / dur, f = fwdOf(yaw); // crouch, leap, land a little further on
    const crouch = t < tj ? ease((t - tj + 0.3) / 0.3) : u > 1 ? Math.max(0, 1 - (t - tj - dur) / 0.25) : 0;
    P.hip -= 0.1 * k * crouch; P.chest -= 0.1 * k * crouch;
    if (u > 0 && u < 1) { const h = 4 * up * k * u * (1 - u), d = fwd * u; P.x += f.x * d; P.z += f.z * d; P.hip += h + 0.02; P.chest += h + 0.08 * Math.cos(PI * u); P.feet = restOf(S).map(([s2, al], i) => { const q = at2(P.x, P.z, yaw, s2, al + (i < 2 ? 0.1 : -0.12) * k * Math.sin(PI * u)); return { ...q, y: y0 + h + (i < 2 ? 0.12 : 0.1) * k, mt: 0.6 }; }); P.hp = -0.5 * (1 - u) + 0.3 * u; P.jaw = u < 0.5 ? 0.9 : 0.15; P.tail = [0, 0.1]; P.ears = 0.6; }
    if (u >= 1) { P.x += f.x * fwd; P.z += f.z * fwd; P.feet = standFeet(S, P.x, P.z, yaw, y0); }
    const apex = tj + dur / 2, mouth = a.mouthAt; if (o.ball !== false) { if (t >= apex) P.ball = 'mouth'; else if (mouth) { const from = o.throw || [x + 2.4 * Math.cos(yaw), y0 + 1.3, z - 2.4 * Math.sin(yaw)], v = clamp((t - (apex - 0.9)) / 0.9); if (v > 0) { P.ball = [from[0] + (mouth.x - from[0]) * v, from[1] + (mouth.y - from[1]) * v + 0.8 * v * (1 - v), from[2] + (mouth.z - from[2]) * v]; } } } }
  if (deed === 'arch') { const u = ease(T / 0.5); P.flex = -0.7 * u; P.hip += 0.03 * k * u; P.chest += 0.02 * k * u; P.tail = [0, 1.6 * u + 0.5 * (1 - u)]; P.tailCurl = -0.4 * u; P.ears = -0.5 * u; P.hp = 0.2 * u; P.jaw = 0.25 * u; }
  if (deed === 'wash') { P.hip = S.hipH * 0.36; P.chest = S.chH * 1.05; P.feet[2] = { ...P.feet[2], ...at2(x, z, yaw, S.w + 0.01, 0.1 * k), mt: 1.35 }; P.feet[3] = { ...P.feet[3], ...at2(x, z, yaw, -S.w - 0.01, 0.1 * k), mt: 1.35 }; const lick = Math.sin(t * 2 * PI * 2.2), mouth = a.mouthAt;
    if (mouth) P.feet[0] = { x: mouth.x + fwdOf(yaw).x * 0.03, z: mouth.z + fwdOf(yaw).z * 0.03, y: mouth.y - 0.05 + 0.015 * lick - S.paw * 0.38, mt: 0.2 }; P.hp = 0.35 + 0.12 * lick; P.hy = 0.25; P.tail = [1.1, -0.4]; P.blink = Math.max(P.blink, 0.6); }
  if (deed === 'sleep') { P.hip = S.paw * 1.5 + S.girth * 0.6; P.chest = S.paw * 1.5 + S.girth * 0.7; const br = Math.sin(t * 2 * PI * 0.4); P.hip += 0.004 * br; P.chest += 0.006 * br; P.feet = restOf(S).map(([s2, al], i) => ({ ...at2(x, z, yaw, s2 * 1.3, al + (i < 2 ? 0.08 : -0.02)), y: y0, mt: 1.5 })); P.hp = 0.6; P.neckUp = -1.0; P.hy = 0.6; P.blink = 1; P.tail = [1.4, -0.9]; P.tail2 = 1.5; }
  if (deed === 'stand' && a.kind === 'dog' && !o.wag) P.tail = [0, 0.45];
  if (o.leash) P.leash = 1;
  return P;
}
const R_TAIL = { dog: 0.45, cat: 1.3 };

// ---- the pigeon -------------------------------------------------------------------------------------------------------------------------
// bones: 0 body, 1 head, 2 eyes, 3 wing L, 4 wing R, 5 tail, 6 leg L, 7 leg R
function buildPigeon() { const R = new Rig(8), c = '#8e96a4', s = '#666e7e', neck = '#6f8a86', ink = '#170f1c';
  R.add(ell(0.07, 0.07, 0.13, 8, 6), 0, c, s, { m: M4(0, 0, 0, -0.25) }); R.add(ell(0.05, 0.06, 0.06, 7, 4), 0, neck, dark(neck), { m: M4(0, 0.04, 0.08) });
  R.add(ell(0.032, 0.034, 0.038, 7, 5), 1, '#7d8594', s); R.add(new THREE.ConeGeometry(0.008, 0.028, 4).rotateX(PI / 2), 1, '#3a3236', '#2a2226', { m: M4(0, -0.004, 0.045) });
  for (const sg of [-1, 1]) R.add(disc(0.0065, 0.0065, 6), 2, '#c8642a', '#c8642a', { m: M4(sg * 0.026, 0.01, 0.018, 0, sg * 1.1, 0), hull: false });
  for (const [b, sg] of [[3, 1], [4, -1]]) R.add(ell(0.01, 0.042, 0.115, 4, 5), b, s, dark(s), { m: M4(sg * 0.004, 0.0, -0.045, 0.25) });
  R.add(ell(0.045, 0.012, 0.08, 6, 3), 5, '#5a6070', '#444a58', { m: M4(0, 0, -0.06) });
  for (const b of [6, 7]) { R.add(rod(0.0065, 0.0065, 0.07, 4, 0, 0), b, '#c8606a', '#9a4650'); R.add(new THREE.BoxGeometry(0.03, 0.006, 0.035), b, '#c8606a', '#9a4650', { m: M4(0, -0.07, 0.01), hull: false }); }
  R.shadow(0.12, 0.1, 0.2, 0, 0, 0, 0); R.kind = 'pigeon'; return R; }
function posePigeon(out, R, P) { const m = i => out.subarray(i * 16, i * 16 + 16), qy = qa(AY, P.yaw), f = fwdOf(P.yaw), body = V(P.x, (P.y || 0) + 0.135 + (P.lift || 0), P.z), qb = qy.clone().multiply(qa(AX, P.pitch || 0)); fromQ(m(0), body, qb);
  const head = body.clone().add(V(0, 0.1, 0.11 + (P.bob || 0)).applyQuaternion(qy)).add(V(0, -(P.peck || 0) * 0.15, (P.peck || 0) * 0.05).applyQuaternion(qy)), qh = qy.clone().multiply(qa(AY, P.hy || 0)).multiply(qa(AX, (P.peck || 0) * 1.2)); fromQ(m(1), head, qh);
  { const b = 1 - 0.9 * clamp(P.blink || 0), mm = new THREE.Matrix4().compose(head, qh, V(1, b, 1)); m(2).set(mm.elements); }
  for (const [i, sg] of [[3, 1], [4, -1]]) { const a = body.clone().add(V(sg * 0.055, 0.035, 0.0).applyQuaternion(qb)), fl = P.flap ?? 0; fromQ(m(i), a, qb.clone().multiply(qa(AZ, sg * (0.1 + 1.6 * fl))).multiply(qa(AX, -0.1 * fl))); }
  fromQ(m(5), body.clone().add(V(0, 0.0, -0.1).applyQuaternion(qb)), qb.clone().multiply(qa(AX, -0.1)));
  for (const [i, ft] of [[6, P.fL], [7, P.fR]]) { const hip = body.clone().add(V(i === 6 ? 0.025 : -0.025, -0.045, 0.01).applyQuaternion(qy)), T = V(ft.x, ft.y + 0.003, ft.z); if (P.lift > 0.05) { limb(m(i), hip, hip.clone().add(V(0, -0.05, -0.04).applyQuaternion(qy)), f); continue; } limb(m(i), hip, T, f); const e = m(i), L = hip.distanceTo(T) / 0.07; for (let k = 4; k < 7; k++) e[k] *= L; }
  void f; return { head, body }; }
function pigeonPose(a, t) { const o = a.o, y0 = o.y || 0; let x = o.x ?? 0, z = o.z ?? 0, yaw = o.yaw ?? 0; const deed = o.deed || 'peck', T = t - (o.t0 || 0), f = fwdOf(yaw), s = sideOf(yaw);
  const P = { x, z, y: y0, yaw, blink: blinkAt(t * 1.3, a.seed), fL: { x: x + s.x * 0.025, z: z + s.z * 0.025, y: y0 }, fR: { x: x - s.x * 0.025, z: z - s.z * 0.025, y: y0 } };
  if (deed === 'peck') { const per = 1.1 + 0.4 * hash(a.seed, 2), u = ((t + hash(a.seed, 3) * per) % per) / per; P.peck = u < 0.3 ? Math.sin(PI * u / 0.3) : 0; P.hy = 0.4 * Math.sin(t * 0.7 + a.seed); P.pitch = 0.15 * P.peck; }
  if (deed === 'walk' || deed === 'fly_off' && T < 0) { const step = 0.12, per = 0.28, n = Math.floor(Math.max(T, 0) / per), u = (Math.max(T, 0) % per) / per, foot = n % 2, along = i => (Math.floor((n + (i === foot ? 1 : 0) + (1 - i)) / 2) * 2 - (1 - i)) * step / 2; const d = (n + (deed === 'walk' ? ease(u) : 0)) * step / 2;
    P.x = x + f.x * d; P.z = z + f.z * d; const put = (i, sg, mv) => { const al = Math.max(along(i), 0) + (mv ? step * ease(u) : 0); return { x: x + f.x * al + s.x * sg * 0.025, z: z + f.z * al + s.z * sg * 0.025, y: y0 + (mv ? 0.02 * Math.sin(PI * u) : 0) }; };
    if (deed === 'walk') { P.fL = put(0, 1, foot === 0 && T > 0); P.fR = put(1, -1, foot === 1 && T > 0); P.x = x + f.x * Math.min(d, Math.max(along(0), along(1)) + 0.0); P.bob = 0.03 * (u < 0.5 ? -1 + 4 * u : 1 - 2 * (u - 0.5) * 2); } }
  if (deed === 'fly_off' && T >= 0) { const u = T, up = 0.9 * u * u + 0.6 * u, away = 1.6 * u * u + 0.4 * u; P.lift = up; P.x += f.x * away; P.z += f.z * away; P.flap = 0.5 + 0.5 * Math.sin(T * 2 * PI * 7); P.pitch = -0.35; if (u < 0.08) { P.lift = 0; P.flap = 0.5 * u / 0.08; } }
  return P; }

// ---- things: the leash (a chain of rods hanging between two points), the ball (in the dog), a bowl -----------------------------------------
function buildLeash(n = 10) { const R = new Rig(n); for (let i = 0; i < n; i++) R.add(rod(0.007, 0.007, 1, 4, 0, 0), i, '#7a2a2c', '#541c1e'); R.n = n; R.kind = 'leash'; return R; }
function poseLeash(out, R, a, b, slack = 0.25) { const n = R.n, pts = []; for (let i = 0; i <= n; i++) { const u = i / n, p = a.clone().lerp(b, u); p.y -= slack * 4 * u * (1 - u); pts.push(p); } for (let i = 0; i < n; i++) { const e = out.subarray(i * 16, i * 16 + 16), L = limb(e, pts[i], pts[i + 1], V(0, 0, 1)); for (let k = 4; k < 7; k++) e[k] *= L; } }
function buildBowl() { const R = new Rig(1); R.add(lathe([[0, 0], [0.1, 0], [0.12, 0.06], [0.105, 0.06], [0.09, 0.015], [0, 0.015]], 12), 0, '#4a6a8a', '#36506a'); R.add(disc(0.088, 0.088, 10).rotateX(-PI / 2), 0, '#8a5a3a', '#6a4028', { m: M4(0, 0.035, 0), hull: false }); R.shadow(0.22, 0.06, 0.22, 0, 0, 0.03, 0); R.kind = 'bowl'; return R; }

// ---- animals(): one call makes them all, in one mesh -------------------------------------------------------------------------------------
export function animals(list, o = {}) {
  const items = list.map((it, i) => { const kind = it.kind || it.animal || 'dog', seed = (o.seed ?? 1) * 100 + i + 0.5; let R;
    if (kind === 'pigeon') R = buildPigeon(); else if (kind === 'bowl') R = buildBowl(); else R = buildQuad(kind === 'cat' ? 'cat' : 'dog', it.breed);
    const a = { i, kind, R, seed, o: { ...it, y: it.y ?? o.y ?? 0 } };
    const deed = it.deed || it.action || 'stand'; a.o.deed = deed;
    if (kind !== 'pigeon' && kind !== 'bowl' && (deed === 'walk' || deed === 'run' || deed === 'trot' || deed === 'walk_edge' || it.from && it.to && deed !== 'jump')) { a.path = [it.from || [a.o.x ?? 0, a.o.z ?? 0], it.to || [(a.o.x ?? 0) + 3, a.o.z ?? 0]]; a.gait = deed === 'run' ? 'run' : deed === 'trot' ? 'trot' : 'walk'; }
    return a; });
  if (list.some(it => it.leash)) items.forEach(a => { if (a.o.leash) { const L = buildLeash(); a.leash = { R: L, mats: null }; } });
  const rigs = []; items.forEach(a => { a.k = rigs.length; rigs.push(a.R); if (a.leash) { a.leash.k = rigs.length; rigs.push(a.leash.R); } });
  const skin = new Skin(rigs, { name: 'animals', line: 0.9 }), J = [];
  const warp = (f, t) => { if (!f) return t; const [f0, f1] = f; return t > f0 && t < f1 ? f0 : t >= f1 ? t - (f1 - f0) : t; };      // freeze: held in mid-movement from f0 to f1, then on
  const at = t0 => { items.forEach(a => { const M = skin.mats[a.k], t = warp(a.o.freeze, t0);
      if (a.kind === 'pigeon') { a.P = pigeonPose(a, t); J[a.i] = posePigeon(M, a.R, a.P); return; }
      if (a.kind === 'bowl') { fromQ(M.subarray(0, 16), V(a.o.x ?? 0, a.o.y ?? 0, a.o.z ?? 0), Q()); J[a.i] = {}; return; }
      // the head and body of 0.1 s before: ears and tail hang on them
      const lagP = quadPose(a, t - 0.1), tmp = new Float32Array(a.R.NB * 16), Jl = poseQuad(tmp, a.R, lagP, null);
      if (!a.mouthAt && (a.o.deed === 'jump' || a.o.deed === 'jump_after' || a.o.deed === 'wash')) { const tj = a.o.t0 ?? 0.6, Pm = quadPose(a, a.o.deed === 'wash' ? 0 : tj + 0.28); Pm.ball = null; const Jm = poseQuad(tmp, a.R, Pm, null); a.mouthAt = Jm.jaw.clone().add(V(0, a.R.spec.muzR * 0.3, a.R.spec.muz * 0.75).applyQuaternion(Jm.qh)); }
      a.P = quadPose(a, t); J[a.i] = poseQuad(M, a.R, a.P, { qh: Jl.qh, qb: Jl.qb });
      if (a.leash) { const j = J[a.i], collar = j.head.clone().add(V(0, -a.R.spec.skull[1] * 0.9, -a.R.spec.skull[2] * 0.6).applyQuaternion(j.qh)), hand = a.o.leash === true ? collar.clone().add(V(0.6, 0.6, 0)) : typeof a.o.leash === 'function' ? a.o.leash(t) : V(...a.o.leash); poseLeash(skin.mats[a.leash.k], a.leash.R, collar, hand, a.o.slack ?? 0.18); } });
    skin.commit(); return J; };
  return { root: skin.root, skin, items, at, joints: J };
}

// ---- stills: node run.mjs scene=animals out=DIR [what=dog,cat,pigeon,dog_run,dog_jump] [t=] [strip=1 frames=8] ---------------------------------
export async function film(R, W, H, grab, q, log) {
  const { sun, aim, stand } = await import('./look.js'), { person } = await import('./people.js'), { U } = await import('./ink.js');
  const shows = {
    dog: { place: 'street', actor: ['nina', 'c'], list: (s, f) => [{ kind: 'dog', x: s.x + 0.55, z: s.z + 0.15, yaw: 0.5, deed: 'sit', wag: 1, leash: () => f?.J?.armR?.wr?.clone() || V(s.x + 0.2, 0.86, s.z + 0.12) }], cam: { p: [1.6, 1.1, 4.6], look: [1.1, 0.7, 1.4], fov: 32 } },
    dog_walk: { place: 'street', actor: ['you', 'b'], list: () => [{ kind: 'dog', deed: 'walk', from: [-5, 1.0], to: [1, 1.0] }, { kind: 'dog', breed: 'terrier', deed: 'trot', from: [3, 2.3], to: [-3, 2.3] }], cam: { p: [-1.4, 1.0, 5.2], look: [-1.4, 0.5, 1.2], fov: 38 } },
    dog_run: { place: 'park', actor: null, list: () => [{ kind: 'dog', deed: 'run', from: [-6, 2.6], to: [6, 2.6] }], cam: { p: [0, 1.0, 7.5], look: [0, 0.45, 2.6], fov: 34 } },
    dog_jump: { place: 'park', actor: null, list: () => [{ kind: 'dog', deed: 'jump', x: -0.6, z: 2.6, yaw: PI / 2, t0: 0.6 }], cam: { p: [0.2, 1.0, 6.4], look: [0.2, 0.65, 2.6], fov: 30 } },
    dog_bark: { place: 'street', actor: ['you', 'b'], list: s => [{ kind: 'dog', x: s.x + 1.2, z: s.z + 0.6, yaw: -2.2, deed: 'bark', barks: [0.4, 0.9, 1.3] }], cam: { p: [-0.6, 1.0, 4.6], look: [-0.9, 0.6, 1.6], fov: 34 } },
    cat: { place: 'kitchen', actor: null, list: () => [{ kind: 'cat', x: -0.2, z: 1.6, yaw: 0.4, deed: 'sit' }, { kind: 'cat', x: 0.6, z: 1.9, yaw: -0.8, deed: 'arch' }, { kind: 'cat', x: -1.0, z: 2.2, yaw: 1.2, deed: 'sleep' }, { kind: 'bowl', x: 0.2, z: 2.3 }], cam: { p: [0.0, 0.9, 4.4], look: [-0.1, 0.3, 1.8], fov: 34 } },
    pigeon: { place: 'square', actor: null, list: () => [{ kind: 'pigeon', x: -0.4, z: 10.6, yaw: 0.3, deed: 'peck' }, { kind: 'pigeon', x: 0.1, z: 10.8, yaw: -1.2, deed: 'walk' }, { kind: 'pigeon', x: 0.6, z: 10.4, yaw: 2.2, deed: 'fly_off', t0: 0.4 }, { kind: 'pigeon', x: -0.9, z: 11.0, yaw: 1.4, deed: 'peck' }], cam: { p: [0.0, 0.7, 13.4], look: [0.0, 0.25, 10.6], fov: 30 } },
    zoo: { place: 'park', actor: null, list: () => [{ kind: 'dog', x: -1.5, z: 3, yaw: PI / 2 }, { kind: 'dog', breed: 'terrier', x: -0.45, z: 3, yaw: PI / 2 }, { kind: 'cat', x: 0.35, z: 3, yaw: PI / 2 }, { kind: 'pigeon', x: 1.0, z: 3, yaw: PI / 2, deed: 'stand' }, { kind: 'dog', x: 1.9, z: 3.1, yaw: -0.4, deed: 'sit' }], cam: { p: [0.1, 0.75, 6.2], look: [0.1, 0.35, 3], fov: 32 } },
  };
  for (const key of (q.what || 'dog').split(',')) { const S = shows[key]; if (!S) continue;
    const { place } = await import(`./place_${S.place}.js`), K = place(), sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(35, W / H, 0.05, 200); sc.add(K.root);
    let f = null; if (S.actor) { f = person(S.actor[0]); sc.add(f.root); f.reset(); f.at = K.spots[S.actor[1]]; }
    const A = animals(S.list(f ? f.at : {}, f), { seed: 2 }); sc.add(A.root); const c = { ...(q.cam ? JSON.parse(q.cam) : S.cam) };
    const times = q.strip ? Array.from({ length: +(q.frames || 8) }, (_, i) => (+q.t || 0) + i * (+q.step || 1) / 25) : [+(q.t ?? 1.2)];
    for (const [ti, t] of times.entries()) { K.reset(); const l = K.light('day'); K.see('front'); K.update(t); sc.background = new THREE.Color(l.back); aim(L, l.key, c, W / H, 4); U.uPx.value = 3.4; U.uPxRoom.value = 2.2; if (f) { f.eye = V(...c.p); f.apply(stand(f.at)); }
      A.at(t); cam.position.set(...c.p); cam.fov = c.fov; cam.updateProjectionMatrix(); cam.lookAt(...c.look); R.render(sc, cam); await grab(`${key}${q.strip ? '_' + String(ti).padStart(2, '0') : ''}.jpg`, 0.9); log(`${key} t=${t.toFixed(2)}: calls ${R.info.render.calls}, triangles ${R.info.render.triangles}`); } }
}
void tone;
