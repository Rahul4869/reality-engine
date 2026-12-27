// own=swerve_c: own_swerve.js from its row 5 on, for a scene of its own.
import { make, scene as from } from './own_swerve.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 5 });
