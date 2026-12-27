// COVER: a film's cover, a picture of its own (not a frame of the film), drawn from a TABLE: every element with its box on the picture, its order and its depth.
// node draw.mjs paper=FILE out=DIR to=1 w=1280 h=720 scene=cover. paper = {"fps", "frames": 1, "cover": TABLE} (whatifs/clickrules.py). No word is drawn here: code letters the note afterwards.
// TABLE: {canvas: [1280, 720], key: "#..", outline: px, elements: [...]}. An element: {kind, id, box: [x, y, w, h], z (order), depth (metres towards the camera), tilt (degrees, + = clockwise)}.
//   kind "figure": who, lean, head (degrees on the picture, + = to the right), yaw, face, edit {face numbers: "apL": 0.6, or "+boR": 0.01}, weight (brows), clench (teeth), gums, strain, eyes (id of another figure), rim,
//                  arms (length factor), hands: [{arm: "L"|"R" (the figure's own), box + angle (0 = to the right, 90 = up) + depth, or head: [x, y, z] in the head's frame, dir, curl, spread, palm: "in"|"out", pole}]
//   other kinds: fill (colors top to bottom, glow, edge {col, px}), bus, post, note (col, curl, pin), clock, money, phone, calendar, heart, cake, crown, glint.
// Back come f00000.jpg, z00000.png (what lies IN FRONT of the note, on magenta) and the note {"cover": {heads, hands, boxes}} in pixels of the picture.
import * as THREE from 'three';
import { U } from './ink.js'; import { V } from './shapes.js'; import { person } from './people.js'; import { FACES, drawFace, BOX } from './face.js';
import { sun, aim, stand } from './look.js';

const INK = '#111111', FOV = 10, HALF = 0.46;      // a long lens: the picture at depth 0 is 0.92 m high, so a face that fills 45 per cent is a head of its own size
const path = (g, pts) => { g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(...p) : g.moveTo(...p))); g.closePath(); };
const ink = (g, fill, px = 7, col = INK) => { if (fill) { g.fillStyle = fill; g.fill(); } if (px) { g.lineWidth = px; g.strokeStyle = col; g.lineJoin = 'round'; g.stroke(); } };
const rr = (g, x, y, w, h, r, fill, px, col) => { g.beginPath(); g.roundRect(x, y, w, h, r); ink(g, fill, px, col); };
const oval = (g, x, y, rx, ry, fill, px, col) => { g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, 7); ink(g, fill, px, col); };

