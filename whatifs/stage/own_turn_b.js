// own=turn_b: own_turn.js from its row 2 on, for a scene of its own.
import { make, pictures, scene as from } from './own_turn.js';
export { make, pictures }; export const scene = c => from({ ...c, row: c.row + 2 });
