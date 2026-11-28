"""v12 V5 step 9: the Observatory's money is a line of the one estimate table (every watch of a month at OBS_WATCH_EST_INR), its month says cap,
spent, plan and room, the sweep counts on every id that the aspect map is whole, and the rehearsal walks one week of the Observatory on a Sheet of its own."""
import datetime as dt, inspect, json, os
from whatifs import core, costguard as CG, observatory as OBS, aspects as ASP

NOW = dt.datetime(2026, 11, 27, 12, 0, tzinfo=dt.timezone.utc)

class Brief:
    memos = []
    def take(self): return {}

def _audit(dept, trigger, budget, ts, inr):
    core.store().append("Org_Audit", [{"ts": ts, "dept": dept, "trigger": trigger, "budget": budget, "cost_inr": inr}])

def test_the_money_table_counts_every_watch_of_a_month():
    """4 pairs a week: (4 x 2 + 1) x 30 / 7 = 38.6 -> 39 watches (each hit, its sibling, one video a week twice) at Rs 2.3 = Rs 89.70 a month, on
    the line obs_watch of kind "observatory"; the number follows the lever and the price cell; the line never enters a film's estimate."""
    L = CG.lines("observatory"); assert [l["key"] for l in L] == ["obs_watch"], L
    l = L[0]
    assert (l["n"], l["unit_inr"], l["inr"], l["stage"], l["item"], l["calls"]) == (39, 2.3, 89.7, "ai_writing", "gemini_flash", {"text:obs_watch": 39}), l
    assert CG.total(L) == 89.7
    core.set_setting("OBS_PAIRS_PER_WEEK", "15"); assert CG.lines("observatory")[0]["n"] == 133          # 31 x 30 / 7 = 132.9
    core.set_setting("OBS_PAIRS_PER_WEEK", "1"); assert CG.lines("observatory")[0]["n"] == 13            # 3 x 30 / 7 = 12.9
    core.set_setting("OBS_WATCH_EST_INR", "3"); assert CG.total(CG.lines("observatory")) == 39.0
    for kind in ("long", "ladder"): assert "obs_watch" not in {x["key"] for x in CG.lines(kind)}, kind
    assert "observatory" not in CG.estimate_lines() and "'observatory'" in CG.lines.__doc__

def test_the_month_says_cap_spent_plan_and_room(monkeypatch):
    """Spent = this month's D2 "observe" runs on the budget "org" (measured, Org_Audit); plan = the one table's line; room = the watches that still
    fit under the cap. The run carries the plan and the spent in its measures."""
    _audit("D2", "observe", "org", "2026-11-03T10:00:00Z", "20.5"); _audit("D2", "observe", "org", "2026-11-20T10:00:00Z", "9.5")
    _audit("D2", "observe", "org", "2026-10-30T10:00:00Z", "40")          # last month
    _audit("D3", "assess", "org", "2026-11-21T10:00:00Z", "50")           # another department's run
    _audit("D2", "observe", "", "2026-11-22T10:00:00Z", "7")              # not on the budget "org"
    st = core.store()
    assert OBS.month(st, NOW) == {"cap": 150.0, "spent": 30.0, "plan": 89.7, "room": 52}          # (150 - 30) // 2.3 = 52
    core.set_setting("OBS_CAP_INR", "0"); assert OBS.month(st, NOW) == {"cap": 0.0, "spent": 30.0, "plan": 89.7, "room": 0}
    core.set_setting("OBS_CAP_INR", "150"); core.set_setting("OBS_PAIRS_PER_WEEK", "1")
    assert OBS.month(st, NOW)["plan"] == 29.9                                                       # 13 x 2.3
    monkeypatch.setattr(OBS, "now_utc", lambda: NOW); monkeypatch.setattr(OBS, "collect", lambda st=None, now=None, **k: ([], []))
    m = OBS.run(Brief()).measures
    assert m["obs_month_plan_inr"] == 29.9 and m["obs_month_spent_inr"] == 30.0, m

