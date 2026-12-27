// own=post_c: own_post.js from its row 24 on.
import { make, scene as from } from './own_post.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 24 });
