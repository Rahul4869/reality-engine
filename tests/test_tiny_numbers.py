"""TINY NUMBERS (22 Dec 2026, his item 1073): our own few views are no yardstick - every rule that reads the Ladder asks lifetime.judged first; the Ladder is read every day; and the
cold start never says it changed what it did not (paper 6, H1). Red first on the state before."""
import ast
import datetime as dt
import glob
import json
import os

import pytest
import time_machine

from whatifs import core, coldstart as COLD, dash as DS, ladder as LAD, lifetime as LIFE, seedbook as SEED
from whatifs.org import learning as LRN, rnd as RND, strategy as STR

NOW = dt.datetime(2027, 1, 2, 6, 0, tzinfo=dt.timezone.utc)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
z = core.iso


@pytest.fixture(autouse=True)
def _resumed(setting):
    """His Resume was before every film of these tests, unless a test says when it was (until it every film of ours is an old one)."""
    setting("JUDGE_FROM", "2026-11-01T00:00:00Z")


def short(sid, days, v48=None, views=None, engaged=None, watched=70.0, fmt="D", first=None, line="A line."):
    """One public Short of ours, `days` old: its row on Specials, on the Ladder and what both clocks read of it."""
    st = core.store(); up = z(NOW - dt.timedelta(days=days)); y = "y" + sid
    st.append("Specials", [{"ts": up, "id": sid, "kind": "short", "format": fmt, "yt_id": y, "status": "POSTED", "made": up, "script": line, "title": f"What if {sid}?", "premise": sid}])
    st.append("Ladder", [{"id": sid, "topic": sid, "premise": sid, "title": f"What if {sid}?", "yt_id": y, "format": fmt, "posted": up, "state": "POSTED"}])
    if v48 is not None: st.append("Monitor48", [{"yt_id": y, "video_key": sid, "kind": "short", "published": up, "v24": "", "v48": v48}])
    if views is not None:
        st.append("Analytics", [{"episode_id": sid, "yt_id": y, "pulled": z(NOW), "views": views, "engaged_views": engaged, "avg_view_pct": watched, "subs": 0, "shares": 0, "days": 6,
                                 "first_json": json.dumps(first or {"days": 3, "views": views, "engaged": engaged})}])


# ------------------------------------------------------------------ the one mend
def test_the_line_is_the_outside_one_and_never_our_own_average(setting):
    up = z(NOW)
    assert [LIFE.judged(v, up) for v in (0, 1, 899, 900, 1499, 1500, 20000)] == ["untested", "untested", "untested", "tested", "tested", "passed", "passed"]
    assert LIFE.judged("", up) == LIFE.judged(None, None) == "untested"                                    # nothing read is no number
    assert LIFE.judged(1000, up, tested=600, passed=1000) == "passed"                                      # the niche's own lines, once they are read (YEARS)
    assert [LIFE.judged(v, up, kind="long") for v in (299, 300, 1999, 2000)] == ["untested", "tested", "tested", "passed"]      # no researched line for a long video: a share is read from 300, 2,000 is the floor
    assert [LIFE.share_ok(v) for v in (None, 0, 299, 300)] == [False, False, False, True]


def test_a_film_public_before_the_first_resume_is_old_whatever_it_counts(setting):
    setting("JUDGE_FROM", "2026-12-26T05:30:00Z")
    assert LIFE.judged(5000, "2026-12-26T05:29:00Z") == LIFE.judged(3, "2026-11-20T00:00:00Z", kind="long") == "old"
    assert LIFE.judged(5000, "2026-12-26T05:30:00Z") == "passed" and LIFE.judged(5000, "") == "passed"      # no date: judged by its views
    setting("JUDGED_ON", "FALSE"); assert LIFE.judged(3, "2026-11-20T00:00:00Z") == "passed" and LIFE.share_ok(1)      # the switch: every number counts, as before


