"""COLD START OF THE STORY SHORTS (FOLLOW1 row 2, 23 Dec 2026): what the Shorts feed did with each film decides what the next story changes (whatifs/storycold.py).
Never tried, tried and left, passed; every other form keeps whatifs/coldstart.py. Fake mode, no keys."""
import copy, datetime as dt, json, os
import pytest
from whatifs import coldstart as OLD, core, lifetime as LIFE, models as M, notify as NT, storycold as COLD, storyshort as ST

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story")
RAW = json.load(open(os.path.join(HERE, "fake.json"), encoding="ascii"))["story"]
NOW = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)

@pytest.fixture(autouse=True)
def _on(setting): setting("PAUSED", "FALSE")

def life(sid, feed, total=None, covered=4, i=0, **k):
    """One row of tab Lifetime: feed = the Shorts feed's views (None = YouTube gives no such row), total = the public count at day 3."""
    src = {} if feed is None else {"SHORTS": [[0, feed - feed // 2, 0], [1, feed // 2, 0]]}
    row = {"yt_id": "yt" + sid, "video_key": sid, "kind": "short", "published": f"2027-01-{1 + i:02d}T10:00:00Z", "covered": covered, "days": "[]", "sources": json.dumps(src), "marks": json.dumps({"3": [3.1, feed if total is None else total]})}
    core.store().append("Lifetime", [dict(row, **k)])

def film(sid, feed, total=None, i=0, well="SAVING", shape="", story=True, **k):
    core.store().append("Specials", [{"id": sid, "kind": "short", "slate": "story:x" if story else "", "title": "T " + sid, "status": "POSTED", "made": "2027-01-01T01:00:00Z"}])
    if story: ST.keep(dict(ST.read(copy.deepcopy(RAW)), id=sid.lower(), title=f"What if {sid}?", well=well, shape=shape), sid)
    life(sid, feed, total, i=i, **k)

def films(*feeds, **k):
    for i, f in enumerate(feeds): film(f"SH{i}", f, i=i, **k)

def told(): return [r["text"] for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("story_cold|")]


# ---------------------------------------------------------------- what the feed did with one film
@pytest.mark.parametrize("feed, total, said", [(300, 320, "left"), (899, 950, "left"), (900, 1000, "between"), (1499, 1600, "between"), (1500, 1700, "passed"), (19999, 21000, "passed"), (20000, 22000, "breakout"),
                                               (None, 12, "never"), (1, 19, "never"), (None, 20, ""), (None, 400, ""), (1, 20, ""), (2, 12, "never")])
def test_a_missing_feed_row_is_no_zero_only_a_film_that_nobody_saw_was_never_tried(feed, total, said):
    life("A", feed, total); assert COLD.feed(core.store().rows("Lifetime")[0]) == said

def test_before_the_first_days_are_read_or_the_sources_or_a_count_after_two_days_nothing_is_said():
    life("A", None, 3, covered=1); life("B", None, 3, sources=""); life("C", None, 3, marks=json.dumps({"1": [1.0, 3]})); life("D", None, 3, marks="{}")
    assert [COLD.feed(r) for r in core.store().rows("Lifetime")] == ["", "", "", ""]

def test_the_line_for_nobody_saw_it_is_one_cell(setting):
    assert core.DEFAULTS["STORY_NEVER_UNDER"][0] == "20"; life("A", None, 40); r = core.store().rows("Lifetime")[0]; assert COLD.feed(r) == ""; setting("STORY_NEVER_UNDER", "50"); assert COLD.feed(r) == "never"


# ---------------------------------------------------------------- the two runs
@pytest.mark.parametrize("feeds, kind, n", [([300, 300], "left", 2), ([300, 300, 300], "left", 3), ([300, 1000, 300, None, 300], "left", 3), ([300, 300, 1600, 300], "left", 1), ([300, 300, 300, 1600], "passed", 1),
                                            ([1600, 1200, 1700, 1800], "passed", 3), ([1600, 1700, 300, 1800], "passed", 1), ([1600, 1700, 30000], "breakout", 1), ([1200, None], "", 0)])
def test_between_and_never_count_for_no_run_and_reset_none_and_one_pass_resets_the_left(feeds, kind, n):
    for i, f in enumerate(feeds): film(f"SH{i}", f, 5 if f is None else None, i=i)
    r = COLD.run(); assert (r["kind"], len(r["ids"])) == (kind, n)

def test_a_film_that_is_no_story_and_one_of_before_the_channel_began_are_in_no_run(setting):
    films(300, 300); film("X", 300, i=2, story=False); assert len(COLD.run()["ids"]) == 2; setting("JUDGE_FROM", "2027-01-02T00:00:00Z"); assert COLD.run()["ids"] == ["SH1"]


# ---------------------------------------------------------------- three and six that were left
def test_two_left_change_nothing_and_neither_does_a_channel_without_films():
    was = ST.ask_words(); films(300, 300, story=True); w = ST.ask_words(); assert "THE LAST" not in was + w and COLD.plan() == COLD.NONE

def test_three_left_open_with_another_kind_of_first_moment_on_another_shape_and_the_wells_stay():
    got, _w = ST._stock(); gone = [x["id"] for x in got[:3]]
    for i in range(3): film(f"SH{i}", 300, i=i, shape=gone[i])
    p = COLD.plan(); w = ST.ask_words(); assert p["left"] and p["opens"] in COLD.OPENS and f"of this ONE kind: {p['opens']}" in w and "name its id in the field shape" in w
    assert ST.spoken(ST.read(copy.deepcopy(RAW)))[0]["say"] in w and not p["well"] and "WHAT ELSE" not in w      # the first moments that did not hold are shown; a sixth is another matter
    for g in gone: assert f"- {g}:" not in w                                                                       # none of the shapes they followed is offered

def test_the_kinds_are_the_writers_own_five_and_they_turn(monkeypatch):
    for k in COLD.OPENS: assert k in ST.form(), k
    films(300, 300, 300); seen = []
    for i in range(6): k = COLD.plan()["opens"]; seen.append(k); ST.keep(dict(ST.read(copy.deepcopy(RAW)), id=f"n{i}", title=f"n{i}", opens_as=k), f"N{i}")
    assert set(seen[:5]) == set(COLD.OPENS) and seen[5] == seen[0]                                                # written faster than the numbers come: each of them opens another way

def _asked(monkeypatch, *answers, note=False):
    out = [copy.deepcopy(a) for a in answers]; log = []
    def ask(role, system, prompt, **k): log.append((role, prompt)); return ({"leave": [{"beat": 2, "why": "x"}]} if note else {}) if role == "jury" else (out.pop(0) if len(out) > 1 else copy.deepcopy(out[0]))
    monkeypatch.setattr(M, "ask", ask); monkeypatch.setattr(ST, "again", lambda st, past: ""); return log      # the films of the test tell one story

def test_the_story_that_was_written_keeps_what_was_changed_and_a_shape_nobody_named_is_asked_for_once(monkeypatch):
    films(300, 300, 300); sid = [x["id"] for x in ST.shapes("", COLD.plan()["but"])[0]][0]
    log = _asked(monkeypatch, RAW, dict(RAW, shape=sid)); st, notes = ST.write("SH9"); assert [r for r, _p in log] == ["story_writer", "jury", "story_writer"] and "name in the field shape" in log[2][1]
    assert st["shape"] == sid and st["opens_as"] in COLD.OPENS and st["opens_as"] in st["followed"] and f"follows the shape {sid}" in st["followed"] and not [n for n in notes if n.startswith("shape")]
    log = _asked(monkeypatch, RAW); st, notes = ST.write("SH9"); assert st["shape"] == "" and [n for n in notes if n.startswith("shape")] and "no shape" in st["followed"]      # it holds nothing

def test_a_finished_story_waits_while_its_kind_of_opening_does_not_hold(monkeypatch):
    _asked(monkeypatch, RAW); assert ST.first()["id"] == "whole-day"; films(300, 300, 300); assert ST.story("SH9")["title"] == RAW["title"]; film("SHW", 1600, i=5); assert ST.story("SH10")["title"] == ST.first_list()[0]["title"]

def test_six_left_change_the_way_it_is_told_too_and_only_after_he_was_told():
    films(*[300] * 6); p = COLD.plan(); assert p["left"] and not p["form"] and "WHAT ELSE" not in ST.ask_words()
    assert COLD.tell(NOW) == 1 and len(told()) == 1; p = COLD.plan(); assert p["form"] in COLD.FORMS and COLD.FORMS[p["form"]] in ST.ask_words() and p["form"] in told()[0] and "look of the pictures stays" in told()[0]
    assert COLD.tell(NOW + dt.timedelta(days=9)) == 0 and len(told()) == 1                                         # once a run, not every week
    film("SHW", 1700, i=7); assert COLD.tell(NOW) == 0 and COLD.plan() == COLD.NONE and not [r for r in NT.open_rows() if str(r.get("dedupe_key")).startswith("story_cold|form")]      # it leaves by itself
    for i in range(6): film(f"SK{i}", 300, i=8 + i)
    assert not COLD.plan()["form"] and COLD.tell(NOW) == 1 and len(told()) == 2                                    # a new run is told anew


# ---------------------------------------------------------------- never tried, and passed without going far
def test_a_film_nobody_was_shown_is_one_line_and_teaches_nothing():
    film("SH1", None, 7); film("SH2", 300, i=1); was = COLD.plan(); assert was == COLD.NONE and COLD.tell(NOW) == 1 and len(told()) == 1 and "T SH1" in told()[0] and "7 views" in told()[0] and "nothing is changed" in told()[0]
    assert COLD.tell(NOW + dt.timedelta(days=1)) == 0 and len(told()) == 1
    core.store().append("Ladder", [{"id": s, "yt_id": "yt" + s, "v48": 7} for s in ("SH1", "SH2")]); w = ST.came_back(); assert "What if SH2?" in w and "What if SH1?" not in w

def test_several_at_once_are_one_line_and_nothing_is_said_in_a_pause(setting):
    film("SH1", None, 7); film("SH2", None, 3, i=1); setting("PAUSED", "TRUE"); assert COLD.tell(NOW) == 0 and told() == []; setting("PAUSED", "FALSE"); assert COLD.tell(NOW) == 1 and len(told()) == 1 and "T SH1" in told()[0] and "T SH2" in told()[0]
    for t in told(): assert all(len(s) <= 160 for s in NT.sentences(t)), t

def test_three_passed_and_none_pushed_on_take_the_subject_from_another_well_and_change_nothing_else():
    for i, (f, w) in enumerate(((1600, "SAVING"), (1000, "LOVE"), (1700, "LOVE"), (5000, "SAVING"))): film(f"SH{i}", f, i=i, well=w)
    p = COLD.plan(); assert p["well"] in ST.WELLS and p["well"] not in ("SAVING", "LOVE") and not p["left"] and not p["opens"] and not p["but"]
    w = ST.ask_words(); assert f"from the well {p['well']}" in w and "THE LAST" not in w and "a story from it passed" not in w and p["well"] in ST._idea()
    ST.keep(dict(ST.read(copy.deepcopy(RAW)), id="n", title="n", well=p["well"]), "N1"); assert COLD.plan()["well"] not in ("SAVING", "LOVE", p["well"])      # the wells turn too
    assert COLD.plan({"after": "SH3"})["well"] == ""                                                               # a hit's follow-up keeps the hit's own feeling

def test_a_story_that_comes_from_the_old_well_again_is_sent_back_once(monkeypatch):
    films(1600, 1700, 1800); log = _asked(monkeypatch, RAW, dict(RAW, well="LOVE")); st, _n = ST.write("SH9"); assert st["well"] == "LOVE" and len(log) == 3 and "comes from the well SAVING again" in log[2][1]


# ---------------------------------------------------------------- the others
def test_every_other_form_keeps_its_cold_start_whatever_the_stories_do(setting):
    for k in ("COLD_VIEWS_48H", "COLD_OPENING_AT", "COLD_LOOK_AT"): setting(k, core.DEFAULTS[k][0])
    st = core.store(); st.append("Specials", [{"id": f"SHC{i}", "kind": "short", "format": "A", "title": f"t{i}", "made": core.iso(NOW)} for i in range(4)])
    st.append("Monitor48", [{"yt_id": f"c{i}", "video_key": f"SHC{i}", "kind": "short", "published": f"2027-01-0{1 + i}T10:00:00Z", "v48": v} for i, v in enumerate((2000, 300, 400, 500))])
    was = (OLD.cold_start(), OLD.mode(), OLD.state(), OLD.bad_run()); assert was[0]["on"] and was[0]["run"] == 3 and was[1] == "topic"
    for i, v in enumerate((5000, 20, 30)): film(f"SH{i}", v, i=i); st.append("Monitor48", [{"yt_id": f"s{i}", "video_key": f"SH{i}", "kind": "short", "published": f"2027-01-1{i}T10:00:00Z", "v48": v}])
    assert (OLD.cold_start(), OLD.mode(), OLD.state(), OLD.bad_run()) == was

def test_a_sheet_that_cannot_be_read_changes_nothing_and_the_tick_asks_after_the_reading(monkeypatch):
    films(300, 300, 300); st = core.store(); real = st.rows; assert COLD.plan()["left"] == 3; monkeypatch.setattr(st, "rows", lambda t: real(t) if t != "Lifetime" else (_ for _ in ()).throw(RuntimeError("away"))); assert COLD.plan() == COLD.NONE
    src = open("whatifs/manage.py", encoding="utf-8").read(); assert src.index("COLDS.tell()") > src.rindex("LIFE.tick()")

@pytest.mark.parametrize("cell", ['{"title": "cut off he', "[1, 2]", '"a word"', "7", '{"beats": 3}', '{"beats": [{}]}'])
def test_one_broken_cell_of_a_story_stops_no_other_story(cell):
    films(300, 300, 300); core.store().update("Stories", "short_id", "SH1", {"json": cell}); p = COLD.plan(); assert p["left"] == 3 and p["opens"] in COLD.OPENS and p["say"].count('- "') == 2
