// COVER: a film's cover, a picture of its own (not a frame of the film): two faces close to the lens, one thing between them, its words lettered on it. 1280 x 720.
// node draw.mjs paper=FILE out=DIR to=1 w=1280 h=720 scene=cover. paper = {"fps", "frames": 1, "cover": {hero, other, hero_face, other_face, thing, words, wall, zoom?, gap?, up?, plain?}} (whatifs/clickrules.py).
// The note of the picture: {"cover": {faces: [[x0,y0,x1,y1], [..]], words, thing, cap_px, apart_m}}, in pixels of the picture: the check measures the drawn picture by them.
import * as THREE from 'three';
import { U } from './ink.js'; import { V } from './shapes.js'; import { person } from './people.js'; import { FACES } from './face.js';
import { sun, aim, stand } from './look.js'; import { font } from './insert.js';

const INK = '#170f1c', PAPER = '#fff3cf', YELLOW = '#ffd23f', RED = '#d8402b';
const NAMES = { hero: 'you', he: 'you', boss: 'grubb' }, FACE = { sly: 'sly', calm: 'proud', angry: { base: 'angry', o: 0.30, t: 0.8, w: 0.046 }, scared: 'scared', surprised: 'wide', love: 'grin' };
// what the other's hands do, by feeling, beside the head: [hand, where in the head's own frame, how the fingers point, curl]; 'L' is the outer hand of the one on the right
const FIST = [0.8, 1, 1, 1, 1], OPEN = [0.1, 0.05, 0.05, 0.08, 0.1];
const HANDS = { angry: [['L', [0.25, 0.04, 0.12], [-0.15, 1, 0], FIST]], scared: [['L', [0.20, 0.02, 0.11], [-0.25, 1, 0], OPEN]], surprised: [['L', [0.24, 0.09, 0.10], [0.25, 1, 0], OPEN]], love: [['L', [0.05, -0.14, 0.20], [-0.7, 0.7, 0], OPEN], ['R', [-0.05, -0.14, 0.20], [0.7, 0.7, 0], OPEN]] };
const BIG = 0.60;      // the bigger face's share of the height the camera aims at

function slab(g, x, y, w, h, r, fill, line = 9) { g.fillStyle = 'rgba(23,15,28,.30)'; g.beginPath(); g.roundRect(x + 12, y + 14, w, h, r); g.fill(); g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = fill; g.fill(); g.lineWidth = line; g.strokeStyle = INK; g.lineJoin = 'round'; g.stroke(); }

// the words, on one, two or three lines: whichever letters them largest. Returns their box and the height of a capital letter
function write(g, text, x, y, w, h) {
  const all = String(text).split(' '); let best = null;
  const splits = (from, k) => k === 1 ? [[all.slice(from).join(' ')]] : Array.from({ length: all.length - from - k + 1 }, (_, i) => splits(from + i + 1, k - 1).map(rest => [all.slice(from, from + i + 1).join(' '), ...rest])).flat();
  g.font = font(100); const unit = g.measureText('H').actualBoundingBoxAscent / 100;
  for (let k = 1; k <= Math.min(3, all.length); k++) for (const lines of splits(0, k)) { const px = Math.min(300, 100 * w / Math.max(...lines.map(l => g.measureText(l).width)), h / (unit * (1 + 1.24 * (k - 1)))); if (!best || px > best.px * 1.02) best = { px, lines }; }
  g.font = font(Math.floor(best.px)); g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.fillStyle = INK;
  const cap = g.measureText('H').actualBoundingBoxAscent, step = cap * 1.24, top = y - (step * (best.lines.length - 1) + cap) / 2; let wide = 0;
  best.lines.forEach((l, i) => { g.fillText(l, x, top + cap + i * step); wide = Math.max(wide, g.measureText(l).width); });
  return { box: [x - wide / 2, top, x + wide / 2, top + step * (best.lines.length - 1) + cap], cap };
}

