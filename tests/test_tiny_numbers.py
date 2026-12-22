"""His item 1073 (22 Dec 2026): NOTHING OF OURS IS CALLED GOOD OR BAD AGAINST OUR OWN SMALL NUMBERS. A Short is judged by the niche's lines alone (900
views at 48 hours = YouTube's first test, 1,500 = passed; lifetime.STEP_TESTED, STEP_PASSED), and never one from before form D. JUDGE_FROM, the results
digest the script writer reads, the paid research questions and the word on his dashboard. Each test was RED on the commit before. Fake mode only."""
import datetime as dt
import json
import re

import pytest
import time_machine

from whatifs import core, dash as DS, lifetime as LIFE, manage as MG
from whatifs.core import iso
from whatifs.org import learning as LRN

UTC = dt.timezone.utc
NOW = dt.datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
FROM = dt.datetime(2026, 12, 25, 6, 0, tzinfo=UTC)          # the first tick after his Resume, in these tests
OLD = dt.datetime(2026, 12, 14, 12, 0, tzinfo=UTC)          # a Short of the films he rejected

def st(): return core.store()

@pytest.fixture(autouse=True)
def _on():
    core.set_setting("ORG_SINCE", "2026-01-01T00:00:00Z")
    core.set_setting("RESULTS_DIGEST_CHARS", "800"); core.set_setting("RESULTS_DIGEST_N", "6"); core.set_setting("RESEARCH_RESULTS_N", "3")
    yield

def _short(sid, line, at, fmt="D", mark=None, day7=None):
    """A public Short; `mark` = its 48-hour public views (its Lifetime row), `day7` = its count a week old."""
    st().append("Specials", [{"ts": iso(at), "id": sid, "kind": "short", "format": fmt, "yt_id": "y" + sid, "title": f"T {sid}", "script": f"{line}\nmore", "status": "POSTED"}])
    marks = {k: v for k, v in (("2", mark and [2.0, mark]), ("7", day7 and [7.0, day7])) if v}
    if marks: st().append(LIFE.TAB, [{"yt_id": "y" + sid, "video_key": sid, "kind": "short", "published": iso(at), "marks": json.dumps(marks)}])

def _read(sid, views, engaged, watched=80.0, subs=1):
    st().append("Analytics", [{"episode_id": "y" + sid, "yt_id": "y" + sid, "pulled": iso(NOW), "views": views, "engaged_views": engaged, "avg_view_pct": watched, "subs": subs}])

def _day(n): return NOW - dt.timedelta(days=n)

# ------------------------------------------------------------------ a. the one rule
def test_a_short_is_judged_by_the_niches_lines_and_never_one_from_before(setting):
    setting("JUDGE_FROM", iso(FROM)); at = iso(FROM + dt.timedelta(days=1))
    assert [LIFE.judged(v, at) for v in (None, 0, 1, 899, 900, 1499, 1500, 90000)] == ["untested"] * 4 + ["tested"] * 2 + ["passed"] * 2
    assert LIFE.judged(90000, iso(FROM - dt.timedelta(seconds=1))) == "old" and LIFE.judged(1500, iso(FROM)) == "passed" and LIFE.judged(1500, "") == "old"

def test_a_long_video_has_no_researched_line_so_it_never_passes(setting):
    setting("JUDGE_FROM", iso(FROM)); at = iso(FROM); floor = core.S("BREAKOUT_MIN_VIEWS", int)
    assert [LIFE.judged(v, at, "long") for v in (None, floor - 1, floor, 50 * floor)] == ["untested", "untested", "tested", "tested"]

def test_while_the_cell_is_empty_every_video_of_ours_is_old():
    assert core.DEFAULTS["JUDGE_FROM"][0] == "" and LIFE.judged(90000, iso(NOW)) == LIFE.judged(90000, iso(NOW), "long") == "old"

# ------------------------------------------------------------------ b. JUDGE_FROM: written once, at the first tick that is not paused
def _tick(at):
    with time_machine.travel(at, tick=False): return MG.tick()

