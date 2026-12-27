// own=sale_c: own_sale.js from its row 5 on, for a scene of its own.
import { make, scene as from } from './own_sale.js';
export { make }; export const scene = c => from({ ...c, row: c.row + 5 });
