// THINGS_FIRE: fire and smoke, drawn as a cartoonist draws them: flat strong colours, an ink line round the
// outside only, two tones. Each returns {root, grip, update(t)} in the thing's own metres, like things_big.js,
// and is entered in things.js ALL the same way. update(t) is a pure function of the paper's second: the same t
// is the same picture on every machine, and a held clock (shot.js paused, the held stretch stands()) freezes
// both. No random draws, no wall clock: every varied number below is a fixed table. See docs/CURRENT/SYSTEM.md.
import * as THREE from 'three';
import { U } from './ink.js'; import { drawTex } from './shapes.js'; import { Kit, group, dark } from './stock.js';
const clamp = (x, a, b) => Math.min(Math.max(x, a), b);
const frac = x => x - Math.floor(x);
const hash = i => frac(Math.sin(i * 12.9898 + 4.1414) * 43758.5453);   // fixed per-i table, never a draw at run time
const kit = (o = {}) => new Kit({ fig: 1, rim: 0, line: 0.8, nosolid: true, cast: false, ...o });

// ---- FIRE: o.size 0.3..3 m (the tallest tongue), o.wide widens the row, o.on 0..1 grows it from nothing and
// puts it out. Three to seven tongues, each an orange tongue with a bent pointed tip and a yellow tongue inside
// it, an ink line round the orange only. Every tongue sways and changes height at its own pace; now and then a
// tongue lets a small piece fly off (an ember on a fixed cycle). It lights what is near through the one warm
// lamp pool of the stage (ink.js uLamp, the lamp stock.lights lays): one warm pool at the flames that flickers
// a little, saturated orange, never a white glare. A place's own lamp is re-laid every frame by its light(n)
// before paper.js calls update, so a fire that goes out leaves the place's lamp standing again next frame.
let lampClaim = 0;
function tongueShape(w, h, tip) {   // one tongue in its own metres: a teardrop, widest low, base on y=0, tip bent towards +x by tip
  const P = [[-0.50, 0], [-0.57, 0.22], [-0.51, 0.45], [-0.31, 0.68], [tip / w - 0.09, 0.87], [tip / w, 1.0], [tip / w + 0.17, 0.79],
    [0.35, 0.57], [0.49, 0.33], [0.53, 0.14], [0.50, 0]].map(p => new THREE.Vector2(p[0] * w, p[1] * h));
  const s = new THREE.Shape();
  s.moveTo(P[0].x, P[0].y); s.splineThru(P.slice(1)); s.lineTo(P[0].x, P[0].y);
  return s;
}
export function fire(o = {}) {
  const size = clamp(+o.size || 1, 0.1, 4), wide = clamp(+o.wide || 1, 0.3, 3), on = clamp(o.on === undefined ? 1 : +o.on || 0, 0, 1);
  let n = o.tongues ? clamp(Math.round(+o.tongues) || 4, 3, 7) : size < 0.55 ? 3 : size < 1.1 ? 4 : size < 1.9 ? 5 : size < 2.5 ? 6 : 7;
  if (wide > 1.5) n = Math.min(7, n + 1);
  const root = group(), tongues = [], W = size * 0.62 * wide;
  for (let i = 0; i < n; i++) {
    const u = n === 1 ? 0 : i / (n - 1) * 2 - 1, g = group();
    const hgt = size * (0.60 + 0.40 * Math.cos(u * Math.PI / 2)) * (0.86 + 0.16 * hash(i + 3));
    const wdt = (n === 1 ? W : W / (n - 1)) * (1.28 - 0.30 * Math.abs(u)) * (0.9 + 0.2 * hash(i + 11));
    const tip = size * (0.14 * u + 0.05 * Math.sin(i * 2.3 + 1));
    const depth = Math.max(0.012, wdt * 0.22);
    const geo = new THREE.ExtrudeGeometry(tongueShape(wdt, hgt, tip), { depth, bevelEnabled: false, curveSegments: 2 });
    geo.translate(0, 0, -depth / 2);
    const K = kit({ line: 0.9, glow: 0.45 });
    K.add(geo, '#f06423', 0, 0, 0, { sh: dark('#f06423', 0.72) });
    K.build(g);
    const inner = new THREE.ShapeGeometry(tongueShape(wdt * 0.60, hgt * 0.60, tip * 0.55), 2);
    const IK = kit({ line: 0, glow: 0.88 });
    IK.add(inner, '#ffcf3f', tip * 0.10, hgt * 0.04, depth / 2 + Math.max(0.0015, size * 0.002), {});
    IK.build(g);
    g.position.set(n === 1 ? 0 : -W / 2 + i * W / (n - 1), 0, (hash(i + 23) - 0.5) * size * 0.10);
    root.add(g);
    tongues.push({ g, i, u, lean: 0.16 * u + 0.05 * Math.sin(i * 1.7), swA: 0.05 + 0.08 * hash(i + 31), swW: 4.2 + 3.4 * hash(i + 37), swP: i * 2.39,
      hA: 0.10 + 0.12 * hash(i + 41), hW: 5.0 + 4.0 * hash(i + 43), hP: i * 1.91, hgt, tip, x0: g.position.x });
  }
  const embers = [];
  for (let i = 0; i < 3; i++) {
    const g = group(), K = kit({ line: 0, glow: 0.9 });
    const r = size * (0.028 + 0.014 * hash(i + 53));
    K.ball(r * 0.7, r * 1.5, r * 0.7, i % 2 ? '#ffcf3f' : '#f06423', 0, 0, 0, { s: 5, s2: 4 });
    K.build(g); root.add(g);
    embers.push({ g, period: 2.1 + 1.3 * hash(i + 59), off: i * 1.37 + 0.6 * hash(i + 61), life: 0.75 + 0.3 * hash(i + 67),
      x0: (hash(i + 71) - 0.5) * W * 0.7, drift: (hash(i + 73) - 0.35) * size * 0.35, rise: size * (0.55 + 0.5 * hash(i + 79)) });
  }
  const claim = ++lampClaim, tmp = new THREE.Vector3();
  const update = t => {
    const tt = +t || 0, grow = on <= 0.003 ? 0 : Math.pow(on, 0.8);
    root.visible = grow > 0;
    root.scale.setScalar(Math.max(grow, 0.0001));
    for (const T of tongues) {
      const sy = 1 + T.hA * Math.sin(tt * T.hW + T.hP) + 0.45 * T.hA * Math.sin(tt * T.hW * 2.63 + T.hP * 1.7);
      T.g.scale.set(1 - 0.35 * (sy - 1), sy, 1);
      T.g.rotation.z = T.lean + T.swA * Math.sin(tt * T.swW + T.swP) * grow;
      T.g.rotation.x = 0.05 * Math.sin(tt * T.swW * 0.61 + T.swP * 2.1) * grow;
    }
    for (const E of embers) {
      const age = ((tt + E.off) % E.period + E.period) % E.period, k = age / E.life;
      if (grow > 0 && k < 1) { E.g.visible = true; E.g.position.set(E.x0 + E.drift * k + 0.03 * size * Math.sin(tt * 9 + E.off * 7) * k,
        (0.55 + E.rise / size * k) * size * 0.8 * (0.8 + 0.2 * k), 0.02 * size * Math.sin(E.off * 5 + k * 4));
        E.g.scale.setScalar(Math.max(0.05, (1 - 0.65 * k)) * grow); E.g.rotation.z = tt * (2 + E.off) + E.off; }
      else E.g.visible = false;
    }
    if (grow > 0) {   // the one warm pool, at the flames, flickering a little
      root.updateWorldMatrix(true, false);
      tmp.set(0, size * 0.38, 0); root.localToWorld(tmp);
      const fl = 0.82 + 0.18 * (0.62 * Math.sin(tt * 11.3) + 0.38 * Math.sin(tt * 23.7 + 1.3));
      U.uLamp.value.set(tmp.x, tmp.y, tmp.z, (size * 2.1 + 0.8) * (0.94 + 0.06 * fl));
      U.uLampCol.value.set('#ff9a3c');
      U.uLampOn.value = clamp(0.30 + 0.30 * size, 0, 0.95) * grow * fl;
      lampClaim = claim;
    } else if (lampClaim === claim) { U.uLampOn.value = 0; lampClaim = 0; }
  };
  update(o.t === undefined ? 0 : o.t);
  return { root, grip: [0, size * 0.35, 0], update };
}

