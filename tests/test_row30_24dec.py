"""Row 30 (24 Dec 2026): stories are written ahead on the free Claude credit, never on his money, and each is told when its turn comes."""
import datetime as dt, json
import pytest
from whatifs import core, preprod as PP, storycold as COLD, storyshort as ST
from whatifs.org import finance as FIN
from tests.test_story_write import raw, asked, shorts      # noqa: F401 (a fixture)
from tests.test_v12_v4c_2 import _open, _plant, NOW

def tail(n): return "bcdfghjklm"[n % 10] * 3 + "ab"[n // 10] * 2
def title(n): return f"What If Every Lamp{tail(n)} Kissed{tail(n)} You{tail(n)}?"
def other(n, **k):
    """A story that shares no word with the others: its own title, power and sentences."""
    st = raw() | {"title": title(n), "power": f"power{tail(n)} glows{tail(n)} softly{tail(n)}"} | k
    for b in st["beats"]:
        for l in b["lines"]: l["say"] = " ".join(w.strip(".,!?") + tail(n) for w in l["say"].split())
    st["core"] = {k: " ".join(w.strip(".,!?") + tail(n) for w in v.split()) for k, v in st["core"].items()}      # what he wants, chooses and ends with is its own too (24 Dec 2026)
    return st

@pytest.fixture
def road(setting, monkeypatch, asked):
    _open(setting, monkeypatch); setting("STORY_ON", "TRUE"); setting("STORY_AHEAD_N", "3")
    monkeypatch.setattr(ST, "ideas", lambda: []); monkeypatch.setattr(ST, "first_list", lambda: []); monkeypatch.setattr(ST, "broken", lambda found: [s for c, s in found if c in ("again", "unsafe", "json")])
    monkeypatch.setattr(ST, "STOCK_LEAST", 0)      # what the month's own money keeps in stock has tests of its own (test_steady_24dec.py): here it is the free credit alone
    asked.eps = []; from whatifs import models as M; real = M.ask
    def ask(role, system, prompt, **k): asked.eps.append(k.get("episode")); return real(role, system, prompt, **k)
    monkeypatch.setattr(M, "ask", ask)
    asked.say["story_writer"] = [other(i) for i in range(9) for _ in "12"]; return asked      # a draft and its rewrite each

def test_the_shelf_is_filled_and_every_call_is_the_credits(road):
    assert ST.ahead_due(NOW); got = ST.write_ahead(NOW); had = ST.rows("ahead")
    assert got["written"] == 3 == len(had) and len({r["id"] for r in had}) == 3 and ST.rows() == []
    assert road.eps and all(str(e).startswith(FIN.WIDE_PREFIX + "-story-") for e in road.eps)
    assert not ST.ahead_due(NOW) and ST.write_ahead(NOW)["written"] == 0      # full

@pytest.mark.parametrize("cell,value", [("CREDIT_TRUE_ZERO_OK", "FALSE"), ("CLAUDE_CREDIT_LINES", "[]"), ("STORY_AHEAD_N", "0"), ("STORY_ON", "FALSE"), ("CREDIT_WIDE_CALLS_DAY", "0")])
def test_without_the_free_credit_nothing_is_written(road, setting, cell, value):
    setting(cell, value); setting("CLAUDE_CREDIT_USD_MONTH", "0"); FIN.forget()
    assert not ST.ahead_due(NOW) and ST.write_ahead(NOW)["written"] == 0 and road.eps == []

def test_when_the_days_share_is_used_it_stops(road):
    _plant("CRD-doctor-20261211-0", 5000, day="2026-12-11"); assert not ST.ahead_due(NOW) and ST.write_ahead(NOW)["written"] == 0 and road.eps == []

def test_a_story_of_the_shelf_is_told_once_and_costs_nothing(road):
    ST.write_ahead(NOW); n = len(road.log); titles = [r["title"] for r in ST.rows("ahead")]
    for i in range(3):
        assert ST.story(f"SH{i}", now=NOW)["title"] == titles[i]; shorts(id=f"SH{i}", slate=f"story|x{i}")
    assert len(road.log) == n and [r["title"] for r in ST.rows()] == titles and ST.first(NOW) is None
    assert ST.ahead_due(NOW)                                      # and the shelf has room again
    ST.story("SH9", now=NOW); assert len(road.log) > n          # an empty shelf: the writer writes

def test_the_first_list_and_a_winner_come_before_the_shelf(road, monkeypatch):
    ST.write_ahead(NOW); n = len(road.log)
    monkeypatch.setattr(ST, "first_list", lambda: [ST.read(other(15)) | {"id": "the-first"}])
    assert ST.story("SH1", now=NOW)["title"] == title(15) and len(road.log) == n
    ST.story("SH2", {"after": "OLD1", "title": "What If Rain Fell Upwards?"}, NOW); assert len(road.log) > n

def test_the_well_of_a_hit_is_told_first(road, monkeypatch):
    road.say["story_writer"] = [other(i, well=w) for i, w in enumerate([list(ST.WELLS)[0], list(ST.WELLS)[0], list(ST.WELLS)[-1]]) for _ in "12"]
    ST.write_ahead(NOW); last = ST.rows("ahead")[-1]; assert last["well"] == list(ST.WELLS)[-1]
    monkeypatch.setattr(ST, "lead", lambda now=None: last["well"]); assert ST.first(NOW)["title"] == last["title"]

def test_a_story_that_was_told_since_stays_on_the_shelf(road):
    ST.write_ahead(NOW); a, b = ST.rows("ahead")[:2]
    ST.keep(json.loads(a["json"]) | {"id": "another-name"}, "OLD", now=NOW); shorts(id="OLD")
    assert ST.first(NOW)["title"] == b["title"]

def test_the_writer_knows_what_lies_on_the_shelf(road):
    ST.write_ahead(NOW); told = ST.ask_words(now=NOW).split("ALREADY TOLD")[1].split("\n\n")[0]
    assert all(r["title"] in told for r in ST.rows("ahead"))

def test_a_story_written_twice_does_not_come_on_the_shelf(road):
    road.say["story_writer"] = [other(1)]; got = ST.write_ahead(NOW)
    assert got["written"] == 1 and len(ST.rows("ahead")) == 1      # two refused in a row end this round

def test_his_open_ideas_are_written_first_and_each_once(road, monkeypatch):
    monkeypatch.setattr(ST, "ideas", lambda: [{"id": "three-wishes", "idea": "You may grant three wishes in one day"}]); ST.write_ahead(NOW)
    asked_for = [p for r, _s, p in road.log if r == "story_writer" and "grant three wishes" in p]
    assert asked_for and [json.loads(r["json"]).get("idea") for r in ST.rows("ahead")] == ["three-wishes", None, None] and ST.open_idea() is None

def test_a_silent_judge_ends_the_round_and_nothing_unjudged_is_kept(road):
    road.say["jury"] = [RuntimeError("away")]; assert ST.write_ahead(NOW)["written"] == 0 and ST.rows("ahead") == [] and ST.ahead_due(NOW)

def test_the_shelf_waits_while_the_last_films_were_left(road, monkeypatch):
    ST.write_ahead(NOW); n = len(road.log); monkeypatch.setattr(COLD, "plan", lambda order=None: dict(COLD.NONE, left=3)); ST.story("SH1", now=NOW); assert len(road.log) > n

def test_the_hourly_job_starts_for_the_shelf_and_fills_it(road, monkeypatch):
    monkeypatch.setattr(PP, "due", lambda now=None: None); monkeypatch.setattr(ST, "now_utc", lambda: NOW)      # the credit of this test ends on 31 December 2026: the shelf reads the same day as the rest of it
    assert PP.run(check_only=True) == "yes" and PP.run()["ahead"]["written"] == 3 and PP.run(check_only=True) == "no"

def test_the_memory_reaches_back_four_months(): assert ST.PAST_N >= 120

def test_half_the_shelf_is_filled_before_the_first_films_are_read():
    """Stories written before any film is out know nothing of what viewers did: 30 wait at first, the desk sets the cell to 60 when the first films have been read."""
    from whatifs import core
    assert core.DEFAULTS["STORY_AHEAD_N"][0] == "30" and int(core.DEFAULTS["COMIC_STOCK_LAST"][0]) <= 45      # never more than two months of films lie written: what the first films teach goes into the next ones (help desk 4, 25 Dec 2026)
