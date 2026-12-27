// own=last_g: own_last.js from its row 9 on: the same instant seen from the wall.
import { make, scene as from } from './own_last.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 9 });
