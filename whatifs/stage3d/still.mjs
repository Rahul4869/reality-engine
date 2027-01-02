// STILL: node still.mjs PIECE.json OUTDIR [MORE.json ...]   five pictures of one grown piece (a deed's things come in the further files). Only on the online machine, as draw.mjs.
import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import { spawnSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
const base = path.dirname(fileURLToPath(import.meta.url)), [file, out, ...more] = process.argv.slice(2), read = f => JSON.parse(fs.readFileSync(f, 'utf8'));
const list = [file, ...more].flatMap(f => { const d = read(f); return Array.isArray(d) ? d : d.pieces || [d]; });
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'still_')), paper = path.join(dir, 'paper.json'), words = path.join(dir, 'words.json'); fs.writeFileSync(paper, JSON.stringify({ pieces: list })); fs.writeFileSync(words, '[]');
const r = spawnSync(process.execPath, [path.join(base, 'draw.mjs'), 'out=' + out, 'scene=still_scene', 'paper=' + paper, 'words=' + words, 'at=15,75,135,195,255', 'procs=1', 'talk=1', 'limit=700', 'w=' + (process.env.W || 1280), 'h=' + (process.env.H || 720)], { stdio: 'inherit' });
process.exit(r.status || 0);
