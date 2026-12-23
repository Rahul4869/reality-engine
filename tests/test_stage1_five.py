"""STAGE 1, row 1 (24 Dec 2026): the set's other five stories, word for word SET_ONE_V6.md 2 to 6, each in its own file of whatifs/data/story/first/. A name of a sound is read here as if its recording were there."""
import json, os
import pytest
from whatifs import freemotion as FM, samplekinds as SK, storycold as COLD, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_story_pics import eye, road      # noqa: F401 - fixtures
from tests.test_story_run import spoken
from tests.test_story_write import raw
from whatifs.packaging import natural_issues
from whatifs.storyshort import cast      # as it ships

FIVE = ("hundred-feet-tall", "read-minds", "boss", "stop-time", "take-back")      # the order they are told in, after INVISIBLE
NEW = {"TATTOO", "PAINTER", "DRIVER", "MUM"}      # drawn once for their film: no kept sheet yet
SAID = {"hundred-feet-tall": (117, 45.5, 16), "read-minds": (122, 47.8, 16), "boss": (115, 45.3, 15), "stop-time": (121, 47.6, 16), "take-back": (124, 48.6, 16)}      # the paper's own COUNT lines: words, seconds, pictures
LINE = {"hundred-feet-tall": "What If You Woke Up 100 Feet Tall?", "read-minds": "What If You Could Read Minds?", "boss": "Your Boss Had To Work For You?", "stop-time": "What If You Could Stop Time?", "take-back": "What If You Could Undo Any Mistake?"}      # the small line in the picture
ENTERS = {"hundred-feet-tall": 12, "read-minds": 12, "boss": 11, "stop-time": 15, "take-back": 15}      # the picture where the music comes in, and it stays

@pytest.fixture(autouse=True)
def as_shipped(monkeypatch):
    hits = {h["what"] for n in FIVE for b in json.loads(ST._file(os.path.join("first", n + ".json")))["beats"] for h in b["sound"]["hits"]}
    monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "HITS", tuple(dict.fromkeys((*ST.HITS, *sorted(hits)))))

def tale(n): return ST.read(json.loads(ST._file(os.path.join("first", n + ".json"))))


@pytest.mark.parametrize("n", FIVE)
def test_it_reads_nothing_in_it_is_broken_and_it_is_as_long_as_the_paper_says(n):
    st = tale(n); assert st["id"] == n and st["set"] == "set-one" and ST.broken(ST.faults(st)) == [] and ST.shots(st)[0]["hero"] and SP._other_opening(st) and st["own_question"]
    assert (sum(ST._words(l["say"]) for l in ST.spoken(st)), ST.seconds(st), len(ST.shots(st))) == SAID[n] and st["openings"][0]["say"] == ST.spoken(st)[0]["say"] and st["openings"][0]["picture"] == ST.shots(st)[0]["start"]

@pytest.mark.parametrize("n", FIVE)
def test_it_has_two_titles_and_one_want_that_is_asked_early_and_answered_late(n):
    st = tale(n); q, k = st["one_question"], len(st["beats"]); assert all(t.startswith("What If ") and len(t) <= 60 and not natural_issues(t) for t in (st["title"], st["other_title"])) and COLD._other_title(st, st["title"]) == st["other_title"]
    assert q["question"].endswith("?") and 1 <= q["asked"] <= 3 and q["answered"] >= k - 2 and sum(x["seconds"] for b in st["beats"][:q["asked"] - 1] for x in b["shots"]) < 6      # the beat it is asked in has begun by second 6

@pytest.mark.parametrize("n", FIVE)
def test_the_music_comes_in_once_at_its_picture_and_nothing_else_is_silent(n):
    st = tale(n); m = [b["sound"]["music"] for b in st["beats"]]; k = m.index("bed"); assert set(m[:k]) == {"out"} and set(m[k:]) == {"bed"} and 1 + sum(len(b["shots"]) for b in st["beats"][:k]) == ENTERS[n]
    for b in st["beats"]:
        assert b["sound"]["silence"] == 0 and len(b["sound"]["hits"]) <= 6 and all(h["at"] < b["shots"][h["shot"] - 1]["seconds"] for h in b["sound"]["hits"])