def test_the_first_unpaused_tick_writes_the_day_once_and_a_later_pause_does_not_move_it(setting, monkeypatch):
    monkeypatch.setattr(LIFE, "tick", lambda now=None: 0)
    setting("PAUSED", "TRUE"); assert _tick(FROM - dt.timedelta(days=1)) == {"action": "paused"} and core.S("JUDGE_FROM") == ""
    setting("PAUSED", "FALSE"); _tick(FROM); assert core.S("JUDGE_FROM") == iso(FROM)
    setting("PAUSED", "TRUE"); _tick(FROM + dt.timedelta(days=5)); setting("PAUSED", "FALSE"); _tick(FROM + dt.timedelta(days=9))
    assert core.S("JUDGE_FROM") == iso(FROM)

def test_a_timed_pause_that_ends_by_itself_writes_it_too(setting, monkeypatch):
    monkeypatch.setattr(LIFE, "tick", lambda now=None: 0)
    setting("PAUSED_UNTIL", iso(FROM)); _tick(FROM - dt.timedelta(hours=1)); assert core.S("JUDGE_FROM") == ""
    _tick(FROM + dt.timedelta(hours=1)); assert core.S("JUDGE_FROM") == iso(FROM + dt.timedelta(hours=1))

def test_a_late_merge_makes_no_form_d_short_old():
    _short("SHB", "An old one.", OLD, fmt="B", mark=36); _short("SHD1", "A new one.", FROM + dt.timedelta(hours=7)); _short("SHD2", "Another.", FROM + dt.timedelta(days=2))
    assert LIFE.judge_from(FROM + dt.timedelta(days=3)) == core.S("JUDGE_FROM") == iso(FROM + dt.timedelta(hours=7))      # the first public form-D Short's own time, never form B's
    assert LIFE.judge_from(FROM + dt.timedelta(days=9)) == "" and core.S("JUDGE_FROM") == iso(FROM + dt.timedelta(hours=7))

def test_the_day_it_is_written_the_digest_with_the_old_films_is_gone():
    """The first Short after his Resume can be written before the next daily job: the tick that writes JUDGE_FROM renews the digest itself."""
    st().append(LRN.DIGEST_TAB, [{"ts": iso(OLD), "text": "WHAT OUR LAST VIDEOS DID: Best Short kept 100%", "hash": "x", "measured": 2, "videos": 2, "json": "{}"}])
    _short("SHB", "An old one.", OLD, fmt="B"); _read("SHB", 1, 1); LIFE.judge_from(FROM)
    assert LRN.results_text() == "WHAT OUR LAST VIDEOS DID: no real number yet - none of our new videos is public yet."

# ------------------------------------------------------------------ c. the digest the script writer reads
def test_one_view_is_no_best_and_no_worst(setting):
    """The live row of 22 Dec: "Best Short ... kept 100%" was ONE view, the worst 5 of 14."""
    setting("JUDGE_FROM", iso(FROM)); _short("SH1", "One viewer stayed.", _day(9), mark=1); _read("SH1", 1, 1, 100.0); _short("SH2", "Fourteen came.", _day(8), mark=14); _read("SH2", 14, 5, 36.0)
    t = LRN.results_refresh(st(), NOW)
    assert "Best" not in t and "worst" not in t and "%" not in t, t
    assert '"One viewer stayed." - not tested by YouTube yet (1 view)' in t and '"Fourteen came." - not tested by YouTube yet (14 views)' in t, t
    d = LRN.results_data(st()); assert d["best"] == d["worst"] == {} and [v["m"] for v in d["videos"]] == [None, None]

def test_an_old_short_leaves_the_digest_wholly_whatever_its_views(setting):
    setting("JUDGE_FROM", iso(FROM)); _short("SHX", "The rejected cave.", OLD, fmt="A", mark=40000); _read("SHX", 40000, 39000)
    assert LRN.results_refresh(st(), NOW) == "WHAT OUR LAST VIDEOS DID: no real number yet - none of our new videos is public yet."
    _short("SH1", "A new one.", _day(5), mark=1000); _read("SH1", 1000, 700); t = LRN.results_refresh(st(), NOW)
    assert "cave" not in t and "A new one." in t and "39" not in t, t

