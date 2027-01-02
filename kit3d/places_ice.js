// PLACES and THINGS of the first scene in the form of the contract (PAPER.md, section 5). The spots stand in lists.json, where the writer and the checker read them too.
import * as THREE from 'three';
import { place, rifle, bolt, bag, KERB, FLOOR } from './place_ice.js';
export const PLACES = { ice_street: () => { const p = place(); p.today.visible = false; return { group: p.root, ground: x => Math.abs(x) > KERB + 0.05 ? FLOOR : 0, light: { window: { key: [0.66, 0.42, -0.62] } } }; } };
const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const THINGS = {
  bag: () => { const g = new THREE.Group(); g.add(bag()); return { group: g }; },
  // the bolt moves on the rifle: state = [back, turned up]
  rifle: () => { const g = new THREE.Group(), b = bolt(); g.add(rifle(), b); b.matrixAutoUpdate = false; return { group: g, held: 1, muzzle: [0, 0.03, 0.80], scope: [0, 0.082, 0.235], port: [-0.03, 0.05, -0.01], set: (t, s = [0, 0]) => { b.matrix.makeTranslation(0, 0.030, -0.085 * s[0]).multiply(new THREE.Matrix4().makeRotationZ(-1.05 * s[1])); } }; } };