// the flat elements: each draws itself in its own box (0, 0, w, h)
const DRAW = {
  fill(g, w, h, e) { const C = e.colors, gr = g.createLinearGradient(0, 0, 0, h); C.forEach((c, i) => gr.addColorStop(C.length > 1 ? i / (C.length - 1) : 0, c)); g.fillStyle = C.length > 1 ? gr : C[0]; g.fillRect(0, 0, w, h);
    if (e.glow) { const r = g.createRadialGradient(w / 2, h * 0.4, 10, w / 2, h * 0.45, w * 0.62); r.addColorStop(0, 'rgba(255,255,255,.22)'); r.addColorStop(0.45, 'rgba(255,255,255,0)'); r.addColorStop(1, 'rgba(0,0,0,.24)'); g.fillStyle = r; g.fillRect(0, 0, w, h); }
    if (e.edge) { g.fillStyle = e.edge.col; g.fillRect(0, 0, w, e.edge.px); } },
  note(g, w, h, e) { const c = e.curl ? 34 : 0, sheet = [[0, 0], [w, 0], [w, h - c], [w - c, h], [0, h]]; g.save(); g.translate(10, 12); path(g, sheet); ink(g, 'rgba(23,15,28,.30)', 0); g.restore();
    path(g, sheet); ink(g, e.col, 7);
    if (e.curl) { path(g, [[w, h - c], [w - c, h], [w - c + 6, h - c + 6]]); ink(g, e.curl, 4); }
    if (e.pin) oval(g, e.pin === true ? w / 2 : e.pin, 4, 18, 18, '#d8402b', 7); },
  bus(g, w, h) { const L = '#1A1E26'; rr(g, 6, 6, w + 60, h - 46, [90, 20, 20, 20], '#e9eef4', 4, L); rr(g, 30, 44, w - 10, 150, 26, '#8fc0ea', 4, L);
    for (const x of [200, 390, 580]) rr(g, x, 44, 16, 150, 0, '#e9eef4', 4, L);
    g.fillStyle = '#2e6fd0'; g.fillRect(8, 236, w + 50, 52); rr(g, 232, 36, 250, h - 90, [30, 30, 0, 0], '#222a38', 4, L); g.fillStyle = '#39445a'; g.fillRect(252, h - 100, 210, 40); rr(g, 488, 44, 34, h - 100, 10, '#c9d4e2', 4, L);
    for (const x of [112, w - 100]) { oval(g, x, h - 46, 66, 66, '#20242e', 4, L); oval(g, x, h - 46, 28, 28, '#aab4c4', 4, L); }
    rr(g, 14, h - 190, 40, 46, 10, '#ffd66b', 4, L); },
  post(g, w, h) { g.fillStyle = '#3b4456'; g.fillRect(4, -10, w - 8, h + 20); g.fillStyle = '#525d73'; g.fillRect(14, -10, 12, h + 20); g.strokeStyle = '#1A1E26'; g.lineWidth = 4; g.strokeRect(4, -10, w - 8, h + 20); },
  cake(g, w, h) { oval(g, w / 2, h - 36, w / 2 - 6, 34, '#efe9dc', 7); const x = 16, cw = w - 32, top = 44;
    g.beginPath(); g.moveTo(x, top); g.lineTo(x, h - 62); g.ellipse(w / 2, h - 62, cw / 2, 32, 0, Math.PI, 0, true); g.lineTo(x + cw, top); g.closePath(); ink(g, '#3B1E12', 7);
    g.beginPath(); g.moveTo(x, top); for (let i = 0; i < 7; i++) { const a = x + cw * i / 7, b = x + cw * (i + 1) / 7; g.quadraticCurveTo((a + b) / 2, top + [96, 62, 108, 70, 100, 60, 90][i], b, top + 30); } g.lineTo(x + cw, top); g.closePath(); ink(g, '#241109', 5);
    oval(g, w / 2, top, cw / 2, 40, '#241109', 7); oval(g, w / 2 - 40, top - 8, cw / 5, 9, '#4a2a1c', 0); },
  crown(g, w, h) { path(g, [[8, h - 8], [2, 20], [w * 0.27, h * 0.52], [w * 0.5, 6], [w * 0.73, h * 0.52], [w - 2, 20], [w - 8, h - 8]]); ink(g, '#FFBE0B', 7); g.fillStyle = '#e39b00'; g.fillRect(12, h - 40, w - 24, 22); for (const [x, y] of [[2, 20], [w / 2, 8], [w - 2, 20]]) oval(g, x, y + 2, 9, 9, '#fff1b8', 4); for (const x of [0.25, 0.5, 0.75]) oval(g, w * x, h - 30, 10, 10, '#d8402b', 3); },
  glint(g, w, h) { g.strokeStyle = 'rgba(255,255,255,.65)'; g.lineCap = 'round'; for (const [x, y, l, t] of [[w * 0.1, h, h * 0.95, 11], [w * 0.55, h * 0.74, h * 0.5, 7]]) { g.lineWidth = t; g.beginPath(); g.moveTo(x, y); g.lineTo(x + l * 0.06, y - l); g.stroke(); } },
  clock(g, w, h) { const r = Math.min(w, h) / 2 - 10, cx = w / 2, cy = h / 2; oval(g, cx, cy, r, r, '#fff3cf', 16); for (let i = 0; i < 12; i++) { g.save(); g.translate(cx, cy); g.rotate(i * Math.PI / 6); g.fillStyle = INK; g.fillRect(-4, -r * 0.86, 8, i % 3 ? r * 0.1 : r * 0.2); g.restore(); }
    for (const [a, l, t, c] of [[0.96, 0.5, 14, INK], [0.997, 0.78, 10, '#d8402b']]) { g.save(); g.translate(cx, cy); g.rotate(a * 2 * Math.PI); g.fillStyle = c; g.fillRect(-t / 2, -r * l, t, r * l + 10); g.restore(); } },
  money(g, w, h) { for (const [a, dy] of [[-0.14, -18], [0.10, 18]]) { g.save(); g.translate(w / 2, h / 2 + dy); g.rotate(a); rr(g, -w * 0.45, -h * 0.26, w * 0.9, h * 0.52, 10, '#5fb574', 7); oval(g, 0, 0, h * 0.15, h * 0.15, '#fff3cf', 6); g.restore(); } },
  phone(g, w, h) { rr(g, w * 0.22, 4, w * 0.56, h - 8, 30, '#2a2d3d', 7); rr(g, w * 0.27, 30, w * 0.46, h - 62, 14, '#8fc0ea', 4); },
  calendar(g, w, h) { rr(g, 8, 26, w - 16, h - 34, 18, '#fff3cf', 7); rr(g, 14, 32, w - 28, h * 0.24, 12, '#d8402b', 4); for (const k of [0.28, 0.72]) rr(g, w * k - 13, 6, 26, 56, 13, '#c9d2dc', 7); for (let r = 0; r < 2; r++) for (let c = 0; c < 4; c++) rr(g, 30 + c * (w - 60) / 4, h * 0.52 + r * h * 0.18, (w - 60) / 4 - 12, h * 0.12, 4, '#cfc3b0', 0); },
  heart(g, w, h) { const x = w / 2, y = h * 0.45, s = Math.min(w, h) * 0.36; g.beginPath(); g.moveTo(x, y + s * 0.9); g.bezierCurveTo(x - s * 1.5, y - s * 0.1, x - s * 0.6, y - s * 1.1, x, y - s * 0.3); g.bezierCurveTo(x + s * 0.6, y - s * 1.1, x + s * 1.5, y - s * 0.1, x, y + s * 0.9); ink(g, '#d8402b', 6); },
};