// the thing between the faces, in the room x .. x + w, y .. y + h; its words stand on it
const THING = {
  note(g, C, x, y, w, h) { slab(g, x, y, w, h, 14, C.plain ? '#ffffff' : YELLOW); g.fillStyle = RED; g.beginPath(); g.arc(x + w / 2, y + 4, 18, 0, 7); g.fill(); g.lineWidth = 7; g.strokeStyle = INK; g.stroke(); return write(g, C.words, x + w / 2, y + h / 2 - 8, w - 34, h - 104); },
  clock(g, C, x, y, w, h) { const r = Math.min(w / 2 - 8, h * 0.155), cx = x + w / 2, cy = y + r + 6; g.beginPath(); g.arc(cx, cy, r, 0, 7); g.fillStyle = PAPER; g.fill(); g.lineWidth = 16; g.strokeStyle = INK; g.stroke(); for (let i = 0; i < 12; i++) { g.save(); g.translate(cx, cy); g.rotate(i * Math.PI / 6); g.fillStyle = INK; g.fillRect(-4, -r * 0.88, 8, i % 3 ? r * 0.1 : r * 0.2); g.restore(); }
    for (const [a, l, wd, c] of [[0.98, r * 0.5, 14, INK], [0.997, r * 0.78, 10, RED]]) { g.save(); g.translate(cx, cy); g.rotate(a * 2 * Math.PI); g.fillStyle = c; g.fillRect(-wd / 2, -l, wd, l + 10); g.restore(); }
    const top = cy + r + 18; slab(g, x, top, w, y + h - top, 14, C.plain ? '#ffffff' : YELLOW); return write(g, C.words, cx, (top + y + h) / 2 - 10, w - 30, y + h - top - 40); },
  phone(g, C, x, y, w, h) { slab(g, x, y, w, h, 46, '#2a2d3d'); g.beginPath(); g.roundRect(x + 18, y + 40, w - 36, h - 80, 22); g.fillStyle = C.plain ? '#ffffff' : YELLOW; g.fill(); return write(g, C.words, x + w / 2, y + h / 2 - 8, w - 66, h - 140); },
  money(g, C, x, y, w, h) { const top = y + h * 0.34; for (const [a, dy] of [[-0.13, 0], [0.10, 14]]) { g.save(); g.translate(x + w / 2, y + h * 0.22 + dy); g.rotate(a); slab(g, -w * 0.42, -h * 0.17, w * 0.84, h * 0.34, 10, '#5fb574', 7); g.beginPath(); g.arc(0, 0, h * 0.09, 0, 7); g.fillStyle = PAPER; g.fill(); g.lineWidth = 6; g.stroke(); g.restore(); }
    slab(g, x, top, w, y + h - top, 14, C.plain ? '#ffffff' : YELLOW); return write(g, C.words, x + w / 2, (top + y + h) / 2 - 12, w - 30, y + h - top - 48); },
  calendar(g, C, x, y, w, h) { slab(g, x, y + 20, w, h - 20, 18, C.plain ? '#ffffff' : PAPER); g.beginPath(); g.roundRect(x + 6, y + 26, w - 12, h * 0.2, 14); g.fillStyle = RED; g.fill(); for (const k of [0.25, 0.75]) slab(g, x + w * k - 14, y, 28, 66, 14, '#c9d2dc', 7); return write(g, C.words, x + w / 2, y + h * 0.62, w - 34, h * 0.62); },
};
const kind = t => /clock|watch|time|timer|hour|second/.test(t) ? 'clock' : /phone|screen|remote/.test(t) ? 'phone' : /money|coin|cash|salary|rupee|dollar/.test(t) ? 'money' : /calendar|day|date|year/.test(t) ? 'calendar' : 'note';
const heart = (g, x, y, s) => { g.beginPath(); g.moveTo(x, y + s * 0.9); g.bezierCurveTo(x - s * 1.5, y - s * 0.1, x - s * 0.6, y - s * 1.1, x, y - s * 0.3); g.bezierCurveTo(x + s * 0.6, y - s * 1.1, x + s * 1.5, y - s * 0.1, x, y + s * 0.9); g.fillStyle = RED; g.fill(); g.lineWidth = 6; g.strokeStyle = INK; g.stroke(); };

