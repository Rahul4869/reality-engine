"""DUET JOB 56 (22 Dec 2026): the first five things a new Short meets. 1 form D's title is the plain what-if question (its first spoken sentence stays a
statement); 2 form D's first picture shows the impossible thing itself; 3 each Short is read at 48 hours in three steps (900 and 1,500 public views),
cold start's line at 900 and the pace reading's ceiling at 3.1 words a second; 4 no paid follow-up under 1,500 public views. Each test was RED on the
commit before its change and is GREEN after. Fake mode only (WI_FAKE=1): no key, no network, nothing bought."""
import datetime as dt
import hashlib
import json

from whatifs import core, formats as FMT, shortab as AB, coldstart as COLD, lifetime as LIFE, manage as MG, breakout as BK
from whatifs.org import shortseat as SEAT

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 22, 6, 0, tzinfo=UTC)
LABELS = tuple(f"Day {n}" for n in range(1, 12))      # 13 scenes: inside form D's 12 to 20


def _d(title="What if your house floated away?", first="Your house floats off the ground, and you lose it by night."):
    """A small form-D script: a condition, a count, an ending - enough for the checks that read the title and the first sentence."""
    return {"title": title, "subject": "your house",
            "beats": [{"role": "condition", "line": first, "picture": "your house lifting off its street", "stake": "home"}]
            + [{"role": "count", "line": f"Your house rises higher on step {i}.", "picture": "your house in the sky", "label": x} for i, x in enumerate(LABELS)]
            + [{"role": "ending", "line": "Your house is a speck in the clouds now.", "picture": "your house far above the clouds", "label": LABELS[-1]}]}


# ------------------------------------------------------------------ 1. form D's title is the plain what-if question
def test_1_form_d_brief_asks_for_the_plain_what_if_question_title():
    b = FMT.short_brief("D", "when"); j = b.split("JSON only:")[1]
    assert '"title": "<= 60 characters, the plain question"' in j and "no question mark" not in j, j[:200]
    assert "NEVER a question" not in b and "What if ...?" in b and "never gives its answer away" in b
    assert "the first SPOKEN sentence is a statement, never a question" in b      # the title asks; the first spoken sentence answers


def test_1_form_d_title_with_a_question_mark_raises_no_issue(setting):
    s = _d()
    issues = FMT.variety_issues(s, "D", []) + FMT.short_kept_issues(s, "D", []) + AB.story_issues(s, "D") + SEAT.script_issues(s, "D", [])
    assert not [i for i in issues if "?" in i or "question" in i.lower() or "title" in i.lower()], issues
    assert not AB.story_report(s, "D")["problems"], AB.story_report(s, "D")


def test_1_form_d_first_spoken_sentence_as_a_question_still_raises_one():
    s = _d(first="What if your house floated off the ground tonight?")
    got = [i for i in FMT.variety_issues(s, "D", []) if "FIRST SENTENCE IS A QUESTION" in i]
    assert len(got) == 1 and "statement" in got[0], FMT.variety_issues(s, "D", [])
    assert not [i for i in FMT.variety_issues(_d(), "D", []) if "FIRST SENTENCE IS A QUESTION" in i]


def test_1_formats_a_b_c_unchanged():
    got = {k: hashlib.sha256(FMT.SHORT_BRIEF[k].encode()).hexdigest()[:16] for k in "ABC"}
    assert got == SHORT_BRIEF_ABC, got
    for k in ("A", "C"):
        assert '"title": "<= 60 characters, the plain question"' in FMT.short_brief(k).split("JSON only:")[1]
        assert '"title": "<= 60 characters, the plain statement, no question mark"' in FMT.short_brief(k, title="statement").split("JSON only:")[1]
    assert "the series' stem and its day" in FMT.short_brief("B").split("JSON only:")[1]


SHORT_BRIEF_ABC = {"A": "cad96811c9aec9c3", "B": "e3f87be66e4cf62d", "C": "f5598159e46f0f99"}      # sha256 (first 16 hex) of the texts of A, B and C before this job


