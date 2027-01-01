"""JOB 116 A: the end of a Short out of a film gives a reason, never a label (whatifs/filmteaser.py). Offline, WI_FAKE=1, the invented film of tests/test_filmteaser_1jan.py."""
import json, re

import pytest
from whatifs import core, filmteaser as FT
from tests.test_filmteaser_1jan import LID, NOW, film, short

ASKED = {0: "The kettle wakes up.", 3: "Then the kettle sits.", 5: "Then the kettle sits again."}      # no narrator line opens up: the look's own question stands in letters
TITLE = "What if your kettle could fly?"


def go(p=None, line="Who pays for the kettle's table?", pick=None, then="", made=(), says=None):
    script, voice = film(says=ASKED if says is None else says); p = p or short()
    t = FT.plan(LID, {"made": list(made)}, p, {"id": LID, "title": TITLE, "yt_id": "v"}, script, voice, "/x", 27.6, now=NOW, keep=lambda: None,
                ask=lambda role, system, prompt: {"pick": pick, "line": line, "then": then}, moves=lambda *a: 9.0, status="public")
    return t, p


def said(p=None, then=""):
    """A teaser whose narrator line 3 is spoken."""
    from tests.test_filmteaser_1jan import SAYS
    return go(p, line="", pick=0, then=then, says=SAYS)


def words(row): return " ".join(re.sub(r"\{[^}]*\}", "", re.sub(r"\{\\p1\}.*?\{\\p0\}", "", row[2])).replace("\\N", " ").split())
def px(row): return int(re.search(r"\\fs(\d+)", row[2])[1])
def end_of(p): return re.search(r";tease_end=(\w*)", FT.turns(p))[1]


@pytest.fixture
def yt_only(setting):
    """A Short that goes to YouTube alone, its film public, its Related video set by hand."""
    for k, v in (("SCENE_TEASER_ON", "TRUE"), ("SCENE_TEASER_S", "4"), ("META_ON", "FALSE"), ("RELATED_LINK_SURE", "TRUE"), ("CHANNEL_NAME", "Far Kettles")): setting(k, v)


# ------------------------------------------------------------------ 1. no label: the question to the last picture, a pointer with a drawn arrow under it
def test_no_label_the_question_stands_to_the_last_picture_and_a_pointer_with_a_drawn_arrow_stands_under_it(yt_only):
    t, p = go(); rows = FT.small(p); every = " ".join(r[2] for r in rows).upper()
    assert "FULL FILM" not in every and "FAR KETTLES" not in every and "YOUTUBE" not in every
    q, ptr = rows
    assert words(q) == "WHO PAYS FOR THE KETTLE'S TABLE?" and q[0] == t["at"] and q[1] == pytest.approx(t["at"] + t["s"])      # the question stands to the last picture
    assert words(ptr) in FT.POINTERS.values() and (ptr[0], ptr[1]) == (q[0], q[1]) and px(ptr) < px(q) and ptr[4] > q[4]      # under it, smaller
    assert re.search(r"\{\\p1\}m [0-9 ml]+\{\\p0\}", ptr[2]) and ptr[2].isascii() and "\\1c" not in ptr[2]      # a drawn shape in the letters' own colour, no symbol of a font


def test_the_two_pointers_take_turns(yt_only):
    seen = []
    for k in range(4):
        _t, p = go(short(12, 18, f"SH{k}")); seen.append(end_of(p))
        core.store().append("Specials", [{"id": f"SH{k}", "kind": "short", "ts": f"2027-01-01T0{k}:00:00Z", "turns": f"story_scene_of={LID};story_scene={k}" + FT.turns(p)}])
    assert seen in (["p1", "p2", "p1", "p2"], ["p2", "p1", "p2", "p1"]), seen


def test_a_spoken_line_and_nothing_in_letters_leaves_the_pointer_alone(yt_only):
    _t, p = said(); rows = FT.small(p)
    assert len(rows) == 1 and words(rows[0]) in FT.POINTERS.values() and "FULL FILM" not in rows[0][2]