def test_judge_from_is_written_once_at_the_first_resume_and_a_later_pause_never_moves_it(setting):
    from whatifs import manage as MG
    setting("JUDGE_FROM", ""); setting("PAUSED", "TRUE"); LIFE.keep_from(NOW); assert core.S("JUDGE_FROM") == ""                        # in a pause nothing begins
    from whatifs import caretaker as CT; CT._policy_answer({}, "RESUME"); first = core.S("RESUMED_AT"); assert first
    LIFE.keep_from(NOW); assert core.S("JUDGE_FROM") == first
    setting("PAUSED", "TRUE"); setting("RESUMED_AT", "2027-02-01T00:00:00Z"); setting("PAUSED", "FALSE"); LIFE.keep_from(NOW); assert core.S("JUDGE_FROM") == first
    setting("JUDGE_FROM", ""); setting("RESUMED_AT", ""); LIFE.keep_from(NOW); assert core.S("JUDGE_FROM") == z(NOW)      # started by hand in the Sheet: from now
    setting("JUDGE_FROM", ""); MG.tick(); assert core.S("JUDGE_FROM")                                      # the tick writes it


# ------------------------------------------------------------------ G3_NEXT 1 (five parts of 90554b71, desk/g2small-22dec, written into this version)
def test_until_his_resume_every_film_of_ours_is_old(setting):
    setting("JUDGE_FROM", ""); assert core.DEFAULTS["JUDGE_FROM"][0] == ""
    assert LIFE.judged(90000, z(NOW)) == LIFE.judged(90000, "") == LIFE.judged(5000, z(NOW), kind="long") == "old"
    short("CAVE", 5, v48=5000, views=5000, engaged=4900); setting("LADDER_ON", "TRUE"); setting("SHORTS_TRACK_ON", "TRUE")
    LAD.read(NOW); assert LAD.runner_ups() == [] and STR.short_items() == []


def test_the_tick_that_writes_the_day_makes_the_writers_digest_anew(setting):
    """The first Short after his Resume can be written before the next daily job: it was written from the numbers of the films he rejected."""
    from whatifs import manage as MG
    setting("RESULTS_DIGEST_CHARS", "900"); setting("JUDGE_FROM", "")
    core.store().append(LRN.DIGEST_TAB, [{"ts": z(NOW - dt.timedelta(days=9)), "text": "WHAT OUR LAST VIDEOS DID: Best Short kept 100%", "hash": "x", "measured": 2, "videos": 2, "json": "{}"}])
    short("CAVE", 40, views=1, engaged=1, line="The cave closes."); setting("PAUSED", "TRUE")
    with time_machine.travel(NOW, tick=False): MG.tick()
    assert "100%" in LRN.results_text()                                                                       # in a pause nothing begins
    setting("PAUSED", "FALSE")
    with time_machine.travel(NOW, tick=False): MG.tick()
    t = LRN.results_text(); assert core.S("JUDGE_FROM") and t == "WHAT OUR LAST VIDEOS DID: no real number yet - none of our new videos is public yet.", t


def test_a_digest_that_cannot_be_made_never_costs_the_day_itself(setting, monkeypatch):
    setting("JUDGE_FROM", ""); monkeypatch.setattr(LRN, "results_refresh", lambda *a, **k: 1 / 0)
    LIFE.keep_from(NOW); assert core.S("JUDGE_FROM") == z(NOW)


def _refs(): return [q[1].split("|")[0] for q in RND.results_questions(now=NOW)]


