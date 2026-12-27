// own=ten: own_fan.js with all ten notes.
import { make, scene as from } from './own_fan.js';
export { make }; export const scene = c => from({ ...c, words: ['10'] });
