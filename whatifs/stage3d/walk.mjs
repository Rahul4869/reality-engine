// WALK: node walk.mjs PAPER.json WORDS.json OUT.json. The paper walked in numbers for its sounds (sound_list.mjs), without a browser: three.js comes from the stage's packages and a canvas that draws nothing stands in for the page's.
import { registerHooks } from 'node:module'; import { pathToFileURL, fileURLToPath } from 'node:url'; import path from 'node:path';
const three = pathToFileURL(path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'stage', 'node_modules', 'three', 'build', 'three.module.js')).href;
registerHooks({ resolve: (s, c, next) => s === 'three' ? { url: three, shortCircuit: true } : next(s, c) });
globalThis.document = { createElement: () => ({ width: 0, height: 0, getContext: () => new Proxy({}, { get: (t, k) => k === 'getImageData' ? (x, y, w, h) => ({ data: new Uint8ClampedArray(w * h * 4).fill(128) }) : () => {}, set: () => true }) }) };
await import('./sound_list.mjs');
