// COVER: a film's cover, a picture of its own (not a frame of the film): two faces close to the lens, one thing between them, its words lettered on it. 1280 x 720.
// node draw.mjs paper=FILE out=DIR to=1 w=1280 h=720 scene=cover. paper = {"fps", "frames": 1, "cover": {hero, other, hero_face, other_face, thing, words, wall, zoom?, gap?, up?, plain?}} (whatifs/clickrules.py).
// The note of the picture: {"cover": {faces: [[x0,y0,x1,y1], [..]], words, thing, cap_px, apart_m}}, in pixels of the picture: the check measures the drawn picture by them.
import * as THREE from 'three';
import { U } from './ink.js'; import { V } from './shapes.js'; import { person } from './people.js'; import { FACES } from './face.js';
import { sun, aim, stand } from './look.js'; import { fit, font } from './insert.js';

const INK = '#170f1c', PAPER = '#fff3cf', YELLOW = '#ffd23f', RED = '#d8402b';
const NAMES = { hero: 'you', he: 'you', boss: 'grubb' }, FACE = { sly: 'sly', calm: 'calm', angry: 'angry', scared: 'scared', surprised: 'wide', love: 'grin' };
const BIG = 0.58;      // the bigger face's share of the height the camera aims at

function slab(g, x, y, w, h, r, fill, line = 9) { g.fillStyle = 'rgba(23,15,28,.30)'; g.beginPath(); g.roundRect(x + 12, y + 14, w, h, r); g.fill(); g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = fill; g.fill(); g.lineWidth = line; g.strokeStyle = INK; g.lineJoin = 'round'; g.stroke(); }

// the words, as large as they fit; returns their box and the height of a capital letter
function write(g, text, x, y, w, h) {
  const f = fit(g, text, w, h, 260); g.font = font(f.px); g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.fillStyle = INK;
  const cap = g.measureText('H').actualBoundingBoxAscent, step = cap * 1.28, top = y - (step * (f.lines.length - 1) + cap) / 2; let wide = 0;
  f.lines.forEach((l, i) => { g.fillText(l, x, top + cap + i * step); wide = Math.max(wide, g.measureText(l).width); });
  return { box: [x - wide / 2, top, x + wide / 2, top + step * (f.lines.length - 1) + cap], cap };
}