// ---- SMOKE: a column of round puffs born at its foot, rising, growing and thinning out at the top, drifting
// with o.wind ([x, z] metres a second, or one number for +x). o.size is the column's height in metres,
// o.rate its density (more puffs, a little faster), o.on 0..1 lets it be born and die. Each puff is ONE drawn
// disc that faces the camera (a sprite: two triangles), a scalloped cluster of circles in two tones -- a light
// tone up-left, a violet-grey shade down-right -- so the column reads at a thumb's size and stays smooth: no
// facets, no stones. The ink line round the whole column is the soft dark rim drawn into the disc itself; an
// ink hull round every puff would make each puff a stone again. The tint follows the scene's light (the ink
// shader's key and shade room tints), pale grey by day, violet-grey at night, unless o.col says otherwise.
let puffTex = null;
function puffTexture() {
  if (puffTex) return puffTex;
  puffTex = drawTex(256, 256, (g) => {
    g.clearRect(0, 0, 256, 256); g.lineJoin = 'round';
    const cluster = (cx, cy, s, col) => { g.fillStyle = col; g.strokeStyle = col; g.lineWidth = 12 * s;
      const blobs = [[0, 0, 46], [-44, 14, 34], [42, 16, 36], [-24, -30, 32], [26, -28, 33], [0, 34, 36], [-52, -12, 24], [54, -10, 25]];
      for (const [x, y, r] of blobs) { g.beginPath(); g.arc(cx + x * s, cy + y * s, r * s, 0, 7); g.fill(); g.stroke(); } };
    cluster(142, 150, 1, '#a39db4');        // the shade tone, down and to the right
    cluster(114, 108, 0.92, '#ececf0');     // the light tone over it, up and to the left
    const fade = g.createRadialGradient(128, 128, 72, 128, 128, 127);   // the rim melts away, so one puff never draws its coin-edge over the next
    fade.addColorStop(0, 'rgba(0,0,0,1)'); fade.addColorStop(1, 'rgba(0,0,0,0)');
    g.globalCompositeOperation = 'destination-in'; g.fillStyle = fade; g.fillRect(0, 0, 256, 256); g.globalCompositeOperation = 'source-over';
  });
  return puffTex;
}
export function smoke(o = {}) {
  const size = clamp(+o.size || 3, 0.15, 12), on = clamp(o.on === undefined ? 1 : +o.on || 0, 0, 1);
  const rate = clamp(o.rate === undefined ? 1 : +o.rate || 1, 0.25, 2.5);
  const wind = Array.isArray(o.wind) ? [+o.wind[0] || 0, +o.wind[1] || 0] : [+o.wind || 0.35, 0];
  const n = clamp(Math.round(14 * rate), 4, 24), life = size / (0.85 * Math.sqrt(rate));   // seconds foot to top
  const root = group(), puffs = [], tex = puffTexture();
  for (let i = 0; i < n; i++) {
    const m = new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, opacity: 0.9 });
    const sp = new THREE.Sprite(m); sp.renderOrder = 6; sp.frustumCulled = false; root.add(sp);
    puffs.push({ sp, m, seed: hash(i + 101), ph0: i / n, spin: (hash(i + 103) - 0.5) * 0.5, latX: hash(i + 107) - 0.5, latZ: hash(i + 109) - 0.5 });
  }
  const grey = new THREE.Color('#b9b7bd'), tmp = new THREE.Color(), tmp2 = new THREE.Color();
  const update = t => {
    const tt = +t || 0;
    root.visible = on > 0.003;
    if (!root.visible) return;
    for (const P of puffs) {
      const ph = frac(tt / life + P.ph0), age = ph * life;
      const growIn = clamp(ph / 0.08, 0, 1), thin = 1 - 0.65 * ph * ph * ph, topShrink = 1 - 0.22 * clamp((ph - 0.85) / 0.15, 0, 1);
      const d = size * (0.17 + 0.30 * ph) * (0.80 + 0.34 * P.seed) * topShrink * Math.pow(on, 0.8);
      P.sp.position.set(wind[0] * age + P.latX * size * 0.24 * ph + 0.07 * size * ph * Math.sin(P.seed * 21 + ph * 7),
        size * 0.06 + ph * size * 0.94,
        wind[1] * age + P.latZ * size * 0.18 * ph);
      P.sp.scale.set(d, d * (0.88 + 0.14 * P.seed), 1);
      P.m.opacity = 0.82 * growIn * thin * on;
      P.m.rotation = P.seed * 2.2 + ph * P.spin * 2;
      if (o.col) tmp.set(o.col); else tmp.copy(U.uKeyRoom.value).lerp(grey, 0.30).lerp(tmp2.copy(U.uShRoom.value), 0.18 + 0.35 * ph);
      P.m.color.copy(tmp).multiplyScalar(1.04 - 0.10 * ph);
    }
  };
  update(o.t === undefined ? 0 : o.t);
  return { root, grip: [0, 0, 0], update };
}
export const ALL_FIRE = { fire, smoke };
