// own=row: everybody of a film side by side, to look at them. For a trial still only.
import { PI } from './daykit.js';
export const make = () => ({});
export function scene(c) { const people = {}, N = Object.keys(c.base); N.forEach((n, i) => { people[n] = { ...c.carry(c.base[n], { x: -5.0 + i * 0.92, z: 5.6, yaw: 0 }), gaze: false, still: 1, face: 'happy' }; }); return { people, things: { bus: { show: false } }, camera: { p: [0, 1.5, 15.6], look: [0, 1.05, 5.6], fov: 36 }, hide: ['kitchenDoor'] }; }
