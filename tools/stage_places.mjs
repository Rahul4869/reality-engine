// THE CATALOGUE of the stage's sets: node tools/stage_places.mjs [out=<file>] loads every whatifs/stage/place_*.js with a stand-in for the canvas (as check.mjs does, no browser) and writes whatifs/stage/places.json:
// {name: {spots: {spot: what stands there or ""}, xy, seat: {spot: [x,y,z] where the sitter lands}, put_xy, walls_xy, things, put, walls, lights, kind, inside?}}. The writer's side (whatifs/stagerows.py) reads it, so it is told only what can be drawn. Run it after a set changes (npm ci in whatifs/stage once).
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const stage = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'whatifs', 'stage');
const arg = Object.fromEntries(process.argv.slice(2).map(s => s.split(/=(.*)/s).slice(0, 2)));
// where each set is: a set that is not named here stops the tool
const KIND = { airport: 'inside', bathroom: 'inside', bedroom: 'inside', bus: 'vehicle', canteen: 'inside', car: 'vehicle', classroom: 'inside', coffee: 'inside', field: 'outside', hall: 'inside', hill: 'outside', hospital: 'inside', kitchen: 'inside', livingroom: 'inside', mayor: 'inside', office: 'inside', park: 'outside', restaurant: 'inside', rooftop: 'outside', runway: 'outside', shop: 'inside', square: 'outside', street: 'outside' };
const stub = () => new Proxy(function () {}, { get: (t, k) => k === 'width' ? 0 : k === 'measureText' ? () => ({ width: 100 }) : k === Symbol.toPrimitive ? () => 0 : stub(), set: () => true, apply: () => stub() });
globalThis.document = { createElement: () => ({ width: 1, height: 1, getContext: () => stub(), style: {}, addEventListener() {} }) };
const names = fs.readdirSync(stage).filter(f => /^place_[a-z_]+\.js$/.test(f)).map(f => f.slice(6, -3)).sort(), out = {};
const sorted = o => Object.keys(o || {}).sort();
for (const n of names) {
  if (!KIND[n]) throw new Error(`the set ${n} has no kind in tools/stage_places.mjs`);
  const { place } = await import(pathToFileURL(path.join(stage, `place_${n}.js`)).href), K = place();
  const xyz = v => (Array.isArray(v) ? v : [v.x || 0, v.y || 0, v.z || 0]).map(x => Math.round((x || 0) * 100) / 100);
  out[n] = { spots: Object.fromEntries(Object.entries(K.spots).map(([s, v]) => [s, String(v.what || '')])), xy: Object.fromEntries(Object.entries(K.spots).map(([s, v]) => [s, [Math.round((v.x || 0) * 100) / 100, Math.round((v.z || 0) * 100) / 100]])),
    seat: Object.fromEntries(Object.entries(K.spots).filter(([, v]) => v.seat).map(([s, v]) => [s, xyz(v.seat)])), put_xy: Object.fromEntries(Object.entries(K.put || {}).map(([s, v]) => [s, xyz(v)])), walls_xy: Object.fromEntries(Object.entries(K.walls || {}).map(([s, v]) => [s, xyz(v)])),
    things: sorted(K.things), put: sorted(K.put), walls: sorted(K.walls),
    lights: [...new Set(['day', 'evening', 'night', ...(K.states || []), ...(/weather\(o\)/.test(fs.readFileSync(path.join(stage, `place_${n}.js`), 'utf8')) ? ['rain'] : [])])], kind: KIND[n],
    ...(K.inside ? { inside: K.inside.map(v => Math.round(v * 1000) / 1000) } : {}) };
}
fs.writeFileSync(arg.out || path.join(stage, 'places.json'), '{\n' + names.map(n => `${JSON.stringify(n)}: ${JSON.stringify(out[n])}`).join(',\n') + '\n}\n');
console.log(`${names.length} sets written`);
