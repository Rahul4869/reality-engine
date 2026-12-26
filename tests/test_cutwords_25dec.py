"""NO WORD OF A PAPER IS CUT IN SILENCE (25 Dec 2026): the loader kept 800 letters of a shot's first picture, and the one thing that picture was about stood in letters 801 to 813. Fake mode, no keys, no network."""
import json
import pytest
from whatifs import core, setfilm as SF, setplan as SPL, storyshort as ST
from tools import paper_rows as PR
from tests.test_set_film import NOW, made      # noqa: F401 - fixture
from tests.test_story_run import road      # noqa: F401 - fixture
from tests.test_alonelong_25dec import leaf, one, paper, job, steps      # noqa: F401 - fixtures

LONG = "He holds the cup up to the window. " * 23 + "In it lies one tiny orange key."      # 836 letters, 800 are kept
def told(): return json.loads(ST._file("first/shoes.json"))
def cuts(st): return [say for c, say in ST.faults(st) if c == "cut"]

def test_a_story_says_what_was_cut_off_and_nothing_when_nothing_was():
    r = told(); assert "cut" not in ST.read(r) and not cuts(ST.read(r)); r["beats"][1]["shots"][0]["start"] = LONG; st = ST.read(r); say, = cuts(st)
    assert str(len(" ".join(LONG.split()))) in say and "800" in say and "He holds the cup up" in say and "cut" not in ST.BROKEN and st["beats"][1]["shots"][0]["start"] == LONG[:800]
    assert "cut" not in ST.read(st)      # read once more it is as long as it may be

def test_a_text_of_exactly_the_most_is_whole():
    r = told(); r["beats"][1]["shots"][0]["start"] = "x" * 800; assert not cuts(ST.read(r))

def test_the_writer_is_told_and_its_story_is_not_held(monkeypatch):
    r = told(); r["beats"][1]["shots"][0]["start"] = LONG; st = ST.read(r); assert not [x for x in ST.broken(ST.faults(st)) if x in cuts(st)]

def test_the_desks_long_film_with_a_text_too_long_is_not_made_and_the_log_shows_none_of_it(one, leaf, tmp_path, capsys):
    assert SF.due(NOW) == "alone"; leaf["film"]["parts"][0]["beats"][0]["shots"][0]["start"] = LONG; (tmp_path / "alone" / "the-photo.json").write_text(json.dumps(leaf), encoding="utf-8")
    capsys.readouterr(); assert SF.due(NOW) == ""; out = capsys.readouterr().out; assert "836 letters" in out and "800" in out and "He holds the cup" not in out

@pytest.mark.parametrize("change", [lambda p: p["places"][0].update(words="a long room, " * 30), lambda p: p["film"].update(comment="SIT or STAND? " * 30), lambda p: p["film"]["parts"][0]["beats"][0]["shots"][0].update(act="He turns round. " * 40)], ids=["a place", "the first comment", "an act"])
def test_every_text_of_the_paper_counts(change):
    p = paper(); old = SPL.broken(SPL.faults(SPL.read(p))); change(p); new = SPL.broken(SPL.faults(SPL.read(p))); assert len([x for x in new if x not in old and "letters" in x]) == 1

def test_a_first_picture_drawn_anew_from_words_too_long_keeps_the_words_it_had(one, steps, leaf, tmp_path):
    one("LONG_ALONE", "the-photo 3000 look 1"); job(); was = SPL.alone()["film"]["script"]["beats"][0]["shots"][0]["start"]; leaf["film"]["parts"][0]["beats"][0]["shots"][0]["start"] = LONG
    (tmp_path / "alone" / "the-photo.json").write_text(json.dumps(leaf), encoding="utf-8"); assert SPL.alone()["film"]["script"]["beats"][0]["shots"][0]["start"] == was

def test_a_set_the_planner_wrote_is_not_lost_for_it():
    from tests.test_set_film import small
    p = small(); p["circle"] = "round and round " * 30; q = SPL.read(p); found = [(c, x) for c, x in SPL.faults(q) if "letters" in x]; assert len(found) == 1 and found[0][0] in SPL.SOFT

def test_the_desks_tool_writes_no_rows_of_such_a_paper(leaf):
    assert PR.too_long("alone", leaf) == [] and PR.too_long("proof", told()) == []; leaf["film"]["parts"][0]["beats"][0]["shots"][0]["start"] = LONG; r = told(); r["beats"][1]["shots"][0]["start"] = LONG
    for kind, x in (("alone", leaf), ("proof", r)): say, = PR.too_long(kind, x); assert "836 letters" in say and "orange key." in say      # on the desk's own screen: which words fall off
    assert PR.paper_rows("alone", "the-photo", json.dumps(leaf))      # the bare cutter is as it was

def test_a_paper_that_cannot_be_read_is_said_too(leaf):
    leaf["figures"][0]["voice"] = "CHOIR"; say, = PR.too_long("alone", leaf); assert "CHOIR" in say

# ------------------------------------------------------------------ two who speak and sound alike
def _speaks(p, kinds):
    """The paper with one speaker more for each of `kinds`, each with a line of its own in the first part."""
    b = p["film"]["parts"][0]["beats"][0]
    for i, k in enumerate(kinds): p["figures"].append({"id": f"KID{'AB'[i]}", "who": f"the {'first second'.split()[i]} child", "voice": k, "words": f"The child {i + 1}: six years old, a red scarf."}); b["lines"].append({"who": f"KID{'AB'[i]}", "tone": "calm", "say": "Nobody told us."})
    return SPL.read(p)

def test_two_children_who_both_speak_are_named_and_hold_nothing():
    q = _speaks(paper(), ("CHILD", "CHILD")); found = [(c, x) for c, x in SPL.faults(q) if "sound alike" in x]; assert len(found) == 1 and found[0][0] in SPL.SOFT and "KIDA" in found[0][1] and "KIDB" in found[0][1]
    assert not [x for _c, x in SPL.faults(_speaks(paper(), ("CHILD", "OLDMAN"))) if "sound alike" in x]

def test_a_child_that_never_speaks_sounds_like_nobody():
    p = paper(); p["figures"].append({"id": "KIDB", "who": "the second child", "voice": "CHILD", "words": "The child: six years old, a red scarf."}); assert not [x for _c, x in SPL.faults(_speaks(p, ("CHILD",))) if "sound alike" in x]
