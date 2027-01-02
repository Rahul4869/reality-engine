// CROWDS: 0..: what each picture shows is in P
import * as THREE from 'three';
import { mats, geo, thing, U } from './paint.js';
import { Hard } from './sdf.js';
import { Crowd } from './crowd.js';
const ST = +new URLSearchParams(location.search).get('stress') || 0; // how many bodies does one picture bear
const P = ST ? [['fans', ST, 'cheer', 2], ['fans', ST, 'cheer', 1]] : [['street', 12, 'stand', 0], ['fans', 60, 'cheer', 1], ['fans', 200, 'cheer', 2], ['court', 40, 'stand', 0], ['court', 40, 'kneel', 0], ['soldiers', 30, 'guard', 1], ['street', 40, 'walk', 1], ['street', 40, 'fear', 0], ['fans', 120, 'clap', 1]];
export const PRE = 0, SHOTS = P.map((p, i) => ({ n: p[0] + p[2], i, a: i * 2 / 30, b: (i + 1) * 2 / 30 }));
export class World { constructor(log) { this.log = log; this.sc = new THREE.Scene(); this.cam = new THREE.PerspectiveCamera(30, 16 / 9, .05, 1500); const g = new Hard(); g.quad([-90, 0, 90], [90, 0, 90], [90, 0, -90], [-90, 0, -90], [.52, .50, .46], 5); const o = thing(geo([g.done()]), mats({}, {}, { noink: 1, nosh: 1 })); o.userData.nosh = 1; this.sc.add(o); }
  begin(S) { if (this.C) this.sc.remove(this.C.o); const [kind, n, act] = P[S.i]; this.C = new Crowd({ n, full: ST ? +(new URLSearchParams(location.search).get('full') || ST) : undefined, kind, acts: [act], seed: 3 + S.i, act: act === 'walk' || act === 'guard' ? act : 'stand', rise: act === 'cheer' && n > 100 ? .34 : 0 }); if (act !== 'walk') this.C.act(act, 0); this.sc.add(this.C.o); this.S = S; this.log(`crowd ${kind} ${n}: ${this.C.ms | 0} ms`); }
  step(t) { const j = Math.round(t * 30) - this.S.i * 2, v = P[this.S.i][3], C = this.cam, tt = 1.6 + j * .4, [p, l] = [[[.6, 1.6, 5.2], [0, 1.2, -1]], [[1.5, 2.1, 7], [0, 1.1, -3]], [[2, 3.0, 13], [0, 2.6, -5]]][v]; C.position.set(...p); C.lookAt(...l); C.updateMatrixWorld(true); C.updateProjectionMatrix(); U.uVP.value.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse.copy(C.matrixWorld).invert()); U.uVP0.value.copy(U.uVP.value); this.C.step(tt, C.position); if (!j) this.log(`triangles ${this.C.triangles() | 0}`); }
  view() { return { sh: { at: [0, 1, -2], r: 7 }, dof: null, mb: 1 }; } }
