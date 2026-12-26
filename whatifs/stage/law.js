// LAW: what every place keeps, so that the actors never stand before a pale, evenly lit room. load(place) is the place loader: the drawer, the
// stills and check.mjs take every place through it, so a place made later comes out strong by itself. lawcheck.js draws the empty place small and
// refuses it with the reason in words (judge below).
//   1 two tones a material, the shade coloured: never grey, never black        2 one key light with a direction and a hard shadow edge
//   3 the wall behind a face is one calm colour, 45 of 255 away from hair and skin        4 mean chroma of the empty room 30 or more
//   5 no more than six colours        6 a thing at the lower edge of a wide picture
import * as THREE from 'three'; import { U, wearPools } from './ink.js'; import { Kit, ROLES, dark } from './stock.js';   // dark() takes a colour, never a '$role'
export const LAW = { apart: 45, calm: 0.7, chroma: 30, colours: 6, hair: 42, skin: 168, shade: 0.86, black: 0.03, shadeChroma: 10, edge: 0.06 };
const C = h => new THREE.Color(h), UP = new THREE.Vector3(0, 1, 0), v3 = a => new THREE.Vector3(...a);
export const luma = (r, g, b) => 0.299 * r + 0.587 * g + 0.114 * b;
export function lab(r, g, b) { // r g b 0..255 -> CIELAB
  const f = c => { c /= 255; return c > 0.04045 ? ((c + 0.055) / 1.055) ** 2.4 : c / 12.92; }, R = f(r), G = f(g), B = f(b), h = t => t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116;
  const x = h((0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047), y = h(0.2126 * R + 0.7152 * G + 0.0722 * B), z = h((0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883);
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
}
const chromaOf = c => { const [, a, b] = lab(c.r * 255, c.g * 255, c.b * 255); return Math.hypot(a, b); };
// the shade tint a key tint allows: darker than it and of a colour; else one is made from the key
export function shadeOf(key, shade) { const k = luma(key.r, key.g, key.b), s = luma(shade.r, shade.g, shade.b); return s <= LAW.shade * k && s >= 0.2 && chromaOf(shade) >= LAW.shadeChroma ? shade : new THREE.Color(key.r * 0.56, key.g * 0.55, Math.min(key.b * 0.82, 1)); }
// ---- pools of light (ink.js): {kind:'cone', at, to, deg} from a lamp; {kind:'shaft', at, dir, u, v, half:[a,b], bar} through a window;
// {kind:'ground', at, dir, len, w:[half at the source, half at the end]}. col = what a lit paint is multiplied by, gain, k = how much of it.
export const POOLS = 2;   // only the first two of a list are laid: each pool is paid for at every pixel of the room
export function pools(list = []) {
  list = list.filter(p => (p.k ?? 1) > 0);   // a pool that lays nothing costs nothing
  list.slice(0, POOLS).forEach((p, i) => {
    const c = C(p.col || '#ffffff'), g = p.gain ?? 1; U.uPE.value[i].set(c.r * g, c.g * g, c.b * g, p.k ?? 1);
    const t = p.kind === 'cone' ? 0 : p.kind === 'shaft' ? 1 : 2; U.uPA.value[i].set(...p.at, t);
    const d = (p.to ? v3(p.to).sub(v3(p.at)) : v3(p.dir || [0, -1, 0])).normalize(); if (t === 2) d.setY(0).normalize();
    U.uPB.value[i].set(d.x, d.y, d.z, t === 0 ? Math.cos(p.deg * Math.PI / 180) : t === 1 ? p.half[0] : p.len);
    const u = v3(p.u || [1, 0, 0]).normalize(), w = v3(p.v || [0, 1, 0]).normalize();
    U.uPC.value[i].set(u.x, u.y, u.z, t === 1 ? p.half[1] : t === 2 ? p.w[0] : 0); U.uPD.value[i].set(w.x, w.y, w.z, t === 1 ? p.bar || 0 : t === 2 ? p.w[1] : 0);
  });
  U.uPN.value = Math.min(list.length, POOLS);
}
// ---- paint: every surface of a role takes the colour the light state gives it: pal = {role: '#hex' or [lit, shade]}
export function paint(root, pal) {
  const key = JSON.stringify(pal); if (root.userData.painted === key) return; root.userData.painted = key;
  const two = v => Array.isArray(v) ? [C(v[0]), C(v[1])] : [C(v), C(dark(v, 0.82))], P = {}; for (const [n, v] of Object.entries(pal)) P[n] = two(v);
  root.traverse(o => { if (!o.isMesh) return; const g = o.geometry, r = g.getAttribute('aRole'), a = g.getAttribute('aCol'), s = g.getAttribute('aSh'), m = o.material;
    if (r && a) { for (let i = 0; i < r.count; i++) { const c = P[ROLES[Math.round(r.getX(i))]]; if (c) { a.setXYZ(i, c[0].r, c[0].g, c[0].b); s.setXYZ(i, c[1].r, c[1].g, c[1].b); } } a.needsUpdate = s.needsUpdate = true; }
    const c = m?.userData?.role && P[m.userData.role]; if (c) { m.uniforms.uColor.value.copy(c[0]); m.uniforms.uShade.value.copy(c[1]); m.uniforms.uHasShade.value = 1; } });
}
// ---- a thing before the lens of a wide picture: (x = -1 left .. 1 right, top = share of the height it rises to, w = share of the width), d m from the camera.
// build(kit, width m, height m) draws it round its own top middle; it shows only when the camera is that wide view (K.see(view, true))
export function near(K, view, o, build) {
  const { x = -0.45, top = 0.16, w = 0.5, d = 1.1 } = o, c = K.views[view], p = v3(c.p), f = v3(c.look).sub(p).normalize(), r = f.clone().cross(UP).normalize(), u = r.clone().cross(f), t = Math.tan(c.fov * Math.PI / 360), asp = 16 / 9;
  const at = p.clone().addScaledVector(f, d).addScaledVector(r, x * t * asp * d).addScaledVector(u, (2 * top - 1) * t * d), g = new THREE.Group(), in_ = new THREE.Group();
  in_.position.copy(at); in_.rotation.y = Math.atan2(p.x - at.x, p.z - at.z); const kit = new Kit({ line: 0.9, cast: false, nosolid: true, pal: K.pal }); build(kit, w * 2 * d * t * asp, 2 * d * t * top + 0.2, in_); kit.build(in_);
  K.fg ||= {}; if (!K.fg[view]) { K.fg[view] = g; g.visible = false; K.root.add(g); } K.fg[view].add(in_); return in_;
}
const plainEdge = (col, trim) => (k, w, h) => { k.box(w, 0.035, 0.16, trim, 0, -0.018, 0).box(w * 0.96, h, 0.1, col, 0, -0.035 - h / 2, -0.01); k.box(w * 0.14, h, 0.14, col, -w * 0.34, -h / 2, 0.02); };
// ---- a place with no palette of its own: how much its colours are lifted, from what its surfaces are
export function liftOf(root) {
  let sum = 0, all = 0; const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), seen = new Map();
  root.updateMatrixWorld(true); root.traverse(o => { if (!o.isMesh || o.material.side === THREE.BackSide) return; const g = o.geometry, P = g.getAttribute('position'), col = g.getAttribute('aCol'); if (!P || !col) return;
    const I = g.index, n = I ? I.count : P.count; for (let i = 0; i + 2 < n; i += 3) { const j = I ? I.getX(i) : i; a.fromBufferAttribute(P, j); b.fromBufferAttribute(P, I ? I.getX(i + 1) : i + 1); c.fromBufferAttribute(P, I ? I.getX(i + 2) : i + 2); const area = b.sub(a).cross(c.sub(a)).length(); if (!(area > 0)) continue;
      const key = col.getX(j) + ',' + col.getY(j) + ',' + col.getZ(j); let ch = seen.get(key); if (ch === undefined) seen.set(key, ch = chromaOf({ r: col.getX(j), g: col.getY(j), b: col.getZ(j) })); sum += ch * area; all += area; } });
  return all ? Math.min(Math.max(36 / Math.max(sum / all, 1), 1.6), 2.6) : 1.6;
}
export const ALIAS = { morning: 'day', dusk: 'evening', midnight: 'night', packed: 'evening', rain: 'day' };
// the tints of a room that has none of its own (K.tint): [lit, shade]
export const TINTS = { day: ['#fffaf2', '#93a4c8'], evening: ['#fff0e0', '#807cb4'], night: ['#eef0ff', '#6c76b0'] };
// THE LOADER: place(o) with the law laid on it
export function load(make, o = {}) {
  const K = make(o), L = K.light, S = K.see || (() => {}); K.states ||= ['day', 'evening', 'night']; K.fg ||= {};
  for (const v of ['front', 'left', 'right']) if (K.views?.[v] && !K.fg[v]) near(K, v, { x: v === 'right' ? 0.5 : -0.5 }, plainEdge(K.edge?.[0] || '#1d2c52', K.edge?.[1] || '#c58a3c'));
  const sat = K.sat ?? liftOf(K.root);
  K.light = n => { const s = K.states.includes(n) ? n : K.states.includes(ALIAS[n]) ? ALIAS[n] : 'day'; U.uPN.value = 0; U.uSat.value = 1.6; const r = L(s); wearPools(K.root); U.uSat.value = sat; if (K.tint) { const [a, b] = TINTS[s] || TINTS.day; U.uKeyRoom.value.set(a); U.uShRoom.value.set(b); } U.uShRoom.value.copy(shadeOf(U.uKeyRoom.value, U.uShRoom.value));
    if (U.uLeadOn.value > 0.5 && K.kind === 'outside' && s === 'night') { U.uKeyRoom.value.multiplyScalar(0.55); U.uShRoom.value.multiplyScalar(0.55); const sl = luma(U.uShRoom.value.r, U.uShRoom.value.g, U.uShRoom.value.b); if (sl < 0.10) U.uShRoom.value.multiplyScalar(0.10 / Math.max(sl, 1e-6)); }   // LEADS at night outside: what no lamp reaches falls to about 0.55 of today's key on the room (never under a luminance of 0.10), so the pools stand out of dark ground
    K.state = s; return r; };
  K.see = (v, wide = false) => { S(v); for (const [k, g] of Object.entries(K.fg)) g.visible = !!wide && k === v; };
  return K;
}
// ---- what the check reads off a drawn picture: rgba = the bytes of a canvas
export function measure(rgba) {
  let n = 0, ch = 0, black = 0, darks = 0, dch = 0; const bins = new Map();
  for (let i = 0; i < rgba.length; i += 16) { const [L, a, b] = lab(rgba[i], rgba[i + 1], rgba[i + 2]), c = Math.hypot(a, b); n++; ch += c; if (L < 5) black++; if (L < 35) { darks++; dch += c; }
    const k = Math.round(a / 8) * 8 + ',' + Math.round(b / 8) * 8; bins.set(k, (bins.get(k) || 0) + 1); }
  const groups = []; for (const [k, m] of [...bins].sort((x, y) => y[1] - x[1])) { const [a, b] = k.split(',').map(Number), g = groups.find(g => Math.hypot(g.a - a, g.b - b) <= 24); if (g) g.n += m; else groups.push({ a, b, n: m }); }
  return { chroma: ch / n, colours: groups.filter(g => g.n / n >= 0.05).length, black: black / n, darks: darks / n, darkChroma: darks ? dch / darks : 0 };
}
export function behind(rgba, w, x0, x1, y0, y1) { // the bytes of the part of a picture that lies behind a head
  const Y = []; for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const i = (y * w + x) * 4; Y.push(luma(rgba[i], rgba[i + 1], rgba[i + 2])); }
  Y.sort((a, b) => a - b); const mid = Y[Y.length >> 1]; return { luma: mid, calm: Y.filter(v => Math.abs(v - mid) <= 30).length / Y.length };
}
// m = {chroma, colours, black, darks, darkChroma, faces: [{spot, luma, calm}], edges: {view: share}, key: [x,y,z], lit, shade} -> the reasons to refuse, in words
export function judge(where, m) {
  const bad = [], say = s => bad.push(`${where}: ${s}`), k = m.key ? Math.hypot(...m.key) : 0;
  if (!k || m.key[1] / k < 0.1 || m.key[1] / k > 0.995) say('the key light has no direction: it comes from nowhere, from below or from straight above');
  if (m.shade > LAW.shade * m.lit) say('one tone a material: the shade is as bright as the lit side');
  if (m.darks > 0.03 && m.darkChroma < LAW.shadeChroma) say(`the shadows are grey (colour ${m.darkChroma.toFixed(0)}, needs ${LAW.shadeChroma})`);
  if (m.black > LAW.black) say(`${(m.black * 100).toFixed(0)} per cent of the empty room is black`);
  if (m.chroma < LAW.chroma) say(`the empty room is pale: mean chroma ${m.chroma.toFixed(0)}, needs ${LAW.chroma}`);
  if (m.colours > LAW.colours) say(`${m.colours} colours, no more than ${LAW.colours}`);
  for (const f of m.faces || []) { for (const [who, v] of [['hair', LAW.hair], ['skin', LAW.skin]]) if (Math.abs(f.luma - v) < LAW.apart) say(`behind a face at spot ${f.spot} the wall is ${f.luma.toFixed(0)} bright, only ${Math.abs(f.luma - v).toFixed(0)} from ${who} (needs ${LAW.apart})`); if (f.calm < LAW.calm) say(`behind a face at spot ${f.spot} the wall is not one calm colour (${(f.calm * 100).toFixed(0)} per cent of it is)`); }
  for (const [v, s] of Object.entries(m.edges || {})) if (s < LAW.edge) say(`no thing at the lower edge of the wide picture from ${v}`);
  return bad;
}