// what our face has no number for, painted over the drawn face: a wide clenched mouth with both rows (and the gum line), strain lines on the forehead
function marks(f, face, e) {
  if (!e.clench && !e.strain) return;
  f.tex.redraw((g, W, H) => { drawFace(g, W, H, face, f.lookF, f.F); const S = W / BOX[2]; g.setTransform(S, 0, 0, -S, -BOX[0] * S, H + BOX[1] * S); g.lineCap = 'round'; g.lineJoin = 'round';
    if (e.clench) { const y = 0.076 + (f.F.my || 0) + face.my, w = 0.052 * (f.F.mw || 1), top = [-w * 0.6, y + 0.022, w * 0.6, y + 0.022], low = [w * 0.7, y - 0.038, -w * 0.7, y - 0.038], P = new Path2D();
      P.moveTo(-w, y - 0.012); P.bezierCurveTo(...top, w, y - 0.012); P.bezierCurveTo(...low, -w, y - 0.012); P.closePath();
      g.save(); g.fillStyle = '#fff7ea'; g.fill(P); g.clip(P);
      if (e.gums) { g.strokeStyle = '#e0707c'; g.lineWidth = 0.011; g.stroke(P); }
      g.strokeStyle = f.look.ink; g.lineWidth = 0.0028; g.beginPath(); g.moveTo(-w, y - 0.012); g.quadraticCurveTo(0, y - 0.005, w, y - 0.012);
      for (const u of [-0.62, -0.22, 0.18, 0.58]) { g.moveTo(u * w, y + 0.03); g.lineTo(u * w * 0.94, y - 0.04); } g.stroke(); g.restore();
      g.strokeStyle = f.look.ink; g.lineWidth = 0.0056; g.stroke(P); }
    g.strokeStyle = f.look.ink; g.lineWidth = 0.0042; for (let i = 0; i < (e.strain || 0); i++) { const y = 0.338 + i * 0.012, x = 0.046 - i * 0.008; g.beginPath(); g.moveTo(-x, y); g.quadraticCurveTo(0, y - 0.006, x, y); g.stroke(); } });
}

