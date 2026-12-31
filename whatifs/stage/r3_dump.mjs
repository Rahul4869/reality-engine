// joints of our stage's deeds, no picture: node r3_dump.mjs out.json
import fs from 'node:fs';
const stub = () => new Proxy(function () {}, { get: (t, k) => k === 'width' ? 0 : k === 'measureText' ? () => ({ width: 100 }) : k === Symbol.toPrimitive ? () => 0 : stub(), set: () => true, apply: () => stub() });
globalThis.document = { createElement: () => ({ width: 1, height: 1, getContext: () => stub(), style: {}, addEventListener() {} }) };
const { Figure } = await import('./figure.js'); const ACT = await import('./actions.js'); const { LOOKS } = await import('./people.js');
const out = {}, V = v => v && v.isVector3 ? [v.x, v.y, v.z].map(a => +a.toFixed(4)) : null;
const walkJ = (o, pre, R) => { for (const k in o) { const v = o[k]; if (!v || typeof v !== 'object') continue; if (v.isVector3) R[pre + k] = V(v); else if (!v.isQuaternion && !Array.isArray(v) && pre.length < 12) walkJ(v, pre + k + '.', R); } return R; };
for (const [name, dx, d] of [['run', 6, 1.8], ['stop', 0, 1.2], ['reach', 0, 1.2], ['sit', 0, 1.5], ['fall', 0, 1.6], ['laugh', 0, 2.4], ['scared', 0, 1.6], ['stumble', 1, 1.6], ['hug', 0, 1.5]]) {
  try { const fig = new Figure({ ...(LOOKS.you || LOOKS.plain), k: 0.62, name: 'c', headK: 1.12 }), from = { x: 0, z: 0, yaw: Math.PI / 2 };
    const fn = ACT.DEEDS[name]({ fig, from, to: dx ? { x: dx, z: 0, yaw: Math.PI / 2 } : null, target: [1, 0.6, 0], seat: [0, 0.4, 0], seed: 1, d }); const L = [];
    for (let i = 0; i <= Math.round(Math.min(fn.total || d, 4) * 24); i++) { const P = fn(i / 24); fig.apply(P); L.push(walkJ(fig.J, '', {})); }
    out[name] = { total: fn.total, pics: L }; console.log(name, fn.total, L.length, Object.keys(L[0] || {}).length);
  } catch (e) { console.log('NO', name, String(e.stack).slice(0, 300)); } }
fs.writeFileSync(process.argv[2], JSON.stringify(out));
