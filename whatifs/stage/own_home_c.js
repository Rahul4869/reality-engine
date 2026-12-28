// own=home_c: own_home.js from its row 5 on, for a scene of its own.
import { make, pictures, scene as from } from './own_home.js';
export { make, pictures }; export const scene = c => from({ ...c, row: c.row + 5 });
