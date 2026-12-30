// own=turn_c: own_turn.js from its row 4 on, for a scene of its own.
import { make, pictures, scene as from } from './own_turn.js';
export { make, pictures }; export const scene = c => from({ ...c, row: c.row + 4 });
