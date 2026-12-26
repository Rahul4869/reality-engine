"""Job 76 part 2 (board L77, second half; 25 Dec 2026): after ten films with numbers the stories that wait on the shelf are judged once more with what those films taught, and the weakest third is written anew once.
Fake mode, no keys, no money: the judge and the writer are stand-ins here; the doors of the money are the credit's own (finance.wide_run)."""
import json
import pytest
from whatifs import core, storycold as COLD, storyshort as ST
from whatifs.org import finance as FIN
from tests.test_row30_24dec import NOW, other, road, title      # noqa: F401 - fixture
from tests.test_story_write import asked      # noqa: F401 - fixture
from tests.test_v12_v4c_2 import _plant

LESSON = "COUNTED: well LOVE, 4 films, middle views 2,400; viewers left at second 7 of 'Lamps'"

def films(n, start=0):
    """n films of our stories with numbers: a row on tab Stories each, its Short's views counted."""
    for i in range(start, start + n): core.store().append(ST.TAB, [{"ts": f"2026-12-0{1 + i % 9}T00:00:00Z", "kind": "story", "id": f"told{i}", "short_id": f"SHF{i}", "title": f"told {i}", "json": "{}"}])

@pytest.fixture
def shelf(road, setting, monkeypatch):
    """Three stories on the shelf (0, 1, 2), the views of every film counted, nobody unseen; what the judge says of a story stands in `say` by its title, what the writer brings in `new`."""
    setting("STORY_AHEAD_N", "3"); ST.write_ahead(NOW); assert len(ST.rows("ahead")) == 3
    monkeypatch.setattr(ST, "views", lambda: {f"SHF{i}": (f"yt{i}", 1000 + i, True) for i in range(40)}); monkeypatch.setattr(COLD, "never", lambda: set()); monkeypatch.setattr(ST, "came_back", lambda now=None: LESSON)
    s = type("S", (), {})(); s.say = {}; s.judged = []; s.new = {}; s.wrote = []; s.doors = []
    def judge(st, ep, told=(), role="jury", taught=""):
        s.judged.append((st["title"], taught, [r["id"] for r in ST.rows(ST.REJUDGE)], role, [q["id"] for q in told]))
        x = s.say.get(st["title"], []); return None if x is None else (list(x), 0, "")
    def write(ep, order=None, now=None, draft=None, patient=False, judged=None):
        s.wrote.append((draft["title"], judged)); x = s.new.get(draft["title"])
        if isinstance(x, Exception): raise x
        return (ST.read(x), ["a note"]) if x else (dict(draft), [])
    real = FIN.wide_run
    def door(lane, est, fn, now=None): s.doors.append((lane, est)); return real(lane, est, fn, now)
    monkeypatch.setattr(ST, "judge", judge); monkeypatch.setattr(ST, "write", write); monkeypatch.setattr(FIN, "wide_run", door); return s

def t(n): return title(n)
LIGHT, HEAVY_ = ("thumb", "beat 2: the thumb moves"), ("nowhere", "beat 3: an uncle comes out of nowhere")


# ------------------------------------------------------------------ nothing before ten films
def test_with_nine_films_nothing_happens_and_nobody_is_asked(shelf):
    films(9); assert not ST.rejudge_due(NOW); got = ST.write_ahead(NOW)
    assert "rejudged" not in got and ST.rows(ST.REJUDGE) == [] and shelf.judged == [] and shelf.wrote == [] and shelf.doors == []

def test_a_film_nobody_was_shown_or_without_views_does_not_count(shelf, monkeypatch):
    films(10); monkeypatch.setattr(COLD, "never", lambda: {"SHF0"}); assert not ST.rejudge_due(NOW)
    monkeypatch.setattr(COLD, "never", lambda: set()); monkeypatch.setattr(ST, "views", lambda: {f"SHF{i}": (f"yt{i}", None if i == 3 else 5, True) for i in range(10)}); assert not ST.rejudge_due(NOW)
    assert ST.rejudge(NOW) == {} and shelf.judged == []


