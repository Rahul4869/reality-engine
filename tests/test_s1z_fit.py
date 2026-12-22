"""JOB 34 Z2 (the desk, 19 Dec 2026) - A DOLLAR AT RS 117 AND HIS RS 20,000 TAP. E4 counts a dollar at the rupees his card really pays (117; it was
99). At that figure the old cells no longer carry the month's plan, and no limit or cell is raised by code. BEFORE his tap the month is planned
inside the old cells: every Short and long video stays planned, what he hears stays on, the moving seconds go to the floor, and his one line says
the rupees that stay uncovered and that his Rs 20,000 waits for one tap. AFTER it the fit is checked against the tap's own figures, month by
month - the figures DUET/FIT_JOB_34.md measured. Fake mode only: FAL_KEY is made up, nothing is bought."""
import datetime as dt, json, os
import pytest
from whatifs import core, governor as G, clips as CL, notify as NT, allin as AI
from tests.test_tools_partb_money import _shipped, _clock, _fill, _forget, _hero_paid, _tap, _real_clock_after, ALL5      # _real_clock_after: the planted clock is put back after each test
from tests.test_m_allin_tap import HIS_SHEET_18DEC
from tests.test_m_allin_credit import LINES_JSON

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)


DEC, JAN, FEB = T("2026-12-19 12:00"), T("2027-01-01 12:00"), T("2027-02-01 12:00")


def _his(setting, monkeypatch):
    """Every cell as it ships, then the nine cells the desk saw on his Sheet on 18 Dec (tests/test_m_allin_tap.py), then stage 1's Short: form D = 100."""
    _shipped(setting, monkeypatch, ab=False)
    for k, v in HIS_SHEET_18DEC: setting(k, v)
    setting("CLAUDE_CREDIT_LINES", LINES_JSON)
    for k in ("S1", "S2", "S3", "A", "B", "C", "D"): setting("SHORT_SHARE_" + k, "100" if k == "D" else "0")
    core._settings_cache = None; _forget()


def _text(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)


# ------------------------------------------------------------------ no limit and no cell is raised; a dollar is Rs 117
def test_a_dollar_is_rs_117_and_no_limit_or_cell_is_raised_for_it():
    D = core.DEFAULTS
    assert D["USD_INR"][0] == "117" and core.S("USD_INR", float) == 117.0
    assert (D["BUDGET_FLOOR_INR"][0], D["BUDGET_CEILING_INR"][0], D["BUDGET_ALL_IN_INR"][0], D["GITHUB_MONTH_MOST_INR"][0]) == ("6370", "6370", "6500", "125")
    assert (D["MONTH_RESERVE_INR"][0], D["SHORTS_PER_MONTH"][0], D["SPECIAL_REEL_CAP_INR"][0]) == ("300", "12", "180")
    assert dict(AI.cells(False)) == {"BUDGET_ALL_IN_INR": "13500", "GITHUB_MONTH_MOST_INR": "2790", "BUDGET_FLOOR_INR": "10710", "BUDGET_CEILING_INR": "10710", "ELEVEN_MONTH_USD": "20"}
    assert dict(AI.cells(True)) == {"BUDGET_ALL_IN_INR": "13500", "GITHUB_MONTH_MOST_INR": "250", "BUDGET_FLOOR_INR": "13250", "BUDGET_CEILING_INR": "13250", "ELEVEN_MONTH_USD": "20"}
    assert AI.cells() == AI.cells(False)                                                                   # MOVED BY RULING 8.3: the cells follow the ONE visibility read; this test's Sheet has none = private, the careful side
    assert AI.OVERRIDES == {"2026-12": "15203"} and AI.DROPPED == ("2027-01",)                            # the tap's figures are his tap's alone (JOB 34A A1: one tap; December 15,203, no January entry, GitHub's most at Rs 117)


