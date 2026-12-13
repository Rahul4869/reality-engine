CREDIT: USD 302 of 500 used

# JOB 21 PART A - what else would be red on GitHub (commit d5c3d11)

## THE ANSWER FIRST
RED TODAY ON GITHUB, BEYOND THE TWO KNOWN: 4 tests, on every machine, from 13 Dec 05:00 UTC to the end of December.
They are red because of the DATE, not fonts and not speed. Three more go red on other days of the month (8 in all).
A test-only mend for all 8 is below; I ran it: 82 passed, Plan Guard GREEN.
Fonts: no new red on GitHub. Speed: no new red. The details are below.

## A1. Job 20 step 1 (20C)
Already pushed: DUET/REPORT_JOB_20C.md on branch duet/final-check-3, commit 1ec876d.

## A2. The unit tests as checks.yml runs them (d5c3d11, Python 3.11.18, the same pip pins, WI_NO_SKIPS=1, no fonts folder, clean trees)
Six shards, run on 12 Dec (the 20C run):
- 5,638 passed; 1 failed: tests/test_format_c.py::test_c3_... (known); 1 skipped: tests/test_dash_panel.py::test_home_stays_within_its_height_at_390_and_no_view_scrolls_sideways_at_360 (no Chrome on my machine; known).
- tests/test_partb_d_paid_again.py::test_d3_... passed in its shard. Today I ran it alone on one CPU shared with a busy loop: it passed again (346 s, rc 0). My machine does not reproduce GitHub's d3 red.

Run again today (13 Dec, 06:05 UTC, real clock, clean tree t21 at d5c3d11):
- FAILED tests/test_joinb.py::test_j7_guard_d_when_the_reserves_free_part_is_under_the_repairs_need_the_card_goes_out_at_once
  test_joinb.py:306: AssertionError: 721.1 / assert 721.1 < 148.5 (shard 5)
- FAILED tests/test_partb_to.py::test_to1b_a_build_the_1st_cannot_start_either_gets_one_card_with_the_budget_that_holds_it
  test_partb_to.py:152: assert (not True) (shard 4)
- FAILED tests/test_partb_to.py::test_to1g_a_repair_the_room_does_not_hold_gets_the_choice_at_once
  test_partb_to.py:178: assert not True (shard 6)
- FAILED tests/test_partb_to.py::test_to1_the_budget_said_really_holds_the_build
  test_partb_to.py:186: y = BLD.holds_at(est, G.build_room_inr()); assert y and ... / assert (None) (shard 3)
They passed in the 12 Dec run. So shards 3, 4, 5 and 6 of any GitHub run today are red on these, as well as shard 6 on test_c3.