# ------------------------------------------------------------------ the round
def test_after_ten_films_the_shelf_is_judged_with_their_lessons_and_the_weakest_third_is_written_anew(shelf):
    films(10); shelf.say = {t(0): [LIGHT, LIGHT], t(1): [HEAVY_, LIGHT], t(2): [LIGHT]}      # weights 2, 3 (a HEAVY note counts twice), 1
    shelf.new = {t(1): other(11)}; was = {r["id"]: r for r in ST.rows("ahead")}; sid = next(i for i, r in was.items() if r["title"] == t(1))
    shelf.say[t(11)] = [LIGHT]      # the rewrite, read by the same judge with the same lessons: weight 1 < 3
    assert ST.rejudge_due(NOW); got = ST.write_ahead(NOW)["rejudged"]
    assert got["judged"] == 3 and got["rewritten"] == 1 and got["replaced"] == 1
    assert [x[0] for x in shelf.judged] == [t(0), t(1), t(2), t(11)] and all(x[1] == LESSON and x[3] == "jury" for x in shelf.judged)      # each once, the rewrite once more, all with what the films taught
    assert all(x[2] == ["rejudged 1"] for x in shelf.judged)      # the round's row stood before the first call was paid
    assert all(i not in x[4] for x in shelf.judged for i in was)      # a story of the shelf is no earlier story of itself
    assert shelf.wrote == [(t(1), ([HEAVY_, LIGHT], 0, ""))]      # only the weakest third (one of three), with that judge's notes
    now = {r["id"]: r for r in ST.rows("ahead")}; assert now[sid]["title"] == t(11) and len(now) == 3 and {i: r["title"] for i, r in now.items() if i != sid} == {i: r["title"] for i, r in was.items() if i != sid}
    old = ST.rows(ST.WAS); assert [(r["id"], r["title"]) for r in old] == [(sid, t(1))] and json.loads(old[0]["json"])["title"] == t(1)      # the replaced one stays on the tab
    row = ST.rows(ST.REJUDGE)[0]; d = json.loads(row["json"]); assert d["films"] == [f"SHF{i}" for i in range(10)] and all(f"SHF{i}" in row["note"] for i in range(10)) and d["done"] and d["replaced"] == [sid]
    assert shelf.doors and all(x == ("story", core.S("STORY_AHEAD_EST_INR", float)) for x in shelf.doors) and len(shelf.doors) == 4      # three readings and one rewrite: every one through the credit's door, no cap of its own

def test_never_twice_for_the_same_ten_and_again_only_after_ten_new_ones(shelf):
    films(10); shelf.say = {t(0): [LIGHT]}; ST.write_ahead(NOW); n = len(shelf.judged); assert n == 3
    ST.write_ahead(NOW); assert len(shelf.judged) == n and len(ST.rows(ST.REJUDGE)) == 1
    films(9, 10); assert not ST.rejudge_due(NOW); ST.write_ahead(NOW); assert len(shelf.judged) == n
    films(1, 19); assert ST.rejudge_due(NOW); ST.write_ahead(NOW); rounds = ST.rows(ST.REJUDGE)
    assert len(rounds) == 2 and json.loads(rounds[1]["json"])["films"] == [f"SHF{i}" for i in range(10, 20)] and len(shelf.judged) == n + 3

@pytest.mark.parametrize("how", ["held", "no better", "same", "silent"])
def test_a_rewrite_that_fails_or_is_liked_no_better_leaves_the_old_story(shelf, how):
    films(10); shelf.say = {t(0): [HEAVY_, LIGHT], t(1): [], t(2): []}
    shelf.new = {t(0): ST.Held("refused") if how == "held" else None if how == "same" else other(12)}; shelf.say[t(12)] = None if how == "silent" else [HEAVY_, LIGHT]
    before = [(r["id"], r["title"], r["json"]) for r in ST.rows("ahead")]; got = ST.write_ahead(NOW)["rejudged"]
    assert got["rewritten"] == 1 and got["replaced"] == 0 and [(r["id"], r["title"], r["json"]) for r in ST.rows("ahead")] == before and ST.rows(ST.WAS) == []
    assert json.loads(ST.rows(ST.REJUDGE)[0]["json"])["done"]

def test_a_story_whose_pictures_are_paid_is_left_alone(shelf):
    first = ST.rows("ahead")[0]; core.store().append(ST.TAB, [{"ts": "2026-12-11T00:00:00Z", "kind": "paid", "id": f"{first['id']}|paid", "short_id": "SHP", "json": "{}"}])
    films(10); shelf.say = {t(0): [HEAVY_, HEAVY_], t(1): [LIGHT], t(2): [LIGHT]}; shelf.new = {t(0): other(13)}
    ST.write_ahead(NOW); assert [x[0] for x in shelf.judged] == [t(1), t(2)] and shelf.wrote == [] and ST.rows("ahead")[0]["title"] == t(0)      # the other two are read; of two, no third is written anew

def test_a_story_without_a_note_is_never_among_the_weakest(shelf):
    films(10); shelf.say = {t(0): [], t(1): [], t(2): []}; got = ST.write_ahead(NOW)["rejudged"]; assert got["judged"] == 3 and got["rewritten"] == 0 and shelf.wrote == []


