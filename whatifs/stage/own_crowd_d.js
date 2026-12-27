// own=crowd_d: own_crowd.js at its row 6 (the crowd again, nearer), for a scene of its own.
import { make, scene as from } from './own_crowd.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 6 });