def test_the_paid_questions_follow_the_rule_and_an_older_digest_asks_nothing(setting):
    setting("RESULTS_DIGEST_CHARS", "900"); setting("RESEARCH_RESULTS_N", "4")
    v = lambda k, e: {"key": k, "yt": "y" + k, "kind": "short", "fmt": "B", "line": "x", "m": {"views": 9, "engaged": e, "watched": 1, "subs_k": 0}}
    core.store().append(LRN.DIGEST_TAB, [{"ts": z(NOW - dt.timedelta(days=9)), "text": "t", "hash": "x", "measured": 2, "videos": 2,
                                           "json": json.dumps({"measured": 2, "videos": [v("A", 1.0), v("B", 0.36)], "best": {"short": "A"}, "worst": {"short": "B"}})}])
    assert _refs() == ["formats"]                                                                             # R&D's round runs before the day's digest is written: the row of before the rule orders nothing
    setting("JUDGE_FROM", "2026-12-26T05:30:00Z"); short("CAVE", 40, views=1, engaged=1); LRN.results_refresh(now=NOW); assert _refs() == ["formats"]      # only old films: what the winners of small channels do is still asked
    short("GOOD", 5, views=4000, engaged=2800); short("WEAK", 4, views=950, engaged=380); short("THIN", 4, views=12, engaged=11); LRN.results_refresh(now=NOW)
    assert _refs() == ["worst", "best", "formats"] and "the best of our last 2 tested videos" in RND.results_questions(now=NOW)[1][2]
    setting("JUDGED_ON", "FALSE"); assert _refs() == ["worst", "best", "formats"]


def test_a_short_under_48_hours_is_too_early_to_say_and_never_not_tested(setting):
    setting("RESULTS_DIGEST_CHARS", "900"); setting("RESEARCH_RESULTS_N", "4")
    short("DAY1", 1, views=300, engaged=200, line="A day old."); short("FAST", 1, views=5000, engaged=4900, line="A fast one."); short("SEEN", 5, views=1000, engaged=400, line="A tested one.")
    text, d = LRN.results(now=NOW)
    assert '"A day old." - under 48 hours old, too early to say (300 views)' in text and '"A fast one." - under 48 hours old, too early to say (5,000 views)' in text and "not tested" not in text and "Best" not in text, text
    assert d["best"] == {} and "engaged 40%" in text
    core.store().update("Ladder", "id", "SEEN", {"posted": z(NOW - dt.timedelta(hours=30))})                 # made five days ago, public for 30 hours: its public time counts
    assert '"A tested one." - under 48 hours old, too early to say (1,000 views)' in LRN.results(now=NOW)[0]


def test_the_dashboard_uses_the_same_words(setting):
    def words():
        with time_machine.travel(NOW, tick=False): return {r["id"]: r["verdict"] for r in DS._videos()["recent"]}
    mark = lambda sid, days, marks: core.store().append(LIFE.TAB, [{"yt_id": "y" + sid, "video_key": sid, "kind": "short", "published": z(NOW - dt.timedelta(days=days)), "marks": json.dumps(marks)}])
    short("NEW", 1); assert words() == {"NEW": "Waiting"}
    mark("NEW", 1, {"1": [1.0, 700]}); assert words() == {"NEW": "Too early"}
    short("LOW", 3); mark("LOW", 3, {"1": [1.0, 5], "2": [2.0, 12]}); short("OK", 4); mark("OK", 4, {"2": [2.0, 950]}); short("HIT", 1); mark("HIT", 1, {"1": [1.0, 26000]})
    assert words() == {"NEW": "Too early", "LOW": "Not tested yet", "OK": "Tested", "HIT": "Hit"}            # read from its 48-hour mark, not only a week later
    setting("JUDGE_FROM", ""); assert set(words().values()) == {""}


# ------------------------------------------------------------------ rows 1 and 2: the digest the writers read, and the research it orders
def digest(setting):
    setting("RESULTS_DIGEST_CHARS", "900"); return LRN.results(now=NOW)


def test_one_view_is_no_best_and_five_of_fourteen_no_worst(setting):
    short("CAVE", 40, views=1, engaged=1, line="The cave closes."); short("FALL", 30, views=14, engaged=5, line="You fall.")
    text, d = digest(setting)
    assert "Best Short" not in text and "points apart" not in text and "100%" not in text and "36%" not in text, text
    assert "not tested by YouTube yet (1 view)" in text and "not tested by YouTube yet (14 views)" in text and d["best"] == d["worst"] == {}, text
    setting("RESEARCH_RESULTS_N", "4"); LRN.results_refresh(now=NOW)
    assert not [q for q in RND.results_questions(now=NOW) if q[1].startswith(("worst|", "best|"))]           # row 2: no paid question about them


