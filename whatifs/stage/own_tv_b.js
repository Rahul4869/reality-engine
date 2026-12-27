// own=tv_b: own_tv.js from its row 3 on: somebody else reads the news.
import { make, pictures, scene as from } from './own_tv.js';
export { make, pictures }; export const scene = c => from({ ...c, row: c.row + 3 });
