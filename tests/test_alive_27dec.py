"""NOBODY IS A PICTURE: who is not frozen acts in quick poses, a speaker on his words. See docs/CURRENT/SYSTEM.md."""
import json
import pathlib
import shutil
import subprocess

import pytest

STAGE = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
HEAD = """import * as A from './alive.js'; const words = [[1.0, 1.2], [1.25, 1.5], [1.55, 2.0], [2.05, 2.3], [2.7, 3.0]].map(([a, b], i) => ({ a, b, stress: i % 2 === 0 }));
const at = (t, o = {}) => A.act({ x: 0, z: 0, yaw: 0, aL: { sw: 0, out: 0.1, el: 0.3 }, aR: { sw: 0, out: 0.1, el: 0.3 }, ...(o.Q || {}) }, t, { a: 0, b: 4, words: o.quiet ? [] : words, seed: 3, action: o.action || 'idle', key: JSON.stringify(o) }); const J = x => console.log(JSON.stringify(x));
"""


def js(code):
    if not shutil.which("node"):
        pytest.skip("no node here")
    r = subprocess.run(["node", "--input-type=module", "-e", HEAD + code], cwd=STAGE, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-600:]
    return json.loads(r.stdout)


def test_he_moves_in_most_eighths_of_a_second_when_he_speaks_and_when_he_does_not():
    got = js("""const go = o => { let n = 0, m = 0; for (let t = 0.2; t < 3.8; t += 0.125) { const p = at(t, o), q = at(t + 0.125, o); n++; if (Math.abs(p.sx - q.sx) + 0.4 * Math.abs(p.hr - q.hr) + 0.4 * Math.abs(p.side - q.side) + Math.abs(p.dy - q.dy) > 0.012) m++; } return m / n; }; J([go({}), go({ quiet: 1 })]);""")
    assert got[0] > 0.7 and got[1] > 0.5


def test_a_speaker_strikes_a_pose_on_his_stressed_words():
    got = js("J(A.beats({ a: 0, b: 4, words, seed: 3 }).filter(t => t >= 0.9 && t < 3.0));")
    for w in (1.0, 1.55, 2.7):
        assert any(abs(t - w) < 0.02 for t in got)


def test_nothing_jumps_and_the_feet_are_not_asked():
    got = js("let most = 0; for (let t = 0; t < 4; t += 1 / 60) { const p = at(t), q = at(t + 1 / 60); most = Math.max(most, Math.abs(p.sx - q.sx), Math.abs(p.dy - q.dy)); } J([most, at(1.7).x, at(1.7).z, 'fL' in at(1.7)]);")
    assert got[0] < 0.045 and got[1:] == [0, 0, False]


def test_who_is_frozen_asleep_or_running_stays_as_he_is():
    got = js("J([{ still: 1 }, { frozen: 1 }, { asleep: 1 }].map(Q => JSON.stringify(at(1.7, { Q })) === JSON.stringify({ x: 0, z: 0, yaw: 0, aL: { sw: 0, out: 0.1, el: 0.3 }, aR: { sw: 0, out: 0.1, el: 0.3 }, ...Q })).concat((at(1.7, { action: 'run' }).sx || 0) === 0));")
    assert got == [True, True, True, True]


def test_a_hand_that_holds_or_points_keeps_its_place():
    got = js("const h = [{ w: 1, p: [1, 1, 1] }]; const p = at(1.7, { Q: { hR: h } }); J([p.hR, p.aR, at(1.7).aR.el > 0.3 || at(1.7).aL.el > 0.3]);")
    assert got[0] == [{"w": 1, "p": [1, 1, 1]}] and got[1] == {"sw": 0, "out": 0.1, "el": 0.3} and got[2]


def test_the_drawer_calls_it():
    t = (STAGE / "paper.js").read_text(encoding="utf-8")
    assert "import * as ALIVE from './alive.js'" in t and "ALIVE.act(" in t


def test_where_the_world_stands_still_only_he_lives():
    got = js("J([['post_b', 'hero'], ['post_b', 'nina'], ['frozen', 'girl'], ['town', 'nina'], ['', 'nina'], ['lasting', 'nina']].map(([o, w]) => A.lives(o, w).may));")
    assert got == [True, False, False, True, True, True]


def test_before_the_stop_and_after_it_everybody_lives_again():
    got = js("J([['swerve', 'nina'], ['frozen_f', 'girl'], ['frozen_e', 'girl'], ['stop_again', 'nina']].map(([o, w]) => A.lives(o, w).may));")
    assert got == [True, True, False, False]


def test_a_still_typed_by_hand_holds_only_where_the_world_stands():
    got = js("J([['door', 'grubb'], ['post', 'nina'], ['post', 'hero']].map(([o, w]) => { const l = A.lives(o, w); return l.may && l.free; }));")
    assert got == [True, False, True]


def test_who_is_small_in_the_picture_plays_bigger():
    got = js("J([2, 4, 9].map(d => A.size({ p: [0, 1.2, d], fov: 34 }, [0, 1.2, 0])));")
    assert got[0] < got[1] < got[2] <= 1.9 and got[0] >= 0.75


def test_a_bystander_shifts_about_without_a_jump_for_ever():
    got = js("let most = 0, sum = 0; for (let t = 0; t < 40; t += 0.04) { const p = A.bystander(t, 5), q = A.bystander(t + 0.04, 5); most = Math.max(most, Math.abs(p.x - q.x), Math.abs(p.dy - q.dy)); sum += Math.abs(p.x - q.x); } J([most, sum]);")
    assert got[0] < 0.08 and got[1] > 2


def test_a_cell_switches_it_off_and_it_reaches_the_paper():
    src = (STAGE.parent / "comicstage.py").read_text(encoding="utf-8")
    assert '"alive": S("ACT_LAYER_ON", bool)' in src
    from whatifs import core
    assert core.DEFAULTS["ACT_LAYER_ON"][0] == "TRUE"
