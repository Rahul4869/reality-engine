// own=last_b: own_last.js from its row 5 on, for a scene of its own.
import { make, scene as from } from './own_last.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 5 });