def test_the_rejected_films_leave_the_digest_and_two_tested_ones_are_compared(setting):
    setting("JUDGE_FROM", "2026-12-26T05:30:00Z")
    short("CAVE", 40, views=1, engaged=1, line="The cave closes."); short("GOOD", 5, views=4000, engaged=2800, line="Your bath boils."); short("WEAK", 4, views=950, engaged=380, line="The Moon turns.")
    text, d = digest(setting)
    assert "The cave closes" not in text and 'Best Short: "Your bath boils." kept 70%' in text and '"The Moon turns." 40% - 30 points apart' in text, text
    setting("RESEARCH_RESULTS_N", "4"); LRN.results_refresh(now=NOW); assert [q[1] for q in RND.results_questions(now=NOW)][:2] == ["worst|WEAK", "best|GOOD"]


# ------------------------------------------------------------------ row 7: the word on his dashboard
def test_six_views_beside_four_and_one_is_not_strong(setting):
    up = z(core.now_utc() - dt.timedelta(days=3)); w = lambda v, peers=(4, 1, 2, 3): DS._verdict(v, list(peers), "short", up)
    assert [w(v) for v in (None, 6, 899, 900, 1500, 20000)] == ["Waiting", "Not tested yet", "Not tested yet", "Tested", "Passed the first test", "Hit"]
    assert w(60, (20, 20, 20)) == "Not tested yet"
    setting("JUDGE_FROM", "2027-02-01T00:00:00Z"); assert w(5000) == ""                                      # an old film has no word
    assert DS._verdict(100, [20, 20, 20], "long", up) == "" and DS._verdict(6000, [2000, 2000, 2000], "long", "2027-03-01T00:00:00Z") == "Strong"      # a long video: our own usual, from 2,000 views on


def test_the_page_colours_the_new_words():
    page = open(os.path.join(ROOT, "mission_control", "mission_control.html"), encoding="utf-8").read()
    assert page.count('"Passed the first test": "high"') == 2 and "The word compares each with your usual" not in page and "too early in its first 48 hours" in page
    assert '"Passed the first test": "high"' in page and 'Hit: "high"' in page


# ------------------------------------------------------------------ the Ladder: read every day, and no rule on it takes an untested Short
def test_the_learning_job_writes_the_shorts_numbers_onto_the_ladder_every_day(setting):
    """YEARS K2 (5ccc605f): only the long videos' gate wrote them; with that door shut every rule about Shorts read nothing."""
    import inspect
    from whatifs import manage as MG
    short("SH1", 6, views=1200, engaged=900, first={"days": 3, "views": 700, "engaged": 500}); assert STR.short_items() == []
    MG.learn(); assert core.store().rows("Ladder")[0]["state"] == "READ" and [(a, v) for a, _t, v in STR.short_items()] == [("D", 500.0)]
    src = inspect.getsource(MG.learn); assert src.index("BRN.daily()") < src.index("LAD.read()") < src.index("SB.keep()")


def test_the_old_cave_short_is_not_the_next_long_video_and_one_is_still_made(setting):
    """His two live rows, 2 January: the rejected cave Short won on 5 engaged viewers, and the room was told PROVEN WITH REAL VIEWERS."""
    setting("LADDER_ON", "TRUE"); setting("SHORTS_TRACK_ON", "TRUE"); setting("JUDGE_FROM", "2026-12-26T05:30:00Z")
    short("CAVE", 20, v48=14, views=14, engaged=5)
    ok, why, row = LAD.gate(NOW); assert not ok and row is None and not LAD.waiting_override(), (ok, why, row)          # the films of before his Resume open nothing either: as with no Short at all, it waits for the new ones
    short("NEW", 5, v48=300, views=310, engaged=120)
    ok, why, row = LAD.gate(NOW)
    assert ok and row["state"] == "OVERRIDE" and row["by"] == "untested" and LAD.pitch() is None and LAD.claim() == row["id"], (ok, why, row)      # as his own "Make it anyway": the bench's topic, the hook lab run
    assert {r["id"]: r["state"] for r in LAD.rows() if r["id"] in ("CAVE", "NEW")} == {"CAVE": "READ", "NEW": "READ"} and LAD.runner_ups() == []


