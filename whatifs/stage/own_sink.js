// own=sink: own_case.js from its row 1 on: she sinks onto the case.
import { make, scene as from } from './own_case.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 1 });
