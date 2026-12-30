// HELDCHECK: what a hand holds is seen: the figure and the thing drawn in flat colours (thing red, figure blue) at 480x270 waist size,
// from the front and 45 degrees either side, for hold, talk, idle, walk and give in the right hand. One line a measure:
// held <thing> <action> <view> vis=<share of the thing's own outline pixels still seen with the figure there> tot=<its pixels alone>
// up=<degrees its own +y stands from upright, vessels> pen=<mm a finger goes through it, hold> glass=<its glass normal towards the eye> glasshead=<towards his head>
// exit 1 with the reasons (soft=1 reports only). sheet=1 draws out/held_after.png: every thing in a hand, named. empty=1 hashes the empty hands' geometry.
import * as THREE from 'three'; import { U } from './ink.js'; import { person } from './people.js'; import * as ACT from './actions.js';
import * as TH from './things.js'; import { hang, heldSw, HELD } from './paper.js'; import { V } from './shapes.js';
const SKIP = new Set(['canoe', 'fridge', 'ticketdesk', 'sheetline', 'trolley_caserow', 'photocamera', 'stopsign', 'bus', 'doorway', 'chair', 'officechair', 'mayorchair', 'car', 'van', 'motorbike', 'bicycle', 'piano', 'televisions', 'television', 'pram', 'sailboat', 'captaincap']);      // planted or room-sized: no one hand holds them (a head-sized cap is worn, not held round)
const THIN = new Set(['pencil', 'fork', 'spoon', 'keys', 'glasses']);      // thinner than 3 cm across: 45 % seen is enough (the rest: 60 %)
const VESSELS = new Set(['cup', 'bowl', 'plate', 'jamJar', 'kettle', 'cake']);      // their opening is their own +y: upright while nobody drinks or pours
const GLASS = new Set(['phone', 'wristphone_case']);
const AT = { hold: 1, talk: 1.2, idle: 1, walk: null, give: 0.52, point: 0.5 };
const VIEWS = { front: 0, left45: Math.PI / 4, right45: -Math.PI / 4 };
export async function film(R, W, H, grab, q, log) {
  const names = q.things ? q.things.split(',') : Object.keys(TH.ALL).filter(n => !SKIP.has(n)), acts = q.actions ? q.actions.split(',') : ['hold', 'talk', 'idle', 'walk', 'give'];
  const views = q.views ? q.views.split(',') : Object.keys(VIEWS), penOn = q.pen !== '0';
  const sc = new THREE.Scene(); sc.background = new THREE.Color('#000000');
  const fig = person('you'); fig.eye = V(0, 1.5, 3); sc.add(fig.root);
  const RED = new THREE.MeshBasicMaterial({ color: '#ff0000', side: THREE.DoubleSide }), BLUE = new THREE.MeshBasicMaterial({ color: '#0000ff', side: THREE.DoubleSide });
  const flat = root => root.traverse(o => { if (!o.isMesh) return; o.userData.orig = o.userData.orig || o.material; o.userData.hull = o.material.side === THREE.BackSide; if (o.userData.hull) { o.visible = false; return; } o.material = root === fig.root ? BLUE : RED; });
  const made = {}; for (const n of names) { const o = TH.ALL[n] && TH.ALL[n]({ text: 'HELD' }); if (!o) throw new Error(`no such thing: ${n}`); made[n] = o; o.root.visible = false; sc.add(o.root); }
  const flat2 = document.createElement('canvas'); flat2.width = W; flat2.height = H; const g2 = flat2.getContext('2d', { willReadFrequently: true });
  const reds = () => { g2.drawImage(R.domElement, 0, 0); const d = g2.getImageData(0, 0, W, H).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] > 165 && d[i + 1] < 115 && d[i + 2] < 115) n++; return n; };
  const poseOf = (act, holds) => {
    const c = { fig, from: { x: 0, z: 0, yaw: 0 }, to: { x: 0, z: 0.9, yaw: 0 }, target: [0.22, 1.18, 0.72], holds: holds || null, d: 4, seed: 0.4, side: 'R' };
    const fn = ACT.DEEDS[act](c), t = AT[act] === null ? fn.total * 0.55 : AT[act];
    fig.reset(); for (let u = Math.max(0, t - 0.3); u < t; u += 0.01) fig.sim(fn(Math.min(u + 0.01, t)), 0.01);
    const P = fn(t); fig.apply(P); return { fn, P, t };
  };
  const camAt = (P, az) => { const tx = P.x || 0, tz = P.z || 0, d = 2.5; return { pos: V(tx + d * Math.sin(az), 1.42, tz + d * Math.cos(az)), look: V(tx, 1.27, tz) }; };
  // the right fingers as figure.js draws them: centreline points and their radii, in the figure's own metres
  const fingers = (P, J) => { const a = J.armR, g = P.gR || {}, k = -1, z = 1.10 * (g.size || 1) * (fig.look.hand || 1), fat = fig.look.fat || 1, hd = a.hd, hn = a.hn;
    const lat = new THREE.Vector3().crossVectors(hn, hd).multiplyScalar(k), at = (x, y, n) => a.wr.clone().addScaledVector(hd, x * z).addScaledVector(lat, y * z).addScaledVector(hn, n * z);
    const curl = g.curl || [0.3, 0.35, 0.4, 0.45, 0.5], sp = g.spread ?? 0.12, len = [0.060, 0.068, 0.077, 0.071, 0.056], out = [];
    for (let i = 0; i < 5; i++) { let p, d; if (i === 0) { p = at(0.020, 0.026, 0.004); d = lat.clone().multiplyScalar(0.85 - 0.5 * curl[0]).addScaledVector(hd, 0.62).addScaledVector(hn, 0.25 + 0.7 * curl[0]).normalize(); }
      else { const y = (2.5 - i) * 0.0218; p = at(0.080 - (i === 4 ? 0.006 : 0), y, 0); d = hd.clone().addScaledVector(lat, (2.5 - i) * sp).normalize(); }
      const pts = [p.clone()], axis = i === 0 ? new THREE.Vector3().crossVectors(d, hn).normalize() : new THREE.Vector3().crossVectors(hd, hn).normalize();
      for (let j = 0; j < 3; j++) { d = d.clone().applyAxisAngle(axis, curl[i] * (i === 0 ? 0.35 : (j === 0 ? 0.85 : 0.95))); p = p.clone().addScaledVector(d, len[i] * z * [0.42, 0.32, 0.26][j]); pts.push(p); }
      const r = (i === 0 ? 0.0148 : i === 4 ? 0.0112 : 0.0124) * z * fat;
      for (let s = 0; s < pts.length - 1; s++) for (let u = 0; u < 6; u++) out.push([pts[s].clone().lerp(pts[s + 1], u / 6), r]); }
    return out; };
  const penOf = (o, P, J) => {   // deepest a finger tube goes into the thing, in mm: signed distance to the nearest face, its sign by ray crossings (three ways, majority: an open end leaks one way only)
    o.root.updateMatrixWorld(true); const tris = [], meshes = [], va = V();
    o.root.traverse(m => { if (!m.isMesh || m.userData.hull) return; const g = m.geometry, pos = g.getAttribute('position'), idx = g.index, M = m.matrixWorld, plane = g.type === 'PlaneGeometry' || g.type === 'CircleGeometry'; if (!plane) meshes.push(m);     // a lens plane is no solid wall for the crossings
      const at = i => va.fromBufferAttribute(pos, i).applyMatrix4(M).clone();     // (cloned per corner below; va is scratch)
      const tri = (a, b, c) => { const n = new THREE.Vector3().crossVectors(b.clone().sub(a), c.clone().sub(a)); if (n.lengthSq() > 0) n.normalize(); tris.push([a, b, c, plane, n]); };
      if (idx) for (let i = 0; i < idx.count; i += 3) tri(at(idx.getX(i)), at(idx.getX(i + 1)), at(idx.getX(i + 2)));
      else for (let i = 0; i < pos.count; i += 3) tri(at(i), at(i + 1), at(i + 2)); });
    const ray = new THREE.Raycaster(), cp = V(), dirs = [[1, 0.37, 0.731], [0.23, 1, 0.41], [-0.71, 0.19, 1]].map(d => V(...d).normalize()); let worst = -1e9;
    for (const [p, r] of fingers(P, J)) { let dmin = 1e9, near = null, nearPt = null;
      for (const t of tris) { new THREE.Triangle(t[0], t[1], t[2]).closestPointToPoint(p, cp); const d = cp.distanceTo(p); if (d < dmin) { dmin = d; near = t; nearPt = cp.clone(); } }
      if (!near) continue;
      let inside = false;
      if (!near[3]) { let odd = 0; for (const d of dirs) { ray.set(p, d); ray.far = 50; if (ray.intersectObjects(meshes, false).length % 2) odd++; } inside = odd >= 2; }
      const sd = near[3] ? p.clone().sub(nearPt).dot(near[4]) : inside ? -dmin : dmin;     // a plane's own two sides: behind it is outside, not inside it
      if (near[3]) { if (Math.abs(sd) <= r) worst = Math.max(worst, (r - Math.abs(sd)) * 1000); }     // through a plane: the tube crosses it
      else if (sd <= r && sd >= -(r + 0.03)) worst = Math.max(worst, (r - sd) * 1000); }
    return Math.max(0, worst); };
  if (q.empty) {   // the empty hands, drawn as always: a hash of the palm and finger geometry itself (CPU numbers, no pixels)
    const mix = (h, v) => { const n = Math.round(v * 1e5); h = Math.imul(h ^ (n & 0xffff), 16777619) >>> 0; return Math.imul(h ^ ((n >> 16) & 0xffff), 16777619) >>> 0; };
    for (const act of q.actions ? q.actions.split(',') : ['idle', 'talk', 'walk', 'give']) {
      const { P } = poseOf(act, null); let h = 2166136261 >>> 0;
      for (const s of 'LR') for (const n of [`palm${s}`, ...[0, 1, 2, 3, 4].map(i => `f${s}${i}`)]) { const part = fig.lofts[n]; if (!part) continue; for (const v of part.pos.array) h = mix(h, v); for (const v of part.nor.array) h = mix(h, v); }
      log(`empty ${act} ${('0000000' + h.toString(16)).slice(-8)}`); }
    await grab('held_empty.jpg'); return; }
  if (q.sheet) {   // every thing in a hand, in its own colours, named: one sheet
    const restore = root => root.traverse(o => { if (o.isMesh && o.userData.orig) { o.material = o.userData.orig; o.visible = true; } });
    restore(fig.root); for (const n of names) restore(made[n].root);
    sc.background = new THREE.Color('#e8e2d4'); U.uPx.value = 4.8; U.uMoonOn.value = 0; U.uLampOn.value = 0; U.uVig.value = 0;
    const { P } = poseOf('hold', names[0]), cols = 6, rows = Math.ceil(names.length / cols), cw = Math.floor(W / cols), ch = Math.floor(H / rows);
    const cam = new THREE.PerspectiveCamera(30, cw / ch, 0.05, 50); R.setScissorTest(true); R.autoClear = false;
    names.forEach((n, i) => { const o = made[n]; fig.root.visible = true; for (const m of names) made[m].root.visible = m === n;
      hang(o, fig.J, V(P.x || 0, 1.42, (P.z || 0) + 2.5), P.yaw || 0, 'R', heldSw(fig, n, 'R'), 'hold', n);
      const c = camAt(P, 0); cam.position.copy(c.pos); cam.lookAt(c.look); cam.updateProjectionMatrix();
      R.setViewport((i % cols) * cw, H - (Math.floor(i / cols) + 1) * ch, cw, ch); R.setScissor((i % cols) * cw, H - (Math.floor(i / cols) + 1) * ch, cw, ch); R.clear(); R.render(sc, cam); });
    R.setScissorTest(false); R.setViewport(0, 0, W, H);
    const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d');
    g.font = `600 ${Math.max(14, Math.round(ch * 0.12))}px Arial, sans-serif`; g.fillStyle = '#16121c'; g.textBaseline = 'bottom';
    names.forEach((n, i) => g.fillText(n, (i % cols) * cw + 8, (Math.floor(i / cols) + 1) * ch - 6));
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.NoColorSpace;
    const ls = new THREE.Scene(), lc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    ls.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthTest: false, depthWrite: false })));
    R.render(ls, lc); await grab('held_after.png'); return; }
  poseOf(acts[0], names[0]);      // one apply first: the figure's merged meshes (and its fold) exist only after it, and flat() must recolour them too
  flat(fig.root); for (const n of names) flat(made[n].root);
  const cam = new THREE.PerspectiveCamera(30, W / H, 0.05, 50); let combos = 0, fails = 0, why = [];
  for (const act of acts) {
    const { P } = poseOf(act, names[0]);   // the pose is the same for every thing: only the hang differs
    for (const n of names) { const o = made[n], sw = heldSw(fig, n, 'R');
      for (const v of views) { const c = camAt(P, VIEWS[v]); cam.position.copy(c.pos); cam.lookAt(c.look); cam.updateMatrixWorld(true);
        hang(o, fig.J, c.pos, P.yaw || 0, 'R', sw, act, n); o.root.updateMatrixWorld(true);
        fig.root.visible = false; for (const m of names) made[m].root.visible = m === n; R.render(sc, cam); const tot = reds();
        fig.root.visible = true; R.render(sc, cam); const vis = reds();
        const up = VESSELS.has(n) ? Math.acos(Math.min(1, Math.max(-1, V(0, 1, 0).applyQuaternion(o.root.quaternion).y))) * 180 / Math.PI : -1;
        const pen = penOn && act === 'hold' && v === views[0] ? penOf(o, P, fig.J) : -1;
        let glass = null, glasshead = null;
        if (GLASS.has(n)) { const zn = V(0, 0, 1).applyQuaternion(o.root.quaternion), gp = o.root.position.clone().add(V(...(o.grip || [0, 0, 0])).applyQuaternion(o.root.quaternion));
          glass = zn.dot(c.pos.clone().sub(gp).normalize()); glasshead = zn.dot(fig.J.headPos.clone().sub(gp).normalize()); }
        const share = tot > 0 ? vis / tot : 0, need = THIN.has(n) ? 0.45 : 0.6;
        combos++; const bad = (tot > 0 && share < need) || (up > 12) || (pen > 6) || (glass !== null && ((act === 'give' || act === 'point') ? glass < 0.55 : glasshead < 0.55));
        if (bad) { fails++; why.push(`${n} ${act} ${v} vis=${share.toFixed(2)} (needs ${need})${up > 12 ? ` up=${up.toFixed(1)}` : ''}${pen > 6 ? ` pen=${pen.toFixed(1)}mm` : ''}${glass !== null && ((act === 'give' || act === 'point') ? glass < 0.55 : glasshead < 0.55) ? ` glass=${glass.toFixed(2)} glasshead=${glasshead.toFixed(2)}` : ''}`); }
        log(`held ${n} ${act} ${v} vis=${tot ? share.toFixed(3) : '0.000'} tot=${tot} up=${up < 0 ? '-1' : up.toFixed(1)} pen=${pen < 0 ? '-1' : pen.toFixed(1)}${glass === null ? '' : ` glass=${glass.toFixed(2)} glasshead=${glasshead.toFixed(2)}`}`); } } }
  await grab('held_check.jpg');
  log(`heldcheck done things=${names.length} combos=${combos} fails=${fails}`);
  for (let i = 0; i < why.length; i += 6) log('WHY ' + why.slice(i, i + 6).join(' | '));
  if (fails && !q.soft) throw new Error(`held things refuse (${fails}): ${why.slice(0, 8).join(' | ')}`);
}
