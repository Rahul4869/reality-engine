"""JOB 53 (Duet, 22 Dec 2026) - JANUARY FIT. Item 1: the film judge's publish gate is priced at its real 13 looks (JOB 45, #38, moved the 3
design looks out of film_verdict to the stills). Item 2: January is 23 Shorts at least (his item 873); 27 only when December's own Shorts measured
the first-try rate at or above the money plan's line (pictures 0.67, clips 0.75) over at least 4 measured Shorts each - decided ONCE by the
pipeline at its first tick on or after 1 Jan 00:00 IST (item 630), one row on Feature_Ledger, one plain line to him. Fake mode only."""
import datetime as dt, json
import pytest
from whatifs import core, push as PU


def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)


JAN = T("2027-01-01 12:00")                 # the planned month's date the fit harness uses (tests/test_s1z_fit.py)
FIRST_TICK = T("2026-12-31 18:30")          # 1 Jan 00:00 IST
BEFORE = T("2026-12-31 18:00")              # 31 Dec 23:30 IST: still December in India


@pytest.fixture
def push(setting, monkeypatch):
    """The push runs to 31 Jan with its cells as they ship (PUSH_WEEK_SHORTS {"2027-01": 6}: 27 by the rate's sum); the tick's clock is planted."""
    setting("PUSH_ON", "TRUE"); setting("PUSH_UNTIL", "2027-01-31")
    clock = {"now": FIRST_TICK}
    monkeypatch.setattr(PU, "now_utc", lambda: clock["now"])
    return clock


def _shorts(stills, clips, n_more=0, step="clips"):
    """December's Shorts on Specials, each with its own steps (shorts2.step): stills / clips are strings of codes '1', 'm', 'h' (one a Short)."""
    rows = []
    for i in range(max(len(stills), len(clips)) + n_more):
        st = {}
        if i < len(stills): st["stills"] = stills[i]
        if i < len(clips): st[step] = clips[i]
        rows.append({"id": f"SH2026121{i:03d}", "kind": "short", "ts": f"2026-12-{10 + i % 18:02d}T10:00:00Z", "steps": json.dumps(st)})
    core.store().append("Specials", rows)


def _rows(): return [r for r in core.store().rows("Feature_Ledger") if r.get("stage") == PU.JAN_STAGE and r.get("feature") == PU.JAN_FEATURE]


def _told(): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "push|jan_count"]


# ------------------------------------------------------------------ item 1: the publish gate at its real 13 looks
def test_the_publish_gate_is_priced_at_13_looks_and_names_no_design_look(setting):
    """RED on ad9bcee1: the line counted LIVE_DESIGN too (16). JOB 45 (#38) took the design looks out of film_verdict (M4 moved to the stills)."""
    from whatifs import costguard as CG, filmjudge as FJ
    L = {l["key"]: l for l in CG.lines("short", fmt="D", seconds=60.0)}["film_judge"]
    assert L["n"] == FJ.LIVE_LOOKS + FJ.LIVE_THIRD + FJ.LIVE_PAIRS == 13 and L["calls"] == {"video:gem_pro": 13}, L
    assert "design" not in L["what"].lower(), L["what"]


# ------------------------------------------------------------------ item 2: January 23 unless December earned 27
def test_with_nothing_measured_january_counts_23_never_27(push):
    """RED on ad9bcee1: ceil(6 x 31 / 7) = 27 with no measure at all."""
    assert PU.terms(JAN, 3, 12)[1] == 23
    r = _rows(); assert len(r) == 1 and json.loads(r[0]["evidence"])["count"] == 23, r


def test_good_rates_over_enough_shorts_earn_27_with_its_evidence_and_one_line(push):
    _shorts("1111111mmm", "11111111mh")                                    # pictures 7 of 10 = 0.70, clips 8 of 10 = 0.80
    assert PU.terms(JAN, 3, 12)[1] == 27
    (row,) = _rows(); ev = json.loads(row["evidence"])
    assert ev["count"] == 27 and ev["pictures"]["rate"] == 0.7 and ev["clips"]["rate"] == 0.8 and ev["pictures"]["measured"] == ev["clips"]["measured"] == 10, ev
    assert (ev["pictures"]["step"], ev["clips"]["step"], ev["pictures"]["line"], ev["clips"]["line"]) == ("stills", "clips", 0.67, 0.75), ev
    (t,) = _told(); assert t["text"].startswith("January: 27 Shorts, not 23, because ") and "70%" in t["text"] and "80%" in t["text"] and "\n" not in t["text"], t