# ------------------------------------------------------------------ BEFORE his tap: planned inside the old cells at Rs 117, what fits is made
@pytest.mark.parametrize("when", [DEC, JAN])
def test_before_his_tap_the_month_is_planned_inside_the_old_cells_and_nothing_is_taken_from_the_count(setting, monkeypatch, when):
    """A new Sheet (every cell as it ships; the rehearsal's Shorts, A and B; the sound library full). The old seed Rs 6,370 stands. At Rs 117 the
    whole plan needs Rs 8,270 and even the floor of motion needs Rs 6,960: Rs 581 stay uncovered. Nothing he hears yields, no Short and no long
    video leaves the plan, every Short keeps the floor's 5 s of moving clip - the month's money stop holds whatever the cap cannot pay."""
    _shipped(setting, monkeypatch); _fill(); _clock(monkeypatch, when)
    floor = float(CL.buy(0.1)[1])
    assert not AI.done() and G.cap_inr() == 6370 and G.cells_most_inr() == 6375 and G.budget_figure() == 6375
    assert G.month_need_inr(full_library=True) == G.month_need_inr() == 8270 > G.cells_most_inr()
    y = G.yields(); b = y["bridge"]; sp = G.split(when)
    assert y["off"] == frozenset() and all(G.tool_on(i) for i in ALL5), sorted(y["off"])                 # what he hears: on
    assert y["fits"] is False and b["clip_s_max"] == floor == G.short_clip_s_max() and b["reserve_inr"] == 300 and b["short_inr"] == pytest.approx(581.28, abs=0.01), y
    assert sp["fit"] == sp["plan"] == 12 and G.max_long_videos() == 4, sp                                  # the count: never fewer
    assert G.can_start_episode()[0], G.can_start_episode()                                                 # what fits is made: nothing is held while the cap has room
    core.set_setting("BUDGET_FLOOR_INR", "6960"); core.set_setting("BUDGET_CEILING_INR", "6960"); _forget()      # a limit, in this test's own Sheet, at which the floor would fit: Rs 590 above the old seed
    y = G.yields(); assert y["fits"] and y["bridge"]["clip_s_max"] == floor and y["bridge"]["short_inr"] == 0, y
    core.set_setting("BUDGET_FLOOR_INR", "6950"); core.set_setting("BUDGET_CEILING_INR", "6950"); _forget()
    assert G.yields()["fits"] is False


