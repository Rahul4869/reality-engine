// The same instant as own_stop.js, come back to later in the film: a name of its own, so that its clock starts anew (own.js counts all rows of one name as one moment). Four seconds long: own_stop.js knows it by that.
import { make, scene as from } from './own_stop.js'; import { flash } from './own.js';
export { make }; export const scene = c => ({ ...from(c), flash: flash(c.t, 0) });      // the slap itself: one picture in black and white
