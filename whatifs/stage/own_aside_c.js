// own=aside_c: own_aside.js from its row 3 on, for a scene of its own.
import { make, scene as from } from './own_aside.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 3 });