def test_a_tested_short_is_promoted_and_no_reading_at_all_still_waits(setting):
    setting("LADDER_ON", "TRUE"); setting("SHORTS_TRACK_ON", "TRUE")
    short("FRESH", 1); ok, why, _r = LAD.gate(NOW); assert not ok and "no numbers yet" in why
    short("THIN", 6, v48=400, views=420, engaged=400, watched=99.0); short("SEEN", 6, v48=950, views=980, engaged=300)
    ok, _why, row = LAD.gate(NOW); assert ok and row["id"] == "SEEN", row
    late = dict(core.store().rows("Ladder")[1], v48=400, views=2500); assert LAD.known(late) == 2500          # the most views it is known to have: one YouTube tested late counts


def test_no_reader_of_the_ladder_leans_on_untested_shorts(setting):
    setting("JUDGE_FROM", "2026-12-26T05:30:00Z"); setting("BREAKOUT_MIN_HISTORY", "3")
    for i in range(3): short(f"T{i}", 5, v48=12, views=12, engaged=10)
    LAD.read(NOW); st = core.store()
    st.append("Premise_Bench", [{"premise": f"T{i}", "family": "moon"} for i in range(3)] + [{"premise": "BIG", "family": "sun"}])
    for r in st.rows("Ladder"): st.update("Ladder", "id", r["id"], {"hook_line": "You die.", "episode_id": "E1"})
    assert STR.short_items() == [] and STR.short_arm_items() == [] and LRN.family_growth() == {} and SEED.own_results() is False
    assert LRN._read_stake({}, st, NOW)["n"] == 0 and LRN._read_pairs({}, st, NOW)["n"] == 0
    short("BIG", 5, v48=1200, views=1300, engaged=800); LAD.read(NOW)
    assert [v for _a, _t, v in STR.short_items()] == [800.0] and list(LRN.family_growth()) == ["sun"]


# Every function that reads tab Ladder asks lifetime.judged (itself, or through ladder.judged / ladder.candidates) - or stands here with its reason.
NO_YARDSTICK = {
    "ladder.rows": "hands the rows out", "ladder.row": "hands one row out", "ladder.order_row": "finds a follow-up's row by its key", "ladder.posted_at": "dates only", "ladder.enter": "adds a row",
    "ladder.read": "writes the numbers down", "ladder.waiting": "a state, not a number", "ladder.waiting_override": "a state", "ladder._promote": "ranks ladder.candidates",
    "ladder.why_not": "says which are unread", "ladder.gate": "asks ladder.promote, then whether any row has numbers at all", "ladder.used_by": "a state", "ladder.release": "gives a topic back",
    "ladder.runner_ups": "ranks ladder.candidates", "ladder.first_comment": "which Short is the newest", "ladder.own_comment": "which Short is the newest",
    "ladder.even_odd": "prints two medians side by side, no verdict", "breakout.hits": "20,000 public views", "breakout.monitor": "short_winner: 3 times the usual AND 1,500 public views",
    "shorts2._earned": "short_winner", "shorts2._viewer_week": "counts Shorts made", "shortslab.pairs": "links", "maker.late": "a state", "org.verdicts._long_row": "one topic",
    "org.verdicts.sync": "which films to ask him about", "org.learning._read_source": "which long videos came from a Short",
}


def test_a_new_reader_of_the_ladder_asks_the_line_or_says_why_not():
    bad, seen = [], set()
    for f in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True):
        mod = os.path.relpath(f, os.path.join(ROOT, "whatifs"))[:-3].replace(os.sep, "."); src = open(f, encoding="utf-8").read()
        if mod == "fakes": continue
        for n in ast.walk(ast.parse(src)):
            if not isinstance(n, ast.FunctionDef): continue
            body = ast.get_source_segment(src, n)
            reads = ('rows("Ladder")' in body or "rows(LAD.TAB)" in body or "LAD.rows()" in body or (mod == "ladder" and ("rows()" in body or "rows(TAB)" in body)))
            if reads: seen.add(f"{mod}.{n.name}")
            if reads and "judged(" not in body and f"{mod}.{n.name}" not in NO_YARDSTICK: bad.append(f"{mod}.{n.name}")
    assert len(seen) > 20 and not set(NO_YARDSTICK) - seen, f"no such reader any more: {sorted(set(NO_YARDSTICK) - seen)}"
    assert not bad, f"these read tab Ladder and never ask lifetime.judged - ask it, or say here why the number is no yardstick: {sorted(set(bad))}"


