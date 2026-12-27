// own=home_d: own_home.js from its row 6 on.
import { make, scene as from } from './own_home.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 6 });
