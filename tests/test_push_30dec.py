"""26 Dec 2026: a slow eased push in on half to two thirds of the shots of a stage film, laid by code; none while words or a number are read, in a held picture or in the last picture; about 30 shots a minute."""
import json, pytest
from whatifs import comiccheck as CC, comicstage as CG, stagerows as SR
from tests.test_comicstage import clock, row
from tests.test_stageshot import js


def many(n=30): return [row(i, "kitchen" if i // 5 % 2 else "street") for i in range(n)], clock(n)


def test_half_to_two_thirds_of_the_shots_push_in_and_they_are_spread():
    rows, c = many(); got = CG.pushes(rows, c)
    assert 0.5 <= len(got) / 30 <= 2 / 3 and 29 not in got and CG.pushed_share(rows, c) == len(got) / 30
    assert all(any(i in got for i in range(k, k + 3)) and not all(i in got for i in range(k, k + 5)) for k in range(0, 24))
    assert all(b - a == (50 if CG._dead(rows[i], c) else 38) for i, (a, b) in got.items())      # 27 Dec 2026: to the end of the shot where nobody acts, else until half a second before it (seen standing in the first whole films)


def test_shots_that_cannot_push_are_made_up_for_by_the_others():
    rows, c = many()
    for i in range(0, 30, 4): rows[i] = dict(rows[i], kind="insert", insert={"what": "note", "text": "GO HOME", "with": ""}, who=[])
    rows[1] = dict(rows[1], things=[{"what": "sign", "at": "left", "state": "", "text": "NO"}]); rows[2] = dict(rows[2], camera=dict(rows[2]["camera"], move="follow"))
    got = CG.pushes(rows, c); assert not {0, 1, 2, 4, 8, 29} & set(got) and 0.5 <= len(got) / 30 <= 2 / 3


def test_a_held_picture_stands_still(monkeypatch):
    rows, c = many(8); c["held"] = [[2.6, 3.4], [4.0, 6.0]]
    monkeypatch.setattr(SR, "PUSH_SHARE", 1.0); got = CG.pushes(rows, c)
    assert got[1] == (50, 65) and 2 not in got and got[0] == (0, 50)      # before the held picture, never in it


def test_the_paper_of_a_scene_carries_the_push_in_its_own_frames():
    rows, c = many(); all_ = CG.pushes(rows, c); shots = [s for k in range(6) for s in CG.paper(rows, c, k)["shots"]]
    assert {s["row"] for s in shots if "push" in s} == set(all_)
    s = next(s for s in shots if "push" in s and s["from"] > 0); a, b, z = s["push"]; assert s["from"] <= a < b <= s["to"] and z == pytest.approx(SR.PUSH_RATE * (25 + (b - a - 25) / 2), abs=1e-4)      # half as fast after the first second


def test_the_push_goes_in_only_eases_and_ends_on_the_named_frame():
    v = js("D.n.map(n => S.pushed(D.s, n))", s={"push": [10, 35, 0.035]}, n=[0, 10, 11, 22, 23, 34, 35, 60])
    assert v[0] == v[1] == pytest.approx(1.035) and v[-1] == v[-2] == 1 and v == sorted(v, reverse=True) and v[1] - v[2] < (v[3] - v[4]) / 3
    assert js("S.pushed({}, 5)") == 1 and js("S.wider({ fov: 40, p: [0, 1, 2] }, 1.035).fov") == pytest.approx(41.3, abs=0.1) and js("S.wider({ fov: 40 }, 1).fov") == 40


def test_the_check_counts_it():
    rows, c = many(); got = CC._pace(rows, c); assert 0.5 <= got["pushes"] <= 0.67 and got["shots_a_minute"] == 30.0


# ------------------------------------------------------------------ 26 Dec 2026: a note in a hand said "NOTE" whatever the story wrote on it, sideways and seen from behind
def _node(code):
    import pathlib, subprocess
    js = (pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage" / "shot.js").as_uri()
    r = subprocess.run(["node", "--input-type=module", "-e", f"import * as S from {json.dumps(js)}; console.log(JSON.stringify({code}))"], capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-600:]
    return json.loads(r.stdout)


def test_the_words_of_a_note_stand_on_it_in_up_to_three_lines():
    assert _node("[S.folded('ONE RULE'), S.folded('Nobody may lie after nine tonight'), S.folded('RUN'), S.folded('')]") == [["ONE", "RULE"], ["Nobody may", "lie after", "nine tonight"], ["RUN"], []]
    stage = open("whatifs/stage/things.js", encoding="utf-8").read(); assert "'NOTE'" not in stage and "folded(o.text)" in stage


def test_a_note_in_a_hand_faces_the_viewer_and_is_never_read_from_behind():
    a = _node("[S.cardTurn({x: 0, z: 1}, {x: 0, z: 5}, 0), S.cardTurn({x: 0, z: 1}, {x: 4, z: 5}, 0.3), S.cardTurn({x: 0, z: 1}, {x: 0, z: 5}, Math.PI)]")
    assert a[0] == 0 and abs(a[1] - 0.785) < 0.01 and a[2] is None      # his back to us: it lies as the hand holds it