# ------------------------------------------------------------------ 2. frame one shows the impossible thing itself
FRAME_ONE = "its picture shows the impossible thing itself, big in the frame, already happening at second 0 - never the calm before it and never only the man's reaction"


def test_2_the_condition_picture_words_are_in_form_d_only():
    assert FRAME_ONE in FMT.short_brief("D", "when")
    for k in [f for f in FMT.SHORTS if f != "D"]:
        assert FRAME_ONE not in FMT.short_brief(k), k


# ------------------------------------------------------------------ 3. each Short read at 48 hours in three steps
def _shorts(*v48):
    st = core.store()
    st.append("Specials", [{"id": f"SH{i}", "kind": "short", "format": "D", "title": f"t{i}", "made": core.iso(NOW)} for i in range(len(v48))])
    st.append("Monitor48", [{"yt_id": f"y{i}", "video_key": f"SH{i}", "kind": "short", "published": f"2026-12-1{i}T10:00:00Z", "v24": "", "v48": v} for i, v in enumerate(v48)])


def test_3_three_shorts_under_900_at_48_hours_turn_cold_start_on(setting):
    setting("COLD_VIEWS_48H", core.DEFAULTS["COLD_VIEWS_48H"][0])
    assert core.DEFAULTS["COLD_VIEWS_48H"][0] == "900"
    _shorts(400, 500, 850); c = COLD.cold_start(); assert c["on"] and c["line"] == 900 and c["views"] == [400.0, 500.0, 850.0], c


def test_3_one_of_them_at_950_keeps_it_off(setting):
    setting("COLD_VIEWS_48H", core.DEFAULTS["COLD_VIEWS_48H"][0])
    _shorts(400, 950, 850); assert not COLD.cold_start()["on"]


def test_3_the_pace_reading_never_asks_more_than_3_1_words_a_second(setting, monkeypatch):
    assert COLD.PACE_WPS_MAX == 3.1
    setting("SHORT_WPS", "3.0"); monkeypatch.setattr(COLD, "mode", lambda: "pace")
    assert SEAT._wps() == 3.1


def test_3_day_2_views_give_steps_1_2_3():
    for v, step, words in ((850, 1, "did not get the full first test"), (1200, 2, "tested, not passed"), (1600, 3, "passed"), (899, 1, ""), (900, 2, ""), (1499, 2, ""), (1500, 3, "")):
        s = LIFE.step({"2": [2.01, v]}, [], 3, 2.5)
        assert (s["step"], s["views"], s["from"]) == (step, v, "mark"), (v, s)
        if words: assert words in s["words"] and f"{v:,} views" in s["words"], s


def test_3_no_step_before_the_mark_is_ripe_and_never_a_guess():
    assert LIFE.step({}, [[0, 300, 0, 0, 0, 0]], 1, 1.5)["step"] == ""                  # under 48 hours
    assert LIFE.step({"1": [1.0, 300]}, [], 2, 2.4)["step"] == ""                        # past 48 hours, mark not taken yet (YouTube may still give it)
    assert LIFE.step({"3": [3.1, 2000]}, [[0, 400, 0, 0, 0, 0]], 1, 3.1)["step"] == ""   # mark lost, but its first two days are not both read: nothing guessed


def test_3_a_lost_mark_is_taken_from_the_daily_views_and_says_so():
    s = LIFE.step({"3": [3.2, 3000]}, [[0, 700, 0, 0, 0, 0], [1, 400, 0, 0, 0, 0], [2, 900, 0, 0, 0, 0]], 3, 3.2)
    assert (s["step"], s["views"], s["from"]) == (2, 1100, "daily") and "daily views" in s["words"], s


def _post(sid, days_old):
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=days_old)), "id": sid, "kind": "short", "title": "T " + sid, "yt_id": "yt_" + sid, "status": "POSTED"}])


