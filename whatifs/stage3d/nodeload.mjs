// The kit's browser files read by plain node (no browser, no drawing): 'three' comes from ../stage/node_modules, the .js files are modules, a canvas that paints nothing stands in.  node --import ./nodeload.mjs file.mjs
import { register } from 'node:module';
const THREE_URL = new URL('../stage/node_modules/three/build/three.module.js', import.meta.url).href, HERE = new URL('./', import.meta.url).href;
register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, next) { if (s === 'three') return { url: ${JSON.stringify(THREE_URL)}, format: 'module', shortCircuit: true }; const r = await next(s, c); return r.url.startsWith(${JSON.stringify(HERE)}) && r.url.endsWith('.js') ? { ...r, format: 'module' } : r; }
export async function load(u, c, next) { return next(u, u.startsWith(${JSON.stringify(HERE)}) && u.endsWith('.js') ? { ...c, format: 'module' } : c); }`), import.meta.url);
const pen = () => new Proxy({}, { get: (t, k) => k === 'getImageData' || k === 'createImageData' ? (x, y, w, h) => ({ data: new Uint8ClampedArray((w * (h ?? y) || x * y) * 4).fill(128) }) : k === 'measureText' ? s => ({ width: String(s).length * 20 }) : /Gradient$/.test(String(k)) ? () => ({ addColorStop() {} }) : () => {}, set: () => true });
globalThis.document ||= { createElement: () => ({ width: 0, height: 0, getContext: pen }) };
