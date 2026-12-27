// own=frozen_f: own_frozen.js from its row 21 on.
import { make, scene as from } from './own_frozen.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 21 });
