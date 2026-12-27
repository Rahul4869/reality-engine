// own=sale_b2: own_sale.js from its row 6 on, for a scene of its own.
import { make, scene as from } from './own_sale.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 6 });
