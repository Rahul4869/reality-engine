// SEEN: node seen.mjs PAPER.json WORDS.json. Before anything is drawn: every shot's camera is walked in numbers (camsafe.js), and a shot whose named person or thing stays hidden longer than
// 0.3 s from every side is refused with its number. Prints "MEND shot N: ..." lines and ends red, as check.py does.
import './nodeload.mjs';
import fs from 'node:fs'; import { dirname } from 'node:path'; import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url)) + '/', rd = p => JSON.parse(fs.readFileSync(p)), [pp, ww] = process.argv.slice(2);
globalThis.READ = n => rd(here + n); globalThis.PAPER = rd(pp); globalThis.WORDS = rd(ww);
const say = console.log; console.log = () => {};
const P = await import('./player.js'), w = new P.World(() => {}), bad = [];
for (const [i, S] of P.SHOTS.entries()) {
  try { w.begin(S); w.shotCam(S); } catch (e) { bad.push(`shot ${i + 1}: it cannot be filmed (${String(e.message).slice(0, 100)})`); continue; }
  if (S.hidden > 0.3) bad.push(`shot ${i + 1}: ${[S.cam?.on ?? S.people?.[0]].flat().join(' and ')} is hidden for ${S.hidden.toFixed(1)} s by a wall, a thing or a body, from every side: put them in a free spot, or choose another "on".`);
}
for (const b of bad) say('MEND ' + b);
say(bad.length + ' to mend'); process.exit(bad.length ? 1 : 0);