// the thing between the faces, in the room x .. x + w, y .. y + h; its words stand on it
const THING = {
  note(g, C, x, y, w, h) { slab(g, x, y, w, h, 14, C.plain ? '#ffffff' : YELLOW); g.fillStyle = RED; g.beginPath(); g.arc(x + w / 2, y + 4, 18, 0, 7); g.fill(); g.lineWidth = 7; g.strokeStyle = INK; g.stroke(); return write(g, C.words, x + w / 2, y + h / 2 + 8, w - 34, h - 66); },
  clock(g, C, x, y, w, h) { const r = Math.min(w / 2 - 8, h * 0.27), cx = x + w / 2, cy = y + r + 6; g.beginPath(); g.arc(cx, cy, r, 0, 7); g.fillStyle = PAPER; g.fill(); g.lineWidth = 16; g.strokeStyle = INK; g.stroke(); for (let i = 0; i < 12; i++) { g.save(); g.translate(cx, cy); g.rotate(i * Math.PI / 6); g.fillStyle = INK; g.fillRect(-4, -r * 0.88, 8, i % 3 ? r * 0.1 : r * 0.2); g.restore(); }
    for (const [a, l, wd, c] of [[0.98, r * 0.5, 14, INK], [0.997, r * 0.78, 10, RED]]) { g.save(); g.translate(cx, cy); g.rotate(a * 2 * Math.PI); g.fillStyle = c; g.fillRect(-wd / 2, -l, wd, l + 10); g.restore(); }
    const top = cy + r + 18; slab(g, x, top, w, y + h - top, 14, C.plain ? '#ffffff' : YELLOW); return write(g, C.words, cx, (top + y + h) / 2, w - 30, y + h - top - 22); },
  phone(g, C, x, y, w, h) { slab(g, x, y, w, h, 46, '#2a2d3d'); g.beginPath(); g.roundRect(x + 18, y + 40, w - 36, h - 80, 22); g.fillStyle = C.plain ? '#ffffff' : YELLOW; g.fill(); return write(g, C.words, x + w / 2, y + h / 2, w - 66, h - 120); },
  money(g, C, x, y, w, h) { const top = y + h * 0.42; for (const [a, dy] of [[-0.13, 0], [0.10, 14]]) { g.save(); g.translate(x + w / 2, y + h * 0.22 + dy); g.rotate(a); slab(g, -w * 0.42, -h * 0.17, w * 0.84, h * 0.34, 10, '#5fb574', 7); g.beginPath(); g.arc(0, 0, h * 0.09, 0, 7); g.fillStyle = PAPER; g.fill(); g.lineWidth = 6; g.stroke(); g.restore(); }
    slab(g, x, top, w, y + h - top, 14, C.plain ? '#ffffff' : YELLOW); return write(g, C.words, x + w / 2, (top + y + h) / 2, w - 30, y + h - top - 22); },
  calendar(g, C, x, y, w, h) { slab(g, x, y + 20, w, h - 20, 18, C.plain ? '#ffffff' : PAPER); g.beginPath(); g.roundRect(x + 6, y + 26, w - 12, h * 0.2, 14); g.fillStyle = RED; g.fill(); for (const k of [0.25, 0.75]) slab(g, x + w * k - 14, y, 28, 66, 14, '#c9d2dc', 7); return write(g, C.words, x + w / 2, y + h * 0.62, w - 34, h * 0.62); },
};
const kind = t => /clock|watch|time|timer|hour|second/.test(t) ? 'clock' : /phone|screen|remote/.test(t) ? 'phone' : /money|coin|cash|salary|rupee|dollar/.test(t) ? 'money' : /calendar|day|date|year/.test(t) ? 'calendar' : 'note';
const heart = (g, x, y, s) => { g.beginPath(); g.moveTo(x, y + s * 0.9); g.bezierCurveTo(x - s * 1.5, y - s * 0.1, x - s * 0.6, y - s * 1.1, x, y - s * 0.3); g.bezierCurveTo(x + s * 0.6, y - s * 1.1, x + s * 1.5, y - s * 0.1, x, y + s * 0.9); g.fillStyle = RED; g.fill(); g.lineWidth = 6; g.strokeStyle = INK; g.stroke(); };

