// STILLS of one grown piece, drawn by main.js like any scene: a place from five sides with people on its spots, a thing from four sides and one beside a man, a deed at five moments.
import * as THREE from 'three';
import { U } from './paint.js';
import { Figure } from './figure.js';
import { place as put } from './motion.js';
import { STANCES as KIT } from './deeds_ice.js';
const raw = await (await fetch('./paper.json')).json(), list = Array.isArray(raw) ? raw : raw.pieces || [raw];
globalThis.GROWN = { places: Object.fromEntries(list.filter(p => p.form === 'place').map(p => [p.name, p])) };
const piece = list[0], others = list.slice(1), things = {}; for (const p of list) if (p.form === 'thing') things[p.name] = p;
const D = await import('./data_parts.js'), DD = await import('./data_deeds.js');
const LOOKS = [{ coat: '#4d5a70', legs: '#33343a', boots: '#33261e', skin: '#cc9a7e', hair: '#3a2a20' }, { coat: '#8a4a3c', legs: '#3a3733', boots: '#2a2019', skin: '#b98a70', hair: '#2b2422' }, { coat: '#5c6a48', legs: '#2f3036', boots: '#33261e', skin: '#d2a184', hair: '#6b4a2f' }];
const STAND = { ...KIT, ...DD.STANCES, chair: DD.CHAIR };
const yawTo = (a, b) => Math.atan2(b[0] - a[0], b[2] - a[2]);
export const PRE = 0.6, SHOTS = [];
const shot = o => { const i = SHOTS.length; SHOTS.push({ n: 'still' + (i + 1), a: i * 2, b: i * 2 + 2, pre: PRE, ...o }); };
export class World {
  constructor(log) { this.log = log; this.sc = new THREE.Scene(); this.f = {}; this.cam = new THREE.PerspectiveCamera(40, 16 / 9, 0.05, 1500); this.first = 1; this.run = null; this.move = null;
    const form = piece.form || (piece.keys ? 'deed' : piece.kind ? 'place' : 'thing');
    if (form === 'place') this.forPlace(); else if (form === 'deed') this.forDeed(); else this.forThing();
    if (D.NOTES.length) log('NOTES ' + D.NOTES.join(' | ')); }
  man(n, k, x, y, z, yaw, as = 'stand') { const f = new Figure('still' + n, LOOKS[k % 3], this.log); this.sc.add(f.o); this.f[n] = f; const st = STAND[as] || KIT.stand; f.P = put(st(f, 'still' + n), x, y, z, yaw); f.floor = y; return f; }
  forPlace() { const p = D.makePlace(piece, piece.name); this.sc.add(p.group); this.place = p; this.log(`PLACE ${piece.name}: ${Math.round(D.trisOf(p.items) / 100) / 10}k triangles in its parts`);
    const W = p.W, Dp = p.D, S = Object.entries(p.spots); S.slice(0, 3).forEach(([k, v], i) => this.man(k, i, v[0], v[1], v[2], v[3], p.fits[k][0]));
    const mid = [0, 1.0, -Dp * 0.12], s0 = S[0]?.[1] || [0, 0, 0, 0], s1 = (S[1] || S[0])?.[1] || s0, view = Object.values(p.views)[0];
    if (p.inside) { shot({ p: [0.2, 1.75, Dp / 2 + Math.max(W, Dp) * 0.55], l: mid, fov: 42, r: 6 }); shot({ p: [-W * 0.40, 2.2, Dp * 0.42], l: [W * 0.14, 0.8, -Dp * 0.24], fov: 52, r: 5 }); shot({ p: [W * 0.40, 1.5, Dp * 0.38], l: [-W * 0.18, 0.95, -Dp * 0.2], fov: 50, r: 5 }); }
    else { const R = Math.max(W, Dp); shot({ p: [0.4, 2.0, R * 0.62], l: [0, 1.3, -R * 0.12], fov: 46, r: 9 }); shot({ p: [-R * 0.46, 3.4, R * 0.44], l: [R * 0.08, 0.7, -R * 0.15], fov: 50, r: 9 }); shot({ p: [R * 0.4, 1.5, R * 0.3], l: [-R * 0.15, 1.4, -R * 0.2], fov: 55, r: 8 }); }
    const near = (s, side) => { const y = s[3] + side; return { p: [s[0] + Math.sin(y) * 2.3, s[1] + 1.5, s[2] + Math.cos(y) * 2.3], l: [s[0], s[1] + 1.15, s[2]], fov: 40, r: 2.4, dof: 2.3 }; };
    shot(near(s0, 0.55)); shot(view ? { p: [view[0] * 0.3 + 1.2, view[1] + 0.7, view[2] + 2.6], l: view, fov: 38, r: 3, dof: 2.8 } : near(s1, -2.4)); }
  floorFor() { const room = D.makePlace({ kind: 'inside', mood: { time: 'day' }, ground: { paint: 'wood', tint: '#8a6a4c', size: [7, 5] }, walls: { paint: 'plaster', tint: '#b9ae9a' }, parts: [] }, 'room'); this.sc.add(room.group); return room; }
  forThing() { this.floorFor(); const mk = D.makeThing(piece, piece.name), o = mk({}), box = mk.box || o.box; this.thing = o; this.sc.add(o.group); o.group.position.set(0, 0, 0);
    const size = box[1].map((v, i) => v - box[0][i]), c = box[1].map((v, i) => (v + box[0][i]) / 2), big = Math.max(...size, 0.12), high = big < 0.9 && box[1][1] < 0.6;
    this.log(`THING ${piece.name}: ${size.map(v => v.toFixed(2)).join(' x ')} m`);
    if (high) { const t = D.makePlace({ kind: 'inside', ground: { paint: 'wood' }, parts: [] }, 'x'); void t; const top = D.meshes(D.build([{ shape: 'plank', at: [0, 0.86, 0], size: [1.5, 0.05, 0.8], paint: 'wood', tint: '#7a5636' }, { shape: 'box', at: [-0.66, 0, 0.32], size: [0.08, 0.86, 0.08], paint: 'wood', mirror: true }, { shape: 'box', at: [-0.66, 0, -0.32], size: [0.08, 0.86, 0.08], paint: 'wood', mirror: true }]), { ground: 0 }); this.sc.add(top); o.group.position.y = 0.91; c[1] += 0.91; }
    const dist = big * 2.1 + 0.18, at = (a, e, k = 1) => [c[0] + Math.sin(a) * Math.cos(e) * dist * k, Math.max(0.15, c[1] + Math.sin(e) * dist * k), c[2] + Math.cos(a) * Math.cos(e) * dist * k];
    const base = { l: c, fov: 38, r: Math.max(0.8, big * 1.4), dof: dist, moveT: 0 };
    shot({ ...base, p: at(0.15, 0.3) }); shot({ ...base, p: at(-0.95, 0.5) }); shot({ ...base, p: at(1.6, 0.25) });
    const names = Object.keys(mk.moves || {}); if (piece.body) { for (const [i, m] of [['run', 0.5], ['sit', 9], ['fly', 0.5], ['swim', 0.5], ['bark', 0.8]].filter(q => names.includes(q[0])).slice(0, 2).entries()) shot({ ...base, p: at(i ? 0.7 : 1.5, 0.22), move: m[0], moveT: m[1] }); } else shot({ ...base, p: at(0.6, 0.62), move: names[0], moveT: 99 });
    const fx = Math.max(box[1][0] + 0.55, 0.6); this.man('m', 0, -fx, 0, -0.1, 0.35); shot({ p: [0.2, 1.5, 3.4], l: [-0.1, 0.95, 0], fov: 38, r: 2.5 }); }
  forDeed() { this.floorFor(); const def = piece, T = def.prop && things[def.prop.thing]; let o = null, mk = null;
    const made = DD.deed(def, def.name, things), run = made.DEEDS[def.name], rest = def.prop?.rest || [0, 0.9, 0.5];
    if (T) { mk = D.makeThing(T, T.name); o = mk({}); this.sc.add(o.group); }
    if (def.prop && rest[1] > 0.35) { const top = rest[1]; this.sc.add(D.meshes(D.build([{ shape: 'box', at: [rest[0], top - 0.05, rest[2] + 0.04], size: [0.5, 0.05, 0.34], paint: 'wood', tint: '#6e4c30' }, { shape: 'box', at: [rest[0], 0, rest[2] + 0.12], size: [0.16, top - 0.05, 0.14], paint: 'stone' }]), { ground: 0 })); }
    this.thing = o; const fig = new Figure('still1', LOOKS[0], this.log); this.sc.add(fig.o); this.f.a = fig; const a = { from: [0, 0], yaw: 0, y: 0, floor: 0, name: 'still1', thing: T ? { name: T.name, is: T.name, at: [rest[0], rest[1], rest[2]] } : undefined };
    this.run = run(fig, a); fig.run = this.run;
    if (def.partner) { const f2 = new Figure('still2', LOOKS[1], this.log); this.sc.add(f2.o); this.f.b = f2; f2.run = made.DEEDS[def.name + '_other'](f2, { from: [0, 1], yaw: Math.PI, y: 0, floor: 0, name: 'still2', with: { at: [0, 0], yaw: 0 } }); }
    const len = this.run.len, keys = (def.keys || []).map(k => +k.t || 0).filter(t => t > 0.05 && t < len - 0.05), want = def.stills || (keys.length >= 5 ? [0, 1, 2, 3, 4].map(i => keys[Math.round(i * (keys.length - 1) / 4)]) : [len * 0.1, len * 0.3, len * 0.5, len * 0.7, len * 0.92]);
    const far = def.partner ? 3.4 : 2.7, tz = def.partner ? (def.partner.at?.[1] ?? 0.9) / 2 : 0.25;
    want.slice(0, 5).forEach((t, i) => { const a1 = def.partner ? (i % 2 ? 1.75 : 1.35) : i % 2 ? 1.15 : 0.62; shot({ p: [Math.sin(a1) * far, 1.55, Math.cos(a1) * far], l: [0, 1.05, tz], fov: 38, r: 2.2, dt: t }); }); }
  begin(S) { this.S = S; this.first = 1; for (const f of Object.values(this.f)) { f.o.visible = true; f.fresh = 1; for (const c of f.cl) { c.first = true; c.had = 0; c.calm = 0; } } }
  step(t) { const S = this.S, u = S.dt === undefined ? 0 : Math.max(0, S.dt - (S.a + 0.5 - t)); U.uTime.value = 3 + t;
    for (const f of Object.values(this.f)) { const P = f.run ? f.run.pose(Math.min(u, f.run.len)) : f.P; f.step(P, 1 / 30, () => [0, 0, 0], f.floor || 0); f.face(f.run?.face ? f.run.face(u) : { lid: 0.8 }); }
    if (this.thing && this.run?.thing) { const m = this.run.thing(Math.min(u, this.run.len)); if (m?.p) { this.thing.group.position.set(...m.p); this.thing.group.quaternion.set(...(m.q || [0, 0, 0, 1])); } }
    if (this.thing && S.move) { const r = this.thing.DO[S.move]({ from: [this.thing.group.position.x, this.thing.group.position.z], y: this.thing.group.position.y, yaw: 0, state: {} }), m = r.at(Math.min(S.moveT, r.len)); if (m.p && !piece.body) { this.thing.group.userData.home ||= this.thing.group.position.clone(); this.thing.group.position.set(...m.p); } if (m.q && !piece.body) this.thing.group.quaternion.set(...m.q); this.thing.set(3 + t, piece.body ? { ...m.state, amp: m.state?.gait ? 1 : 0, phase: m.state?.gait ? 0.3 : 0 } : m.state); } else if (this.thing?.set && !this.run) { const h = this.thing.group.userData.home; if (h) this.thing.group.position.copy(h); this.thing.group.quaternion.identity(); this.thing.set(3, {}); }
    const C = this.cam; C.fov = S.fov; C.position.set(...S.p); C.lookAt(...S.l); C.updateMatrixWorld(true); C.updateProjectionMatrix(); U.uVP0.value.copy(U.uVP.value); U.uVP.value.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse.copy(C.matrixWorld).invert()); if (this.first) { U.uVP0.value.copy(U.uVP.value); this.first = 0; } }
  view() { const S = this.S; return { sh: { at: S.l, r: S.r }, dof: S.dof ? { z: S.dof, k: 25, max: 6 } : null }; }
}
