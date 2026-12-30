"""27 Dec 2026: 14 of the last 15 faults of the first long film were one: a close-up on a face whose hand works outside the picture."""
import copy

import pytest

from tests.test_talk_27dec import ROOMS, lines12, rows12
from whatifs import comicwrite as CW
from whatifs import stagerows as SR
from whatifs import stagewrite as ST
from whatifs import talk as TK


def alone(rows): return [k for k, r in enumerate(rows) if r["camera"].get("size") == "face" and r["who"][0]["action"] not in SR.GOES]


@pytest.mark.parametrize("how", ["action", "holds", "beat"])
def test_a_talk_never_goes_to_a_face_alone_while_that_hand_works(how):
    lines, rows = lines12(), rows12(); hit = alone(TK.stage(copy.deepcopy(rows), lines)); assert hit      # the last line of the talk is a face alone
    for k in hit:
        p = rows[k]["who"][0]
        if how == "action": p.update(action="point", target="nina" if p["person"] == "hero" else "hero")
        elif how == "holds": p.update(holds="note")
        else: rows[k]["beats"].append({"at": 0.5, "who": 0, "action": "give", "face": None, "faces": None})
    got = TK.stage(rows, lines)
    assert not set(alone(got)) & set(hit) and all(not SR.hands(got[k], got[k]["camera"]["on"]) for k in alone(got))


def test_the_last_mend_before_drawing_holds_it_for_one_person_alone_too():
    lines, rows = lines12(), rows12(); rows[2]["who"][0]["holds"] = "note"; rows[3]["camera"]["size"] = "eyes"; rows[3]["who"][0]["action"] = "write"
    got = ST.close(rows, lines)
    assert got[2]["camera"]["size"] == got[3]["camera"]["size"] == "waist" and got[0]["camera"]["size"] == "face"


def test_a_long_shot_cut_in_two_keeps_the_hand_too():
    lines = [CW.read_line({"say": "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen", "who": "hero", "place": "kitchen", "seen": "he stands in the kitchen"})]
    rows = [rows12()[0]]; rows[0]["camera"]["size"] = "waist"; rows[0]["who"][0]["holds"] = "note"; free = copy.deepcopy(rows); free[0]["who"][0]["holds"] = None
    cut, plain = ST.fill(rows, lines, ROOMS), ST.fill(free, lines, ROOMS)
    assert len(cut) > 1 and "face" in [r["camera"]["size"] for r in plain], (len(cut), [r["camera"]["size"] for r in plain])
    assert {r["camera"]["size"] for r in cut} == {"waist"}, [r["camera"]["size"] for r in cut]


def test_only_the_one_the_camera_is_on_counts_and_every_word_is_a_real_act():
    r = rows12()[0]; r["who"].append(dict(r["who"][0], person="nina", action="hold", holds="cup"))
    assert not SR.hands(r, "hero") and SR.hands(r, "Nina") and set(SR.HANDS) <= set(SR.ACTIONS)