export async function film(R, W, H, grab, q, log, note = () => {}) {
  const C = (await (await fetch('/paper.json')).json()).cover, sc = new THREE.Scene(), L = sun(sc, 2048), cam = new THREE.PerspectiveCamera(20, W / H, 0.05, 50);
  try { const f = new FontFace('Stage', 'url(/font)'); await f.load(); document.fonts.add(f); } catch { log('no Anton font: the words are lettered in the stand-in'); }
  sc.background = new THREE.Color(C.wall || '#2f8f9d');
  const look = n => NAMES[n] || n, mine = look(C.hero), theirs = look(C.other) === mine ? 'lady' : look(C.other);
  const men = [person(mine), person(theirs)], faces = [C.hero_face, C.other_face].map(n => FACES[FACE[n] || 'calm'] || FACES.calm);
  men.forEach((f, i) => { f.seed = 0.4 + i * 1.7; sc.add(f.root); });
  let half = 0.42, camY = 1.5, d = 3.2; const want = 470 + (C.gap || 0), share = BIG * Math.min(C.zoom || 1, 1.2), lens = () => { cam.position.set(0, camY, d); cam.lookAt(0, camY, 0); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true); };
  // the two stand turned a little to each other, their heads a little forward, both looking out of the picture
  const pose = () => men.forEach((f, i) => { const x = (i ? 1 : -1) * half, Q = stand({ x, z: i ? 0.03 : 0, yaw: i ? -0.30 : 0.30 }); Q.face = faces[i]; Q.hr = i ? -0.05 : 0.06; f.reset(); for (let k = 0; k < 60; k++) f.sim(Q, 0.01); f.eye = V(0, camY, d); f.root.visible = true; f.apply(Q); });
  // the box of a head on the picture, by every point of it: chin, ears, hair
  const box = f => { sc.updateMatrixWorld(true); const b = [1e9, 1e9, -1e9, -1e9], v = new THREE.Vector3(); f.head.traverseVisible(m => { const P = m.isMesh && m.geometry.attributes.position; if (!P) return; for (let k = 0; k < P.count; k++) { v.fromBufferAttribute(P, k).applyMatrix4(m.matrixWorld).project(cam); const x = (v.x + 1) / 2 * W, y = (1 - v.y) / 2 * H; b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); } }); return b; };
  let B;
  for (let n = 0; n < 7; n++) {
    lens(); pose(); B = men.map(box);
    const tall = Math.max(...B.map(b => b[3] - b[1])) / H; d *= tall / share; lens(); B = men.map(box);
    const perM = H / (2 * d * Math.tan(cam.fov * Math.PI / 360));      // pixels of the picture to a metre where they stand
    half = Math.max(0.2, half + (want - (B[1][0] - B[0][2])) / perM / 2);
    const mid = (B[0][1] + B[0][3] + B[1][1] + B[1][3]) / 4; camY -= (mid - (0.43 * H - (C.up || 0))) / perM;      // the faces in the upper middle
    half = Math.max(half, 0.2);
  }
  lens(); pose(); B = men.map(box);
  const perM = H / (2 * d * Math.tan(cam.fov * Math.PI / 360)), apart = (B[1][0] - B[0][2]) / perM;
  U.uPx.value = 8; U.uPxRoom.value = 4; const back = new THREE.Color(C.wall || '#2f8f9d'); aim(L, [-0.45, 0.7, 0.75], { p: [0, camY, d], look: [0, camY, 0], fov: cam.fov }, W / H); sc.background = back;
  // the thing: drawn flat and sharp between the two faces, in front of their shoulders
  const flat = document.createElement('canvas'); flat.width = W; flat.height = H; const g = flat.getContext('2d');
  const x0 = Math.max(B[0][2] + 14, 0.20 * W), x1 = Math.min(B[1][0] - 14, 0.80 * W), tw = Math.max(x1 - x0, 260), tx = (x0 + x1) / 2 - tw / 2, ty = H * 0.34 - (C.up || 0), th = H * 0.50;
  const wrote = (THING[kind(String(C.thing || '').toLowerCase())] || THING.note)(g, C, tx, ty, tw, th);
  if (C.other_face === 'love') for (const [k, y] of [[0.15, 0.05], [0.85, -0.02], [1.02, 0.25]]) heart(g, B[1][0] + (B[1][2] - B[1][0]) * k, Math.max(B[1][1] + H * y, 40), 30);
  const tex = new THREE.CanvasTexture(flat); tex.colorSpace = THREE.NoColorSpace; const fsc = new THREE.Scene(), fcam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); fsc.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, transparent: true, depthTest: false, depthWrite: false })));
  R.render(sc, cam); R.autoClear = false; R.render(fsc, fcam); R.autoClear = true;
  await grab('f00000.jpg', 0.95);
  note({ cover: { faces: B.map(b => b.map(Math.round)), words: wrote.box.map(Math.round), thing: [tx, ty, tx + tw, ty + th].map(Math.round), cap_px: Math.round(wrote.cap), apart_m: +apart.toFixed(3) } });
  log(`cover: faces ${B.map(b => Math.round(100 * (b[3] - b[1]) / H)).join(' and ')} per cent of the height, ${apart.toFixed(2)} m apart, letters ${Math.round(wrote.cap)} px`);
}
