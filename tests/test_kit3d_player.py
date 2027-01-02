"""The player alone (no drawing): a held thing stays in the hand, a thing that grew or rose is looked at where it is seen, and a paper with gaps still plays."""
import json
import math

from tests.test_kit3d_grow import js, needs_node

RUN = """
const words = [[0.2, 'w0'], [4.0, 'w1'], [8.0, 'w2'], [11.0, 'w3'], [14.0, 'end']];
const hall = { form: 'place', name: 'hall', kind: 'inside', ground: { size: [14, 14] }, walls: { height: 12 }, parts: [], spots: { a: [0, -0.6, 0, 'stand'], b: [0, 0.62, 180, 'stand'], rest: [-3.6, -4, 0, 'stand', 1.2], far: [2, -4, 0, 'stand'] } };
const paper = { place: 'hall', cast: { ann: { look: { is: 'woman' } }, ben: { look: { is: 'man' } } }, things: { blade1: { is: 'long_blade', at: 'rest' }, ball: { is: 'cup', at: 'far', scale: 20, lift: 5 } }, grown: { places: { hall } },
  shots: [{ from: 'w0', who: { ann: { at: 'a', do: [['blade_to_neck', '+0', 'ben']] }, ben: { at: 'b' } }, cam: { size: 'full' } },
    { from: 'w1', who: { ann: { do: [['whisper_in_ear', '+0', 'ben']] } }, cam: { size: 'bust', on: 'ben' } },
    { from: 'w2', cam: { size: 'group', on: 'ball' } },
    { from: 'w3', leap: { ann: 'later' }, who: { ann: { at: 'a', do: 'stand' } }, cam: { size: 'full', on: 'ann' } }] };
const fs = await import('node:fs'), asked = [];
globalThis.READ = n => n === 'lists.json' ? JSON.parse(fs.readFileSync(new URL(K + 'lists.json'), 'utf8')) : n === 'words.json' ? words : paper;
const err = console.log; console.log = (...a) => asked.push(a.join(' '));
const P = await imp('player.js'), w = new P.World(() => {}), d = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]); w.plan();
const hand = t => d(w.thingAt('blade1', t).p, w.pose('ann', t).hR), cam = i => { const S = P.SHOTS[i], t = S.a + 1, c = w.shotCam(S)(t), C = w.onBig(S, t, c); return { l: Array.from(C.l), p: Array.from(C.p) }; };
const out = { held_end: hand(3.6), held_later: Math.max(hand(5.2), hand(5.8), hand(6.4)), moved: d(w.thingAt('blade1', 3.6).p, w.thingAt('blade1', 5.8).p), back: d(w.thingAt('blade1', 12.5).p, [-3.6, 1.2, -4]), look: cam(2).l, eye: cam(2).p, first: cam(0).p, shot: P.SHOTS.length, said: asked.filter(x => x.startsWith('KITSHOT')) };
console.log = err; console.log(JSON.stringify(out));
"""


def test_a_held_thing_stays_in_the_hand_until_a_leap_and_the_camera_finds_what_grew(tmp_path):
    needs_node()
    out = js(tmp_path, RUN)
    assert out["said"] == [], out["said"]                                  # no shot fell over a missing "on" or a one-word "do"
    assert out["held_end"] < 0.6 and abs(out["held_later"] - out["held_end"]) < 0.12 and out["moved"] > 0.1, out      # it goes with the hand
    assert out["back"] < 0.05, out                                         # after a leap it lies where it lay
    assert out["look"][1] > 4.5, out                                       # the camera looks at the risen thing, not at the floor under it
    assert sum((a - b) ** 2 for a, b in zip(out["look"], out["eye"])) ** 0.5 > 3.0, out


