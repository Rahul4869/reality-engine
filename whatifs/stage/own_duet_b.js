// own=duet_b: own_duet.js from its row 2 on, for a scene of its own.
import { make, pictures, scene as from } from './own_duet.js';
export { make, pictures }; export const scene = c => from({ ...c, row: c.row + 2 });
