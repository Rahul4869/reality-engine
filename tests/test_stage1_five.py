"""STAGE 1, row 1 (24 Dec 2026): five stories of set one, each in its own file of whatifs/data/story/first/. Their words stand in tests/test_v10_24dec.py; here are the checks of the road."""
import json, os
import pytest
from whatifs import freemotion as FM, samplekinds as SK, storycold as COLD, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_story_pics import eye, road      # noqa: F401 - fixtures
from tests.test_story_run import spoken
from whatifs.packaging import natural_issues
from whatifs.storyshort import cast      # as it ships

FIVE = ("hundred-feet-tall", "read-minds", "boss", "stop-time", "take-back")
NEW = {"MUM", "GRUBB"}      # drawn once for their film: no kept sheet yet (25 Dec 2026: the boss has a new look, his old sheet is gone)

@pytest.fixture(autouse=True)
def as_shipped(monkeypatch):
    monkeypatch.setattr(ST, "cast", cast)

def tale(n): return ST.read(json.loads(ST._file(os.path.join("first", n + ".json"))))


@pytest.mark.parametrize("n", FIVE)
def test_it_reads_nothing_in_it_is_broken_and_it_opens_two_ways(n):
    st = tale(n); assert st["id"] == n and st["set"] == "set-one" and ST.broken(ST.faults(st)) == [] and ST.shots(st)[0]["hero"] and SP._other_opening(st) and st["own_question"]
    assert st["openings"][0]["say"] == ST.spoken(st)[0]["say"] and st["openings"][0]["picture"] == ST.shots(st)[0]["start"]

@pytest.mark.parametrize("n", FIVE)
def test_it_has_two_titles_and_one_want_that_is_asked_early_and_answered_late(n):
    st = tale(n); q, k = st["one_question"], len(st["beats"]); assert all(t.startswith("What If ") and len(t) <= 60 and not natural_issues(t) for t in (st["title"], st["other_title"])) and COLD._other_title(st, st["title"]) == st["other_title"]
    assert q["question"].endswith("?") and 1 <= q["asked"] <= 3 and q["answered"] >= k - 2

@pytest.mark.parametrize("n", FIVE)
def test_the_music_comes_in_once_and_no_more_than_one_beat_is_silent(n):
    st = tale(n); m = [b["sound"]["music"] for b in st["beats"]]; k = m.index("bed"); assert set(m[:k]) == {"out"} and set(m[k:]) == {"bed"} and sum(b["sound"]["silence"] > 0 for b in st["beats"]) <= 1
    for b in st["beats"]:
        assert len(b["sound"]["hits"]) <= 6 and all(h["at"] < b["shots"][h["shot"] - 1]["seconds"] for h in b["sound"]["hits"])

@pytest.mark.parametrize("n", FIVE)
def test_its_people_are_the_kept_ones_and_only_a_new_one_is_drawn(n, road, tmp_path):
    st = tale(n); kept = {c["id"]: c for c in cast()}; new = {f["id"] for f in st["figures"] if not kept.get(f["id"], {}).get("file")}; assert new <= NEW and all(f[k] == kept[f["id"]][k] for f in st["figures"] if f["id"] in kept for k in ("who", "voice", "words"))
    by, _go = road(st); assert set(SP.sheets(st, "SHST", str(tmp_path), by)) == {f["id"] for f in st["figures"]} and bool(by[0].asked) is bool(new) and by[1].asked == []
    assert all(next(f["voice"] for f in st["figures"] if f["id"] == l["who"]) for l in ST.spoken(st) if l["who"] != ST.NARRATOR)      # whoever speaks has a voice

@pytest.mark.parametrize("n", FIVE)
def test_every_word_that_goes_to_a_maker_passes_its_door(n):
    st = tale(n)
    for k, x in enumerate(ST.shots(st), 1):
        w, s, c = SP.picture_words(st, k), SP.picture_words(st, k, short=True), SP.clip_words(st, k); assert all(t.isascii() for t in (w, s, c)) and len(s) <= SK.text_most("pic_google") and x["act"].rstrip(".") in c, (n, k)
        assert FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": c}, "clip")[1] == "", (n, k)
    pl = STR.plan(st, spoken(st)); assert STR.topic_line(st) and STR.cover_of(st)[0] in ST.pictures(st) and len(pl["shots"]) == len(ST.shots(st))

def test_every_take_back_is_a_clip_that_runs_backwards_and_so_is_its_sound():
    f = json.loads(ST._file(os.path.join("first", "take-back.json"))); st = tale("take-back"); runs = [x.get("reverse") for x in ST.shots(st)]; assert sum(map(bool, runs)) >= 2
    back = [(st["beats"][i]["shots"][h["shot"] - 1].get("reverse"), h["what"]) for i, b in enumerate(f["beats"]) for h in b["sound"]["hits"] if h.get("backwards")]; assert back and all(r for r, _w in back), back

def test_the_street_that_is_cut_dead_comes_back():
    h = [x["what"] for b in tale("stop-time")["beats"] for x in b["sound"]["hits"] if x["what"] in ("stop", "go")]
    assert h and h == ["stop", "go"] * (len(h) // 2)
