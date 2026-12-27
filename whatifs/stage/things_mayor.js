// THINGS_MAYOR: the large things of the mayor's room. Each returns {root, grip, ...its moving parts} in the thing's own metres, like things_big.js, and is entered in things.js ALL the same way. Lit like the figures. See docs/CURRENT/SYSTEM.md.
import * as THREE from 'three';
import { Kit, group, dark } from './stock.js';
const kit = (o = {}) => new Kit({ fig: 1, rim: 0, line: 0.85, nosolid: true, ...o });
// mayorchair: a huge red high-backed chair on a column and a star foot, its lever on its left (+x, where the sitter's left hand falls);
// sink(k), k 0..1, lowers seat, arms and back together by 0.5 m on the telescoping column; seat() is the point one sits on, at every k
export function mayorchair(o = {}) {
  const root = group(), red = o.col || '#a52a24', redD = dark(red, 0.72), steel = '#565b62', chrome = '#9aa0ac', blk = '#26282e';
  const K = kit();
  for (let i = 0; i < 5; i++) { const a = Math.PI / 2 + i / 5 * Math.PI * 2, x = Math.sin(a), z = Math.cos(a);
    K.box(0.075, 0.05, 0.46, steel, x * 0.20, 0.055, z * 0.20, { ry: a, sh: '#3a3d42' });
    K.cyl(0.038, 0.038, 0.032, blk, x * 0.40, 0.038, z * 0.40, { rz: Math.PI / 2, ry: a, s: 12 }); }
  K.cyl(0.105, 0.13, 0.09, steel, 0, 0.045, 0, { s: 16, sh: '#3a3d42' });
  K.build(root);
  const midG = group(); root.add(midG);
  const MK = kit(); MK.cyl(0.058, 0.058, 0.32, chrome, 0, 0.18, 0, { s: 16, sh: '#6e747c' }); MK.build(midG);
  const upG = group(); root.add(upG);
  const U = kit();
  U.cyl(0.046, 0.046, 0.20, chrome, 0, 0.44, 0, { s: 16, sh: '#6e747c' });
  U.box(0.34, 0.07, 0.34, blk, 0, 0.525, 0.0);
  U.rod([0.16, 0.52, 0.12], [0.52, 0.50, 0.12], 0.014, steel, { s: 8 }).box(0.20, 0.025, 0.055, blk, 0.60, 0.50, 0.12, { rz: -0.15 }).ball(0.028, 0.028, 0.028, blk, 0.70, 0.485, 0.12, { s: 10 });
  U.box(0.68, 0.05, 0.60, redD, 0, 0.545, 0.01).box(0.64, 0.09, 0.56, red, 0, 0.575, 0.02, { sh: redD });
  U.cyl(0.055, 0.055, 0.60, red, 0, 0.60, 0.29, { rz: Math.PI / 2, s: 12, sh: redD });
  U.box(0.66, 1.06, 0.055, redD, 0, 1.16, -0.335, { rx: -0.06 });
  U.box(0.58, 1.08, 0.07, red, 0, 1.12, -0.275, { rx: -0.06, sh: redD });
  U.cyl(0.06, 0.06, 0.62, red, 0, 1.64, -0.37, { rz: Math.PI / 2, s: 14, sh: redD });
  for (const bx of [-0.18, 0, 0.18]) for (const by of [0.92, 1.12, 1.32, 1.52]) U.cyl(0.016, 0.016, 0.012, redD, bx, by, -0.236 - (by - 1.14) * 0.06, { rx: Math.PI / 2, s: 8, line: 0.4 });
  for (const s of [-1, 1]) {
    U.box(0.05, 0.36, 0.26, red, s * 0.28, 1.48, -0.24, { ry: -s * 0.5, sh: redD });
    U.box(0.055, 0.30, 0.055, redD, s * 0.355, 0.74, 0.22).box(0.055, 0.34, 0.055, redD, s * 0.355, 0.76, -0.24, { rx: 0.06 });
    U.box(0.10, 0.055, 0.56, red, s * 0.355, 0.905, 0.0, { sh: redD }).ball(0.045, 0.045, 0.045, redD, s * 0.355, 0.90, 0.28, { s: 10 });
  }
  U.build(upG);
  let cur = 0;
  const seat = k => { const q = k === undefined ? cur : Math.min(1, Math.max(0, +k || 0)); return [0, 0.62 - 0.5 * q, 0.02]; };
  const sink = k => { cur = Math.min(1, Math.max(0, +k || 0)); upG.position.y = -0.5 * cur; midG.position.y = -0.25 * cur; return seat(); };
  sink(o.sink !== undefined ? o.sink : o.k || 0);
  return { root, grip: [0.30, 1.66, -0.36], sink, seat, open: k => sink(k) };
}
