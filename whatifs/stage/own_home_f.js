// own=home_f: own_home.js from its row 11 on: he before the wall of notes.
import { make, pictures, scene as from } from './own_home.js';
export { make, pictures }; export const scene = c => from({ ...c, row: c.row + 11 });
