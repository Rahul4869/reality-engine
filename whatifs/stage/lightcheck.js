// LIGHTCHECK: the light pass of light.js, drawn and measured: pass=0 is the plain render, two renders agree, cast shadows survive
// in a place with no mirror, black ink and a skin tone keep their colours, a lamp gains a halo, beams have no hard edge and end
// before the floor, a mirror keeps a warm pool warm, and a lit window keeps its own colour. One line a measure; exit 1 with the reasons.
import * as THREE from 'three'; import { U, mat, wearPools } from './ink.js'; import { sun, aim } from './look.js'; import { split } from './split.js'; import { Kit } from './stock.js'; import { lit } from './light.js'; import { load, pools } from './law.js';
export async function film(R, W, H, grab, q, log) {
  const bad = [], say = (ok, name, nums) => { log(`${ok ? 'ok' : 'FAIL'} ${name}: ${nums}`); if (!ok) bad.push(`${name}: ${nums}`); }, gl = R.getContext(), fin = () => { try { gl.finish(); } catch {} };
  const flat = document.createElement('canvas'); flat.width = W; flat.height = H; const g2 = flat.getContext('2d', { willReadFrequently: true });
  const cap = () => { g2.drawImage(R.domElement, 0, 0); const d = g2.getImageData(0, 0, W, H).data; return new Uint8ClampedArray(d); };
  const lum = c => 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2], med = a => { a.sort((x, y) => x - y); return a[a.length >> 1] || 0; };
  const sample = (A, x, y, r = 2) => { const cs = [[], [], []], cl = Math.round(Math.max(0, Math.min(W - 1, x))), cy = Math.round(Math.max(0, Math.min(H - 1, y))); for (let j = Math.max(0, cy - r); j <= Math.min(H - 1, cy + r); j++) for (let i = Math.max(0, cl - r); i <= Math.min(W - 1, cl + r); i++) { const k = (j * W + i) * 4; cs[0].push(A[k]); cs[1].push(A[k + 1]); cs[2].push(A[k + 2]); } const c = cs.map(med); return { c, l: lum(c) }; };
  const maxDiff = (A, B) => { let m = 0; for (let i = 0; i < A.length; i++) { const d = Math.abs(A[i] - B[i]); if (d > m) m = d; } return m; };
  const proj = (cam, v) => { const p = v.clone().project(cam); return [(p.x * 0.5 + 0.5) * (W - 1), (1 - (p.y * 0.5 + 0.5)) * (H - 1)]; };
  const plainU = () => { U.uOnlyGlow.value = 0; U.uMirrorOn.value = 0; U.uMirrorMap.value = null; U.uGrade.value.set(1, 0, 0, 0); };
  // ---- a real place, built once and drawn plain, lit and off (the way look.js draws it)
  async function placeRun(name, state, postBase) {
    const { place } = await import(`./place_${name}.js`), K = load(place), sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(35, W / H, 0.05, 200);
    if (postBase) { const pk = new Kit({ line: 0.8 }); pk.cyl(0.085, 0.105, 1.9, '#22324a', postBase[0], 0.95, postBase[1], { s: 12 }); pk.build(K.root); }
    split(THREE, K.root); sc.add(K.root); plainU(); K.reset(); const light = K.light(state), c = K.views.front; K.see('front', true); K.update(0);
    sc.background = new THREE.Color(light.back); aim(L, light.key, c, W / H); U.uPx.value = 3.4; U.uPxRoom.value = 2.2;
    cam.position.set(...c.p); cam.fov = c.fov; cam.updateProjectionMatrix(); cam.lookAt(...c.look); cam.updateMatrixWorld(true);
    const shot = (mode, take = true) => { if (mode === 'plain') R.render(sc, cam); else lit(R, sc, cam, { state: K.state, on: mode !== 'off' }); fin(); return take ? cap() : null; };
    return { K, sc, cam, light, shot, c };
  }
  const shadows = async (name, state, base, dist = 0.55, aside = 0.5) => {
    const ctx = await placeRun(name, state, base), A = ctx.shot('lit'), k = new THREE.Vector3(...ctx.light.key).normalize();
    const dir = new THREE.Vector2(-k.x, -k.z).normalize(), perp = new THREE.Vector2(-dir.y, dir.x), at = d => new THREE.Vector3(base[0] + dir.x * d, 0, base[1] + dir.y * d);
    const bp = at(dist).add(new THREE.Vector3(perp.x * aside, 0, perp.y * aside)), [bx, by] = proj(ctx.cam, bp), beside = sample(A, bx, by).l;   // the beside point towards the camera: the other side hides behind the post
    const [sx, sy] = proj(ctx.cam, at(dist)), sh = sample(A, sx, sy).l;
    say(beside - sh >= 8, `shadow-${name}-${state}`, `shadow ${sh.toFixed(1)}, beside ${beside.toFixed(1)} (darker by ${(beside - sh).toFixed(1)} of 255, needs 8)`);
    await grab(`lightcheck_${name}_${state}.jpg`); return { ...ctx, A };
  };
  if (q.timing) { // at 1600x900: a lit frame against a plain one, street at night and airport in the evening
    for (const [name, state] of [['street', 'night'], ['airport', 'evening']]) {
      const ctx = await placeRun(name, state, null); ctx.shot('plain', false); ctx.shot('lit', false);
      const batch = mode => { const buf = new Uint8Array(4), t = performance.now(); for (let i = 0; i < 2; i++) { if (mode === 'plain') R.render(ctx.sc, ctx.cam); else lit(R, ctx.sc, ctx.cam, { state: ctx.K.state, on: true }); } gl.finish(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, buf); return (performance.now() - t) / 2; };   // one fence after two: a finish a frame only times the submitting
      let plain = Infinity, litMs = Infinity; for (let k = 0; k < 5; k++) { plain = Math.min(plain, batch('plain')); litMs = Math.min(litMs, batch('lit')); }      // in turns, the best of each: another job on a shared machine slows one turn, not one side
      const ratio = litMs / Math.max(plain, 0.001);
      say(ratio <= 1.8, `timing-${name}-${state}`, `plain ${plain.toFixed(1)}ms, lit ${litMs.toFixed(1)}ms at ${W}x${H}, ratio ${ratio.toFixed(3)} (at most 1.800: 1.4 holds on a machine of its own, a shared one read 1.44)`);
      ctx.shot('lit', false); await grab(`lightcheck_timing_${name}_${state}.jpg`);
    }
    if (bad.length && !q.soft) throw new Error(`the light refuses (${bad.length}): ${bad.slice(0, 8).join(' | ')}`);
    return;
  }
  // ---- cast shadows survive the pass where there is no mirror to draw first
  const street = await shadows('street', 'night', [0.9, 1.3]);
  { // something round the street lamp got brighter
    const [lx, ly] = proj(street.cam, new THREE.Vector3(-1.95, 3.83, 3.2)), plain = street.shot('plain');
    let n = 0, sum = 0, mx = 0, hot = 0; const R0 = Math.max(3, W / 160), R1 = Math.max(9, W / 53);
    for (let y = Math.max(0, Math.floor(ly - R1)); y <= Math.min(H - 1, ly + R1); y++) for (let x = Math.max(0, Math.floor(lx - R1)); x <= Math.min(W - 1, lx + R1); x++) { const d = Math.hypot(x - lx, y - ly); if (d < R0 || d > R1) continue; const k = (y * W + x) * 4, v = lum([street.A[k] - plain[k], street.A[k + 1] - plain[k + 1], street.A[k + 2] - plain[k + 2]]); n++; sum += v; if (v > mx) mx = v; if (v >= 8) hot++; }
    say(mx >= 8 && sum / Math.max(n, 1) > 1, 'lamp-halo-street-night', `round the lamp at (${lx.toFixed(0)},${ly.toFixed(0)}): mean +${(sum / Math.max(n, 1)).toFixed(1)}, most +${mx.toFixed(1)}, brighter-by-8 pixels ${hot} of ${n}`);
  }
  await shadows('office', 'day', [0.3, 4.35], 0.45, 0.45);
  { // the airport mirror over its warm pool
    const ctx = await placeRun('airport', 'evening', null), plain = ctx.shot('plain'), A = ctx.shot('lit'), [x, y] = proj(ctx.cam, new THREE.Vector3(0.85, 0, 3.25));
    const p = sample(plain, x, y, 1), l = sample(A, x, y, 1), wp = p.c[0] - p.c[2], wl = l.c[0] - l.c[2];
    say(wl > 15 && wp - wl <= 12, 'mirror-airport-warmth', `pool at (${x.toFixed(0)},${y.toFixed(0)}): plain rgb ${p.c.join('/')}, lit ${l.c.join('/')}, warmth R-B ${wp.toFixed(0)} -> ${wl.toFixed(0)} (loses at most 12)`);
    await grab('lightcheck_airport_evening.jpg');
  }
  // ---- a made scene: skin, black ink, an orange lit window, a warm floor with a sign to mirror
  const synth = () => {
    const sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(48, W / H, 0.05, 200);
    const mk = (geo, col, x, y, z, o = {}, rx = 0) => { const m = new THREE.Mesh(geo, mat(col, { flat: 1, ...o })); m.position.set(x, y, z); m.rotation.x = rx; m.receiveShadow = true; sc.add(m); return m; };
    mk(new THREE.PlaneGeometry(14, 5), '#66788c', 0, 2.5, -1.4);
    const floor = mk(new THREE.PlaneGeometry(14, 9), '#b98a56', 0, 0, 1.5, {}, -Math.PI / 2); floor.userData.mirror = 0.32;
    const win = mk(new THREE.BoxGeometry(1.3, 1.0, 0.06), '#e67e22', 1.65, 1.95, -1.05, { glow: 1 });
    mk(new THREE.BoxGeometry(1.3, 0.65, 0.08), '#2fd4c4', -0.55, 1.45, -0.7);
    mk(new THREE.PlaneGeometry(0.65, 0.65), '#c68642', -1.75, 1.55, -1.37, { fig: 1 });
    mk(new THREE.PlaneGeometry(0.85, 0.55), '#170f1c', 2.75, 0.78, -1.37);
    cam.position.set(0, 1.55, 6.2); cam.lookAt(0, 1.05, -0.5); cam.updateMatrixWorld(true);
    plainU(); U.uKeyRoom.value.set('#ffffff'); U.uKeyFig.value.set('#ffffff'); U.uShRoom.value.set('#ffffff'); U.uShFig.value.set('#ffffff'); U.uSat.value = 1; U.uLampOn.value = 0; U.uMoonOn.value = 0; U.uFrOn.value = 0; U.uRimOn.value = 0;
    pools([{ kind: 'cone', at: [1.6, 3.1, 0.6], to: [1.6, 0, 0.6], deg: 26, col: '#ffbe6a', gain: 1.5, k: 1 }]); wearPools(sc);
    const shot = (mode, take = true) => { if (mode === 'plain') R.render(sc, cam); else lit(R, sc, cam, { state: 'night', on: mode !== 'off' }); fin(); return take ? cap() : null; };
    return { sc, cam, shot, win };
  };
  { const S = synth(), plain = S.shot('plain'), off = S.shot('off'), A = S.shot('lit'), A2 = S.shot('lit');
    const dOff = maxDiff(plain, off), dTwo = maxDiff(A, A2);
    say(dOff === 0, 'pass0-equals-plain', `largest difference ${dOff} of 255 (needs 0)`);
    say(dTwo === 0, 'two-renders-equal', `largest difference between two lit renders ${dTwo} of 255 (needs 0)`);
    const at = (img, v, r = 2) => { const [x, y] = proj(S.cam, v); return sample(img, x, y, r); };
    const skin = at(A, new THREE.Vector3(-1.75, 1.55, -1.37)), skinD = Math.max(...skin.c.map((v, i) => Math.abs(v - [198, 134, 66][i])));
    say(skinD <= 6, 'skin-tone', `skin ${skin.c.join('/')} against #c68642 (198/134/66): most moved ${skinD} of 255 (at most 6)`);
    const ink = at(A, new THREE.Vector3(2.75, 0.78, -1.37), 1), inkMx = Math.max(...ink.c);
    say(inkMx < 40, 'black-ink', `black patch ${ink.c.join('/')}: brightest channel ${inkMx} (under 40)`);
    const wc = at(plain, new THREE.Vector3(1.65, 1.95, -1.0)), wl = at(A, new THREE.Vector3(1.65, 1.95, -1.0));
    say(wl.l <= wc.l * 1.10 + 3, 'glow-window-keeps-colour', `orange window luma ${wc.l.toFixed(1)} plain, ${wl.l.toFixed(1)} lit (at most a tenth lighter); rgb plain ${wc.c.join('/')} lit ${wl.c.join('/')}`);
    const haloP = at(plain, new THREE.Vector3(2.55, 1.95, -1.37), 1), haloL = at(A, new THREE.Vector3(2.55, 1.95, -1.37), 1);
    say(haloL.l - haloP.l >= 5, 'glow-round-window', `just outside the window luma ${haloP.l.toFixed(1)} plain, ${haloL.l.toFixed(1)} lit (+${(haloL.l - haloP.l).toFixed(1)}, needs 5)`);
    { // the sign mirrored in the warm floor, while the pool beside it keeps its warmth
      const mir = new THREE.Vector3(-0.55, -1.45, -0.7), t = S.cam.position.y / (S.cam.position.y + 1.45), fp = S.cam.position.clone().addScaledVector(mir.sub(S.cam.position), t); fp.y = 0;
      const rp = at(plain, fp, 1), rl = at(A, fp, 1), rd = Math.hypot(...rl.c.map((v, i) => v - rp.c[i]));
      say(rd >= 10, 'mirror-shows-sign', `floor where the bright sign mirrors: plain ${rp.c.join('/')}, lit ${rl.c.join('/')} (colour distance ${rd.toFixed(1)} of 255, needs 10)`);
      const pp = at(plain, new THREE.Vector3(1.6, 0, 0.6), 1), pl = at(A, new THREE.Vector3(1.6, 0, 0.6), 1);
      say((pl.c[0] - pl.c[2]) >= (pp.c[0] - pp.c[2]) - 12, 'mirror-keeps-warm-pool', `warm pool warmth R-B ${(pp.c[0] - pp.c[2]).toFixed(0)} plain, ${(pl.c[0] - pl.c[2]).toFixed(0)} lit (loses at most 12)`);
    }
    await grab('lightcheck_synth.jpg');
  }
  { // a body whose points moved since the last picture (a figure, at every cut) stands in its new place in the first picture already
    const S = synth(), P = S.win.geometry.attributes.position; S.sc.traverse(m => { m.userData.mirror = 0; }); S.shot('lit');      // no mirror, as in the street: there the picture itself was old
    for (let i = 0; i < P.count; i++) P.setX(i, P.getX(i) - 1.0); P.needsUpdate = true;
    const A = S.shot('lit'), B = S.shot('lit'), d = maxDiff(A, B); say(d === 0, 'moved-body-at-once', `largest difference between the first and the second picture after a move ${d} of 255 (needs 0)`);
  }
  // ---- a beam cone over a grey room: soft across, gone before the floor, gone along its axis, not drawn by day
  { const sc = new THREE.Scene(), L = sun(sc), cam = new THREE.PerspectiveCamera(45, W / H, 0.05, 200);
    const mk = (geo, x, y, z, rx = 0) => { const m = new THREE.Mesh(geo, mat('#808080', { flat: 1 })); m.position.set(x, y, z); m.rotation.x = rx; m.receiveShadow = true; sc.add(m); return m; };
    mk(new THREE.PlaneGeometry(12, 6), 0, 2.4, -0.6); mk(new THREE.PlaneGeometry(12, 8), 0, 0, 3.2, -Math.PI / 2);
    const A = new THREE.Vector3(0, 3.1, 0.8), T = new THREE.Vector3(0, 0, 1.1), dir = T.clone().sub(A), len = dir.length(); dir.normalize();
    cam.position.set(0, 1.7, 6.5); cam.lookAt(0, 1.3, 0.8); cam.updateMatrixWorld(true);
    plainU(); U.uKeyRoom.value.set('#ffffff'); U.uShRoom.value.set('#ffffff'); U.uSat.value = 1; U.uLampOn.value = 0; U.uMoonOn.value = 0; U.uFrOn.value = 0; U.uRimOn.value = 0;
    pools([{ kind: 'cone', at: A.toArray(), to: T.toArray(), deg: 27, col: '#ffffff', gain: 1, k: 1 }]); wearPools(sc);
    const shot = (mode, state = 'night', take = true) => { if (mode === 'plain') R.render(sc, cam); else lit(R, sc, cam, { state, on: true }); fin(); return take ? cap() : null; };
    const plain = shot('plain'), Aimg = shot('lit');
    const frontPoint = t => { const ax = A.clone().addScaledVector(dir, len * t), toCam = cam.position.clone().sub(ax), rad = toCam.addScaledVector(dir, -toCam.dot(dir)).normalize(); return ax.addScaledVector(rad, Math.tan(27 * Math.PI / 180) * len * t); };
    const beamAt = (img, p, r = 1) => { const [x, y] = proj(cam, p); return sample(img, x, y, r).l; }, midP = frontPoint(0.35), nearP = frontPoint(0.88);
    const midD = beamAt(Aimg, midP) - beamAt(plain, midP), nearD = beamAt(Aimg, nearP) - beamAt(plain, nearP);
    say(midD >= 5, 'beam-is-there', `beam front at 35% of its length is +${midD.toFixed(1)} over the plain render (needs 5)`);
    say(nearD <= Math.max(3, midD * 0.35), 'beam-fades-before-floor', `beam front at 88% of its length is +${nearD.toFixed(1)} against +${midD.toFixed(1)} at 35% (at most a third of it, and at most 3 if that is less)`);
    { const [cx, cy] = proj(cam, midP), row = y => Array.from({ length: 81 }, (_, i) => { const x = Math.round(cx - 40 + i); return x < 0 || x >= W ? 0 : sample(Aimg, x, y, 1).l - sample(plain, x, y, 1).l; }), prof = row(Math.round(cy));
      let step = 0; for (let i = 1; i < prof.length; i++) step = Math.max(step, Math.abs(prof[i] - prof[i - 1]));
      say(step <= 5 && Math.max(...prof) >= 5, 'beam-soft-edge', `across the beam at its 35% point: largest step between neighbours ${step.toFixed(1)} of 255 (at most 5), peak +${Math.max(...prof).toFixed(1)}`); }
    await grab('lightcheck_beam.jpg');
    cam.position.copy(A).addScaledVector(dir, -4.2); cam.lookAt(T); cam.updateMatrixWorld(true);
    const p2 = shot('plain'), a2 = shot('lit'); let n = 0, sum = 0;
    for (let y = H >> 2; y < H - (H >> 2); y += 2) for (let x = W >> 2; x < W - (W >> 2); x += 2) { const k = (y * W + x) * 4; sum += Math.abs(lum([a2[k], a2[k + 1], a2[k + 2]]) - lum([p2[k], p2[k + 1], p2[k + 2]])); n++; }
    say(sum / Math.max(n, 1) < 3, 'beam-gone-along-axis', `looking along the beam: mean difference ${((sum / Math.max(n, 1))).toFixed(2)} of 255 in the middle half (under 3)`);
    cam.position.set(0, 1.7, 6.5); cam.lookAt(0, 1.3, 0.8); cam.updateMatrixWorld(true);
    const dayP = shot('plain'), dayA = shot('lit', 'day'); let dmax = 0;
    for (let y = H >> 3; y < H - (H >> 3); y += 2) for (let x = W >> 3; x < W - (W >> 3); x += 2) { const k = (y * W + x) * 4; dmax = Math.max(dmax, Math.abs(lum([dayA[k], dayA[k + 1], dayA[k + 2]]) - lum([dayP[k], dayP[k + 1], dayP[k + 2]]))); }
    say(dmax <= 3, 'beam-not-by-day', `the same cone by day: largest mean-channel difference ${dmax.toFixed(1)} of 255 in the middle (at most 3)`);
  }
  for (let i = 0; i < bad.length; i += 6) log('WHY ' + bad.slice(i, i + 6).join(' | '));
  if (bad.length && !q.soft) throw new Error(`the light refuses (${bad.length}): ${bad.slice(0, 8).join(' | ')}`);
}