def test_two_tested_shorts_still_get_a_best_and_a_worst_with_their_views(setting):
    setting("JUDGE_FROM", iso(FROM))
    _short("SH1", "You have eight minutes.", _day(9), mark=2100); _read("SH1", 2300, 1610); _short("SH2", "Day one on Mars.", _day(8), mark=950); _read("SH2", 1000, 400)
    _short("SH3", "Nobody was shown this.", _day(7), mark=30); _read("SH3", 30, 29)
    t = LRN.results_refresh(st(), NOW)
    assert 'Best Short: "You have eight minutes." kept 70% of 2,300 views (engaged views); worst: "Day one on Mars." 40% of 1,000 - 30 points apart.' in t, t
    assert "2,300 views: engaged 70%" in t and "1,000 views: engaged 40%" in t and "97%" not in t and "not tested by YouTube yet (30 views)" in t, t

def test_a_share_is_read_from_300_views_only(setting):
    """YouTube's own count runs behind the public one: 1,200 public views, 299 of them read."""
    setting("JUDGE_FROM", iso(FROM)); _short("SH1", "Read late.", _day(4), mark=1200); _read("SH1", 299, 290); t = LRN.results_refresh(st(), NOW)
    assert "%" not in t and '"Read late." - tested by YouTube (1,200 views); its shares are not read yet' in t, t
    _read("SH1", 300, 150); assert "300 views: engaged 50%" in LRN.results_refresh(st(), NOW)

def test_a_short_under_48_hours_is_no_example_and_a_late_start_is_tested_never_passed(setting):
    setting("JUDGE_FROM", iso(FROM)); _short("SH1", "A day old.", _day(1)); _read("SH1", 5000, 4500); _short("SH2", "It started late.", _day(9), mark=500, day7=15000); _read("SH2", 15000, 9000)
    got = LIFE.own([("SH1", iso(_day(1)), "short", 5000), ("SH2", iso(_day(9)), "short", 15000)], NOW)
    assert [(o["judged"], o["views"], o["newest"]) for o in got] == [("untested", None, 5000), ("tested", 15000, 15000)], got
    t = LRN.results_refresh(st(), NOW); assert '"A day old." - under 48 hours old, too early to say (5,000 views)' in t and "15,000 views: engaged 60%" in t and "Best" not in t, t

def test_the_script_writers_real_prompt_carries_no_verdict_from_a_handful_of_views(setting):
    from tests.test_roles_r import _spy_run
    setting("JUDGE_FROM", iso(FROM)); _short("SHX", "The rejected cave.", OLD, fmt="A"); _read("SHX", 1, 1, 100.0)
    _short("SH1", "Your house floats off the ground.", _day(9), mark=12); _read("SH1", 12, 11); _short("SH2", "The sea leaves the beach.", _day(6), mark=1810); _read("SH2", 1900, 1140, 71.0, 4)
    LRN.results_refresh(st(), NOW); p = _spy_run("D14", "write", "short_writer", "EPTINY")
    i = p.index("WHAT OUR LAST VIDEOS DID"); print("\n" + p[i:i + 700])
    assert "cave" not in p and "Best Short" not in p and "not tested by YouTube yet (12 views)" in p and "1,900 views: engaged 60%" in p

# ------------------------------------------------------------------ d. the paid research questions
def _refs(): from whatifs.org import rnd as RND; return [q[1].split("|")[0] for q in RND.results_questions(st(), NOW)]

def test_no_best_and_no_worst_is_no_question_on_them_and_the_formats_question_stays(setting):
    setting("JUDGE_FROM", iso(FROM)); _short("SHX", "The rejected cave.", OLD, fmt="A"); _read("SHX", 1, 1); LRN.results_refresh(st(), NOW)
    assert _refs() == ["formats"]                                       # only old films: what the small channels' winners do is still asked
    _short("SH1", "A new one.", _day(9), mark=6); _read("SH1", 6, 6); _short("SH2", "Another.", _day(8), mark=4); _read("SH2", 4, 1); LRN.results_refresh(st(), NOW)
    assert _refs() == ["formats"]