def test_before_his_tap_his_one_line_says_the_gap_at_117_and_that_his_rs_20000_waits(setting, monkeypatch):
    """His Sheet as the desk saw it on 18 Dec, stage 1's Short (form D), his Rs 20,000 card open and not tapped. December's old cap Rs 7,775 is
    Rs 4,292 short of the plan at Rs 117 (MOVED BY MENDS 22 Dec 9, each bought clip looked at: was Rs 3,701; MOVED BY MENDS 22 Dec 7, form D's music: was Rs 3,526; MOVED BY THE BEAT SHEET: was Rs 3,504; MOVED BY F5: the picture at its measured Rs 5.89, was Rs 3,284 at the bound; MOVED BY JOB 35's mend 4 (JOB 36 item 3 d: the publish gate's 13 looks, Rs 52.41 a Short, were 2 looks at Rs 10.24): was Rs 2,998); the line offers no other tap - it names the one that waits. The month's money alarm does the same."""
    _his(setting, monkeypatch); setting("SHORT_MOTION_ON", "FALSE")      # P1 (22 Dec): the bridge and its line stand with the switch off; with form D alone the share fits the clips and says its own line (tests/test_p1_share.py)
    _clock(monkeypatch, DEC); monkeypatch.setattr(AI, "now_utc", lambda: DEC)
    assert AI.card(DEC) and AI.waits() and not AI.done()
    assert G.cap_inr() == 7775 and G.month_need_inr() == 12070          # MOVED BY MENDS 22 Dec 9 (the look at each bought clip and its second takes, priced: P1_RULING D): was 11,480; MOVED BY MENDS 22 Dec 7 (form D's music: the month's sound line, USD 1.50 = Rs 175.50 while the library fills, spread over its Shorts): was 11,310; MOVED BY THE BEAT SHEET (batch 2: the looks at a Short's first picture, at most 4, Rs 1.79 a Short, priced in the plan; with SHORT_BEAT_ON FALSE the old figures come back to the paisa): was 11,280; MOVED BY JOB 53 item 1 (JOB 45 took the 3 design looks out of film_verdict: the film judge's line Rs 60.45 -> Rs 52.41 a Short again): was 11,380; MOVED BY JOB 39 (the M4 caller patch: + 3 design looks, the film judge's line Rs 52.41 -> Rs 60.45 a Short): was 11,280; MOVED BY JOB 35's mend 4 (JOB 36 item 3 d: the publish gate's 13 looks, Rs 52.41 a Short, were 2 looks at Rs 10.24): was 10,780
    y = G.yields(DEC); b = y["bridge"]
    assert y["off"] == frozenset() and y["fits"] is False and b["clip_s_max"] == float(CL.buy(0.1)[1]) and b["short_inr"] == pytest.approx(2664.58, abs=0.01), y      # MOVED BY MENDS 22 Dec 9 (the look at each bought clip and its second takes, priced: P1_RULING D): was 2390.5; MOVED BY MENDS 22 Dec 7 (form D's music: the month's sound line, USD 1.50 = Rs 175.50 while the library fills, spread over its Shorts): was 2215.06; MOVED BY THE BEAT SHEET (batch 2: the looks at a Short's first picture, at most 4, Rs 1.79 a Short, priced in the plan; with SHORT_BEAT_ON FALSE the old figures come back to the paisa): was 2193.58 (12 Shorts at 1.79); MOVED BY JOB 53 item 1 (JOB 45 took the 3 design looks out of film_verdict: the film judge's line Rs 60.45 -> Rs 52.41 a Short again): was 2290.06; MOVED BY JOB 39 (the M4 caller patch: + 3 design looks, the film judge's line Rs 52.41 -> Rs 60.45 a Short): was 2193.58; MOVED BY F5 (was 1973.5; need 11,060 -> 10,780); MOVED BY JOB 35's mend 4 (JOB 36 item 3 d: the publish gate's 13 looks, Rs 52.41 a Short, were 2 looks at Rs 10.24) (was 1687.54)
    row = _text(G.yield_tell(DEC)); t = row["text"]
    assert t.startswith("Rs 7,775 this month is Rs 4,292 short of the plan; all 12 Shorts and 4 long videos are still planned, but Rs 2,665 stays uncovered"), t      # MOVED BY MENDS 22 Dec 9 (the look at each bought clip and its second takes, priced: P1_RULING D): was 3,701 and 2,390; MOVED BY MENDS 22 Dec 7 (form D's music: the month's sound line, USD 1.50 = Rs 175.50 while the library fills, spread over its Shorts): was 3,526 and 2,215; MOVED BY THE BEAT SHEET (batch 2: the looks at a Short's first picture, at most 4, Rs 1.79 a Short, priced in the plan; with SHORT_BEAT_ON FALSE the old figures come back to the paisa): was 3,504 and 2,194; MOVED BY JOB 53 item 1 (JOB 45 took the 3 design looks out of film_verdict: the film judge's line Rs 60.45 -> Rs 52.41 a Short again): was 3,601 and 2,290; MOVED BY JOB 39 (the M4 caller patch: + 3 design looks, the film judge's line Rs 52.41 -> Rs 60.45 a Short): was 3,504 and 2,194; MOVED BY JOB 35's mend 4 (JOB 36 item 3 d: the publish gate's 13 looks, Rs 52.41 a Short, were 2 looks at Rs 10.24): was 2,998 and 1,688
    assert t.endswith(" " + AI.WAIT_LINE) and "Tap Set Rs" not in t and row["buttons"] == '[["OK", "OK"]]', (t, row["buttons"])
    G.cap_reached_tell("the test's reason")
    stop = next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "money_stop")
    assert stop["text"].endswith(" " + AI.WAIT_LINE) and "Set Rs" not in stop["buttons"], stop


# ------------------------------------------------------------------ AFTER his tap: the fit against the tap's own figures, month by month
FULL = (("2026-12", DEC, 15203, None), ("2027-01", JAN, 10710, None), ("2027-02", FEB, 10710, None))
EMPTY = FULL                                                                                             # JOB 34A A1: at the cells January no longer leans on the reserve (at 8,340 it did, for Rs 98)


