// own=leaf_b: own_leaf.js from its row 1 on: the photo on her phone.
import { make, scene as from } from './own_leaf.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 1 });
