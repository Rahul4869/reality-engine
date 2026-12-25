"""Row L98 (25 Dec 2026), the paper's side of it: a story may name the shot in which the lost orange sock lies hidden. storyfind (its own branch) lays it and says no where it cannot; here only: the field is not lost when a
story is read, a new story may have it, and the shipped stories that can bear it name a shot of their own with a floor in it."""
import re
import pytest
from whatifs import storyshort as ST
from whatifs.storyshort import cast as shipped_cast, first_list as shipped      # the conftest swaps both for the older ones
from tests.test_story_write import raw

GROUND = re.compile(r"\b(?:floor|stone|grass|meadow)\b", re.I); GOOD = {"shot": 5, "where": "floor left", "size": "small"}

@pytest.fixture(autouse=True)
def people(monkeypatch): monkeypatch.setattr(ST, "cast", shipped_cast)

def test_the_field_is_still_there_when_a_story_was_read_and_read_again():
    assert "find" not in ST.read(raw()); st = ST.read(dict(raw(), find=dict(GOOD, shot="5", more="x"))); assert st["find"] == GOOD and ST.read(st)["find"] == GOOD
    assert ST.read(dict(raw(), find={"shot": 5, "where": "Floor Left"}))["find"] == GOOD      # small is the size nobody has to name

@pytest.mark.parametrize("bad", [None, "a sock", [], {}, {"shot": 5}, dict(GOOD, shot="five"), dict(GOOD, shot=0), dict(GOOD, shot=True), dict(GOOD, where="on his nose"), dict(GOOD, where=None), dict(GOOD, size="huge")])
def test_what_is_no_place_is_left_out_and_the_story_stays(bad): st = ST.read(dict(raw(), find=bad)); assert "find" not in st and st["beats"]

def test_the_writer_is_told_of_it_in_two_lines():
    f = ST.form(); at = [i for i, l in enumerate(f.split("\n")) if '"find"' in l or "THE LOST SOCK" in l]; assert len(at) == 2 and at[1] == at[0] + 1; two = " ".join(f.split("\n")[at[0]:at[1] + 1])
    assert all(w in two for w in (*ST.FIND_WHERE, *ST.FIND_SIZE, "never the first or the last", "leave it out")) and len(two) < 700

def test_the_shipped_stories_that_can_bear_it_name_a_floor_that_is_seen():
    has = {st["id"]: st["find"] for st in shipped() if st.get("find")}; assert set(has) == {"fly-unseen", "repair", "shadow", "talk-to-animals"}
    for st in shipped():
        if not (f := st.get("find")): continue
        xs = ST.shots(st); x = xs[f["shot"] - 1]; words = x["start"] + x["act"] + x["end"]; assert 1 < f["shot"] < len(xs) and x["take"] == "picture" and x["seconds"] >= 2 and not x.get("near") and not x.get("flip"), st["id"]
        assert GROUND.search(words) and "sock" not in words.lower() and "sock" not in ST.text(st).lower(), st["id"]

def test_the_paper_and_the_code_that_lays_it_mean_the_same_places():
    FIND = pytest.importorskip("whatifs.storyfind"); assert set(ST.FIND_WHERE) == set(FIND.WHERE) and set(ST.FIND_SIZE) == set(FIND.SIZES)
    assert [(st["id"], w) for st in shipped() if st.get("find") for w in [FIND.wrong(st, st["find"]["shot"])] if w] == []
