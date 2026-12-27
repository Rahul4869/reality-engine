// SKINPLAN: where the painted pictures of a place lie (skins.js hangs them): plain numbers, no drawing, so a test can read them.
export const PARTS = ['front', 'far', 'floor'], file = (place, state, part) => `painted_${String(place).toLowerCase().trim().replace(/[^a-z]+/g, '_')}_${state}_${part}.png`;
// the files a scene can use: its place, the lights of its rows
export const wanted = (place, lights, state) => [...new Set(lights.map(state))].flatMap(s => PARTS.map(p => file(place, s, p)));
// a front of n pictures side by side round x = 0, each w x h metres; every second one is mirrored, so two edges that meet are the same edge. hole [x0, x1, height]: a door of ours opens there; its piece of the picture is the "plug", shown while the door is away.
export function panels({ w, h, n = 1, hole = null }) {
  const out = [], piece = (c, m, x0, x1, y0, y1, plug) => { if (x1 - x0 < 1e-6 || y1 - y0 < 1e-6) return; const u = x => m ? 0.5 - (x - c) / w : 0.5 + (x - c) / w, p = { x: [x0, x1], y: [y0, y1], u: [u(x0), u(x1)], v: [y0 / h, y1 / h] }; if (plug) p.plug = true; out.push(p); };
  for (let i = 0; i < n; i++) { const k = i - (n - 1) / 2, c = k * w, m = Math.abs(Math.round(k)) % 2 === 1, a = c - w / 2, b = c + w / 2;
    if (hole && hole[0] >= a && hole[1] <= b) { piece(c, m, a, hole[0], 0, h); piece(c, m, hole[1], b, 0, h); piece(c, m, hole[0], hole[1], hole[2], h); piece(c, m, hole[0], hole[1], 0, hole[2], true); } else piece(c, m, a, b, 0, h); }
  return out;
}
