// own=crowd_c: own_crowd.js from its row 4 on, for a scene of its own.
import { make, scene as from } from './own_crowd.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 4 });
