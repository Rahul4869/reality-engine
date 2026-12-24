"""24 Dec 2026: what can be read of our own finished films for nothing stands on their rows, is counted against views and against who stayed, and is told to the writer and the director as a hint. Made-up films; no keys, no network, no money."""
import copy, json
import pytest
from whatifs import core, storycold as COLD, storyrun as RUN, storyshort as ST, storyteach as TEACH
from tests.test_follow1_cold import RAW, life
from tests.test_story_pics import first
from tests.test_story_run import spoken

HOOKED = "TEACH.line()" in open(ST.__file__, encoding="utf-8").read()      # the writer's line stands in storyshort.py, which another builder has in hand

def film(i, views, stay=None, well="SAVING", **of):
    """One made-up story film that is public: its views, of 100 viewers how many stayed, and what stands on its row."""
    sid = f"SHT{i}"; core.store().append("Specials", [{"id": sid, "kind": "short", "slate": "story:x", "title": sid, "status": "POSTED", "yt_id": "yt" + sid, "made": "2027-01-01T01:00:00Z", "steps": json.dumps({"file": "1", **({"made_of": of} if of else {})})}])
    ST.keep(dict(ST.read(copy.deepcopy(RAW)), id=sid.lower(), title=f"What if {i}?", well=well, shape="", opens_as=""), sid)
    life(sid, views, views, i=i % 20, days=json.dumps([[0, views, round(views * stay / 100), 0, 0]] if stay else []))

# ------------------------------------------------------------------ what is read of a film
def test_what_is_read_of_a_finished_film_costs_nothing_and_is_right(monkeypatch):
    from whatifs import models as M, sellers as SL
    for m, f in ((M, "ask"), (M, "ask_vision"), (M, "ask_video"), (SL, "buy")): monkeypatch.setattr(m, f, lambda *a, **k: pytest.fail("it was asked"))
    st = first(); pl = RUN.plan(st, spoken(st)); d = TEACH.facts(st, pl, 7, {"still_pct": 12.34}); assert d["length"] == round(pl["seconds"], 1) and d["clips"] == 7 and d["still"] == 12.3 and d["figures"] == len(st["figures"]) and "directed" not in d
    assert d["first"] == ("narrator" if ST.spoken(st)[0]["who"] == ST.NARRATOR else "figure") and TEACH.facts(dict(st, directed=True), pl, 7)["directed"] is True and "still" not in TEACH.facts(st, pl, 7)
    two = copy.deepcopy(st); ST.shots(two)[1]["take"] = "on"; one = copy.deepcopy(st); ST.shots(one)[1].pop("take", None); assert TEACH.facts(one, pl, 7)["cut"] == round(pl["shots"][1]["start"], 2) and TEACH.facts(two, pl, 7)["cut"] > TEACH.facts(one, pl, 7)["cut"]      # a shot that goes on with the clip before it is no cut

@pytest.mark.parametrize("d, words", [({"length": 34.9}, "under 35 s long"), ({"length": 35}, "35 to 42 s long"), ({"length": 42}, "42 to 50 s long"), ({"length": 50}, "over 50 s long"), ({"clips": 5}, "up to 5 clips"), ({"clips": 9}, "9 clips or more"),
                                      ({"cut": 1.2}, "first cut before 1.5 s"), ({"still": 30}, "still in over 25 per cent of its seconds"), ({"figures": 1}, "one figure"), ({"first": "figure"}, "a figure speaks first"), ({"directed": False}, "not directed")])
def test_the_bands(d, words): assert list(TEACH._kinds(d, {}).values()) == [words]

def test_it_stands_on_the_row_of_a_film_that_is_made(monkeypatch):
    from tests.test_sound_anew_24dec import ID
    from whatifs import ladder as LAD, shorts2 as SH, storyproof as PROOF
    st = first(); v = spoken(st); pl = RUN.plan(st, v); SH._STEPS_SEEN.clear(); SH._STEPS_SEEN[ID] = {"film": {"still_pct": 8.0}}; monkeypatch.setattr(LAD, "keep", lambda *a, **k: ""); monkeypatch.setattr(PROOF, "keep", lambda *a, **k: ""); monkeypatch.setattr(SH, "_keep_master", lambda *a: {"made": core.iso(), "sha": "0", "file": "drive:x"})
    ok = {"ok": True, "failed": [], "rows": []}; core.store().append("Specials", [{"id": ID, "kind": "short", "ts": core.iso()}])
    RUN._over({"id": ID, "status": "MADE"}, ST.script(st), st, v, pl, {"path": "f.mp4", "seconds": 45.0, "clips": 6, "cover": "", "loop_diff": 1}, ok, dict(ok, ok=False), {}, ID, "", ".", False, core.now_utc())
    d = json.loads(next(r["steps"] for r in core.store().rows("Specials") if r["id"] == ID)); assert d["made_of"]["clips"] == 6 and d["made_of"]["still"] == 8.0 and d["film"] == {"still_pct": 8.0}

