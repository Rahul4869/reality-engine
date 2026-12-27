// own=frozen_c: own_frozen.js from its row 10 on, for a scene of its own.
import { make, scene as from } from './own_frozen.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 10 });
