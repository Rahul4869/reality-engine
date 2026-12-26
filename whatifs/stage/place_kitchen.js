// PLACE kitchen: the pattern every place_NAME.js follows. place(o) returns K:
//   root     THREE.Group with everything in it. Metres; the back wall is at z = 0, the floor at y = 0, people stand at z > 0 and the front camera looks towards -z. A person with yaw 0 faces +z.
//   spots    the six spots where people stand: {x, z, yaw}, each on free floor, at least 0.6 m from the next and from any thing. what = the thing that stands there, by its name in things
//   views    front, left, right: {p, look, fov}; from each the whole room reads and nothing stands before the lens
//   see(v)   shows what this view needs and hides the wall the camera looks through; the shell calls it once a shot
//   light(n) "day", "evening" or "night": sets the colours in U, returns {key: [x, y, z] towards the light, back: colour behind the room}
//   things   {name: {open(k) 0 to 1, at: [x, y, z] where a hand takes hold}}: what can be opened or worked
//   put      {name: [x, y, z]}: tops where a thing can be laid down (counter, table)
//   walls    {name: {x, y, z, yaw}}: flat free places 0.5 m wide where a note can hang
//   reset()  everything back as at the start; update(t) the small life of the room, t in seconds, the same t gives the same picture
//   weather  'dry' or 'wet' (o.weather, else ?weather= of the page): rain on the window and the street. A place may have more views than the three.
import * as THREE from 'three'; import { U } from './ink.js'; import { place as room } from './kitchen.js';
const C = h => new THREE.Color(h);
export const weather = o => o.weather || (globalThis.location ? new URLSearchParams(globalThis.location.search).get('weather') : '') || 'dry';
export function place(o = {}) {
  const R = room(o), K = { root: R.root, room: R }, wet = weather(o) !== 'dry'; K.spots = {
    back_left: { x: -2.3, z: 1.0, yaw: 0, what: '' }, back: { x: -0.1, z: 1.0, yaw: 0, what: 'window' }, back_right: { x: 2.45, z: 1.55, yaw: Math.PI, what: 'fridge' },
    left: { x: -2.3, z: 2.4, yaw: 0.9, what: '' }, right: { x: 2.4, z: 2.5, yaw: -0.9, what: '' }, front: { x: 0.2, z: 2.9, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.2, 1.45, 5.6], look: [0.2, 1.15, 0], fov: 38 }, left: { p: [-2.7, 1.6, 4.3], look: [1.3, 1.05, 0.6], fov: 42 }, right: { p: [2.9, 1.6, 4.3], look: [-1.2, 1.05, 0.6], fov: 42 }, back: { p: [1.0, 1.6, 0.75], look: [-0.5, 1.15, 4.6], fov: 50 } };
  K.see = v => { R.near.visible = false; R.back.visible = v === 'back'; R.left.visible = v !== 'left'; R.right.visible = v !== 'right'; R.side.visible = v !== 'right'; };
  K.light = n => { U.uMoonOn.value = n === 'night' ? 1 : 0; U.uLampOn.value = n === 'day' ? 0 : 1; U.uRimOn.value = n === 'night' ? 1 : 0; U.uFrOn.value = 0; R.view.set(n, wet); U.uKeyRoom.value.copy(C(n === 'evening' ? '#f6dcc0' : '#ffffff')); U.uShRoom.value.copy(C(n === 'day' ? '#aab0c2' : '#7f86a6')); U.uKeyFig.value.copy(C('#fff6e6')); U.uShFig.value.copy(C('#b3a6c4')); return { key: n === 'evening' ? [0.7, 0.55, 0.5] : [-0.35, 0.8, 0.55], back: n === 'day' ? '#a9bcc6' : '#1c2338' }; };
  K.things = { fridge: { open: k => { R.door.rotation.y = 1.9 * k; U.uFrAng.value = 1.9 * k; U.uFrOn.value = R.fridge.position.x ? 0 : k; }, at: [2.06, 1.22, 0.95], move: x => { R.moveFridge(x); if (R.fridge.position.x) U.uFrOn.value = 0; } },
    door: { open: k => R.backDoor.open(k), at: [1.2, 1.0, 4.53] } }; // the fridge's light is drawn at its place by the wall: away from it, it stays off
  K.put = { counter: [0.9, 0.95, 0.4] }; K.walls = { fridge: { x: 2.46, y: 1.42, z: 0.894, yaw: 0 } };
  K.reset = () => { R.reset(); R.moveFridge(2.45); K.things.fridge.open(0); K.things.door.open(0); R.note.visible = false; R.plate.visible = false; }; K.update = t => R.update(t, 0); return K;
}
