// own=pack_b: own_pack.js from its row 1 on: the lid comes down.
import { make, scene as from } from './own_pack.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 1 });