# ------------------------------------------------------------------ paper 6, H1 and row 8: the cold start says and does only what is true for the form in use
def _cold(setting, monkeypatch, views=300, stay=0.44, watched=80.0, shares=("D",)):
    from whatifs import formats as FMT, publish as PUB
    setting("COLD_VIEWS_48H", "900"); setting("WINNER_ENGAGED_MIN", "0.60"); setting("WINNER_APV_MIN", "70")
    for i in range(3): short(f"C{i}", 4 + i, v48=views)
    monkeypatch.setattr(FMT, "short_shares", lambda: {f: 100 // len(shares) for f in shares}); monkeypatch.setattr(PUB, "yt_retention", lambda v, s: (stay, watched))
    monkeypatch.setattr(COLD, "cold_hits", lambda now=None: [{"video_id": "h1"}])
    from whatifs import notify as NT
    COLD.cold_tell(NOW); return next(r["text"] for r in core.store().rows("Owner_Actions") if r.get("kind") == "cold_start"), NT


def test_with_the_running_form_the_opening_reading_changes_the_topic_and_says_so(setting, monkeypatch):
    from whatifs import premise as PRM, shorts2 as SH
    text, NT = _cold(setting, monkeypatch)
    assert core.S("COLD_WHY") == "opening" and COLD.mode() == "topic" and SH._cold() == "topic"
    assert "swipe away" in text and "new kind of opening" not in text and "1.5 seconds" not in text and "small what-if channels" in text, text
    assert len(NT.sentences(text)) == 3 and all(len(s) <= 160 for s in NT.sentences(text)), [len(s) for s in NT.sentences(text)]
    bench = [{"bench_id": "B1", "premise": "What if the Moon fell", "demand_json": ""}, {"bench_id": "B2", "premise": "What if your bath boiled", "demand_json": '{"video_id": "h1", "multiple": 6}'}]
    monkeypatch.setattr(PRM, "bench_rows", lambda mark_stale=False: [dict(b) for b in bench]); monkeypatch.setattr(SH, "_slate_topic", lambda fmt: None)
    assert SH.pick_topic(fmt="D")["bench_id"] == "B2" and PRM._cold_fresh() == {"h1"}                         # the next topic answers a small channel's hit, and the bench is refilled for them


def test_with_the_running_form_the_pace_reading_changes_the_topic_and_says_so(setting, monkeypatch):
    text, _NT = _cold(setting, monkeypatch, stay=0.8, watched=20.0)
    assert core.S("COLD_WHY") == "pace" and COLD.mode() == "topic" and "1.5 seconds" not in text and "tighter words" not in text and "small what-if channels" in text, text


def test_a_form_that_can_change_still_does(setting, monkeypatch):
    setting("SHORT_OPENINGS_2_ON", "TRUE"); text, _NT = _cold(setting, monkeypatch, shares=("A",))
    assert COLD.mode() == "opening" and "a new kind of opening" in text, text


def test_no_reason_is_claimed_from_a_handful_of_views(setting, monkeypatch):
    text, _NT = _cold(setting, monkeypatch, views=12)
    assert core.S("COLD_WHY") == "topic" and "swipe away" not in text and "not readable yet" in text, text


def test_the_old_shorts_start_no_cold_start(setting):
    setting("COLD_VIEWS_48H", "900"); setting("JUDGE_FROM", "2026-12-26T05:30:00Z")
    for i in range(3): short(f"O{i}", 20 + i, v48=4)
    assert not COLD.cold_start()["on"]
