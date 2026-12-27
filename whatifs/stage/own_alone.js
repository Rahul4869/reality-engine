// own=alone: own_last.js from its row 10 on: 0 he alone at the post, the empty street behind him, 1 the same nearer.
import { make, scene as from } from './own_last.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 10 });