def test_two_tested_shorts_are_asked_about_and_a_digest_from_before_the_rule_is_not(setting):
    from whatifs.org import rnd as RND
    v = lambda k, e: {"key": k, "yt": "y" + k, "kind": "short", "fmt": "B", "line": "x", "m": {"views": 9, "engaged": e, "watched": 1, "subs_k": 0}}
    st().append(LRN.DIGEST_TAB, [{"ts": iso(OLD), "text": "t", "hash": "x", "measured": 2, "videos": 2, "json": json.dumps({"measured": 2, "videos": [v("A", 1.0), v("B", 0.36)], "best": {"short": "A"}, "worst": {"short": "B"}})}])
    assert _refs() == ["formats"]                                       # R&D's round runs BEFORE the day's digest is written: the old row asks nothing more
    setting("JUDGE_FROM", iso(FROM)); _short("SH1", "One.", _day(9), mark=2100); _read("SH1", 2300, 1610); _short("SH2", "Two.", _day(8), mark=950); _read("SH2", 1000, 400); _short("SH3", "Three.", _day(7), mark=3)
    LRN.results_refresh(st(), NOW); assert _refs() == ["worst", "best", "formats"]
    assert "the best of our last 2 tested videos" in RND.results_questions(st(), NOW)[1][2]

# ------------------------------------------------------------------ e. the word on his dashboard
def _words(now=NOW):
    with time_machine.travel(now, tick=False): return {r["id"]: r["verdict"] for r in DS._videos()["recent"]}

def test_six_views_beside_four_and_one_is_not_strong(setting):
    setting("JUDGE_FROM", iso(FROM))
    for i, v in enumerate((4, 1, 4, 6)): _short(f"SH{i}", "x", _day(12 - i), mark=v); st().update("Specials", "id", f"SH{i}", {"views_7d": v})
    assert _words() == {f"SH{i}": "Not tested yet" for i in range(4)}

def test_each_word_stands_on_youtubes_lines_and_an_old_film_gets_none(setting):
    setting("JUDGE_FROM", iso(FROM)); _short("SHOLD", "x", OLD, mark=40000); st().update("Specials", "id", "SHOLD", {"views_7d": 40000})
    assert _words() == {"SHOLD": ""}
    for sid, d, mark, day7 in (("SHA", 1, None, None), ("SHB", 9, 899, None), ("SHC", 8, 900, None), ("SHD", 7, 1500, None), ("SHE", 6, 1600, 20000)): _short(sid, "x", _day(d), mark=mark, day7=day7)
    assert _words() == {"SHA": "Waiting", "SHB": "Not tested yet", "SHC": "Tested", "SHD": "Passed the first test", "SHE": "Hit"}
    st().append(LIFE.TAB, [{"yt_id": "ySHA", "video_key": "SHA", "kind": "short", "published": iso(_day(1)), "marks": json.dumps({"1": [1.0, 700]})}])
    assert _words()["SHA"] == "Too early"

def test_a_long_video_gets_no_praise_from_our_own_median(setting):
    setting("JUDGE_FROM", iso(FROM)); floor = core.S("BREAKOUT_MIN_VIEWS", int)
    for i, v in enumerate((20, 20, 30, floor)):
        st().append("Episodes", [{"episode_id": f"EP{i}", "yt_id": f"v{i}", "slot_et": iso(_day(9 - i)), "status": "LIVE", "title": f"L{i}"}]); st().append("Analytics", [{"episode_id": f"EP{i}", "yt_id": f"v{i}", "views": v}])
    assert _words() == {"EP0": "Not tested yet", "EP1": "Not tested yet", "EP2": "Not tested yet", "EP3": "Tested"}

def test_the_page_and_its_sample_know_the_words():
    page = open("mission_control/mission_control.html", encoding="utf-8").read(); sample = open("mission_control/sample.js", encoding="utf-8").read()
    said = re.findall(r'verdict: "([^"]*)", thumb', sample)
    assert set(said) == {"Too early", "Hit", "Passed the first test", "Not tested yet", "Waiting"}, said
    assert page.count('"Passed the first test": "high", Hit: "high"') == 2 and "Strong" not in page and "your usual" not in page      # nor the line under the list that said "compares each with your usual"