@pytest.mark.parametrize("full,months", [(True, FULL), (False, EMPTY)])
def test_after_his_tap_the_rehearsals_plan_fits_every_month_with_no_clip_cut(setting, monkeypatch, full, months):
    """The rehearsal's Sheet (every cell as it ships, Shorts A and B) after his ONE tap (JOB 34A A1): December at Rs 15,203, January and February
    at the cells' Rs 10,710. The whole plan (Rs 8,270; Rs 8,440 while the sound library is empty) is paid in each: nothing he hears yields, no
    Short's clip is shortened, the hero is paid, and no month leans on the reserve."""
    _shipped(setting, monkeypatch)
    if full: _fill()
    _tap(monkeypatch, DEC)
    for mk, when, cap, reserve in months:
        _clock(monkeypatch, when)
        assert G.cap_inr() == cap and when.strftime("%Y-%m") == mk, (mk, G.cap_inr())
        assert G.month_need_inr() == (8270 if full else 8440), (mk, G.month_need_inr())
        y = G.yields(); b = y["bridge"]
        assert y["fits"] and y["off"] == frozenset() and all(G.tool_on(i) for i in ALL5) and _hero_paid()[0] and G.split(when)["fit"] == 12, (mk, y)
        if reserve is None: assert b is None, (mk, b)
        else: assert b["clip_s_max"] is None and b["cut_s"] == 0 and b["short_inr"] == 0 and b["reserve_inr"] == b["gap_inr"] == pytest.approx(reserve, abs=0.01), (mk, b)
        assert G.short_clip_s_max() == core.S("SHORT_CLIP_S_MAX", float), mk                               # every Short keeps all its moving seconds


