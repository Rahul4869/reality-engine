// own=aside_b: own_aside.js from its row 2 on, for a scene of its own.
import { make, pictures, scene as from } from './own_aside.js';
export { make, pictures }; export const scene = c => from({ ...c, row: c.row + 2 });
