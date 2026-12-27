// SKINPLAN: where the painted pictures of a place lie (skins.js hangs them): plain numbers, no drawing, so a test can read them.
export const PARTS = ['front', 'far', 'floor'], file = (place, state, part) => `painted_${String(place).toLowerCase().trim().replace(/[^a-z]+/g, '_')}_${state}_${part}.png`;
// the files a scene can use: its place, the lights of its rows
export const wanted = (place, lights, state) => [...new Set(lights.map(state))].flatMap(s => PARTS.map(p => file(place, s, p)));
// a front of n pictures side by side round x = 0, each w x h metres; every second one is mirrored, so two edges that meet are the same edge. hole [x0, x1, height]: a door of ours opens there; its piece of the picture is the "plug", shown while the door is away.
export function panels({ w, h, n = 1, hole = null, clip = null }) {
  const out = [], piece = (c, m, x0, x1, y0, y1, plug) => { if (clip) { x0 = Math.max(x0, clip[0]); x1 = Math.min(x1, clip[1]); } if (x1 - x0 < 1e-6 || y1 - y0 < 1e-6) return; const u = x => m ? 0.5 - (x - c) / w : 0.5 + (x - c) / w, p = { x: [x0, x1], y: [y0, y1], u: [u(x0), u(x1)], v: [y0 / h, y1 / h] }; if (plug) p.plug = true; out.push(p); };
  for (let i = 0; i < n; i++) { const k = i - (n - 1) / 2, c = k * w, m = Math.abs(Math.round(k)) % 2 === 1, a = c - w / 2, b = c + w / 2;
    if (hole && hole[0] >= a && hole[1] <= b) { piece(c, m, a, hole[0], 0, h); piece(c, m, hole[1], b, 0, h); piece(c, m, hole[0], hole[1], hole[2], h); piece(c, m, hole[0], hole[1], 0, hole[2], true); } else piece(c, m, a, b, 0, h); }
  return out;
}
// A ROOM (K.inside = [x0, x1, y0, y1, z0, z1]): its painting is as high as the room and lies OFF before the back wall and the two side walls, so all that hangs flat on them is behind it; what people touch stands further in.
export const OFF = 0.17, SIDE = 0.06;
export function room([x0, x1, , y1, z0, z1]) { const h = y1, x = (x0 + x1) / 2, z = (z0 + z1) / 2, d = (z1 - z0) / 2, w = (x1 - x0) / 2;
  return { hide: [], front: [{ at: [x, 0, z0 + OFF], yaw: 0, h, clip: [-w, w] }, { at: [x0 + SIDE, 0, z], yaw: Math.PI / 2, h, clip: [-d, d], far: 1 }, { at: [x1 - SIDE, 0, z], yaw: -Math.PI / 2, h, clip: [-d, d], far: 1 }], floor: { at: [x, 0.006, z], w: 2 * w, d: 2 * d, tile: 6 } }; }
// how many pictures of width w fill a wall of width 2 * half, one in the middle
export const count = (w, half) => 2 * Math.ceil(Math.max(0, half / w - 0.5) - 1e-9) + 1;
// AN OPEN PLACE: its picture runs all round on a ring of radius r, n times (an even number, every second one mirrored), its middle straight behind the scene (-z); its horizon, the share "sky" up from its lower edge, stands at the height of the eye
export function ring({ r, n, eye, sky }, asp) { const w = 2 * Math.PI * r / n, h = w / asp; return { w, h, y: eye - sky * h, u: k => k * n + 0.5 + (n / 2) % 2 }; }
// A SCENE WITH A WORLD OF ITS OWN (own_*.js) may export pictures = {name: {file, for: the thing it stands behind or replaces, hide: [things], at, turn, w, n, hole, far, gain}}; have = the names whose file is there
export function hung(r, list, have) { const things = { ...r.things }; for (const n of have) { const p = list[n], v = r.things[p.for], on = !!v && v.show !== false; things['pic_' + n] = { show: on, at: p.at, turn: p.turn || [0, 0, 0] }; if (on) for (const h of p.hide || []) things[h] = { ...things[h], show: false }; } return { ...r, things }; }
