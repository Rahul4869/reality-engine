// only for trials: the pose a man is in before a deed, by the name of a stance
import { STANCES as ICE } from './deeds_ice.js';
import { STANCES as M1 } from './deeds_moves1.js';
import { place } from './motion.js';
const ALL = { ...ICE, ...M1 };
export const pose0 = (f, w) => w.p0 ? { ...w.a, pose0: place(ALL[w.p0](f, 'x'), w.a.from[0], 0, w.a.from[1], w.a.yaw || 0) } : w.a;