def test_3_the_step_stands_beside_the_verdict_on_the_row_and_in_life(monkeypatch):
    from whatifs import brain as BR
    monkeypatch.setattr(BK, "_views", lambda ids: {y: 1200 for y in ids})
    monkeypatch.setattr(BR, "_short_days", lambda y, t, now: [{"i": i, "views": x, "engaged": x // 2, "avp": 60.0, "shares": 0, "subs": 0} for i, x in enumerate([800, 400])])
    monkeypatch.setattr(LIFE, "_sources", lambda y, t, now: {})
    _post("S1", 0); LIFE.tick(NOW + dt.timedelta(days=2, hours=2))
    v = LIFE.life("S1"); assert v["step"] == 2 and v["step_from"] == "mark", v
    assert "48 hours: step 2 of 3, tested, not passed (1,200 views)" in v["verdict"], v["verdict"]


def test_3_a_long_video_has_the_same_step():      # 26 Dec 2026: the three lines hold for long films too
    assert LIFE.step({"2": [2.0, 5000]}, [], 3, 2.5, kind="long")["step"] == 3


def test_3_the_old_defaults_move_once_and_a_typed_figure_stays(setting):
    setting("COLD_VIEWS_48H", "100"); setting("WINNER_FLOOR_VIEWS", "1000")
    assert sorted(MG.job56_upgrade(core.store())) == ["COLD_VIEWS_48H", "WINNER_FLOOR_VIEWS"]
    assert core.S("COLD_VIEWS_48H") == "900" and core.S("WINNER_FLOOR_VIEWS") == "1500"
    setting("COLD_VIEWS_48H", "100"); assert MG.job56_upgrade(core.store()) == [] and core.S("COLD_VIEWS_48H") == "100"      # stamped: never twice


def test_3_a_cell_typed_250_stays_250(setting):
    setting("COLD_VIEWS_48H", "250"); setting("WINNER_FLOOR_VIEWS", "2000")
    assert MG.job56_upgrade(core.store()) == [] and core.S("COLD_VIEWS_48H") == "250" and core.S("WINNER_FLOOR_VIEWS") == "2000"


# ------------------------------------------------------------------ 4. no paid follow-up on a Short that failed its first test
def _winner(monkeypatch, setting, views):
    from tests.test_v12_ladder import _quiet, _short, _monitored, NOW as LNOW
    from whatifs import publish as PUB
    for k in ("WINNER_FLOOR_VIEWS", "WINNER_ENGAGED_MIN", "WINNER_APV_MIN", "WINNER_APV_MIN_C", "SHORTS_BREAKOUT_X", "BREAKOUT_MIN_HISTORY"): setting(k, core.DEFAULTS[k][0])
    _quiet(monkeypatch)
    for i in range(3): _short(f"SHO{i}", f"po{i}", 9, now=LNOW, v24=50, v48=50)                 # the usual at 24 hours: 50 public views
    _short("SHW", "pSHW", 0, now=LNOW - dt.timedelta(hours=25))
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, s: (0.8, 80.0))                         # its other bars met: engaged 80%, watched 80%
    monkeypatch.setattr(PUB, "yt_engaged", lambda vid, s: views, raising=False)
    _monitored(monkeypatch, {"yt_SHW": views})
    return LNOW


def _orders(): return [q["video_key"] for q in core.store().rows("Breakout_Queue")]


def test_4_1200_views_on_a_usual_of_50_orders_nothing(monkeypatch, setting):
    now = _winner(monkeypatch, setting, 1200)
    assert core.DEFAULTS["WINNER_FLOOR_VIEWS"][0] == "1500"
    assert BK.monitor(now) == [] and _orders() == []


def test_4_1600_with_its_other_bars_met_orders_one(monkeypatch, setting):
    now = _winner(monkeypatch, setting, 1600)
    assert [f["key"] for f in BK.monitor(now)] == ["SHW"] and _orders() == ["SHW"]
