// The same instant as own_stop.js, come back to later in the film: a name of its own, so that its clock starts anew (own.js counts all rows of one name as one moment). Four seconds long: own_stop.js knows it by that.
import { make, scene as from } from './own_stop.js'; import { flash } from './own.js';
// second cut: the spilled cup hangs in the air before the lens (the pedal in the dark told nothing)
const CUP = t => ({ p: [-0.62 - 0.12 * (t - 0.76), 0.74, 1.62 + 0.14 * (t - 0.76)], look: [-1.38, 0.79, 2.72], fov: 20 });
export { make }; export const scene = c => { const s = from(c), t = c.t, cup = t >= 0.76 && t < 1.21; return { ...s, ...(cup ? { camera: CUP(t), upright: { ...CUP(t), fov: 40 } } : {}), flash: flash(t, 0) }; };      // flash = the slap itself: one picture in black and white