## A3. The hunt
### (0) NEW CLASS - THE DATE (the most serious; not in the brief)
CAUSE: governor.split() / governor.build_room_inr() (whatifs/governor.py:323-345, 871-895) count, from the real clock, the long-video
Saturdays left this month on US Eastern time (episodes_left_this_month, whatifs/governor.py:358-366, PUBLISH_DAYS "Sat") and the days left
for the reserve. The tests below were tuned on 12 Dec (3 Saturdays left). The core clock was frozen at 1, 5, 7, 8, 10, 12, 13 and 29 Dec and
2, 9 and 20 Jan (by a helper, then I checked today's four with the real clock myself):

| test | assert | red when |
|---|---|---|
| test_joinb.py::test_j7_guard_d_when_the_reserves_free_part_is_under_the_repairs_need_the_card_goes_out_at_once | :306 | under 3 Saturdays left (ET): 13 Dec 05:00 UTC to the month's end |
| test_partb_to.py::test_to1b_a_build_the_1st_cannot_start_either_gets_one_card_with_the_budget_that_holds_it | :152/:158 | every day except about the 8th to 12th |
| test_partb_to.py::test_to1g_a_repair_the_room_does_not_hold_gets_the_choice_at_once | :178/:180 | same |
| test_partb_to.py::test_to1_the_budget_said_really_holds_the_build | :186/:187 | same |
| test_tools_i_no_plan.py::test_a_build_the_month_holds_is_dispatched_with_its_model_its_cap_and_its_cost_row | :55-56 | early in a month (1-7 Dec, 2-9 Jan) |
| test_tools_i_no_plan.py::test_the_model_comes_from_the_models_list_and_nothing_else_reaches_the_command_line | :68 | same |
| test_tools_i_no_plan.py::test_the_upper_stop_is_never_extra_money | :101 | same |
| test_v11_stage_e.py::test_free_money_is_proposed_on_monday_and_needs_the_owner | :20 | from 1 Jan 2027 on (the date 2027-01-02 is typed in) |

All 8 pass together only on about 8-12 Dec. The heavier production test files that also reach split() (test_v12_money, motion, ladder,
owner, strategy) were not run at other dates.

MEND (test-only; it reuses the clock fixture test_partb_to.py:193 already has, which freezes the shared clock at 2026-12-12 00:07 UTC).
I applied it to a copy of d5c3d11 and ran the four files with today's real clock: 82 passed in 197 s; Plan Guard GREEN. The helper ran the
same mend at every date above: all pass. Never pushed to our branches.

```diff
--- a/tests/test_joinb.py
+++ b/tests/test_joinb.py
@@ -2,6 +2,7 @@
 No keys, no network: fake mode, the offline stand-ins of the tests (tests/conftest.py)."""
 import datetime as dt, json, os
 import pytest
+from tests.test_partb_to import clock      # noqa: F401 - the fixture: 2026-12-12 00:07 UTC, the day the build room was measured
 from whatifs import core, contract as CON, governor as G, motion as MOT, shorts2 as SH, specials as SP
 
 DEC = dt.datetime(2026, 12, 1, 6, 0, tzinfo=dt.timezone.utc)
@@ -297,7 +298,7 @@
     assert not BLD.request_build("Show a small countdown clock in the cold open", "tweak") and not started and len(_waits()) == 1
 
 
-def test_j7_guard_d_when_the_reserves_free_part_is_under_the_repairs_need_the_card_goes_out_at_once(setting, monkeypatch):
+def test_j7_guard_d_when_the_reserves_free_part_is_under_the_repairs_need_the_card_goes_out_at_once(setting, monkeypatch, clock):
     """Guard (d), TO's case (the videos need all the money): the repair does not start and his card goes out at once."""
     from whatifs import builds as BLD
     from tests.test_partb_to import _month_short_by_a_little
--- a/tests/test_partb_to.py
+++ b/tests/test_partb_to.py
@@ -147,7 +147,7 @@
     setting("SHORTS_PER_MONTH", "11"); setting("BUILDS_ON", "TRUE")                                         # the month's videos leave the build only the maintenance part
     setting("BUDGET_FLOOR_INR", "6000"); setting("BUDGET_CEILING_INR", "6000")      # JOINB (TO x M): under M's split 10 Shorts at Rs 6,370 left Rs 200 (the build started); at Rs 6,000 with 11 the room is Rs 119 and a budget under M's ceiling Rs 6,375 holds it - set at the join
 
-def test_to1b_a_build_the_1st_cannot_start_either_gets_one_card_with_the_budget_that_holds_it(github, setting):
+def test_to1b_a_build_the_1st_cannot_start_either_gets_one_card_with_the_budget_that_holds_it(github, setting, clock):
     ans, sent = github; _month_short_by_a_little(setting)
     assert not BLD.request_build(SPEC, "tweak") and len(_rows("build_wait")) == 1
     k = BLD._key({"spec": SPEC, "kind": "tweak"}); now = core.now_utc(); _last_month(k, now)
@@ -162,7 +162,7 @@
     assert said == f"done: the month's budget is Rs {y:,}; the build started", said
     assert G.cap_inr() - G.breakout_fund_inr() == y and [s for s in sent if s[0] == "post" and "claude-build.yml" in s[1]] and BLD.waiting() == []
 
-def test_to1b_his_silence_on_the_second_months_card_drops_the_build(github, setting):
+def test_to1b_his_silence_on_the_second_months_card_drops_the_build(github, setting, clock):
     _month_short_by_a_little(setting); setting("SHORTS_PER_MONTH", "40")                                     # no budget inside Rs 6,350 holds it
     assert not BLD.request_build(SPEC, "tweak")
     k = BLD._key({"spec": SPEC, "kind": "tweak"}); now = core.now_utc(); _last_month(k, now)
@@ -173,14 +173,14 @@
     c = _card(c["id"]); assert c["status"] == "DEFAULTED" and c["answer"] == "dropped: it is not built" and BLD.waiting() == [], c
     assert BLD.start_waiting(BLD._first_of_next_month(now) + dt.timedelta(days=1)) == []                      # never a third month
 
-def test_to1g_a_repair_the_room_does_not_hold_gets_the_choice_at_once(github, setting):
+def test_to1g_a_repair_the_room_does_not_hold_gets_the_choice_at_once(github, setting, clock):
     _month_short_by_a_little(setting)
     assert not BLD.request_build("REPAIR. a traceback", "repair")
     c = _rows("build_wait")[0]; k = BLD._key({"spec": "REPAIR. a traceback", "kind": "repair"}); y = BLD.holds_at(BLD.est_inr(), G.build_room_inr(repair=True), True)
     assert y and json.loads(c["buttons"]) == [[f"Set {y:,}", f"BUDGETSET {y} {k}"], ["Wait for the 1st", f"WAIT1ST {k}"]], c["buttons"]
     assert c["default_action"] == "built on the 1st" and f"A budget of Rs {y:,} would, and it starts at once; Set makes it your budget for this month and every month after, until you change it." in c["text"]
 
-def test_to1_the_budget_said_really_holds_the_build(setting):
+def test_to1_the_budget_said_really_holds_the_build(setting, clock):
     """holds_at is read on the safe side: with the budget it names, the door (governor.build_room_inr) holds the build."""
     _month_short_by_a_little(setting); est = BLD.est_inr()
     y = BLD.holds_at(est, G.build_room_inr()); assert y and G.build_room_inr() < est
--- a/tests/test_tools_i_no_plan.py
+++ b/tests/test_tools_i_no_plan.py
@@ -6,6 +6,7 @@
 'setup-token'. No keys, no network: dispatch is proven on a fake GitHub reply."""
 import ast, datetime as dt, json, os, re
 import pytest, requests, yaml
+from tests.test_partb_to import clock      # noqa: F401 - the fixture: 2026-12-12 00:07 UTC
 from whatifs import core, builds as BLD, governor as G, costguard as CG, caretaker as CT, notify as NT
 
 ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
@@ -16,7 +17,7 @@
     status_code = 204; text = ""
 
 @pytest.fixture
-def posted(monkeypatch):
+def posted(monkeypatch, clock):
     """The real dispatch path (FAKE off in builds only) against a fake GitHub that accepts: what it was sent is kept."""
     out = []
     monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setenv("GH_REPO", "owner/repo")
--- a/tests/test_v11_stage_e.py
+++ b/tests/test_v11_stage_e.py
@@ -17,7 +17,7 @@
     row = next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "replan")
     assert "done" in NT.answer(row["id"], "REPLAN GO")
     assert core.S("SHORTS_PER_WEEK") == "4"
-    assert RPL.month_restore(dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc))                 # next month: the owner's values come back
+    assert RPL.month_restore((core.now_utc().replace(day=1) + dt.timedelta(days=32)).replace(day=2))                 # next month: the owner's values come back
     assert core.S("SHORTS_PER_WEEK") == "3"
 
 def test_no_proposal_when_the_money_is_not_free(monkeypatch, setting):
```

### (i) Fonts folder there or not
Readers in product code: shortab.fonts_dir / measure / _table / _width (whatifs/shortab.py:27, 409-411, 420-480); contract._caption_font
(whatifs/contract.py:1042-1050, skipped in fake mode); media.font / caps_ratio / caps_px / _plain_font (whatifs/media.py:450-507); the
thumbnails through media.font (whatifs/art.py); Pillow's own font in whatifs/drawn.py:80 and whatifs/org/floor.py:86.
- Run without fonts/ (as on GitHub): all 17 test files that reach these readers are green, except test_c3 (known).
- With a GitHub-like fontconfig (DejaVu, Liberation and the system aliases): test_join5_type and test_format_c: only test_c3 fails (known).
- Run WITH fonts/ (Anton, Inter): test_c3 passes and ONE test fails the other way round - red on a machine that HAS fonts/ (the desk's
  laptop, if its fonts/ is filled), never on GitHub:
  tests/test_review1_s.py::test_s10_a_long_label_verdict_or_bar_word_is_set_smaller_and_a_short_one_keeps_its_size, assert at :232.
  Cause: in Anton, "OVERWHELMING 6%" fits the bar at its own size, so it is never set smaller; the test demands s < size. Mend (passes both ways):

```diff
--- a/tests/test_review1_s.py
+++ b/tests/test_review1_s.py
@@ -231,3 +231,4 @@
             body = _re.sub(r"\{[^}]*\}", "", l.split(",,", 1)[1].split(",,", 1)[1]); s = fs(l) or size
-            assert (s >= lo if st != "Bar" else s < size) and scale(l) <= peak and AB._width(body, s * scale(l), W, H, m) <= AB.avail_of(W), (st, l, lo)
+            whole = AB._width(body, size, W, H, m) <= AB.avail_of(W)            # the font that draws here may fit the bar's word at its own size (Anton: OVERWHELMING does)
+            assert (s >= lo if st != "Bar" else (s < size or whole)) and scale(l) <= peak and AB._width(body, s * scale(l), W, H, m) <= AB.avail_of(W), (st, l, lo)
```

- Not a test, but for the desk: the fake thumbnails' phone check (whatifs/art.py:57, bar > 38 at whatifs/qc.py:34) depends on the font.
  120 fake thumbnails without fonts/: none under the bar (lowest 39.1). The same 120 with Anton: 21 under the bar (score 2 to 9 points
  lower). So a machine with fonts/ takes the redraw and runner-up paths more often, by episode id; GitHub's unit tests are on the safe side.

### (ii) Machine speed
Method: a copy where the atmosphere drops its layers in every other render (the slow-runner case at whatifs/atmosphere.py:107-111),
with YIELD_MEMO_S and CARRY_MEMO_S at 0; every test that makes a film twice or retries was run on it (partb_d, join6, j5, long_l2, l3,
l5, patch1_publish, drawn resume, floor_his_word, v12_money, opening_e2e, strategy, v82, v91_flaky_root, format_c, tools_partb_money):
137 tests, 2 failed - test_d3 (as expected: the simulation reproduces GitHub's red) and test_c3 (fonts). No other.
Switches checked, none turns a test today:
- whatifs/atmosphere.py:96-111 ATMOSPHERE_MAX_OVERHEAD_PCT: only d3. The golden-frame tests render 36 frames, under the 120-frame check;
  test_v91_atmos.py:62 (per < 2.0 s) measured 0.015 s a frame on a throttled CPU.
- whatifs/drawn.py:602-611 budget_s: limit 90 s, at most 5.6 s measured (the 1920 "flow" scene, one niced CPU).
- whatifs/models.py:784 PREPROD deadline (hours, floor 15 min); :396 (270 s cache) and :885 (refusal hold): minutes; reset in every test.
- whatifs/episode.py:155 PRODUCE_JOB_MIN, whatifs/shorts2.py:74 SHORT_JOB_MIN: test margins of 20 min or more.
- whatifs/research.py:17-35, :133 RESEARCH_BUDGET_SEC 150: test_safety sets its own deadline.
- whatifs/core.py:364-386 read keep: test_sheet_reads freezes the clock; test_job2b_tick: a tick takes about 0.3 s against a 60 s keep.
- whatifs/core.py:308 pacing, :1979 cost flush (45 s): the tests patch sleep and the clock, or finish in under 1 s.
- whatifs/governor.py:689 YIELD_MEMO_S, whatifs/formats.py:544 CARRY_MEMO_S: set to 0, nothing changed.
- whatifs/media.py:26, :55 fal polling: every test fakes the clock or stubs fal_run.
- Subprocess timeouts in shortab, motion, contract, opening: 60 to 3600 s.
Not tested (low risk): the order of Cost_Log rows from the parallel picture and clip fetches (whatifs/episode.py:391, :417); no test
compares that order.

## FOR THE DESK
1. The date class is the urgent one: GitHub is red today on 4 tests outside the two known, whatever else is mended. The mend above is
   test-only and pins the day the numbers were measured; it does not change a limit.
2. I am checking FINAL HEAD 5 (42eaeb4) now, round 1; if it already carries a date mend, 21D will say so.

## PART D WAIT
FINAL HEAD 5 was named (42eaeb41, 05:07 UTC); round 1 started 06:12 UTC.