@pytest.mark.parametrize("n", FIVE)
def test_its_people_are_the_kept_ones_and_only_a_new_one_is_drawn(n, road, tmp_path):
    st = tale(n); kept = {c["id"]: c for c in cast()}; new = {f["id"] for f in st["figures"]} - set(kept); assert new <= NEW and all(f[k] == kept[f["id"]][k] for f in st["figures"] if f["id"] in kept for k in ("who", "voice", "words"))
    by, _go = road(st); assert set(SP.sheets(st, "SHST", str(tmp_path), by)) == {f["id"] for f in st["figures"]} and bool(by[0].asked) is bool(new) and by[1].asked == []
    assert all(next(f["voice"] for f in st["figures"] if f["id"] == l["who"]) for l in ST.spoken(st) if l["who"] != ST.NARRATOR)      # whoever speaks has a voice

@pytest.mark.parametrize("n", FIVE)
def test_every_word_that_goes_to_a_maker_passes_its_door(n):
    st = tale(n)
    for k, x in enumerate(ST.shots(st), 1):
        w, s, c = SP.picture_words(st, k), SP.picture_words(st, k, short=True), SP.clip_words(st, k); assert all(t.isascii() for t in (w, s, c)) and len(s) <= SK.TEXT_MOST and x["act"].rstrip(".") in c, (n, k)
        assert FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": c}, "clip")[1] == "", (n, k)
    pl = STR.plan(st, spoken(st)); assert STR.topic_line(st) == LINE[n] and STR.cover_of(st)[0] in ST.pictures(st) and len(pl["shots"]) == len(ST.shots(st))

def test_every_take_back_is_a_clip_that_runs_backwards_and_so_is_its_sound():
    f = json.loads(ST._file(os.path.join("first", "take-back.json"))); st = tale("take-back"); assert [k for k, x in enumerate(ST.shots(st), 1) if x.get("reverse")] == [1, 2, 4, 9] and not any(x.get("reverse") for n in FIVE[:4] for x in ST.shots(tale(n)))
    back = [(b["shots"][h["shot"] - 1].get("reverse"), h["what"]) for b in f["beats"] for h in b["sound"]["hits"] if h.get("backwards")]; assert back and all(r for r, _w in back) and {w for _r, w in back} == {"splat", "window_break", "ball_leaves", "latch"}

def test_the_street_is_cut_dead_on_every_breath_in_and_back_on_every_breath_out():
    st = tale("stop-time"); h = [x["what"] for b in st["beats"] for x in b["sound"]["hits"] if x["what"] in ("stop", "go", "breath_in", "breath_in_deep", "gasp_out")]
    assert h == ["stop", "gasp_out", "go", "breath_in", "stop", "gasp_out", "go", "breath_in_deep", "stop", "gasp_out", "go", "breath_in", "stop"]


# ------------------------------------------------------------------ what their pictures need that no story had before
def one_with(**more): r = raw(); r["beats"][0]["shots"][0].update(more); return ST.read(r)

def test_other_clothes_than_on_the_sheet_are_drawn_and_are_no_fault(eye, tmp_path):
    k = next(k for k, x in enumerate(ST.shots(ST.read(raw())), 1) if len(x["figures"]) == 1); st = ST.read(raw()); ST.shots(st)[k - 1]["wears"] = "yellow pyjamas with small ducks"
    for short in (False, True): w = SP.picture_words(st, k, short=short); assert "in other clothes than there: yellow pyjamas with small ducks" in w and "same clothes" not in w and "same face, same hair" in w
    p = str(tmp_path / "a.png"); from PIL import Image; Image.new("RGB", (9, 16)).save(p); SP.look(p, st, k, p, "SHST"); assert "yellow pyjamas with small ducks" in eye.asked[-1][0] and "that is right" in eye.asked[-1][0]
    assert ST.shots(one_with(wears="a hat"))[0]["wears"] == "a hat" and "wears" not in ST.shots(one_with())[0] and '"wears"' in ST.form()

def test_two_people_may_each_have_a_bubble():
    two, st = "TWO bubbles: in hers he has a crown, in his she has one", one_with(bubble="a kitten"); w = SP.picture_words(st, 1); assert "Inside ONE large thought bubble: a kitten." in w
    w = SP.picture_words(one_with(bubble=two), 1); assert two + "." in w and "ONE large thought bubble" not in w

def test_the_sets_own_row_is_written_once_with_its_first_story():
    st = dict(ST.read(raw()), set="set-one"); assert ST.rows("set") == []; ST.keep(st, "SHA"); ST.keep(st, "SHB"); r = ST.rows("set"); assert [(x["id"], str(x["short_id"] or "")) for x in r] == [("set-one", "")] and ST.set_waits("SHA") and ST.set_waits("SHB") and len(ST.rows()) == 2
    ST.keep({k: v for k, v in st.items() if k != "set"}, "SHC"); assert len(ST.rows("set")) == 1 and not ST.set_waits("SHC")
