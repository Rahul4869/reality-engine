// own=last_e: own_last.js at its row 1 (her face at the door), for a scene of its own.
import { make, scene as from } from './own_last.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 1 });
