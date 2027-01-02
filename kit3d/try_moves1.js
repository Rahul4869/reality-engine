// what is tried: n name, d deed, as stance before, at, yaw, a more, thing, cam { d far, az, h, y, x }
import { STANCES as ICE } from './deeds_ice.js';
import { STANCES } from './deeds_moves1.js';
import { place } from './motion.js';
const P = Math.PI, E = P / 2, me = { at: [0, 60], yaw: P }, gK = (x, z) => x < 0 ? 0.16 : 0;
export const TRY = [
  { n: 'fall_left', d: 'fall_standing', at: [0, 0], yaw: E, a: { with: me, knees: 0 }, cam: { d: 4.6, az: -0.5, h: 0.5, y: 0.7, x: 0.1 } },
  { n: 'fall_knees', d: 'fall_standing', at: [0, 0], yaw: E, a: { with: me, knees: 1 }, cam: { d: 4.6, az: 0.9, h: 0.5, y: 0.7, x: 0.1 } },
  { n: 'fall_back', d: 'fall_standing', at: [0, 0], yaw: E, a: { with: { at: [60, 0], yaw: -E } }, cam: { d: 4.6, az: 0.3, h: 0.5, y: 0.7, x: -0.4 } },
  { n: 'stand_up', d: 'stand_up', as: 'kneel', at: [0, 0], yaw: 0.9, cam: { d: 4.2 } },
  { n: 'kneel_down', d: 'kneel_down', at: [0, 0], yaw: 0.9, cam: { d: 4.2 } },
  { n: 'walk', d: 'walk', at: [-1.7, 0], yaw: E, to: [1.7, 0], cam: { d: 6.2, x: 1.7 } },
  { n: 'walk_open', d: 'walk_open_hands', at: [-0.8, 0], yaw: 0.6, to: [0.3, 1.6], cam: { d: 5.2, az: 0.1, x: 0.5 } },
  { n: 'push_near', d: 'push_boat', at: [-1.5, 0], yaw: E, a: { until: 2.2 }, thing: [0, 0, 0], cam: { d: 6.0, x: 1.4, az: -0.35 } },
  { n: 'push_run', d: 'push_boat', at: [-3.4, 0.9], yaw: E, a: { until: 99 }, thing: [0, 0, 0], lying: 1, cam: { d: 8.5, x: 3.0, az: -0.35 } },
  { n: 'tip_over', d: 'tip_over', at: [-1.4, 0], yaw: E, thing: [0, 0, 0], cam: { d: 6.2, az: -0.55, x: 0.9 } },
  { n: 'climb_in', d: 'climb_in', at: [0, -1.15], yaw: 0, thing: [0, 0, 0], lying: 1, cam: { d: 5.2, az: 2.7, h: 0.8 } },
  { n: 'throw_weight', d: 'throw_weight', as: 'in_boat', at: [-0.10, 0], yaw: 0, boat: 1, lying: 1, cam: { d: 4.2, az: 2.8, h: 0.6, y: 0.6 } },
  { n: 'climb_out', d: 'climb_out', as: 'in_boat', at: [0, 0], yaw: E, thing: [0, 0, 0], lying: 1, cam: { d: 5.2, az: 2.7, h: 0.8 } },
  { n: 'legs_fail', d: 'legs_fail', as: 'sit_kerb', at: [-0.2, 0], yaw: E, g: gK, cam: { d: 3.9, az: 0.7, h: 0.5, y: 0.6 } },
  { n: 'sit_on_kerb', d: 'sit_on_kerb', at: [-0.55, 0], yaw: E, g: gK, cam: { d: 4.4, az: 0.6, h: 0.6 } },
  { n: 'kerb_up', d: 'stand_up', as: 'sit_kerb', at: [-0.2, 0], yaw: E, g: gK, cam: { d: 4.2, az: 0.6, h: 0.5 } },
  { n: 'crawl', d: 'crawl', as: 'prone', at: [-1.2, 0], yaw: E, to: [0.4, 0], cam: { d: 4.4, h: 0.5, y: 0.3, x: 0.4, az: 0.5 } },
  { n: 'arms_hang', d: 'arms_hang', at: [0, 0], yaw: 0.5, a: { until: 2.4 }, cam: { d: 3.4, y: 1.1, h: 0.2 } },
  // the film's own way: four men at the end of the lying boat, each started where the movement begins; and a man who was seen elsewhere walks to his work first
  { n: 'push_four', d: 'push_boat', at: [-1.82, -0.215], yaw: E, a: { until: 2.6 }, thing: [0, 0, 0], lying: 1, men: [[-1.82, 0.215], [-1.82, -0.60], [-1.82, 0.60]], cam: { d: 6.0, x: 1.2, az: -0.9, h: 0.7 } },
  { n: 'four_front', d: 'push_boat', at: [-1.82, -0.215], yaw: E, a: { until: 2.6 }, thing: [0, 0, 0], lying: 1, men: [[-1.82, 0.215], [-1.82, -0.60], [-1.82, 0.60]], cam: { d: 5.6, x: 1.0, az: 0.75, h: 0.9 } },
  { n: 'walk_tip', d: 'tip_over', at: [-2.0, 2.2], yaw: 1.9, a: { prev: {} }, thing: [0, 0, 0], cam: { d: 6.6, az: -0.75, x: 1.3, h: 0.8 } },
  { n: 'walk_in', d: 'climb_in', at: [-1.9, -2.0], yaw: 0.6, a: { prev: {} }, thing: [0, 0, 0], lying: 1, cam: { d: 6.0, az: 2.5, h: 0.9, x: 1.2, z: -0.6 } }];
export const args = (fig, c) => { const as = c.as || 'stand', P0 = place((STANCES[as] || ICE[as])(fig, 'man'), c.at[0], 0, c.at[1], c.yaw); return { from: c.at, to: c.to || c.at, yaw: c.yaw, speed: 1, name: 'man', as, y: c.boat ? 0.055 : 0, pose0: P0, until: 9, ground: c.g, thing: c.thing && { name: 'boat', at: c.thing, yaw: E, state: { lying: c.lying || 0 } }, ...c.a }; };