def test_while_no_step_clips_is_written_january_stays_at_23(push):
    """P1 (22 Dec 2026): the finished file's gate looks at no clip, so its rate never stands for the clips' - until a look at each bought clip writes
    the step 'clips', ten perfect files earn nothing: too few measured, 23. RED while JAN_LINE read the step 'file'."""
    _shorts("1111111111", "1111111111", step="file")
    assert PU.terms(JAN, 3, 12)[1] == 23
    (row,) = _rows(); ev = json.loads(row["evidence"]); assert (ev["clips"]["step"], ev["clips"]["measured"], ev["count"]) == ("clips", 0, 23), ev
    assert "too few" in _told()[0]["text"] and "clips 0" in _told()[0]["text"], _told()


def test_exactly_four_measured_shorts_at_the_line_are_enough(push):
    _shorts("111m", "1111")                                                # 0.75 and 1.00 over 4: both at or above the line
    assert PU.terms(JAN, 3, 12)[1] == 27


def test_clips_under_their_line_keep_january_at_23(push):
    _shorts("1111111mmm", "1111111mmh")                                    # pictures 0.70 (above 0.67), clips 0.70 (under 0.75)
    assert PU.terms(JAN, 3, 12)[1] == 23
    (t,) = _told(); assert t["text"].startswith("January: 23 Shorts, not 27, because December's first-try rate stayed under the plan's line (clips 70% of 75%)"), t


def test_pictures_under_their_line_keep_january_at_23(push):
    _shorts("111111mmmm", "1111111111")                                    # pictures 0.60
    assert PU.terms(JAN, 3, 12)[1] == 23


def test_three_measured_shorts_are_too_few_whatever_their_rate(push):
    _shorts("111", "111", n_more=2)                                        # 3 measured (all first try), 2 more with no step on record
    assert PU.terms(JAN, 3, 12)[1] == 23
    ev = json.loads(_rows()[0]["evidence"]); assert ev["pictures"]["measured"] == 3 and ev["count"] == 23, ev
    assert "too few" in _told()[0]["text"]


def test_his_own_january_cell_wins_and_nothing_is_decided(push, setting):
    _shorts("1111111mmm", "11111111mh"); setting("PUSH_MONTH_SHORTS", '{"2026-12": 18, "2027-01": 25}')
    assert PU.terms(JAN, 3, 12)[1] == 25 and not _rows() and not _told()


def test_a_weekly_rate_he_typed_still_sets_january_and_nothing_is_decided(push, setting):
    """tests/test_m_p4_january.py: a rate he typed wins over the desk's dated rate - and so over the desk's 23 or 27."""
    _shorts("1111111mmm", "11111111mh"); setting("PUSH_SHORTS_PER_WEEK", "7")
    assert PU.terms(JAN, 3, 12)[1] == 31 and not _rows() and not _told()


def test_the_decision_is_made_once_and_never_again_at_a_later_tick(push):
    _shorts("1m", "11")                                                    # 2 measured at the first tick: 23
    assert PU.terms(JAN, 3, 12)[1] == 23 and len(_rows()) == 1
    _shorts("1111111111", "1111111111"); push["now"] = T("2027-01-02 06:00")      # December's late rows arrive; a later tick
    assert PU.terms(JAN, 3, 12)[1] == 23 and PU.jan_decide() is None and len(_rows()) == 1 and len(_told()) == 1


def test_before_the_first_tick_january_counts_23_and_nothing_is_decided(push):
    """A plan for January worked out in December (the harness's JAN date while the tick's clock is still December) never decides and never counts 27."""
    _shorts("1111111mmm", "11111111mh"); push["now"] = BEFORE
    assert PU.terms(JAN, 3, 12)[1] == 23 and not _rows() and not _told()


def test_never_below_the_plans_own_count(push):
    _shorts("1111111mmm", "11111111mh")
    assert PU.terms(JAN, 3, 30)[1] == 30


def test_a_store_that_cannot_be_read_leaves_23(push, monkeypatch):
    def boom(*a, **k): raise RuntimeError("no store")
    monkeypatch.setattr(PU, "jan_decide", boom)
    assert PU.terms(JAN, 3, 12)[1] == 23


def test_no_money_cell_moves(push):
    D = core.DEFAULTS
    assert (D["PUSH_WEEK_SHORTS"][0], D["PUSH_MONTH_SHORTS"][0], D["SHORTS_PER_MONTH"][0]) == ('{"2027-01": 3}', '{"2026-12": 18, "2027-01": 12}', "12")      # MOVED BY item 1115 (they were 6 a week and no January count)
    assert (D["BUDGET_FLOOR_INR"][0], D["BUDGET_CEILING_INR"][0], D["MONTH_RESERVE_INR"][0]) == ("6370", "6370", "300")
