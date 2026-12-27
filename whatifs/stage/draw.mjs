// DRAW: a scene of a film from its paper. node draw.mjs paper=FILE.json out=DIR [from=first frame] [to=one past the last] [procs=2] [gl=vk|swift|gpu] [w= h=] [limit=seconds] [scene=paper]
// paper = {"fps", "frames", "place", "shots": [...]} (whatifs/comicstage.py writes it); frame n is out/f00000.jpg and so on. The page (scene=paper: paper.js) fetches it as /paper.json.
// The drawing engine of a machine without a graphics chip dies now and then (measured 26 Dec 2026: 7 of 36 runs) and would hand out black frames: a browser that loses it, gets the slow one or stands still is started again two frames before.
// The last line is JSON: {"frames", "missing", "restarts", "black", "seconds"}; notes the page sends (/note) lie in out/notes.json. Exit 1 when a frame is missing.
import http from 'node:http'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { spawn, spawnSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
import { diveCuts, DIVE_FRAMES } from './shot.js';
const base = path.dirname(fileURLToPath(import.meta.url)), a = Object.fromEntries(process.argv.slice(2).map(s => s.split(/=(.*)/s).slice(0, 2))), win = process.platform === 'win32', text = fs.readFileSync(a.paper, 'utf8'), paper = JSON.parse(text);
const A = +a.from || 0, Z = a.to ? +a.to : paper.frames, P = Math.max(1, Math.min(+a.procs || 2, Z - A)), TRIES = 12, STILL_MS = 90000, out = path.resolve(a.out); fs.mkdirSync(out, { recursive: true });
const exe = [process.env.CHROME, '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(p => p && fs.existsSync(p));
if (!exe) { console.log('no browser found: set CHROME to its path'); process.exit(1); }
// THE DIVE: the page mixes the two pictures at such a cut, so each side it needs is drawn first as a still of its own paper (bare=1), by this same file: one scene, two and the cloud go alike. A side whose way is not clear leaves no still.
const stills = fs.mkdtempSync(path.join(os.tmpdir(), 'dive_')), dived = new Set(), asked = a.at ? a.at.split(',').map(Number) : Array.from({ length: Z - A }, (_, k) => A + k);
if (!a.bare) for (const c of diveCuts(paper)) { if (!asked.some(n => n >= c.at - DIVE_FRAMES && n < c.at + DIVE_FRAMES)) continue; for (let n = c.at - DIVE_FRAMES; n < c.at + DIVE_FRAMES; n++) dived.add(n);
  for (const [side, here] of [['from', c.out !== null], ['to', c.in !== null]]) {
    if (here && (c.out === null || c.in === null)) continue;      // of two scene files only the other one's picture is wanted
    const p = here ? paper : c.paper, n = here ? (side === 'from' ? c.at - 1 : c.at) : side === 'from' ? p.frames - 1 : 0, dir = path.join(stills, `${c.at}_${side}`), sheet = `${dir}.json`; fs.writeFileSync(sheet, JSON.stringify(p));
    const r = spawnSync(process.execPath, [fileURLToPath(import.meta.url), ...process.argv.slice(2).filter(s => !/^(paper|out|from|to|at|procs)=/.test(s)), `paper=${sheet}`, `out=${dir}`, `at=${n}`, 'procs=1', 'bare=1'], { encoding: 'utf8' });
    let got; try { got = JSON.parse(r.stdout.trim().split('\n').pop()); } catch {} if (!got || got.missing) throw new Error(`the still of a dive is missing: ${got?.why || r.stderr || r.stdout}`);
    if (JSON.parse(fs.readFileSync(path.join(dir, 'notes.json'))).dive?.[n]) fs.copyFileSync(path.join(dir, `f${String(n).padStart(5, '0')}.jpg`), path.join(stills, `s${c.at}_${side}.jpg`));
  } }
const kind = a.gl || (win ? 'gpu' : 'vk'), GL = { swift: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'], vk: ['--use-gl=angle', '--use-angle=vulkan', '--enable-features=Vulkan', '--disable-vulkan-surface', '--ignore-gpu-blocklist'], gpu: [] }[kind];
const TYPES = { '.js': 'text/javascript', '.html': 'text/html' }, seen = new Set(), notes = {}, t0 = Date.now(); let restarts = 0, bad = '', port = 0, over = false;
const W = Array.from({ length: P }, (_, i) => { const s = A + Math.round(i * (Z - A) / P); return { i, g: 0, first: s, at: s, end: A + Math.round((i + 1) * (Z - A) / P), kid: null, busy: true, t: 0 }; });
const kill = w => { if (!w.kid) return; try { win ? spawn('taskkill', ['/PID', String(w.kid.pid), '/T', '/F'], { stdio: 'ignore' }) : process.kill(-w.kid.pid, 'SIGKILL'); } catch {} };
function start(w) { w.g++; w.t = Date.now(); const q = new URLSearchParams({ scene: 'paper', ...a, b: w.i, g: w.g, from: w.at, to: w.end }); q.delete('paper'); q.delete('out');
  w.kid = spawn(exe, ['--headless=new', '--no-sandbox', `--user-data-dir=${fs.mkdtempSync(path.join(os.tmpdir(), 'draw_'))}`, '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--disable-dev-shm-usage', '--disable-gpu-watchdog', '--mute-audio', '--window-size=400,300', ...(win ? ['--edge-skip-compat-layer-relaunch'] : []), ...GL, `http://127.0.0.1:${port}/page.html?${q}`], { stdio: 'ignore', detached: !win }); }
function again(w, why) { if (over) return; restarts++; kill(w); console.log(`browser ${w.i} starts again at frame ${w.at}: ${why}`); if (w.g > TRIES) return end('too many starts'); start(w); }
function end(why = '') { if (over) return; over = true; W.forEach(kill); bad = why; const want = a.at ? a.at.split(',').map(Number) : Array.from({ length: Z - A }, (_, k) => A + k), missing = want.filter(k => !seen.has(k)).length, name = k => path.join(out, `f${String(k).padStart(5, '0')}.jpg`);
  const black = want.filter(k => seen.has(k) && !dived.has(k) && !a.bare && fs.statSync(name(k)).size < 14000).length; fs.writeFileSync(path.join(out, 'notes.json'), JSON.stringify(notes)); // an empty full HD picture is a file of about 12,500 bytes; code looks again at the film itself (comiccheck); in a dive one thing fills the picture or two are mixed: a small file too
  console.log(JSON.stringify({ frames: seen.size, missing, restarts, black, seconds: +((Date.now() - t0) / 1000).toFixed(1), why: bad })); setTimeout(() => process.exit(missing ? 1 : 0), 400); }
http.createServer((q, r) => { const u = new URL(q.url, 'http://x'), f = u.pathname.startsWith('/three/') ? path.join(base, 'node_modules', 'three', u.pathname.slice(7)) : path.join(base, u.pathname);
  if (q.method === 'POST') { const b = []; q.on('data', d => b.push(d)); q.on('end', () => { r.end('ok'); const w = W[+u.searchParams.get('b')], B = Buffer.concat(b); if (!w || +u.searchParams.get('g') !== w.g || over) return; w.t = Date.now();
      if (u.pathname === '/frame') { const n = path.basename(u.searchParams.get('n')), k = +n.slice(1, 6); fs.writeFileSync(path.join(out, n), B); seen.add(k); w.at = k + 1; }
      else if (u.pathname === '/note') { for (const [k, v] of Object.entries(JSON.parse(B.toString()))) notes[k] = { ...notes[k], ...v }; }
      else if (u.pathname === '/lost') { w.at = Math.max(w.first, w.at - 2); again(w, 'its drawing engine was lost'); }
      else if (u.pathname === '/log') { const s = B.toString(); console.log(s.slice(0, 400)); if (kind === 'vk' && s.startsWith('GPU') && /SwiftShader/.test(s)) again(w, 'it had the slow engine'); }
      else if (u.pathname === '/err') { const s = B.toString().slice(0, 1500); if (w.why === s) end(s); else { w.why = s; again(w, s); } }      // the same fault twice is a fault of the paper or the code: no use in trying on
      else if (u.pathname === '/done') { w.busy = false; kill(w); if (W.every(x => !x.busy)) end(); } }); return; }
  if (u.pathname === '/paper.json') { r.setHeader('content-type', 'application/json'); return r.end(text); }
  if (u.pathname.startsWith('/still/')) { const t = path.join(stills, path.basename(u.pathname)); if (!fs.existsSync(t)) { r.statusCode = 404; return r.end(); } return r.end(fs.readFileSync(t)); }
  if (u.pathname === '/font') { const t = [process.env.STAGE_FONT, path.join(base, '..', '..', 'fonts', 'Anton-Regular.ttf')].find(p => p && fs.existsSync(p)); if (!t) { r.statusCode = 404; return r.end(); } return r.end(fs.readFileSync(t)); }
  if (!path.resolve(f).startsWith(base) || !fs.existsSync(f)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', TYPES[path.extname(f)] || 'application/octet-stream'); r.end(fs.readFileSync(f)); }).listen(0, '127.0.0.1', function () { port = this.address().port; W.forEach(start); });
setInterval(() => W.forEach(w => { if (w.busy && Date.now() - w.t > STILL_MS) again(w, 'it stood still'); }), 5000); setTimeout(() => end('time limit'), (+a.limit || 5000) * 1000);
