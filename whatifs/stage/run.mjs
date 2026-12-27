// RUN: a tiny local server and one browser without a window; the page sends each frame back. node run.mjs out=DIR [scene=NAME and what the scene takes] [w= h=] [gl=swift|vk|gpu] [limit=seconds]
// The browser: CHROME=path, else Chrome, Chromium or Edge where they usually lie. gl: swift = no graphics chip needed (Linux default), vk = Mesa's Vulkan (faster, wants mesa-vulkan-drivers), gpu = this machine's own chip (Windows default).
import http from 'node:http'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { spawn } from 'node:child_process'; import { fileURLToPath } from 'node:url';
const base = path.dirname(fileURLToPath(import.meta.url)), a = Object.fromEntries(process.argv.slice(2).map(s => s.split(/=(.*)/s).slice(0, 2))), win = process.platform === 'win32';
const out = path.resolve(a.out || path.join(os.tmpdir(), 'stage_out')); fs.mkdirSync(out, { recursive: true });
const exe = [process.env.CHROME, '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(p => p && fs.existsSync(p));
if (!exe) { console.log('no browser found: set CHROME to its path'); process.exit(1); }
const GL = { swift: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'], vk: ['--use-gl=angle', '--use-angle=vulkan', '--enable-features=Vulkan', '--disable-vulkan-surface', '--ignore-gpu-blocklist'], gpu: [] }[a.gl || (win ? 'gpu' : 'swift')];
const TYPES = { '.js': 'text/javascript', '.html': 'text/html' }; let n = 0, t0 = 0, tl = 0, child, bad = 0, ended = false;
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'stage_'));
function end() { if (ended) return; ended = true; const s = (tl - t0) / 1000; if (!n) bad = 1; console.log(`frames ${n}, seconds ${s.toFixed(1)}, a frame ${(s / Math.max(n - 1, 1)).toFixed(3)}`);
  if (win) spawn('taskkill', ['/PID', String(child.pid), '/T', '/F'], { stdio: 'ignore' }).on('close', () => process.exit(bad)); else { try { process.kill(-child.pid, 'SIGKILL'); } catch {} setTimeout(() => process.exit(bad), 300); } }
const srv = http.createServer((q, r) => { const u = new URL(q.url, 'http://x');
  if (q.method === 'POST') { const b = []; q.on('data', d => b.push(d)); q.on('end', () => { const B = Buffer.concat(b); r.end('ok');
    if (u.pathname === '/frame') { fs.writeFileSync(path.join(out, path.basename(u.searchParams.get('n'))), B); n++; t0 ||= Date.now(); tl = Date.now(); }
    else if (u.pathname === '/log') console.log('PAGE', B.toString().slice(0, 1500)); else if (u.pathname === '/err') { console.log('ERR', B.toString().slice(0, 3000)); bad = 1; end(); } else if (u.pathname === '/done') end(); }); return; }
  const f = u.pathname.startsWith('/three/') ? path.join(base, 'node_modules', 'three', u.pathname.slice(7)) : path.join(base, u.pathname); if (!path.resolve(f).startsWith(base) || !fs.existsSync(f)) { r.statusCode = 404; return r.end(); }
  r.setHeader('content-type', TYPES[path.extname(f)] || 'application/octet-stream'); r.setHeader('cache-control', 'no-store'); r.end(fs.readFileSync(f)); });
srv.listen(0, '127.0.0.1', () => { const { port } = srv.address();
  child = spawn(exe, ['--headless=new', '--no-sandbox', `--user-data-dir=${prof}`, '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--disable-dev-shm-usage', '--mute-audio', '--window-size=400,300', ...(win ? ['--edge-skip-compat-layer-relaunch'] : []), ...GL, `http://127.0.0.1:${port}/page.html?${new URLSearchParams(a)}`], { stdio: 'ignore', detached: !win });
  child.on('exit', () => setTimeout(() => { if (!ended) { console.log('the browser left early'); bad = 1; end(); } }, 1500)); setTimeout(() => { if (!ended) { console.log('time limit'); bad = 1; end(); } }, (+a.limit || 300) * 1000); });