export async function film(R, W, H, grab, q, log, note = () => {}) {
  const C = (await (await fetch('/paper.json')).json()).cover, sc = new THREE.Scene(), L = sun(sc, 2048), cam = new THREE.PerspectiveCamera(20, W / H, 0.05, 50);
  try { const f = new FontFace('Stage', 'url(/font)'); await f.load(); document.fonts.add(f); } catch { log('no Anton font: the words are lettered in the stand-in'); }
  // the wall: one calm colour, lighter behind the thing and darker to the corners, so the two stand off it
  const wall = C.wall || '#2f8f9d', back = document.createElement('canvas'); back.width = 640; back.height = 360; { const g = back.getContext('2d'), shade = (to, k) => '#' + new THREE.Color(wall).lerp(new THREE.Color(to), k).getHexString(THREE.SRGBColorSpace), r = g.createRadialGradient(320, 150, 20, 320, 170, 400); r.addColorStop(0, shade('#ffffff', 0.20)); r.addColorStop(0.45, wall); r.addColorStop(1, shade('#000000', 0.22)); g.fillStyle = r; g.fillRect(0, 0, 640, 360); }
  const sky = new THREE.CanvasTexture(back); sky.colorSpace = THREE.NoColorSpace; sc.background = sky;
  const look = n => NAMES[n] || n, mine = look(C.hero), theirs = look(C.other) === mine ? 'lady' : look(C.other);
  const men = [person(mine), person(theirs)], faces = [C.hero_face, C.other_face].map((n, i) => { const f = FACE[n] || (i ? 'scared' : 'sly'); return typeof f === 'string' ? FACES[f] : f; });
  const holds = men.map((f, i) => { f.seed = 0.4 + i * 1.7; const g = new THREE.Group(); g.add(f.root); sc.add(g); return g; });
  // the thing: a flat card drawn on its own and stood in the room between the two, so a hand can hold it
  const PAD = 30, flat = document.createElement('canvas'), tex = new THREE.CanvasTexture(flat); tex.colorSpace = THREE.NoColorSpace;
  const card = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, transparent: true, alphaTest: 0.02 })); sc.add(card);
  const camY = 1.5, ZC = 0.20; let half = 0.42, d = 3.2, spot = null, ppmC = 1; const want = 470 + (C.gap || 0), share = BIG * Math.min(C.zoom || 1, 1.2);
  const lens = () => { cam.position.set(0, camY, d); cam.lookAt(0, camY, 0); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true); };
  const at = (sx, sy, z) => [(sx - W / 2) / ppmC, camY - (sy - H / 2) / ppmC, z];      // a point of the picture, at the card's depth
  // the two stand turned a little to each other, both looking out of the picture; their hands say what they feel
  const pose = () => men.forEach((f, i) => {
    const x = (i ? 1 : -1) * half, Q = stand({ x, z: i ? 0.03 : 0, yaw: i ? -0.28 : 0.28 }); Q.face = faces[i]; Q.hr = i ? -0.07 : 0.07; Q.lean = 0.06;
    if (i) for (const [s, p, dir, curl] of (C.hands === false ? [] : HANDS[C.other_face] || [])) { Q['h' + s] = [{ w: 1, rel: 'head', p, dir, nor: [0, 0, s === 'L' && C.other_face === 'angry' ? 1 : -1], pole: [0.5, -1, 0.1] }]; Q['g' + s] = { curl, spread: curl === OPEN ? 0.5 : 0 }; }
    else if (spot && C.hands !== false) { const h = at(spot[0] - 34, spot[3] + 24, ZC + 0.05); h[1] -= holds[i].position.y; Q.hL = [{ w: 1, p: h, dir: [0.95, 0.22, 0.1], nor: [0, 0, -1], pole: [0.7, -0.8, -0.2] }]; Q.gL = { curl: [0.3, 0.45, 0.5, 0.55, 0.6] }; }
    f.reset(); for (let k = 0; k < 60; k++) f.sim(Q, 0.01); f.eye = V(0, camY, d); f.root.visible = true; f.apply(Q); });
  // the box of a head on the picture, by every point of it: chin, ears, hair
  const box = f => { sc.updateMatrixWorld(true); const b = [1e9, 1e9, -1e9, -1e9], v = new THREE.Vector3(); f.head.traverseVisible(m => { const P = m.isMesh && m.geometry.attributes.position; if (!P) return; for (let k = 0; k < P.count; k++) { v.fromBufferAttribute(P, k).applyMatrix4(m.matrixWorld).project(cam); const x = (v.x + 1) / 2 * W, y = (1 - v.y) / 2 * H; b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); } }); return b; };
  const perM = z => H / (2 * (d - z) * Math.tan(cam.fov * Math.PI / 360));      // pixels of the picture to a metre at the depth z
  const room = B => { const x0 = Math.max(B[0][2] + 14, 0.20 * W), x1 = Math.min(B[1][0] - 14, 0.80 * W), tw = Math.max(x1 - x0, 260), tx = (x0 + x1) / 2 - tw / 2, ty = H * 0.34 - (C.up || 0); return [tx, ty, tx + tw, ty + H * 0.57]; };
  let B;
  for (let n = 0; n < 8; n++) {
    lens(); pose(); B = men.map(box);
    const tall = Math.max(...B.map(b => b[3] - b[1])) / H; d *= tall / share; lens(); B = men.map(box);
    B.forEach((b, i) => { holds[i].position.y += ((b[1] + b[3]) / 2 - (0.43 * H - (C.up || 0))) / perM(0); });      // both faces in the upper middle, the short one lifted to the tall
    half = Math.max(0.2, half + (want - (B[1][0] - B[0][2])) / perM(0) / 2);
    spot = room(B); ppmC = perM(ZC);
  }
  lens(); pose(); B = men.map(box); spot = room(B); ppmC = perM(ZC); pose(); B = men.map(box);
  const apart = (B[1][0] - B[0][2]) / perM(0);
  U.uPx.value = 8; U.uPxRoom.value = 4; aim(L, [-0.45, 0.7, 0.75], { p: [0, camY, d], look: [0, camY, 0], fov: cam.fov }, W / H);
  const [tx, ty, x1, y1] = spot, tw = x1 - tx, th = y1 - ty; flat.width = Math.round(tw) + 2 * PAD; flat.height = Math.round(th) + 2 * PAD; const g = flat.getContext('2d');
  const wrote = (THING[kind(String(C.thing || '').toLowerCase())] || THING.note)(g, C, PAD, PAD, tw, th), off = [tx - PAD, ty - PAD];
  card.scale.set(flat.width / ppmC, flat.height / ppmC, 1); card.position.set(...at(off[0] + flat.width / 2, off[1] + flat.height / 2, ZC)); tex.needsUpdate = true;
  if (C.other_face === 'love') { const hearts = document.createElement('canvas'); hearts.width = hearts.height = 90; heart(hearts.getContext('2d'), 45, 42, 30); const h = new THREE.CanvasTexture(hearts); h.colorSpace = THREE.NoColorSpace; const m = new THREE.MeshBasicMaterial({ map: h, toneMapped: false, transparent: true, alphaTest: 0.02 });
    for (const [k, y] of [[0.02, 0.02], [0.92, -0.06], [1.08, 0.24]]) { const q = new THREE.Mesh(new THREE.PlaneGeometry(90 / ppmC, 90 / ppmC), m); q.position.set(...at(B[1][0] + (B[1][2] - B[1][0]) * k, Math.max(B[1][1] + H * y, 48), ZC)); sc.add(q); } }
  R.render(sc, cam);
  // how much of the words something in front of the card hides: the picture against the card as drawn, both made small so that edges do not count
  const small = (from, sx, sy) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round((wrote.box[2] - wrote.box[0]) / 4)); c.height = Math.max(1, Math.round((wrote.box[3] - wrote.box[1]) / 4)); const k = c.getContext('2d', { willReadFrequently: true }); k.drawImage(from, sx, sy, wrote.box[2] - wrote.box[0], wrote.box[3] - wrote.box[1], 0, 0, c.width, c.height); return k.getImageData(0, 0, c.width, c.height).data; };
  const seen = small(R.domElement, wrote.box[0] + off[0], wrote.box[1] + off[1]), meant = small(flat, wrote.box[0], wrote.box[1]); let gone = 0; for (let i = 0; i < meant.length; i += 4) if (Math.abs(seen[i] - meant[i]) + Math.abs(seen[i + 1] - meant[i + 1]) + Math.abs(seen[i + 2] - meant[i + 2]) > 140) gone++;
  await grab('f00000.jpg', 0.95);
  note({ cover: { faces: B.map(b => b.map(Math.round)), words: wrote.box.map((v, i) => Math.round(v + off[i % 2])), thing: spot.map(Math.round), cap_px: Math.round(wrote.cap), apart_m: +apart.toFixed(3), hidden: +(gone * 4 / meant.length).toFixed(3) } });
  log(`cover: faces ${B.map(b => Math.round(100 * (b[3] - b[1]) / H)).join(' and ')} per cent of the height, ${apart.toFixed(2)} m apart, letters ${Math.round(wrote.cap)} px`);
}
