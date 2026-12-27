// own=frozen_d: own_frozen.js from its row 15 on.
import { make, scene as from } from './own_frozen.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 15 });