def test_the_sweep_counts_a_whole_map_and_names_a_broken_one(monkeypatch):
    """The sweep asks of every id: the map's own check, then the film's weakest aspect (or that it has no score to compare); a broken map is named
    with its first two problems; the counter aspect_map_whole counts a good id only; every mode of `one()` asks it."""
    from tools import sweep as SW
    assert SW.aspect_of(core, "EPV59A") == (True, "the aspect map held: 24 rows whole, no score to compare")
    core.store().append("Breakout_Scores", [{"ts": core.iso(NOW), "episode_id": "EPV59A", "format": "F2", "score": 60, "grade": "B", "weakest": "hook",
                                             "components": "{}", "missing": ""}])
    ok, words = SW.aspect_of(core, "EPV59A"); assert ok and words == "the aspect map held: 24 rows whole, weakest A04", words
    s = SW.summary([{"id": "a", "outcome": "ok", "aspect": words}, {"id": "b", "outcome": "odd", "aspect": words}, {"id": "c", "outcome": "ok"},
                    {"id": "d", "outcome": "ok", "aspect": "the aspect map is broken: x"}])
    assert s["aspect_map_whole"] == 1
    monkeypatch.setattr(ASP, "ASPECTS", [dict(a, owner="") if a["id"] in ("A04", "A05", "A12") else a for a in ASP.ASPECTS])
    ok, words = SW.aspect_of(core, "EPV59A")
    assert not ok and words.startswith("the aspect map is broken: aspect A04 ") and "no owner department" in words and words.count(" | ") == 1, words
    src = inspect.getsource(SW.one)
    assert src.count('ok_a, res["aspect"] = aspect_of(core, ep)') == 3 and src.count('res["problems"].append("the aspect map: " + res["aspect"])') == 2
    assert src.count('if not ok_a: late.append("the aspect map: " + res["aspect"][:240])') == 1

def test_the_rehearsal_week_is_whole():
    """Step 9 point 3: the week, walked on its own Sheet, says what it held; the rehearsal walks it as its last scene, before its green line."""
    from tools import rehearsal as RH
    assert RH.observatory_week() == "the Observatory's week held: 12 pairs, 1 pattern, 1 refused, 1 trial, 1 line"
    src = inspect.getsource(RH.run); at = src.index("print(observatory_week())")
    assert src.index('print("owner road:"') < at < src.index('print("REHEARSAL: GREEN")')

def test_the_rehearsal_week_leaves_the_main_sheet_as_it_was():
    """The week's rows, cells and Palace items stay on its own Sheet (a file of its own in the work folder); the main Sheet and its cells are put back."""
    from tools import rehearsal as RH
    st = core.store(); core.set_setting("OBS_PAIRS_PER_WEEK", "3")
    _audit("D9", "planted", "org", "2026-11-20T10:00:00Z", "1.0")
    before = json.dumps(st.d, sort_keys=True, default=str)
    RH.observatory_week()
    assert core.store() is st and json.dumps(st.d, sort_keys=True, default=str) == before
    assert core.S("OBS_PAIRS_PER_WEEK") == "3" and core.S("OBSERVATORY_ON") == "FALSE" and not st.rows(OBS.TAB)
    assert os.path.exists(os.path.join(os.environ["WI_WORK"], "observatory_week.json"))

def test_the_rehearsal_week_keeps_each_log_line_on_its_own_sheet(monkeypatch):
    """FIX-V5a (CR 6): a line logged before the week lands on the main Run_Log, and no line of the week does (measured: the fake week logs
    nothing of its own, so its Observatory run is made to log one)."""
    from tools import rehearsal as RH
    real = OBS.run; monkeypatch.setattr(OBS, "run", lambda brief: (core.log("FIX-V5a: a line of the week", "WARN"), real(brief))[1])
    st = core.store(); core.flush_log(); before = [json.dumps(r, sort_keys=True, default=str) for r in st.rows("Run_Log")]
    core.log("FIX-V5a planted: a line of the main rehearsal before the week", "WARN"); RH.observatory_week(); core.flush_log()
    after = [json.dumps(r, sort_keys=True, default=str) for r in st.rows("Run_Log")]
    assert after[:len(before)] == before and len(after) == len(before) + 1 and "FIX-V5a planted" in after[-1]

def test_a_film_with_no_score_is_named_apart_and_the_map_is_asked_once(monkeypatch):
    """FIX-V5b (CR 17): "no score to compare" is not counted whole - the summary names it apart; the map's own check is asked once."""
    from tools import sweep as SW
    ok, words = SW.aspect_of(core, "EPV59B"); assert ok and words.endswith("no score to compare"), words
    s = SW.summary([{"id": "a", "outcome": "ok", "aspect": words}])
    assert s["aspect_map_whole"] == 0 and s["aspect_map_no_score"] == 1
    n = []; monkeypatch.setattr(ASP, "issues", lambda *a, **k: (n.append(1), ["planted problem"])[1])
    assert SW.aspect_of(core, "EPV59B") == (False, "the aspect map is broken: planted problem") and len(n) == 1
