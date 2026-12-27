// own=door_b: own_door.js from its row 1 on: his face, the red door and the other behind his shoulder.
import { make, scene as from } from './own_door.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 1 });
