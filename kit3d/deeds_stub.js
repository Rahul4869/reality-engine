// STUB, for the walk without drawing only: every deed of lists.json that no part has built yet, as a plain change of stance. Never for pictures.
import { STANCES as ICE } from './deeds_ice.js'; import { place as put, mix, E } from './motion.js';
const L = globalThis.READ('lists.json'), mk = n => (fig, a) => { const d = L.deeds[n], as = d.to === 'same' ? a.as : d.to, go = d.target === 'spot', S = STANCES[as] || STANCES.stand, end = as === 'aim' ? a.pose0 : put(S(fig, a.name), a.to[0], 0, a.to[1], go ? a.toYaw ?? a.yaw : a.yaw), len = Math.max(d.takes || 1, d.least || 0.5) * (a.speed || 1); return { len, end: { at: a.to, yaw: go ? a.toYaw ?? a.yaw : a.yaw }, pose: u => { const k = E.io(Math.min(1, Math.max(0, u / len))); return { ...end, ...mix(a.pose0, end, k) }; } }; };
export const STANCES = { ...ICE, run: ICE.stand, prone: ICE.lie, sit_kerb: ICE.sit, in_boat: ICE.sit };
export const DEEDS = Object.fromEntries(Object.keys(L.deeds).map(n => [n, mk(n)]));