GROWN = """
const words = [[0.2, 'w0'], [4.0, 'w1'], [8.0, 'w2'], [12.0, 'end']];
const hall = { form: 'place', name: 'hall', kind: 'inside', ground: { size: [14, 14] }, walls: { height: 12 }, parts: [], spots: { a: [0, -0.6, 0, 'stand'], b: [0, 0.62, 180, 'stand'], rest: [-3.6, -4, 0, 'stand', 1.2], far: [2, -4, 0, 'stand'] } };
const globe = { form: 'thing', name: 'globe', parts: [{ shape: 'ball', at: [0, 0, 0], size: [0.1, 0.1, 0.1], paint: 'stone' }, { id: 'sky', shape: 'ball', at: [0, 0, 0], size: [60, 60, 60], paint: 'stone' }], moves: { fill_sky: { id: 'sky', show: true, seconds: 2 } } };
const paper = { place: 'hall', cast: { ann: { look: { is: 'woman' } }, ben: { look: { is: 'man' } } }, things: { blade1: { is: 'long_blade', at: 'rest' }, orb: { is: 'globe', at: 'far', scale: 20, lift: 3 } }, grown: { places: { hall }, things: { globe } },
  shots: [{ from: 'w0', who: { ann: { at: 'a', do: [['blade_to_neck', '+0', 'ben']] }, ben: { at: 'b' } }, cam: { size: 'full', on: 'ann' } }, { from: 'w1', cam: { size: 'waist', on: 'ben' } }, { from: 'w2', cam: { size: 'group', on: 'orb' } }] };
const fs = await import('node:fs');
globalThis.READ = n => n === 'lists.json' ? JSON.parse(fs.readFileSync(new URL(K + 'lists.json'), 'utf8')) : n === 'words.json' ? words : paper;
const P = await imp('player.js'), w = new P.World(() => {}); w.plan();
const S = P.SHOTS[2], t = S.a + 1, C = w.onBig(S, t, w.shotCam(S)(t));
console.log(JSON.stringify({ second: P.SHOTS[1].people, far: Math.hypot(...[0, 1, 2].map(i => C.p[i] - C.l[i])), high: C.l[1] }));
"""


def test_the_holder_stays_in_the_picture_and_hidden_parts_do_not_push_the_camera_away(tmp_path):
    needs_node()
    out = js(tmp_path, GROWN)
    assert "ann" in out["second"], out                                     # who holds the blade to his neck is drawn with him
    assert out["far"] < 25 and 2.5 < out["high"] < 6, out                  # the ball of 2 m at 3 m height, not the hidden sky of 1200 m


CLOSE = """
const words = [[0.2, 'w0'], [4.0, 'w1'], [8.0, 'end']];
const hall = { form: 'place', name: 'hall', kind: 'inside', ground: { size: [14, 14] }, walls: { height: 12 }, parts: [], spots: { a: [0, -0.6, 0, 'stand'], b: [0, -0.15, 180, 'kneel'], far: [4, -4, 0, 'stand'] } };
const gem = { form: 'thing', name: 'gem', parts: [{ shape: 'ball', at: [0, 0.05, 0], size: [0.1, 0.1, 0.1], paint: 'stone' }] };
const paper = { place: 'hall', cast: { ann: { look: { is: 'woman' } }, ben: { look: { is: 'man' } } }, things: { jewel: { is: 'gem', at: 'far', lift: 1.2 } }, grown: { places: { hall }, things: { gem } },
  shots: [{ from: 'w0', who: { ann: { at: 'a' }, ben: { at: 'b', as: 'kneel' } }, cam: { size: 'waist', on: 'ann', side: 'front' } }, { from: 'w1', cam: { size: 'waist', on: 'jewel' } }] };
const fs = await import('node:fs');
globalThis.READ = n => n === 'lists.json' ? JSON.parse(fs.readFileSync(new URL(K + 'lists.json'), 'utf8')) : n === 'words.json' ? words : paper;
const P = await imp('player.js'), w = new P.World(() => {}); w.plan();
const c = w.shotCam(P.SHOTS[0])(1.0), S = P.SHOTS[1], C = w.onBig(S, S.a + 1, w.shotCam(S)(S.a + 1));
const chest = [0, 1.25, -0.6], ben = [0, 0.95, -0.15], ab = [0, 1, 2].map(i => chest[i] - c.p[i]), k = [0, 1, 2].reduce((s, i) => s + (ben[i] - c.p[i]) * ab[i], 0) / ab.reduce((s, v) => s + v * v, 0), off = Math.hypot(...[0, 1, 2].map(i => c.p[i] + ab[i] * k - ben[i]));
console.log(JSON.stringify({ past: k > 0 && k < 1 ? off : 9, gem: Math.hypot(...[0, 1, 2].map(i => C.p[i] - C.l[i])), lens: C.fov }));
"""


def test_nobody_stands_before_the_chest_of_the_one_looked_at_and_a_small_thing_fills_a_close_look(tmp_path):
    needs_node()
    out = js(tmp_path, CLOSE)
    assert out["past"] > 0.4, out                                          # the camera asked for behind ben goes round him
    assert 2 * out["gem"] * math.tan(math.radians(out["lens"]) / 2) < 0.6, out   # a 10 cm stone: a picture under 60 cm high, not 1.5 m