def test_after_his_tap_stage_1s_plan_month_by_month_as_measured(setting, monkeypatch):
    """His Sheet of 18 Dec with stage 1's Short (form D = 100), after his ONE tap (JOB 34A A1; RAN, the figures of DUET/FIT_JOB_34A.md). December
    (Rs 15,203) and February (the cells, Rs 10,710) pay the whole plan (MOVED BY MENDS 22 Dec 9: February with one clip less a Short). January at the cells does NOT: while the push runs the plan counts 23
    Shorts (MOVED BY JOB 53 item 2: 27 only once December's first tries earn it; none is measured here) and needs Rs 17,240 (MOVED BY MENDS 22 Dec 9 from 16,110; MOVED BY MENDS 22 Dec 7 from 15,930; MOVED BY THE BEAT SHEET from 15,890; was 27 and Rs 17,440); even at the floor of motion Rs 3,681 stay uncovered (MOVED BY MENDS 22 Dec 9 from 3,155; MOVED BY MENDS 22 Dec 7 from 2,980; MOVED BY THE BEAT SHEET from 2,939; MOVED BY JOB 53: was Rs 4,367 at 27 Shorts, 16 looks; MOVED BY F5 from 16,940 and 3,655; MOVED BY JOB 35's mend 4 (JOB 36 item 3 d: the publish gate's 13 looks, Rs 52.41 a Short, were 2 looks at Rs 10.24) from 16,300 and 3,011) (at 8,340 it was Rs 6,025). Nothing he hears yields there
    either, and no video leaves the plan: his line says the rupees. The tap also wrote the Claude credit's floor and cover (the lane is open)."""
    _his(setting, monkeypatch); setting("SHORT_MOTION_ON", "FALSE")      # P1 (22 Dec): the bridge and its line stand with the switch off; with form D alone the share fits the clips and says its own line (tests/test_p1_share.py)
    _tap(monkeypatch, DEC)
    assert core.S("MONTH_CAP_OVERRIDES") == "2026-12=15203" and core.S("CREDIT_FLOOR_INR") == "990" and core.S("CREDIT_COVER_MONTH_MAX_INR") == "22410"
    floor = float(CL.buy(0.1)[1])
    _clock(monkeypatch, DEC); y = G.yields(DEC)
    assert G.cap_inr() == 15203 and G.month_need_inr() == 12070 and y["fits"] and y["bridge"] is None and y["off"] == frozenset(), y      # MOVED BY MENDS 22 Dec 9 (the look at each bought clip and its second takes, priced: P1_RULING D): was 11,480; MOVED BY THE BEAT SHEET (batch 2: the looks at a Short's first picture, at most 4, Rs 1.79 a Short, priced in the plan; with SHORT_BEAT_ON FALSE the old figures come back to the paisa): was 11,280 (February 10,430, January 15,890)
    _clock(monkeypatch, FEB); y = G.yields(FEB)
    b = y["bridge"]
    assert G.cap_inr() == 10710 and G.month_need_inr() == 11220 and y["fits"] and y["off"] == frozenset() and b["short_inr"] == 0 and (b["clip_s_was"], b["clip_s_max"]) == (25.0, 20.0) and b["gap_inr"] == pytest.approx(500.86, abs=0.01), y      # MOVED BY MENDS 22 Dec 9 (the look at each bought clip and its second takes, priced: P1_RULING D): was 10,620 and no bridge; now four clips a Short, not five, and nothing uncovered; MOVED BY MENDS 22 Dec 7 (form D's music: the month's sound line, USD 1.50 = Rs 175.50 while the library fills, spread over its Shorts): was 10,450 (December 11,310, January 15,930); MOVED BY JOB 53 item 1 (JOB 45 took the 3 design looks out of film_verdict: the film judge's line Rs 60.45 -> Rs 52.41 a Short again): Dec 11,380 -> 11,280, Feb 10,520 -> 10,430 (both still fit); MOVED BY JOB 39 (the M4 caller patch: + 3 design looks, the film judge's line Rs 52.41 -> Rs 60.45 a Short): Dec 11,280 -> 11,380, Feb 10,430 -> 10,520 (both still fit); MOVED BY JOB 35's mend 4 (JOB 36 item 3 d: the publish gate's 13 looks, Rs 52.41 a Short, were 2 looks at Rs 10.24): Dec 10,780 -> 11,280, Feb 9,920 -> 10,430 (both still fit)
    _clock(monkeypatch, JAN); y = G.yields(JAN); b = y["bridge"]
    assert G.cap_inr() == 10710 and G.push_shorts(12, JAN) == 23 and G.month_need_inr() == 17240, (G.cap_inr(), G.month_need_inr())          # MOVED BY MENDS 22 Dec 9 (the look at each bought clip and its second takes, priced: P1_RULING D): was 16,110; MOVED BY JOB 53 (item 1: the gate's 13 looks; item 2, his item 873: January counts 23 until December's first tries earn 27 - nothing is measured here): was 27 Shorts and Rs 17,660; MOVED BY JOB 39 (the M4 caller patch: + 3 design looks, the film judge's line Rs 52.41 -> Rs 60.45 a Short): was 17,440
    assert y["fits"] is False and y["off"] == frozenset() and b["clip_s_max"] == floor and b["reserve_inr"] == 300 and b["short_inr"] == pytest.approx(3680.76, abs=0.01), y      # MOVED BY MENDS 22 Dec 9 (the look at each bought clip and its second takes, priced: P1_RULING D): was 3155.44; MOVED BY MENDS 22 Dec 7 (form D's music: the month's sound line, USD 1.50 = Rs 175.50 while the library fills, spread over its Shorts): was 2979.94; MOVED BY THE BEAT SHEET (batch 2: the looks at a Short's first picture, at most 4, Rs 1.79 a Short, priced in the plan; with SHORT_BEAT_ON FALSE the old figures come back to the paisa): was 2938.77 (23 Shorts at 1.79); MOVED BY JOB 53 (items 1 and 2: 13 looks, 23 Shorts): was 4366.83; MOVED BY JOB 39 (the M4 caller patch: + 3 design looks, the film judge's line Rs 52.41 -> Rs 60.45 a Short): was 4149.75; MOVED BY F5 (was 3654.57; Feb 10,210 -> 9,920, Jan 16,940 -> 16,300); MOVED BY JOB 35's mend 4 (JOB 36 item 3 d: the publish gate's 13 looks, Rs 52.41 a Short, were 2 looks at Rs 10.24) (was 3011.16; Jan 16,300 -> 17,440)
    t = _text(G.yield_tell(JAN))["text"]
    assert t.startswith("Rs 10,710 this month is Rs 6,525 short of the plan") and "Rs 3,681 stays uncovered" in t and AI.WAIT_LINE not in t, t      # MOVED BY MENDS 22 Dec 9 (the look at each bought clip and its second takes, priced: P1_RULING D): was 5,393 and 3,155; MOVED BY MENDS 22 Dec 7 (form D's music: the month's sound line, USD 1.50 = Rs 175.50 while the library fills, spread over its Shorts): was 5,217 and 2,980; MOVED BY THE BEAT SHEET (batch 2: the looks at a Short's first picture, at most 4, Rs 1.79 a Short, priced in the plan; with SHORT_BEAT_ON FALSE the old figures come back to the paisa): was 5,176 and 2,939; MOVED BY JOB 53 (items 1 and 2): was 6,941 and 4,367; MOVED BY JOB 39 (the M4 caller patch: + 3 design looks, the film judge's line Rs 52.41 -> Rs 60.45 a Short): was 6,724 and 4,150; tapped: nothing waits any more


