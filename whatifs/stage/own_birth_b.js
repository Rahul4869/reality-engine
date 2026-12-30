// own=birth_b: own_birth.js from its row 1 on: the way is free.
import { make, scene as from } from './own_birth.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 1 });