export async function film(R, W, H, grab, q, log, note = () => {}) {
  const T = (await (await fetch('/paper.json')).json()).cover, sc = new THREE.Scene(), L = sun(sc, 2048), cam = new THREE.PerspectiveCamera(FOV, W / H, 0.5, 60), tan = Math.tan(FOV * Math.PI / 360), D = HALF / tan, k = W / T.canvas[0];
  cam.position.set(0, 0, D); cam.lookAt(0, 0, 0); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
  const ppm = z => H / (2 * (D - z) * tan), at = (x, y, z) => V((x * k - W / 2) / ppm(z), -(y * k - H / 2) / ppm(z), z);
  U.uPx.value = (T.outline || 7) * 1080 / H; U.uPxRoom.value = U.uPx.value * 0.6; U.uVig.value = 0; U.uMoonOn.value = 0; U.uLampOn.value = 0; U.uFrOn.value = 0; if (T.key) U.uKeyFig.value.set(T.key);
  const boxes = {}, heads = {}, hands = [], folk = {};
  // the flat elements
  const plane = e => { const [x, y, w, h] = e.box, m = e.kind === 'fill' ? 0 : 24, c = document.createElement('canvas'); c.width = w + 2 * m; c.height = h + 2 * m; const g = c.getContext('2d'); g.translate(m, m); DRAW[e.kind](g, w, h, e);
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.NoColorSpace; tex.anisotropy = 8; const z = e.depth, grow = e.kind === 'fill' && w >= T.canvas[0] ? 1.02 : 1;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(c.width * k / ppm(z) * grow, c.height * k / ppm(z) * grow), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, transparent: true, alphaTest: 0.02 }));
    mesh.position.copy(at(x + w / 2, y + h / 2, z)); mesh.rotation.z = -(e.tilt || 0) * Math.PI / 180; mesh.userData.e = e; sc.add(mesh); boxes[e.id || e.kind] = [x, y, x + w, y + h].map(v => v * k); return mesh; };
  const flats = T.elements.filter(e => e.kind !== 'figure').map(plane);
  // the figures: each is stood so that its head has the size and the place its box asks for, then given its hands
  T.elements.filter(e => e.kind === 'figure').forEach((e, n) => {
    const f = person(e.who), G = new THREE.Group(); G.add(f.root); sc.add(G); f.seed = 0.4 + n * 1.7; if (e.weight) f.F.brow = (f.F.brow || 1) * e.weight;
    if (e.arms) f.D = { ...f.D, up: f.D.up * e.arms, fore: f.D.fore * e.arms };
    if (e.rim) { const col = { value: new THREE.Color(e.rim) }, dir = { value: new THREE.Vector3(e.box[0] + e.box[2] / 2 < T.canvas[0] / 2 ? 0.8 : -0.8, 0.35, -0.5).normalize() }; f.root.traverse(m => { if (m.material?.uniforms?.uRim) m.material.uniforms = { ...m.material.uniforms, uRim: col, uRimDir: dir }; }); }
    folk[e.id] = { e, f, G };
  });
  const box = f => { sc.updateMatrixWorld(true); const b = [1e9, 1e9, -1e9, -1e9], v = new THREE.Vector3(); f.head.traverseVisible(m => { const P = m.isMesh && m.geometry.attributes.position; if (!P) return; for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld).project(cam); const x = (v.x + 1) / 2 * W, y = (1 - v.y) / 2 * H; b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); } }); return b; };
  const local = (G, v) => G.worldToLocal(v.clone()), turn = (G, a) => V(...a).applyQuaternion(G.quaternion.clone().invert()).toArray();
  const pose = (m, withHands) => {
    const { e, f, G } = m, Q = stand({ x: 0, z: 0, yaw: e.yaw || 0 }), lean = e.lean || 0, face = { ...FACES[e.face] };
    for (const [n, v] of Object.entries(e.edit || {})) n[0] === '+' ? (face[n.slice(1)] += v) : (face[n] = v);
    Q.face = face; Q.hr = -((e.head || 0) - lean) * Math.PI / 180; Q.lean = e.bend ?? 0.05; sc.updateMatrixWorld(true);
    const other = e.eyes && folk[e.eyes]; Q.eyes = local(G, other ? other.f.head.getWorldPosition(new THREE.Vector3()).add(V(0, 0.2 * other.G.scale.x, 0)) : cam.position).toArray();
    if (withHands) for (const h of e.hands || []) {
      const s = h.arm;
      if (h.head) Q['h' + s] = [{ w: 1, rel: 'head', p: h.head, dir: h.dir || [0, 1, 0], nor: [0, 0, h.palm === 'out' ? 1 : -1], pole: h.pole || [0.9, -0.5, 0.2] }];
      else { const a = (h.angle || 0) * Math.PI / 180, dir = h.dir || [Math.cos(a), Math.sin(a), 0], z = h.depth ?? e.depth + 0.25, wr = at(h.box[0] + h.box[2] / 2, h.box[1] + h.box[3] / 2, z).sub(V(...dir).normalize().multiplyScalar(0.07 * G.scale.x * f.k));
        Q['h' + s] = [{ w: 1, p: local(G, wr).toArray(), dir: turn(G, dir), nor: turn(G, [0, 0, h.palm === 'out' ? 1 : -1]), pole: h.pole || [0.7, -0.8, 0] }]; }
      Q['g' + s] = { curl: h.curl || [0.1, 0.05, 0.05, 0.08, 0.1], spread: h.spread || 0 };
    }
    f.reset(); for (let i = 0; i < 60; i++) f.sim(Q, 0.01); f.eye = local(G, cam.position); f.root.visible = true; f.apply(Q); marks(f, face, e);
  };
  for (const m of Object.values(folk)) {
    const { e, f, G } = m, [x, y, w, h] = e.box, want = (e.headH || 0.56 * h) * k; G.position.set(at(x + w / 2, y, e.depth).x, -1.2, e.depth); G.rotation.z = -(e.lean || 0) * Math.PI / 180;
    for (let n = 0; n < 3; n++) { pose(m, false); let b = box(f); G.scale.multiplyScalar(want / (b[3] - b[1])); b = box(f); G.position.x += ((x + w / 2) * k - (b[0] + b[2]) / 2) / ppm(e.depth); G.position.y -= (y * k - b[1]) / ppm(e.depth); }
  }
  for (const m of Object.values(folk)) {
    pose(m, true); heads[m.e.id] = box(m.f).map(Math.round);
    for (const h of m.e.hands || []) { const a = m.f.j['arm' + h.arm], pts = [0, 0.12].map(n => { const v = a.wr.clone().addScaledVector(a.hd, n).multiplyScalar(m.f.k).applyMatrix4(m.G.matrixWorld).project(cam); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H]; }), r = 30 * k;
      hands.push([Math.min(pts[0][0], pts[1][0]) - r, Math.min(pts[0][1], pts[1][1]) - r, Math.max(pts[0][0], pts[1][0]) + r, Math.max(pts[0][1], pts[1][1]) + r].map(Math.round)); }
  }
  aim(L, T.light || [-0.45, 0.7, 0.75], { p: [0, 0, D], look: [0, 0, 0], fov: FOV }, W / H);
  // first what lies in front of the note, on magenta: code never lets a letter go under it
  const paper = flats.find(m => m.userData.e.kind === 'note');
  if (paper) {
    const z = paper.userData.e.z, was = flats.map(m => m.visible); flats.forEach(m => { m.visible = m.userData.e.z > z; });
    const hide = new THREE.Mesh(paper.geometry, new THREE.MeshBasicMaterial({ map: paper.material.map, alphaTest: 0.5, colorWrite: false })); hide.position.copy(paper.position); hide.rotation.copy(paper.rotation); hide.renderOrder = -10; sc.add(hide);
    sc.background = new THREE.Color('#ff00ff'); R.render(sc, cam); await grab('z00000.png');
    sc.remove(hide); sc.background = null; flats.forEach((m, i) => { m.visible = was[i]; });
  }
  R.render(sc, cam);
  await grab('f00000.jpg', 0.95);
  note({ cover: { heads, hands, boxes } });
  log(`cover: heads ${Object.values(heads).map(b => Math.round(100 * (b[3] - b[1]) / H)).join(' and ')} per cent of the height, ${flats.length} flat elements`);
}
