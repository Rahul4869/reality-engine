// own=last_f: own_last.js from its row 3 on (the slap, and the bus goes round him), for a scene of its own.
import { make, scene as from } from './own_last.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 3 });
