// own=home_e: own_home.js from its row 8 on.
import { make, scene as from } from './own_home.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 8 });