def test_the_rehearsal_makes_his_tap_before_anything_is_produced():
    src = open(os.path.join(ROOT, "tools", "rehearsal.py"), encoding="utf-8").read()
    tap = src.index('tap34 = AI34.card(); assert tap34 and not NT34.answer(tap34, AI34.CHOICE, who="dash").startswith(NT34.UNDONE) and AI34.done()')
    assert src.index("MG.setup(); print(\"setup ok\")") < tap < min(src.index("EP.produce("), src.index("SH12.run("))
    assert '("at the seed limit a tool he hears yields", sorted(y12["off"]), y12["line"])' in src         # the money step's own line is not edited


# ------------------------------------------------------------------ what Rs 117 leaves outside its cap as shipped: said, not hidden
def test_at_rs_117_a_special_reel_is_above_its_own_cap_so_none_is_made_as_shipped(setting):
    """Specials ship paused. A special reel (4 clips and its pictures) is estimated at Rs 200 at Rs 117 a dollar; its cap is the owner's Rs 180 and
    is not raised by code - so with the cells as shipped no special reel is made, and the reason is said in one line."""
    from whatifs import specials as SP
    assert core.DEFAULTS["SPECIALS_ON"][0] == "FALSE" and core.S("SPECIAL_REEL_CAP_INR", float) == 180.0
    assert round(SP.est_inr(4)) == 200 and SP.allowed(4) == (False, "estimated Rs 200 is above the per-reel cap Rs 180")


# ------------------------------------------------------------------ his phone: a cut line keeps inside its width, the three dots included
def test_a_cut_phone_line_never_runs_past_its_width():
    """At Rs 117 the money line's first sentence (181 characters) was cut after "money stop": 157 characters and " ..." = 161, one past the
    phone's 160. The dots are counted inside the width now; a sentence that fits is left whole, and an https address is still never cut."""
    first = ("Rs 5,800 this month is Rs 2,462 short of the plan; all 12 Shorts and 4 long videos are still planned, but Rs 1,151 stays uncovered "
             "and the month's money stop holds the last of them.")
    lines, cut = NT.phone_lines(first + " Until you tap, the reserve and shorter clips cover the rest.")
    assert cut and len(first) == 181 and lines[0].endswith(" ...") and len(lines[0]) <= NT.PHONE_LINE_CHARS == 160, (len(lines[0]), lines[0])
    assert lines[0] == first[:first.index(" stop holds")] + " ..." and lines[1] == "Until you tap, the reserve and shorter clips cover the rest."
    for n in range(150, 175):                                                                             # every length around the width
        s = ("word " * 60)[:n].rstrip() + "."
        got = NT.phone_lines(s)[0][0]
        assert len(got) <= 160 and (got == s if len(s) <= 160 else got.endswith(" ...")), (n, len(got))