# ------------------------------------------------------------------ the money: the credit's doors alone, and nothing half done twice
def test_no_room_and_the_round_waits_for_the_next_run_and_nothing_is_done_twice(shelf, monkeypatch):
    films(10); shelf.say = {t(0): [LIGHT], t(1): [HEAVY_, HEAVY_], t(2): [LIGHT]}; shelf.new = {t(1): other(14)}; shelf.say[t(14)] = [LIGHT]
    real = FIN.wide_run; budget = [1]      # one call of the round has room today
    def door(lane, est, fn, now=None):
        if budget[0] <= 0: return "no room", "story needs Rs 115 and the day's share has Rs 0 left"
        budget[0] -= 1; return real(lane, est, fn, now)
    monkeypatch.setattr(FIN, "wide_run", door)
    got = ST.rejudge(NOW); assert "no room" in got["why"] and [x[0] for x in shelf.judged] == [t(0)] and not json.loads(ST.rows(ST.REJUDGE)[0]["json"])["done"]
    assert ST.rejudge_due(NOW)      # the round that is begun is due until it is over
    budget[0] = 1; ST.rejudge(NOW); assert [x[0] for x in shelf.judged] == [t(0), t(1)]
    budget[0] = 9; got = ST.rejudge(NOW); assert [x[0] for x in shelf.judged] == [t(0), t(1), t(2), t(14)] and len(shelf.wrote) == 1 and got["replaced"] == 1 and len(ST.rows(ST.REJUDGE)) == 1
    budget[0] = 9; assert ST.rejudge(NOW) == {} and len(shelf.wrote) == 1

def test_a_rewrite_whose_run_died_is_not_paid_again(shelf, monkeypatch):
    films(10); shelf.say = {t(0): [HEAVY_], t(1): [], t(2): []}; shelf.new = {t(0): RuntimeError("the job was killed")}
    got = ST.rejudge(NOW); assert len(shelf.wrote) == 1 and "failed" in got["why"]      # the credit's door shuts the lane for the day, as for any job of it
    FIN.forget(); core.set_setting("CREDIT_WIDE_FAILED", "{}"); shelf.new = {t(0): other(15)}; ST.rejudge(NOW); assert len(shelf.wrote) == 1 and ST.rows("ahead")[0]["title"] == t(0) and json.loads(ST.rows(ST.REJUDGE)[0]["json"])["done"]

def test_the_days_share_used_up_and_nothing_of_the_round_is_paid(shelf):
    films(10); _plant("CRD-doctor-20261211-0", 5000, day="2026-12-11"); got = ST.rejudge(NOW)
    assert "no room" in got["why"] and shelf.judged == [] and len(ST.rows(ST.REJUDGE)) == 1      # the round is noted, nothing of it is paid; it goes on when the credit has room

def test_a_full_shelf_with_a_round_due_is_reason_enough_to_start(shelf, setting):
    assert not ST.ahead_due(NOW); films(10); assert ST.ahead_due(NOW); setting("STORY_ON", "FALSE"); assert not ST.ahead_due(NOW) and not ST.rejudge_due(NOW)


# ------------------------------------------------------------------ the two seams in the judge and the writer
def test_the_judge_reads_what_the_films_taught_only_when_it_is_given(asked):
    st = ST.read(other(1)); ST.judge(st, "S1"); ST.judge(st, "S1", taught=LESSON); a, b = [p for r, _s, p in asked.log if r == "jury"]
    assert not a.startswith("WHAT OUR LAST FILMS") and LESSON not in a and b.startswith("WHAT OUR LAST FILMS BROUGHT BACK") and LESSON in b and b.endswith(a)

def test_a_draft_already_judged_is_not_judged_again_and_is_no_earlier_story_of_itself(asked, monkeypatch):
    st = dict(ST.read(other(2)), id="on-shelf"); seen = []; real = ST.faults
    monkeypatch.setattr(ST, "past", lambda ahead=False: [{"id": "on-shelf", "title": st["title"], "power": st["power"], "well": st["well"], "core": st.get("core") or {}, "text": ST.text(st), "short": "", "built": "", "ends_with": []}])
    monkeypatch.setattr(ST, "faults", lambda s, told=(): seen.append([q["id"] for q in told]) or real(s, told))
    ST.write("S2", draft=st, patient=True, judged=([("thumb", "beat 2: the thumb moves")], 0, "")); assert "jury" not in [r for r, _s, _p in asked.log] and seen and all("on-shelf" not in x for x in seen)
