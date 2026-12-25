"""25 Dec 2026: the boss has a new look, for the picture maker refuses the old one at the second picture. No story that is told and no kept figure may still order the old one; and as no sheet of the new one is kept, each film has its
own drawn, from the new words, instead of the old man out of the box."""
import json, os, re
import pytest
from whatifs import storypics as SP, storyshort as ST
from whatifs.storyshort import cast as shipped_cast, first_list as shipped      # the conftest swaps both for the older ones
from tests.test_story_pics import eye, road      # noqa: F401 - fixtures

OLD = re.compile(r"\bbald\b|moustache|\bducks?[- ](?:tie|necktie|pattern)|small yellow ducks|wine-red necktie|broad and heavy|huge boss", re.I)

@pytest.fixture(autouse=True)
def people(monkeypatch): monkeypatch.setattr(ST, "cast", shipped_cast)

def test_no_story_that_is_told_and_no_kept_figure_carries_the_old_boss():
    boss = next(c for c in ST.cast() if c["id"] == "GRUBB"); assert not OLD.search(boss["words"]) and "bow tie" in boss["words"]; n = 0
    for name in [st["id"] for st in shipped()] + ["boss"]:
        d = json.loads(ST._file(f"first/{name}.json")); mine = [f for f in d["figures"] if f["id"] == "GRUBB"]; n += len(mine)
        if name == "shoes": continue      # another hero in another office: his portrait and his tie are in pictures that are paid already
        assert all(f["words"] == boss["words"] for f in mine), name
        whole = json.dumps({k: v for k, v in d.items() if k != "figures"}); hit = OLD.findall(whole) if mine else re.findall(r"\bducks?[- ](?:tie|necktie|pattern)|small yellow ducks|huge boss", whole, re.I); assert not hit, (name, hit)
    assert n >= 4      # voices, photo-of-tomorrow, three-wishes, boss

def test_a_figure_without_a_kept_sheet_is_drawn_from_its_words_and_the_others_are_not(road, tmp_path):
    st = next(s for s in shipped() if s["id"] == "voices"); by, _go = road(st); sh = SP.sheets(st, "SHNB", str(tmp_path), by); new = [f for m in by for f in m.asked]
    assert new == [("sheets", ["GRUBB"])] and sh["GRUBB"] == os.path.join(str(tmp_path), "sheet_GRUBB.png") and all(os.path.join("data", "story", "cast") in p for i, p in sh.items() if i != "GRUBB")
    assert not [c["id"] for c in ST.cast() if c["file"] and not os.path.isfile(os.path.join(ST.DATA, "cast", c["file"]))]