# ------------------------------------------------------------------ what they teach
def test_from_three_films_of_two_kinds_on_it_is_told_with_views_and_who_stayed():
    for i, v in enumerate((1000, 1200, 5000)): film(i, v, 60, length=33, clips=7)
    for i, v in enumerate((2000, 3000)): film(10 + i, v, 80, length=45, clips=7)
    assert TEACH.line() == ""                                                                                        # two films are no kind yet
    film(12, 4000, 90, length=45, clips=7); s = TEACH.line(); assert "a hint, never a rule" in s and s.index("42 to 50 s long: 3 films, middle views 3,000, of 100 viewers 80 stayed") < s.index("under 35 s long: 3 films, middle views 1,200, of 100 viewers 60 stayed")
    assert "clips" not in s and "LESS" not in s                                                                      # every film has as many clips: that teaches nothing

def test_a_film_nobody_was_shown_or_too_few_saw_and_one_without_the_fields_teach_nothing(monkeypatch):
    for i in range(3): film(i, 2000, length=33); film(10 + i, 899, length=45)
    assert TEACH.line() == ""; film(20, 2000); film(21, 2100); film(22, 2200); assert TEACH.line() == ""
    for i in range(3): film(30 + i, 3000, length=45)
    assert "42 to 50" in TEACH.line(); monkeypatch.setattr(COLD, "never", lambda: {f"SHT{30 + i}" for i in range(3)}); assert TEACH.line() == ""

def test_what_did_worse_than_the_rest_over_five_films_each_is_said_in_plain_words():
    for i in range(5): film(i, 950 + i, 50, cut=3.5)
    for i in range(4): film(10 + i, 3000 + i, 80, cut=1.0)
    assert "LESS" not in TEACH.line(); film(14, 3100, 80, cut=2.0); s = TEACH.line().splitlines()[-1]                 # the rest are five now, of two kinds
    assert s.startswith("DO THIS LESS") and "a hint, never a rule" in s and "first cut after 2.5 s (5 films, middle views 952; the other 5 films 3,002)" in s and s.count("films, middle") == 1

@pytest.mark.parametrize("bad, stay", [((950, 5000, 960, 4000, 970), 50), ((950, 951, 952, 953, 954), 95)])
def test_a_difference_that_may_be_chance_or_that_who_stayed_speaks_against_is_no_word_against_it(bad, stay):
    for i, v in enumerate(bad): film(i, v, stay, cut=3.5)
    for i in range(5): film(10 + i, 3000 + i, 80, cut=1.0)
    assert "LESS" not in TEACH.line() and "first cut after 2.5 s: 5 films" in TEACH.line()

def test_a_well_that_did_worse_is_said_too_and_its_numbers_are_told_only_once():
    for i in range(5): film(i, 950 + i, well="SAVING")
    for i in range(5): film(10 + i, 3000 + i, well="WISH")
    s = TEACH.line(); assert s.startswith("DO THIS LESS") and "from the well SAVING" in s and "READ OF" not in s

def test_it_never_stops_anything(monkeypatch):
    film(1, 2000, length=33); core.store().update("Specials", "id", "SHT1", {"steps": "{broken"}); assert TEACH.line() == ""
    monkeypatch.setattr(ST, "views", lambda: 1 / 0); assert TEACH.line() == ""

@pytest.mark.skipif(not HOOKED, reason="the one line in storyshort.py is handed over")
def test_the_writer_reads_it():
    for i in range(3): film(i, 1000, 60, length=33); film(10 + i, 3000, 60, length=45)
    s = ST.came_back(); assert TEACH.line() in s and "READ OF OUR OWN FINISHED FILMS" in ST.ask_words()
