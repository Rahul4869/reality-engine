// PEOPLE MORE: the small parts of a long film, dressed out of the bodies of people.js: each is a neighbour's build (passerLook) or one of the cast in other clothes. Loaded by paper.js; their names stand in stagerows.CAST_TEXT too.
import { LOOKS, passerLook } from './people.js';
const of = (o, name, more) => ({ ...o, twoRows: 0, tick: null, ...more, name }), D = LOOKS;
export const MORE = {
  referee: of(D.brother, 'referee', { ...{ hair: '#241c24', hairSh: '#140f16', brow: '#140f16', hairKind: 'bald', beard: null }, k: 1.0, top: null, tee: '#ffe23c', teeSh: '#c8a81c', sleeve: 0.4, legs: '#2a2440', legsSh: '#1b172c', shoe: '#2a2440', shoeSh: '#1b172c' }),
  player: of(D.brother, 'player', { top: null, tee: '#f0483c', teeSh: '#b02c28', sleeve: 0.4, legs: '#fff4e2', legsSh: '#d0c4cc', shoe: '#241c34', shoeSh: '#150f22', k: 1.06 }),
  player2: of(passerLook(13), 'player2', { hat: null, beard: null, tache: null, glasses: null, top: null, tee: '#3f8fe0', teeSh: '#2a62a8', sleeve: 0.4, legs: '#fff4e2', legsSh: '#d0c4cc', shoe: '#241c34', shoeSh: '#150f22' }),
  teacher: of(D.doctor, 'teacher', { ...{ hair: '#8a6a4a', hairSh: '#644c34', brow: '#644c34', hairKind: 'bun', hairHi: null }, glasses: { col: '#e0404a', r: 0.05 }, top: 'cardigan', col: '#c868a8', colSh: '#924478', rib: '#b0508f', ribSh: '#924478', ribLine: null, tee: '#fff4e2', teeSh: '#d8c8c0', legs: '#4a4a78', legsSh: '#323258', extra: chain }),
  mum: of(D.nina, 'mum', { hair: '#a84a2a', hairSh: '#7a2f1c', brow: '#7a2f1c', hairKind: 'tail', col: '#3fa0c0', colSh: '#28708c', trim: '#358cac', trimSh: '#205c74', button: '#fff4e2' }),
};
for (const [n, l] of Object.entries(MORE)) LOOKS[n] ||= l;
