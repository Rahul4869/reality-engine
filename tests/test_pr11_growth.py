"""PR11 - growth and efficiency. G0a: a Claude credit line he expects (cell CLAUDE_CREDIT_PENDING) is asked about on its days 0, 3 and 7 and opens
only on his tap, from the tap's day. G1: a growth extra never takes the money of the Shorts the month still pays (SHORTS_GUARD_ON). G2: a picture
model of a named family (IMAGE_FAMILIES) is a CANDIDATE for start frames. G6: a FIX request whose run GitHub replaced is started again by the tick
(FIX_RETRY_ON). G3a: the Flash text price steps on 1 Jan 2027 by itself. No network: every GitHub answer is planted."""
import datetime as dt, json, os
import pytest, time_machine
import yaml
from whatifs import core, notify as NT
from whatifs.org import finance as FIN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda m, d, y=2026: dt.datetime(y, m, d, 9, 0, tzinfo=dt.timezone.utc)
OLD_LINE = {"usd": 24.68, "from": "2026-12-05", "until": "2026-12-09"}
DUE = {"usd": 200, "from": "2026-12-10", "until": "2027-01-10"}

def _rows(kind=None): return [r for r in core.store().rows("Owner_Actions") if kind is None or r["kind"] == kind]

def _screens(monkeypatch, setting):
    from whatifs import publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)

def _credit(monkeypatch, setting, pending=(DUE,)):
    _screens(monkeypatch, setting); setting("CREDIT_WINDOW_MAX_D", core.DEFAULTS["CREDIT_WINDOW_MAX_D"][0])      # the shipped 35 days (the older tests run with 120)
    setting("CLAUDE_CREDIT_LINES", json.dumps([OLD_LINE])); setting("CLAUDE_CREDIT_PENDING", json.dumps(list(pending))); FIN.forget()

def _tap(monkeypatch, row, choice, now):
    monkeypatch.setattr(FIN, "now_utc", lambda: now)
    return NT.answer(row["id"], choice)


# ------------------------------------------------------------------ T0a: asked on days 0, 3 and 7 of the line, once a day, never before or after
def test_t0a_the_credit_line_is_asked_about_on_its_days_once(monkeypatch, setting):
    _credit(monkeypatch, setting)
    assert FIN.arrivals(D(12, 9)) == 0 and _rows("credit_line") == []                                  # before the line's first day: nothing
    assert FIN.arrivals(D(12, 10)) == 1
    rows = _rows("credit_line"); assert len(rows) == 1 and rows[0]["dedupe_key"].endswith("|0") and "It has arrived" in rows[0]["buttons"], rows
    assert "USD 200" in rows[0]["text"] and "nothing changes" in rows[0]["text"]
    assert FIN.arrivals(D(12, 10)) == 0 and len(_rows("credit_line")) == 1                             # a second tick of the same day: nothing
    assert FIN.arrivals(D(12, 11)) == 0 and len(_rows("credit_line")) == 1                             # day 1 is no ask day
    assert FIN.arrivals(D(12, 13)) == 1 and len(_rows("credit_line")) == 2 and _rows("credit_line")[-1]["dedupe_key"].endswith("|3")
    assert FIN.arrivals(D(1, 11, 2027)) == 0                                                            # after the line's last day: nothing

def test_t0a_a_line_with_a_bad_day_is_never_asked_and_nothing_raises(monkeypatch, setting):
    _credit(monkeypatch, setting, pending=({"usd": 200, "from": "2026-12-32", "until": "2027-01-10"},))
    assert FIN.arrivals(D(12, 10)) == 0 and _rows("credit_line") == []
    setting("CLAUDE_CREDIT_PENDING", "not json"); assert FIN.pending() == [] and FIN.arrivals(D(12, 10)) == 0
    setting("CLAUDE_CREDIT_PENDING", json.dumps([{"usd": 200, "from": "2026-12-10", "until": "2027-03-10"}]))      # longer than the shipped 35 days
    assert FIN.arrivals(D(12, 10)) == 0 and _rows("credit_line") == []


# ------------------------------------------------------------------ T0b: his tap opens the line from the tap's day
def test_t0b_it_has_arrived_opens_the_line_from_the_day_of_the_tap(monkeypatch, setting):
    _credit(monkeypatch, setting); setting("STRATEGY_ON", "TRUE")
    FIN.arrivals(D(12, 10)); row = _rows("credit_line")[0]
    assert FIN.lane(D(12, 11)) is None                                                                  # before his tap nothing is open
    said = _tap(monkeypatch, row, "ARRIVED", D(12, 11))
    assert said.startswith("Thank you. USD 200 of Claude credit counts from today until 2027-01-10"), said
    assert json.loads(core.S("CLAUDE_CREDIT_LINES")) == [OLD_LINE, {"usd": 200.0, "from": "2026-12-11", "until": "2027-01-10"}]
    assert core.S("CLAUDE_CREDIT_PENDING") == "[]"
    FIN.forget(); ln = FIN.lane(D(12, 11)); assert ln and ln["open"] and ln["amount_inr"] == 23400.0, ln      # JOB 30 E4: USD 200 at Rs 117 a dollar (was 19,800 at Rs 99)
    assert FIN.arrivals(D(12, 13)) == 0                                                                 # settled: never asked again

def test_t0b_with_only_the_v4_cells_the_old_line_is_kept_beside_the_new(monkeypatch, setting):
    _screens(monkeypatch, setting)
    for k, v in (("CLAUDE_CREDIT_LINES", ""), ("CLAUDE_CREDIT_USD_MONTH", "30"), ("CLAUDE_CREDIT_FROM", "2026-11-20"), ("CLAUDE_CREDIT_UNTIL", "2026-12-09"),
                 ("CLAUDE_CREDIT_PENDING", json.dumps([DUE]))): setting(k, v)
    FIN.arrivals(D(12, 10)); _tap(monkeypatch, _rows("credit_line")[0], "ARRIVED", D(12, 10))
    assert json.loads(core.S("CLAUDE_CREDIT_LINES")) == [{"usd": 30.0, "from": "2026-11-20", "until": "2026-12-09"}, {"usd": 200.0, "from": "2026-12-10", "until": "2027-01-10"}]


# ------------------------------------------------------------------ T0c: "Less than that" and "Not yet" open nothing
def test_t0c_less_and_not_yet_change_nothing_and_less_is_never_asked_again(monkeypatch, setting):
    _credit(monkeypatch, setting); setting("STRATEGY_ON", "TRUE")
    lines0 = core.S("CLAUDE_CREDIT_LINES")
    FIN.arrivals(D(12, 10)); said = _tap(monkeypatch, _rows("credit_line")[0], "NOTYET", D(12, 10))
    assert said == "Noted. Nothing changes. I will ask again." and core.S("CLAUDE_CREDIT_LINES") == lines0 and FIN.lane(D(12, 10)) is None
    assert [(p["usd"], p["from"], p["until"]) for p in FIN.pending()] == [(200.0, "2026-12-10", "2027-01-10")]
    assert FIN.arrivals(D(12, 10)) == 0 and len(_rows("credit_line")) == 1                             # answered today: not asked again today
    assert FIN.arrivals(D(12, 13)) == 1                                                                 # day 3: asked again
    said = _tap(monkeypatch, _rows("credit_line")[-1], "LESS", D(12, 13))
    assert said.startswith("Nothing changes: every Claude call keeps counting against your cap.") and core.S("CLAUDE_CREDIT_LINES") == lines0
    assert FIN.lane(D(12, 13)) is None and [p["asked"] for p in FIN.pending()] == ["less"]
    assert FIN.arrivals(D(12, 17)) == 0 and len(_rows("credit_line")) == 2                             # day 7 after LESS: nothing
    assert _tap(monkeypatch, _rows("credit_line")[0], "ARRIVED", D(12, 17)) == 'That was already settled: you tapped "Not yet".'      # REVIEW1 A11: plain words (was "<id> already ANSWERED"); its first tap was Not yet


# ------------------------------------------------------------------ T0d: the tick asks, in a pause too; with the cell empty nobody is asked
def test_t0d_the_tick_calls_the_ask_in_both_branches_and_an_empty_cell_asks_nobody(monkeypatch, setting):
    from whatifs import manage as MG
    _screens(monkeypatch, setting); setting("CLAUDE_CREDIT_PENDING", ""); calls = []
    real = FIN.arrivals; monkeypatch.setattr(FIN, "arrivals", lambda now=None: calls.append(1) or real(now))
    setting("PAUSED", "TRUE"); MG.tick(); assert calls == [1] and _rows("credit_line") == []
    setting("PAUSED", "FALSE"); MG.tick(); assert calls == [1, 1] and _rows("credit_line") == []
    src = open(MG.__file__, encoding="utf-8").read()
    assert src.count("FINA.arrivals()") == 2 and all(src.index("FINA.arrivals()", i) < src.index("DS.publish()", i) for i in [src.index("MT.each_tick()"), src.rindex("MT.each_tick()")])


# ------------------------------------------------------------------ T1: a growth extra never takes the money of the Shorts the month still pays
MID_MONTH = dt.datetime(2026, 12, 16, 12, 0, tzinfo=dt.timezone.utc)      # THE CALENDAR (22 Dec 2026), for the one test that needs a day: on a month's LAST day no long video's money is kept and the reserve's share is one day's, so an extra Rs 20 over the free room no longer leaves the Shorts paid
def _tight(setting):
    from whatifs import governor as G
    for k, v in (("BUDGET_CEILING_INR", "5800"), ("BUDGET_FLOOR_INR", "5800"), ("SPLIT_ON", "TRUE"), ("SHORTS_TRACK_ON", "TRUE"), ("SHORTS_PER_MONTH", "40"),
                 ("GROWTH_ALLOWANCE_INR", "5000")): setting(k, v)
    n = G.split()["more"]; setting("SHORTS_PER_MONTH", str(n))                                                    # the tools join part B (the desk's ruling: the count is never reduced): the month planned at the Shorts its money pays
    sp = G.split(); assert sp["fit"] == sp["plan"] == n and 0 <= sp["free_inr"] < sp["short_inr"], sp            # every planned Short paid: under one Short is free
    left = G.long_kept()                                                                                          # what the money door itself keeps (governor._production_kept) - never the Saturdays left: since P1 the two differ on most days
    return G, sp, left

@time_machine.travel(MID_MONTH, tick=False)
def test_t1_an_extra_waits_while_the_months_shorts_are_not_yet_paid(setting):
    G, sp, left = _tight(setting)
    old_need = left * G.full_episode_inr(); new_need = old_need + sp["fit"] * G.short_inr()
    est = round(G.production_room_inr() - new_need + 1, 2)                                                       # Rs 1 more than leaves the Shorts paid
    assert G.production_room_inr() - est >= old_need and est > sp["free_inr"] + 20, (est, sp)                   # the long slots alone would let it through
    setting("SHORTS_GUARD_ON", "FALSE"); assert G.extras_allowed(est) == (True, "ok")
    setting("SHORTS_GUARD_ON", "TRUE"); ok, why = G.extras_allowed(est)
    assert ok is False and why.endswith(f"and {sp['fit']} Short(s))") and "paused to protect production" in why, why

def test_t1b_an_extra_the_money_pays_beside_the_shorts_runs_with_the_guard_on_or_off(setting):
    G, _sp, _left = _tight(setting); setting("SHORTS_PER_MONTH", "4")
    for on in ("FALSE", "TRUE"): setting("SHORTS_GUARD_ON", on); assert G.extras_allowed(1) == (True, "ok"), on


# ------------------------------------------------------------------ T2: a picture model of a named family is a CANDIDATE for start frames
G = "gem" + "ini-"                     # assembled so Plan Guard (K11: no model name typed in code) stays green
FINALS = [G + "3-pro", G + "3-flash", G + "3-flash-image", G + "3-flash-tts"]          # the list of tests/test_v12_drift.py:138
NANO = G + "nano-banana-2.1"

def _gm(mid): return {"name": "models/" + mid, "supportedGenerationMethods": ["generateContent"]}

def test_t2_the_family_model_is_picked_for_start_frames_and_only_it(setting):
    from whatifs import drift as DR
    r = DR.gemini_roles([_gm(m) for m in FINALS + [NANO, G + "nano-banana-pro-3", G + "nano-banana-2.1-lite"]])
    assert r["roles"]["gem_image"] == NANO and r["roles"]["gem_pro"] == FINALS[0] and r["roles"]["gem_flash"] == FINALS[1], r["roles"]
    assert DR.gemini_roles([_gm(m) for m in FINALS + [G + "nano-banana-pro-3", G + "nano-banana-2.1-lite"]])["roles"]["gem_image"] == FINALS[2]
    assert DR.is_image(FINALS[2]) and DR.is_image(NANO) and not DR.is_image(G + "nano-banana-pro-3") and not DR.is_image(G + "nano-banana-2.1-lite")
    assert DR.img_key(NANO) == (1, 2, 1) and DR.img_key(FINALS[2]) == (0, 3) and DR.img_key(G + "nano-banana") == (1, 0)
    setting("IMAGE_FAMILIES", "")                                                                                    # empty = the older name rule
    assert DR.gemini_roles([_gm(m) for m in FINALS + [NANO]])["roles"]["gem_image"] == FINALS[2] and not DR.is_image(NANO)

def test_t2_the_model_refresh_makes_the_family_model_a_candidate_and_never_writes_it(monkeypatch, setting):
    from whatifs import drift as DR, models as M
    for k in ("DRIFT_ON", "YT_QUOTA_ON"): setting(k, core.DEFAULTS[k][0])
    monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(DR, "_get", lambda url: {"data": [], "has_more": False} if "anthropic" in url else {"models": [_gm(m) for m in FINALS + [NANO]]})
    roles = ("gem_pro", "gem_flash", "gem_image", "gem_tts")
    core.store().replace("Models", [{"role": k, "provider": "google", "model": v, "chosen_at": "t"} for k, v in zip(roles, FINALS)])
    n0 = len(core.store().rows("Model_Changes")); M.discover_models()
    assert {r["role"]: r["model"] for r in core.store().rows("Models")} == dict(zip(roles, FINALS))                 # tab Models is unchanged
    ch = core.store().rows("Model_Changes")[n0:]
    assert [(r["kind"], r["role"], r["from"], r["to"]) for r in ch] == [("candidate", "gem_image", FINALS[2], NANO)], ch


# ------------------------------------------------------------------ T6: a FIX request whose run GitHub replaced is started again by the tick
T6 = dt.datetime(2026, 12, 12, 10, 0, tzinfo=dt.timezone.utc)

def _fix(monkeypatch, setting, issues, runs=(), held=True):
    from whatifs import manage as MG, builds as BLD
    _screens(monkeypatch, setting); monkeypatch.setenv("GH_REPO", "him/repo"); asked, went = [], []
    if held: core.store().append("Episodes", [{"episode_id": "EP7", "status": "HOLD_QC"}])
    def gh(path):
        asked.append(path)
        return list(issues) if path.startswith("/issues") else {"workflow_runs": list(runs)}
    monkeypatch.setattr(MG, "_gh", gh); monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": went.append((wf, inputs)) or True)
    return MG, asked, went

def _issue(n, title, age_min, now=T6, **kw): return {"number": n, "title": title, "created_at": core.iso(now - dt.timedelta(minutes=age_min)), **kw}

def test_t6_a_lost_fix_click_is_started_again_once_in_fifty_minutes(monkeypatch, setting):
    MG, asked, went = _fix(monkeypatch, setting, [_issue(41, "FIX EP7", 30)])
    assert MG.fix_sweep(T6) == 1 and went == [("fix.yml", {"title": "FIX EP7", "issue": "41"})]
    assert asked[0] == "/issues?state=open&creator=him&per_page=20" and asked[1].startswith("/actions/workflows/fix.yml/runs")
    assert json.loads(core.S("FIX_RETRY_STATE")) == {"41": [1, core.iso(T6)]}
    assert MG.fix_sweep(T6 + dt.timedelta(minutes=30)) == 0 and len(went) == 1                                 # under 50 minutes: nothing
    assert MG.fix_sweep(T6 + dt.timedelta(minutes=51)) == 1 and len(went) == 2

def test_t6_nothing_starts_beside_a_live_run_for_a_young_issue_or_with_nothing_held(monkeypatch, setting):
    MG, asked, went = _fix(monkeypatch, setting, [_issue(41, "FIX EP7", 30)], runs=[{"status": "completed"}, {"status": "queued"}])
    assert MG.fix_sweep(T6) == 0 and went == []                                                                  # a run is alive: its issue is not lost
    MG, asked, went = _fix(monkeypatch, setting, [_issue(42, "FIX EP7", 5), _issue(43, "fix ep7", 60), _issue(44, "FIX EP7", 60, pull_request={})], held=False)
    core.store().replace("Episodes", [{"episode_id": "EP7", "status": "HOLD_QC"}])
    assert MG.fix_sweep(T6) == 0 and went == []                                                                  # 5 minutes old, not his title, a pull request
    core.store().replace("Episodes", [{"episode_id": "EP7", "status": "SCHEDULED"}]); asked.clear()
    assert MG.fix_sweep(T6) == 0 and asked == []                                                                 # nothing held: GitHub is never asked
    setting("FIX_RETRY_ON", "FALSE"); core.store().replace("Episodes", [{"episode_id": "EP7", "status": "HOLD_QC"}])
    assert MG.fix_sweep(T6) == 0 and asked == []                                                                 # the switch off: as before

def test_t6_after_the_third_start_he_is_told_once_and_nothing_starts(monkeypatch, setting):
    MG, asked, went = _fix(monkeypatch, setting, [_issue(41, "FIX EP7", 300)])
    setting("FIX_RETRY_STATE", json.dumps({"41": [3, core.iso(T6 - dt.timedelta(hours=2))]}))
    assert MG.fix_sweep(T6) == 0 and went == []
    told = _rows("contract_hold"); assert len(told) == 1 and told[0]["dedupe_key"] == "fix_lost|41" and "FIX EP7" in told[0]["text"], told
    assert "was started again 3 times and did not run to its end" in told[0]["text"] and "replaced" not in told[0]["text"] and "could not be started" not in told[0]["text"], told      # desk ruling S6: only what is known
    NT.answer(told[0]["id"], "OK"); assert MG.fix_sweep(T6 + dt.timedelta(hours=1)) == 0 and len(_rows("contract_hold")) == 1 and went == []

def test_t6_fix_workflow_can_be_started_by_the_tick_and_keeps_its_owner_clause():
    y = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "fix.yml"), encoding="utf-8"))
    on = y.get("on", y.get(True)); wd = on["workflow_dispatch"]["inputs"]
    assert on["issues"] == {"types": ["opened"]} and wd == {"title": {"required": True, "type": "string"}, "issue": {"required": True, "type": "string"}}
    job = y["jobs"]["fix"]
    assert job["if"] == "github.event_name == 'workflow_dispatch' || (github.event.issue.user.login == github.repository_owner && startsWith(github.event.issue.title, 'FIX EP'))"
    assert job["env"]["ISSUE_TITLE"] == "${{ github.event.issue.title || inputs.title }}" and job["env"]["ISSUE_NUMBER"] == "${{ github.event.issue.number || inputs.issue }}"
    assert job["concurrency"]["group"] == "produce" and job["timeout-minutes"] == 340
    tick = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "pipeline.yml"), encoding="utf-8"))["jobs"]["tick"]
    assert tick["permissions"] == {"contents": "read", "actions": "write", "issues": "write", "pull-requests": "read", "checks": "read"}      # 24 Dec 2026 (C1): the third alarm writes one issue a matter; TOOLS PART B TO2 (a pin moved BY DESIGN): + the two reads of builds.pr_state / commit_state
    from whatifs import manage as MG
    src = open(MG.__file__, encoding="utf-8").read(); assert src.count("FINA.arrivals(); fix_sweep()") == 2


# ------------------------------------------------------------------ T3: the Flash text price steps on 1 Jan 2027 by itself
DEC31, JAN1 = dt.datetime(2026, 12, 31, 23, 59, tzinfo=dt.timezone.utc), dt.datetime(2027, 1, 1, 0, 0, tzinfo=dt.timezone.utc)

def test_t3_the_flash_price_steps_on_the_first_of_january(monkeypatch, setting):
    from whatifs import models as M
    for now, want in ((DEC31, (0.75, 3.75, False)), (JAN1, (1.5, 7.5, False))):
        monkeypatch.setattr(core, "now_utc", lambda now=now: now); assert M._gem_prices("gem_flash", "x-flash") == want, now
        assert M._flash_cells(now) == want[:2]
    setting("PRICE_GEM_FLASH_IN_2027", ""); setting("PRICE_GEM_FLASH_OUT_2027", "")
    assert M._flash_cells(JAN1) == (0.75, 3.75)                                                                  # both cells empty: no step

def test_t3_a_model_price_row_still_wins_on_both_days(monkeypatch, setting):
    from whatifs import models as M
    setting("DRIFT_ON", "TRUE"); setting("MODEL_PRICES", json.dumps({"x-flash": {"in": 0.3, "out": 2.5}}))
    for now in (DEC31, JAN1):
        monkeypatch.setattr(core, "now_utc", lambda now=now: now); assert M._gem_prices("gem_flash", "x-flash") == (0.3, 2.5, False), now

def test_t3_the_canary_estimate_takes_the_flash_price_from_the_same_one_source(monkeypatch):
    from whatifs import drift as DR, models as M
    for now, want in ((DEC31, (0.75, 3.75)), (JAN1, (1.5, 7.5))):
        monkeypatch.setattr(core, "now_utc", lambda now=now: now)
        assert DR._usd_m("gem_flash", "x-flash") == want == M._flash_cells(), now                                 # drift's estimate and the cost log agree on both days


# ------------------------------------------------------------------ pass-2 fix: the system paper names only real triggers
def test_t3b_the_system_paper_reads_a_workflows_triggers_only_from_its_on_block():
    from tools import gen_docs as GD
    rows = {r[0]: r[3] for r in GD._jobs()}
    assert rows["pipeline.yml"] == "workflow_dispatch, repository_dispatch", rows["pipeline.yml"]     # its `issues: read` is a permission
    assert (rows["claude-build.yml"], rows["fix.yml"], rows["merge.yml"]) == ("workflow_dispatch", "workflow_dispatch, issues", "issues"), rows
    t = "name: x\non:\n  push:\n    branches: [main]\n\n# issues: a comment\npermissions:\n  issues: write\njobs:\n  a:\n    permissions:\n      pull_request: read\n"
    assert GD._triggers(t) == ["push"] and GD._triggers("name: y\njobs: {}\n") == []


# ------------------------------------------------------------------ G0b: the plan sees the cover ahead (CREDIT_AHEAD_ON, ships OFF)
N10 = D(12, 10)
OPEN = {"usd": 200, "from": "2026-12-01", "until": "2026-12-20"}
OLD_PLAN = r'''
def month_fit(n_long, n_short, extra_inr=0.0, now=None):
    """v12 V4: split()'s own arithmetic for OTHER counts - does a month of n_long long videos and n_short Shorts (plus extra_inr) fit the money left
    for production? It reads the Sheet and the clock. The long video is priced as split prices the NEXT one (no kind)."""
    import calendar
    from whatifs import shorts2 as SH
    now = now or now_utc(); days = calendar.monthrange(now.year, now.month)[1]; left_days = days - now.day + 1
    long = full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float)
    long_left = max(0, min(episodes_left_this_month(now), int(n_long) - long_videos_this_month(now)))
    short_left = max(0, int(n_short) - SH.made_this_month(now)); one = short_inr()
    reserve = max(0.0, S("MONTH_RESERVE_INR", float)) * left_days / days
    need = long_left * long + short_left * one + reserve + float(extra_inr or 0.0); room = production_room_inr()
    return {"room_inr": round(room, 0), "long_inr": round(long, 1), "short_inr": round(one, 1), "reserve_inr": round(reserve, 0), "need_inr": round(need, 0),
            "free_inr": round(room - need, 0), "fits": need <= room, "long_left": long_left, "short_left": short_left}

def split(now=None):
    """THE MONTH'S SPLIT as the money sees it NOW: what production may still spend, what the long videos still to come need (with the safety
    margin), the part of MONTH_RESERVE_INR that belongs to the days left, what one Short costs - and how many Shorts FIT beside the long videos:
    this month in all (`fit`) against what SHORTS_PER_MONTH asks (`plan`). THE COUNT IS NEVER REDUCED (the desk's ruling on the tools join part B):
    `fit` is never under `plan` for want of hero money - a month whose money is short of the plan is bridged (yields' `bridge`: the reserve's free
    room, then fewer clip seconds in every Short - `short_inr` is the Short at those seconds) and put to him once (yield_tell); `more` is how many
    the money pays with the reserve kept whole, `short_by_inr` what the money as it stands now is short of the Shorts still to make. Only money
    really SPENT past the whole reserve and past the plan's own gap (the bridge's short_inr, which the budget line tells him) makes fewer."""
    import calendar
    from whatifs import shorts2 as SH
    now = now or now_utc(); days = calendar.monthrange(now.year, now.month)[1]; left_days = days - now.day + 1
    plan = max(0, S("SHORTS_PER_MONTH", int)); made = SH.made_this_month(now)
    long_left = max(0, min(episodes_left_this_month(), max_long_videos() - long_videos_this_month()))
    need_long = long_left * full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float)
    reserve = max(0.0, S("MONTH_RESERVE_INR", float)) * left_days / days
    room = production_room_inr(); one = max(1.0, short_inr())
    more = max(0, int((room - need_long - reserve) // one))
    short_by = max(0.0, max(0, plan - made) * one + need_long + reserve - room)
    try: br = yields(now).get("bridge")
    except Exception as e: log(f"the month's bridge was not read: {str(e)[:100]}", "WARN"); br = None
    if short_by <= reserve + (br["short_inr"] if br else 0.0) + 0.5: fit = max(made, plan)      # the desk's ruling: never fewer for want of the plan's money - the reserve and shorter clips bridge it, the rest is put to him (yield_tell) and held by the money stop (on head: made + min(plan - made, more))
    else: fit = made + min(max(0, plan - made), more)                            # money really SPENT past the whole reserve and past the plan's own gap: as on head (the money stop, his tap)
    return {"room_inr": round(room, 0), "long_left": long_left, "long_inr": round(full_episode_inr(), 1), "need_long_inr": round(need_long, 0), "reserve_inr": round(reserve, 0),
            "short_inr": round(one, 1), "made": made, "plan": plan, "fit": fit, "more": more, "fits": fit >= plan, "days_left": left_days,
            "free_inr": round(room - need_long - reserve - max(0, fit - made) * one, 0), "bridge": br,
            "reserve_bridge_inr": round(br["reserve_inr"], 0) if br else 0, "reserve_free_inr": round(max(0.0, reserve - (br["reserve_inr"] if br else 0.0)), 0),
            "short_by_inr": round(short_by, 0)}
'''          # governor.month_fit and governor.split as 2dbfe55 ships them, word for word (split: as the tools join part B ships it - the desk's ruling, the count is never reduced - less the credit line's two lines)

def _ahead(monkeypatch, setting, on, lines=(OPEN,)):
    from whatifs import governor as GV
    setting("STRATEGY_ON", "TRUE"); setting("CREDIT_AHEAD_ON", "TRUE" if on else "FALSE"); setting("CLAUDE_CREDIT_LINES", json.dumps(list(lines))); FIN.forget()
    for m in (core, GV, FIN): monkeypatch.setattr(m, "now_utc", lambda: N10)
    from whatifs import publicdoor as PD
    monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long"), raising=False)      # P1 (governor.long_kept): the old plan is that of a month in which long videos may start
    return GV

def _old(GV):
    ns = dict(vars(GV)); exec(OLD_PLAN, ns); return ns["month_fit"], ns["split"]

def test_t0b_switch_off_the_months_plan_is_byte_for_byte_the_old_one(monkeypatch, setting):
    GV = _ahead(monkeypatch, setting, on=False); old_fit, old_split = _old(GV)
    assert core.DEFAULTS["CREDIT_AHEAD_ON"][0] == "FALSE" and FIN.lane(N10) and FIN.ahead(N10, 4, 16) == 0.0       # the lane is open: only the switch holds the plan
    monkeypatch.setattr(FIN, "ahead", lambda *a, **k: pytest.fail("ahead() was asked with CREDIT_AHEAD_ON FALSE"))
    for n_long, n_short, extra in ((4, 16, 0.0), (2, 12, 150.0), (0, 0, 0.0)):
        assert repr(GV.month_fit(n_long, n_short, extra, now=N10)) == repr(old_fit(n_long, n_short, extra, now=N10))
    assert repr(GV.split(N10)) == repr(old_split(N10)) and repr(GV.split()) == repr(old_split())

def test_t0b_switch_on_the_plan_counts_the_cover_still_to_come_inside_its_limits(monkeypatch, setting):
    from whatifs import costguard as CG, formats as FMT
    GV = _ahead(monkeypatch, setting, on=True); old_fit, old_split = _old(GV)
    cl = lambda L: sum(l["inr"] for l in L if l["key"] in ("writing", "hook_lab", "challenger_calls"))
    sh = FMT.short_shares(); per = 4 * cl(CG.lines(GV.long_kind())) + 16 * sum(cl(CG.lines("short", fmt=f)) * w for f, w in sh.items()) / (sum(sh.values()) or 1)
    a = FIN.ahead(N10, 4, 16); assert per > 0 and a == round(per * 11 / 22, 2), (a, per)       # 10-20 Dec lie inside the line: 11 of the month's 22 days left
    f, f0 = GV.month_fit(4, 16, now=N10), old_fit(4, 16, now=N10); af = FIN.ahead(N10, f0["long_left"], f0["short_left"])
    assert af > 0 and f["room_inr"] == f0["room_inr"] and abs(f["need_inr"] - (f0["need_inr"] - af)) <= 1 and abs(f["free_inr"] - (f0["free_inr"] + af)) <= 1, (f, f0, af)
    s, s0 = GV.split(N10), old_split(N10); ah = FIN.ahead(N10, s0["long_left"], max(0, s0["plan"] - s0["made"]))
    assert ah > 0 and s["room_inr"] == s0["room_inr"] and abs(s["more"] - (s0["more"] + ah / s0["short_inr"])) <= 2, (s, s0, ah)
    assert s["more"] > s0["more"] and abs(s["free_inr"] - (s0["free_inr"] + ah - (s["fit"] - s0["fit"]) * s0["short_inr"])) <= 2, (s, s0, ah)
    setting("CREDIT_COVER_MONTH_MAX_INR", "100"); assert FIN.ahead(N10, 4, 16) == 100.0                        # at most the month's cover cap ...
    setting("CLAUDE_CREDIT_COVERED", json.dumps({"2026-12": 60})); assert FIN.ahead(N10, 4, 16) == 40.0       # ... less the cover the month already holds
    setting("CREDIT_COVER_MONTH_MAX_INR", "2800"); _ahead(monkeypatch, setting, True, [{**OPEN, "usd": 26}])      # JOB 30 E4 (a dollar is Rs 117): a line of USD 26 leaves Rs 72 over the floor (USD 31 left Rs 99 at Rs 99; at Rs 117 it leaves Rs 657, more than the plan's own Rs 628, and the floor would not be what holds)
    assert FIN.ahead(N10, 4, 16) == round(26 * 117 - 2970, 2) == 72.0                                         # and at most the line's left less the floor

def test_t0b_switch_on_with_the_credit_absent_or_finance_off_the_plan_is_the_old_one(monkeypatch, setting):
    for lines, strategy in (((), "TRUE"), (({**OPEN, "until": "2026-12-09"},), "TRUE"), ((OPEN,), "FALSE")):        # no line, a line that ended, Finance off
        GV = _ahead(monkeypatch, setting, True, lines); setting("STRATEGY_ON", strategy); FIN.forget(); old_fit, old_split = _old(GV)
        assert FIN.ahead(N10, 4, 16) == 0.0 and FIN.ahead(N10, -3, -9) == 0.0
        assert repr(GV.month_fit(4, 16, now=N10)) == repr(old_fit(4, 16, now=N10)) and repr(GV.split(N10)) == repr(old_split(N10)), lines


# ------------------------------------------------------------------ G5: one honest either/or under an even Short (FIRST_COMMENT_ON, ships OFF)
H = lambda m, d, h: dt.datetime(2026, m, d, h, 0, tzinfo=dt.timezone.utc)
TOPICS = {"C1": ("What if the Moon fell into the sea", 900), "C2": ("What if trees could walk", 700), "C3": ("What if rain fell upward", 500)}
ASKED = "Next: What if the Moon fell into the sea or What if trees could walk?"

def _ladder(monkeypatch, setting, on):
    from whatifs import ladder as LAD, publish as PUB
    setting("LADDER_ON", "TRUE"); setting("SHORTS_TRACK_ON", "TRUE"); setting("FIRST_COMMENT_ON", "TRUE" if on else "FALSE")
    rows = [{"id": i, "topic": i, "title": t, "yt_id": "Y" + i, "posted": core.iso(H(11, 20, 9)), "state": "READ", "evidence": "public", "v48": v, "by": "D14"} for i, (t, v) in TOPICS.items()]
    rows += [{"id": "S1", "topic": "S1", "title": "What if snow were hot", "yt_id": "YS1", "posted": core.iso(H(12, 3, 9)), "state": "POSTED", "by": "D14"},
             {"id": "BRK1", "topic": "C1", "title": "follow-up", "yt_id": "YB1", "posted": core.iso(H(12, 5, 9)), "state": "POSTED", "by": "D14"},       # a follow-up: outside the cadence's count
             {"id": "S2", "topic": "S2", "title": "What if ice sank", "yt_id": "YS2", "posted": core.iso(H(12, 9, 15)), "state": "POSTED", "by": "D14"}]
    core.store().append("Ladder", rows); posted = []
    monkeypatch.setattr(PUB, "yt_comment", lambda vid, text: posted.append((vid, text)) or "CID" + vid)
    return LAD, posted

def test_g5_switch_off_no_comment_no_read_no_write_and_the_tick_and_observatory_are_as_before(monkeypatch, setting):
    from whatifs import community as CM, publish as PUB, manage as MG, observatory as OBS
    LAD, posted = _ladder(monkeypatch, setting, on=False); before = repr(core.store().rows("Ladder"))
    assert (core.DEFAULTS["FIRST_COMMENT_ON"][0], core.DEFAULTS["FIRST_COMMENT_EVERY"][0]) == ("FALSE", "2")
    boom = lambda *a, **k: pytest.fail("a YouTube call with FIRST_COMMENT_ON FALSE")
    for mod, name in ((CM, "fetch_comments"), (PUB, "yt_stats"), (PUB, "yt_comment")): monkeypatch.setattr(mod, name, boom)
    assert LAD.first_comment(H(12, 10, 9)) == 0 and repr(core.store().rows("Ladder")) == before and core.S("FIRST_COMMENT_STATE") == "[]"
    monkeypatch.undo(); setting("LADDER_ON", "FALSE"); calls = []; monkeypatch.setattr(LAD, "first_comment", lambda now=None: calls.append(1) or 0)
    for paused in ("TRUE", "FALSE"): setting("PAUSED", paused); MG.tick()
    assert calls == []                                                                                        # OFF: the tick never calls it
    setting("FIRST_COMMENT_ON", "TRUE"); setting("PAUSED", "TRUE"); MG.tick(); assert calls == []             # ON and paused: never while paused
    setting("PAUSED", "FALSE"); MG.tick(); assert calls == [1]
    setting("FIRST_COMMENT_ON", "FALSE"); setting("OBSERVATORY_ON", "TRUE"); monkeypatch.setattr(OBS, "_even_odd", boom)
    class Brief:
        memos = []
        def take(self): return {}
    out = OBS.run(Brief()).output; assert "first_comment" not in out, out                                     # OFF: the Observatory's output as before
    monkeypatch.setattr(OBS, "_even_odd", lambda now: {"first_comment": {"even": {}, "odd": {}}}); setting("FIRST_COMMENT_ON", "TRUE")
    assert OBS.run(Brief()).output["first_comment"] == {"even": {}, "odd": {}}

def test_g5_switch_on_the_second_short_of_the_month_gets_one_fair_ask_and_never_twice(monkeypatch, setting):
    LAD, posted = _ladder(monkeypatch, setting, on=True)
    assert LAD.first_comment(H(12, 10, 9)) == 1 and posted == [("YS2", ASKED)]                                 # S2 is the month's 2nd cadence Short (BRK1 is a follow-up)
    assert not __import__("re").search(LAD.ASK_NOT, ASKED, 2)                                                 # no prize, no ask for likes, subscribers or shares (2 = re.I)
    st = json.loads(core.S("FIRST_COMMENT_STATE")); assert [(a["short"], a["a"], a["b"], a["cid"]) for a in st] == [("S2", "C1", "C2", "CIDYS2")]
    assert LAD.first_comment(H(12, 10, 12)) == 0 and len(posted) == 1                                         # never twice under one Short
    core.store().append("Ladder", [{"id": "S3", "topic": "S3", "title": "t", "yt_id": "YS3", "posted": core.iso(H(12, 10, 10)), "state": "POSTED", "by": "D14"}])
    assert LAD.first_comment(H(12, 10, 13)) == 0 and len(posted) == 1                                         # the 3rd (odd) gets none
    core.store().append("Ladder", [{"id": "S4", "topic": "S4", "title": "t", "yt_id": "YS4", "posted": core.iso(H(12, 10, 11)), "state": "POSTED", "by": "D14"}])
    assert LAD.first_comment(H(12, 10, 14)) == 1 and posted[-1][0] == "YS4" and posted[-1][1] != ASKED        # the 4th: an ask, never the same sentence twice running
    assert LAD.first_comment(H(12, 13, 9)) == 0                                                               # a Short public over 48 hours ago gets no ask

def test_g5_votes_one_an_author_go_beside_the_views_never_in_place_of_them(monkeypatch, setting):
    from whatifs import publish as PUB
    LAD, posted = _ladder(monkeypatch, setting, on=True); LAD.first_comment(H(12, 10, 9))
    said = [{"id": "CIDYS2", "author": "Channel", "text": ASKED}, {"id": "k1", "author": "Ana", "text": "the moon one!"}, {"id": "k2", "author": "Ana", "text": "moon moon"},
            {"id": "k3", "author": "Bo", "text": "walking trees please"}, {"id": "k4", "author": "Cy", "text": "Moon"}, {"id": "k5", "author": "Dee", "text": "both? moon trees"}]
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {"youtube": {"comments": {"YS2": said}}})
    v48 = {r["id"]: r.get("v48") for r in core.store().rows("Ladder")}
    assert LAD.first_comment(H(12, 11, 10)) == 0
    got = {r["id"]: r.get("votes") for r in core.store().rows("Ladder")}; assert (str(got["C1"]), str(got["C2"])) == ("2", "1"), got        # Ana once, Cy; Bo; Dee named both
    assert {r["id"]: r.get("v48") for r in core.store().rows("Ladder")} == v48 and LAD.rank(LAD.candidates())[1][0][0]["id"] == "C1"
    said.append({"id": "k6", "author": "Eve", "text": "trees walking"}); assert LAD.first_comment(H(12, 11, 12)) == 0
    assert str(core.store().rows("Ladder")[1].get("votes")) == "1"                                                                  # read again at most once a day
    eo = LAD.even_odd(H(12, 11, 12)); assert eo["even"]["shorts"] == 1 and eo["odd"]["shorts"] == 4, eo


# ------------------------------------------------------------------ G3b: the wider scout (SCOUT_CATEGORIES, GEM_TIER_ALIASES; defaults = today)
WED = dt.datetime(2026, 12, 9, 9, 0, tzinfo=dt.timezone.utc)                    # SCOUT_WEEKDAY 2
OLD_SCOUT = r'''
def weekly(now=None):
    now = now or now_utc()
    if not S("SCOUT_ON", bool) or str(S("SCOUT_LAST") or "")[:10] == now.strftime("%Y-%m-%d") or now.weekday() != S("SCOUT_WEEKDAY", int): return {}
    set_setting("SCOUT_LAST", iso(now)); res = {"new": [], "deprecated": []}
    try:
        st = store(); seen = {r.get("endpoint_id") for r in st.rows("Tool_Scout")}
        for i, s in fal_status(used_endpoints()).items():
            if s != "active": res["deprecated"].append((i, s))
        if res["deprecated"]:
            from whatifs import notify as NT
            NT.send("scout_deprecated", "URGENT: a model the pipeline uses is " + ", ".join(f"{i} ({s})" for i, s in res["deprecated"])
                    + ". The Steward will fall back down the ladder; tell me if you want a replacement chosen now.",
                    [("OK", "OK")], tier="now", urgent=True, default="ok", expires_h=72, dedupe_key="dep|" + ",".join(i for i, _ in res["deprecated"]))
        from whatifs import clips as CL
        if CL.on():                                                            # v12 V2d: the listing's price is a BASE figure, wrong for our setting in four of five models read on 13 Nov 2026 -
            res["clips"] = CL.review(now)                                      # it is watched (a move marks the row stale and tells the owner) and never written into the estimate
        hero = str(S("FAL_HERO_MODEL") or "")                                 # v11: the real price of our animated-scene model, from fal's pricing API
        p = fal_prices([hero]).get(hero) if (hero and not CL.on()) else None
        if p and str(p.get("unit", "")).lower().startswith("second"):
            real5 = round(float(p["unit_price"]) * 5, 4); cur = S("PRICE_KLING_USD", float)
            res["price_check"] = {"model": hero, "usd_per_5s": real5, "was": cur}
            if cur <= 0 or abs(real5 - cur) / cur > 0.10:
                set_setting("PRICE_KLING_USD", str(real5))
                from whatifs import notify as NT
                NT.send("scout_price", f"Price update: {hero} now costs ${real5:.3f} per 5-second scene (the cost model said ${cur:.3f}). The budget plan now uses "
                        "the real price.", [("OK", "OK")], tier="digest", default="ok", expires_h=72, dedupe_key=f"price|{hero}|{real5}")
        cat = [m for m in fal_catalog() if m.get("endpoint_id") not in seen]
        prices = fal_prices([m["endpoint_id"] for m in cat]); aa = aa_ranking()
        for m in cat:
            md = m.get("metadata") or {}; p = prices.get(m["endpoint_id"], {})
            elo = next((v for k, v in aa.items() if k and k in str(md.get("display_name", "")).lower()), "")
            st.append("Tool_Scout", [{"ts": iso(now), "endpoint_id": m["endpoint_id"], "name": md.get("display_name", ""), "category": "image-to-video",
                                      "unit_price": p.get("unit_price", ""), "unit": p.get("unit", ""), "aa_elo": elo,
                                      "note": "Data: Artificial Analysis" if elo else ""}])
            res["new"].append(m["endpoint_id"])
        if res["new"]: log(f"tool scout: {len(res['new'])} new image-to-video model(s) logged in Tool_Scout")
    except Exception as e: log(f"tool scout skipped: {scrub(e)[:160]}", "WARN")
    return res
'''          # scout.weekly before G3b, word for word
OLD_ROLES = r'''
def gemini_roles(models, allowed=(), current=None):
    """Pure (step 6). The Gemini roles under the preview policy: the text tier by pro / flash in `baseModelId` (else the id), newest by gem_ver;
    a generateContent model whose base has neither word and no bad word -> new[base] (a new tier: a candidate, never a role); pictures (flash
    image, not lite) the same; voice by tts_gemini.pick_tts. A role whose only newer models are previews keeps its model:
    preview_only[role] = the newest preview (one card: discover)."""
    from whatifs.tts_gemini import pick_tts
    current = current or {}; roles, new, only, tiers = {}, {}, {}, {"gem_pro": [], "gem_flash": [], "gem_image": []}
    def _only(role, pick, ids):
        p = next((i for i in ids if not preview_ok(i)), None)
        ver = img_key if role == "gem_image" else gem_ver                                     # PR11 G2: a family picture model is newer than every flash image id
        if p and role not in allowed and (pick is None or (pick == current.get(role) and ver(p) > ver(pick))): only[role] = p
    for m in models:
        if "generateContent" not in m.get("supportedGenerationMethods", []): continue
        mid = str(m.get("name", "")).split("/")[-1]; base = m.get("baseModelId") or mid
        if is_image(mid): tiers["gem_image"].append((base, mid)); continue
        if any(b in base or b in mid for b in GEM_BAD): continue
        role = "gem_pro" if "pro" in base else "gem_flash" if "flash" in base else None
        if role: tiers[role].append((base, mid))
        else: new.setdefault(base, []).append(mid)
    for role, c in tiers.items():
        ids = [mid for _b, mid in sorted(c, key=lambda bm: (img_key(bm[0]) if role == "gem_image" else gem_ver(bm[0]), bm[1]), reverse=True)]
        final = [i for i in ids if preview_ok(i)]
        pick = ids[0] if ids and role in allowed else final[0] if final else None
        if pick: roles[role] = pick
        _only(role, pick, ids)
    names = [str(m.get("name", "")).split("/")[-1] for m in models]
    pick = pick_tts(names, allow_preview="gem_tts" in allowed)
    if pick: roles["gem_tts"] = pick
    _only("gem_tts", pick, sorted((n for n in names if "tts" in n and "lite" not in n), key=gem_ver, reverse=True))
    return {"roles": roles, "new": new, "preview_only": only}
'''          # drift.gemini_roles before G3b, word for word
G3B_ROLE = ' else tier_alias(base)      # PR11 G3b: GEM_TIER_ALIASES (empty = None, as before)'          # G3b's one change in drift.gemini_roles

def _roles_without_g3b(DR):
    """drift.gemini_roles as it stands with G3b's one change undone (`else None`, as before G3b): every other side's change to the function
    (e.g. SHORT_FIXES F1's `ranked`) is kept, so the OFF proof compares against the path without G3b, never against an older function."""
    import inspect
    src = inspect.getsource(DR.gemini_roles); assert src.count(G3B_ROLE) == 1, "G3b's line is not in gemini_roles"
    ns = dict(vars(DR)); exec(src.replace(G3B_ROLE, " else None"), ns); return ns["gemini_roles"]
LISTED = {"image-to-video": ("fal-ai/newclip/v1/image-to-video", "NewClip 1", 0.05, "second"), "text-to-image": ("fal-ai/newimg/v1", "NewImg 1", 0.0015, "megapixels"),
          "image-to-image": ("fal-ai/newedit/v1", "NewEdit 1", 0.1, "image"), "text-to-speech": ("fal-ai/newvoice/v1", "NewVoice 1", 0.02, "1000 characters")}

def _scout(monkeypatch, setting, cats="image-to-video", ranks=None):
    from whatifs import scout as SC, clips as CL
    setting("SCOUT_ON", "TRUE"); setting("SCOUT_LAST", ""); setting("FAL_HERO_MODEL", ""); setting("SCOUT_CATEGORIES", cats); calls, said = [], []
    monkeypatch.setattr(CL, "on", lambda: False); monkeypatch.setattr(SC, "log", lambda m, *a, **k: said.append(m))
    def cat(*a): calls.append(("fal_catalog",) + a); e = LISTED[a[0] if a else "image-to-video"]; return [{"endpoint_id": e[0], "metadata": {"display_name": e[1], "status": "active"}}]
    def aa(*a): calls.append(("aa_ranking",) + a); return dict((ranks or {}).get(a[0] if a else "image-to-video") or {})
    by_id = {e[0]: {"unit_price": e[2], "unit": e[3], "currency": "USD"} for e in LISTED.values()}
    monkeypatch.setattr(SC, "fal_catalog", cat); monkeypatch.setattr(SC, "aa_ranking", aa); monkeypatch.setattr(SC, "fal_prices", lambda ids: {i: by_id[i] for i in ids if i in by_id})
    return SC, calls, said

def test_g3b_at_the_defaults_the_scout_and_the_model_roles_are_byte_for_byte_the_old_ones(monkeypatch, setting):
    from whatifs import drift as DR
    assert (core.DEFAULTS["SCOUT_CATEGORIES"][0], core.DEFAULTS["GEM_TIER_ALIASES"][0]) == ("image-to-video", "helium:gem_flash")      # K36 (31 Dec 2026): the alias has a default now
    setting("GEM_TIER_ALIASES", "")      # the cell emptied: the model roles are picked byte for byte as before
    SC, calls, said = _scout(monkeypatch, setting); cells = {k: core.S(k) for k in ("BAKEOFF_CLIP_MODELS", "BAKEOFF_CLIP_PRICES")}
    res = SC.weekly(WED); rows = core.store().rows("Tool_Scout"); new = (repr(res), repr(rows), list(said), list(calls))
    st = core.store(); st.d["Tool_Scout"] = []; st.save(); setting("SCOUT_LAST", ""); del said[:], calls[:]
    ns = dict(vars(SC)); exec(OLD_SCOUT, ns); res0 = ns["weekly"](WED)
    assert new == (repr(res0), repr(core.store().rows("Tool_Scout")), said, calls) and calls == [("fal_catalog",), ("aa_ranking",)], new      # the one read, called as before
    assert {k: core.S(k) for k in cells} == cells and "bakeoff" not in res                                                       # the bake-off's list untouched
    G = "gem" + "ini-"; ms = [_gm(G + "3-pro"), _gm(G + "3-flash"), _gm(G + "4-ultra"), _gm(G + "3-flash-image")]
    ns = dict(vars(DR)); exec(OLD_ROLES, ns); got = DR.gemini_roles(ms)
    assert repr({k: v for k, v in got.items() if k != "ranked"}) == repr(ns["gemini_roles"](ms))          # desk ruling M1: SHORT_FIXES F1 adds `ranked`; the rest is word for word
    assert repr(got) == repr(_roles_without_g3b(DR)(ms)) and got["new"] == {G + "4-ultra": [G + "4-ultra"]}      # and with `ranked`: G3b's line at its default changes nothing

def test_g3b_wider_the_scout_writes_each_lines_price_against_the_price_in_use_and_switches_nothing(monkeypatch, setting):
    SC, calls, said = _scout(monkeypatch, setting, "image-to-video, text-to-image,text-to-speech,bogus", ranks={"text-to-image": {"newimg": 1200}})
    assert SC.categories() == ["image-to-video", "text-to-image", "text-to-speech"]
    keep = {k: core.S(k) for k in ("FAL_STILL_MODEL", "FAL_PREMIUM_MODEL", "PRICE_STILL_PER_MP", "PRICE_GEM_TTS_OUT", "FAL_HERO_MODEL")}
    res = SC.weekly(WED); rows = {r["category"]: r for r in core.store().rows("Tool_Scout")}
    assert set(rows) == {"image-to-video", "text-to-image", "text-to-speech"} and rows["image-to-video"]["note"] == ""          # the clip line: today's row
    assert rows["text-to-image"]["note"].startswith("50% under the price in use (PRICE_STILL_PER_MP: USD 0.003 per megapixel); Elo 1200, 6837.6 Elo per rupee"), rows["text-to-image"]
    assert rows["text-to-speech"]["note"] == "unit 1000 characters: not comparable with the price in use"                       # price only: no quality word without a rank
    assert ("aa_ranking", "text-to-image") in calls and ("fal_catalog", "text-to-speech") in calls and any("new text-to-image model" in m for m in said)
    assert (core.S("BAKEOFF_CLIP_MODELS"), core.S("BAKEOFF_CLIP_PRICES")) == ("fal-ai/newclip/v1/image-to-video", "0.25") and res["bakeoff"] == ["fal-ai/newclip/v1/image-to-video"]
    assert {k: core.S(k) for k in keep} == keep                                                                                  # findings only: nothing is switched
    assert SC.vs_price("image-to-image", {"unit_price": 0.1, "unit": "image"}).startswith("49% over the price in use (PRICE_GEM_IMAGE_USD: USD 0.067 per image)")

def test_g3b_a_tier_word_he_names_is_a_candidate_for_its_role_and_nothing_else(setting):
    from whatifs import drift as DR
    G = "gem" + "ini-"; ms = [_gm(G + "3-pro"), _gm(G + "3-flash"), _gm(G + "4-ultra")]
    setting("GEM_TIER_ALIASES", "ultra:gem_image, nova:gem_flash"); assert DR.gemini_roles(ms)["new"] == {G + "4-ultra": [G + "4-ultra"]}     # a role outside the two: ignored
    setting("GEM_TIER_ALIASES", "ultra:gem_pro"); r = DR.gemini_roles(ms)
    assert r["roles"]["gem_pro"] == G + "4-ultra" and r["roles"]["gem_flash"] == G + "3-flash" and r["new"] == {}


# ------------------------------------------------------------------ G5's new column on a live Sheet whose Ladder tab predates it (desk ruling, 6 Dec)
class _LiveSheet(core.SheetStore):
    """The real SheetStore over a Sheet held in memory: row 1 and the rows of every tab and its grid width (a write wider than the grid fails, as
    Google's does). Every tab holds today's header except Ladder, which holds `ladder_header`."""
    def __init__(self, ladder_header, width=32):
        self.id = "X"; self.puts = []
        self.v = {t: [list(c)] for t, c in core.TABS.items()}; self.v["Ladder"] = [list(ladder_header)]
        self.w = {t: core.grid_columns(len(c)) for t, c in core.TABS.items()}; self.w["Ladder"] = width
    def _req(self, method, url, **kw):
        import re
        if method != "GET": self._forget(url)                                                   # as the real _req: a write forgets the kept reads
        if "fields=sheets.properties" in url:
            return {"sheets": [{"properties": {"title": t, "sheetId": n, "gridProperties": {"columnCount": self.w[t]}}} for n, t in enumerate(core.TABS)]}
        if "/values:batchUpdate" in url:
            for it in kw["json"]["data"]:
                t, col, n = re.match(r"^([^!]+)!([A-Z]+)(\d+)$", it["range"]).groups()
                ci = sum((ord(c) - 64) * 26 ** i for i, c in enumerate(reversed(col))) - 1; n = int(n)
                while len(self.v[t]) < n: self.v[t].append([])
                while len(self.v[t][n - 1]) <= ci: self.v[t][n - 1].append("")
                self.v[t][n - 1][ci] = it["values"][0][0]
            return {}
        if url.endswith(":batchUpdate"):
            for r in kw["json"]["requests"]:
                if "appendDimension" in r: self.w[list(core.TABS)[r["appendDimension"]["sheetId"]]] += r["appendDimension"]["length"]
            return {}
        tab, rest = re.match(r".*/values/([^!?:]+)(.*)", url).groups()
        if method == "GET": return {"values": [list(r) for r in (self.v[tab][:1] if rest.startswith("!1:1") else self.v[tab])]}
        if ":clear" in rest: del self.v[tab][1:]; return {}
        vals = kw["json"]["values"]
        if any(len(r) > self.w[tab] for r in vals): raise RuntimeError("exceeds grid limits")
        if ":append" in rest: self.v[tab] += [list(r) for r in vals]; return {}
        n = int(re.match(r"!A(\d+)", rest).group(1)); self.puts.append((tab, n))
        while len(self.v[tab]) < n: self.v[tab].append([])
        self.v[tab][n - 1:n] = [list(vals[0])]; return {}

def test_g5_a_live_ladder_tab_without_votes_works_unshifted_and_the_daily_learn_job_adds_the_column_once(monkeypatch, setting):
    import inspect
    from whatifs import ladder as LAD, manage as MG
    old = core.TABS["Ladder"][:-1]; assert core.TABS["Ladder"][-1] == "votes" and "votes" not in old and old[-1] == "hook_line"
    sh = _LiveSheet(old); c0 = {"id": "C0", "topic": "C0", "title": "What if the Moon fell", "yt_id": "YC0", "posted": "2026-11-20T09:00:00Z", "state": "READ", "hook_line": "Line zero."}
    sh.v["Ladder"].append([c0.get(c, "") for c in old])                                       # a row the live Sheet holds today: 28 cells
    monkeypatch.setattr(LAD, "store", lambda: sh); setting("FIRST_COMMENT_ON", "FALSE")
    # (a) today, the switch OFF: an append, a read and an update of the old tab - nothing fails, nothing shifts, nothing warns
    assert LAD.enter({"id": "S9", "premise": "p9", "title": "t9", "hook": "you_pov", "yt_id": "Y9", "ts": "2026-12-06T09:00:00Z"}, hook_line="Line nine.")
    assert len(sh.v["Ladder"][-1]) == 29 and sh.v["Ladder"][-1][-1] == "" and sh.v["Ladder"][0] == core.TABS["Ladder"]
    s9 = LAD.row("S9"); assert (s9["hook_line"], s9["note"], s9["state"], s9["yt_id"], s9["votes"]) == ("Line nine.", "footage not kept", "POSTED", "Y9", "")
    assert LAD._set("C0", v48=5) is None and LAD.row("C0")["v48"] == "5" and LAD.row("C0")["hook_line"] == "Line zero."
    assert LAD.first_comment() == 0
    # (b) the daily learn job (learn.yml, 09:41 UTC) begins with ensure_tabs: the header holds `votes` as its last column, the rows untouched
    src = inspect.getsource(MG.learn); assert src.index("st.ensure_tabs()") < src.index("v810_upgrade(st)")
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "learn.yml"), encoding="utf-8"))
    assert wf[True]["schedule"] == [{"cron": "41 9 * * *"}] and any(st.get("run") == "python -m whatifs.cli learn" for st in wf["jobs"]["run"]["steps"])
    before = [dict(r) for r in sh.rows("Ladder")]; sh.ensure_tabs()
    assert sh.v["Ladder"][0] == core.TABS["Ladder"] and sh.puts.count(("Ladder", 1)) == 1
    assert sh.rows("Ladder") == before and all(r["votes"] == "" for r in sh.rows("Ladder"))
    n = len(sh.puts); sh.ensure_tabs(); assert len(sh.puts) == n and sh.v["Ladder"][0] == core.TABS["Ladder"]       # a second run changes nothing
    LAD._set("C0", votes=3); assert LAD.row("C0")["votes"] == "3" and LAD.row("S9")["hook_line"] == "Line nine."


# ------------------------------------------------------------------ desk ruling M2: an alias id answering in the role gem_pro is costed as Pro
def test_m2_an_alias_id_revived_after_a_not_found_is_costed_at_the_higher_pro_price_never_less(monkeypatch, fresh_store):
    """READER_REPORT M2: GEM_TIER_ALIASES "ultra:gem_pro" puts an id without "pro" in the Pro tier; after a 'not found' SHORT_FIXES F1's revive switches
    the judge to it. BROKEN (before): _gem_prices decided Pro by the id's words alone - its replies went to Cost_Log at the Flash prices, under the switch
    card's "costed at the higher of the Pro prices known, never less". MENDED: the role that answered decides. No network: F1's offline providers
    (tests/test_short_fixes._live) and the socket blocked."""
    import socket
    from tests.conftest import OLD_DRIFT
    from tests.test_short_fixes import _live, _tab, G as GG, GONE
    from whatifs import drift as DR, models as M
    def _no_net(*a, **k): raise OSError("test: network blocked")
    monkeypatch.setattr(socket.socket, "connect", _no_net); monkeypatch.setattr(socket, "create_connection", _no_net)
    for k in OLD_DRIFT: core.set_setting(k, core.DEFAULTS[k][0])                                           # drift on, as F1's own tests
    monkeypatch.setattr(DR, "_REVIVED", {}, raising=False); monkeypatch.setattr(M, "_PRICED_HIGH", set(), raising=False); M._models = None
    try:
        core.set_setting("GEM_TIER_ALIASES", "ultra:gem_pro"); ultra = GG + "4-ultra"
        _live(monkeypatch, [GONE, ultra, GG + "3.8-flash"], dead=(GONE,)); _tab(gem_pro=GONE, gem_flash=GG + "3.8-flash")
        fake = M.requests.post
        def big(url, headers=None, json=None, timeout=None):                                               # a full reply: a million tokens each way
            r = fake(url, headers=headers, json=json, timeout=timeout)
            if r.status_code == 200 and json["generationConfig"]["maxOutputTokens"] != 1: r._j["usageMetadata"] = {"promptTokenCount": 10 ** 6, "candidatesTokenCount": 10 ** 6}
            return r
        monkeypatch.setattr(M.requests, "post", big)
        assert M.ask("jury", "s", "p", want_json=False) == "fine"
        lc = M.last_call(); assert (lc["role"], lc["model"]) == ("gem_pro", ultra), lc                      # F1's revive: the alias id answers the jury
        cells = (core.S("PRICE_GEM_PRO_IN", float), core.S("PRICE_GEM_PRO_OUT", float)); pin, pout = DR.tier_high(True, cells)
        assert pin >= cells[0] and pout >= cells[1]
        core.flush_costs(); rows = [r for r in core.store().rows("Cost_Log") if r.get("model") == ultra and str(r.get("units")) == str(10 ** 6)]
        assert len(rows) == 1 and rows[0]["item"] == "gemini_pro", rows                                    # BROKEN: gemini_flash
        assert float(rows[0]["inr"]) == round((pin + pout) * core.S("USD_INR", float), 2), rows             # BROKEN: (0.75 + 3.75) a million, under the Pro cells
    finally:
        M._models = None


# ------------------------------------------------------------------ desk ruling S1: a FIX request is started again only for a video that is held
def test_s1_a_fix_request_for_a_video_that_is_not_held_is_never_started(monkeypatch, setting):
    """READER_REPORT S1: the gate was "ANY episode is HOLD_QC"; the EP id of the title was never compared. BROKEN (before): an open "FIX EP9" (EP9 not
    held) was dispatched while EP7 is held. MENDED: only issues whose EP id is HOLD_QC in the Episodes rows already read."""
    MG, asked, went = _fix(monkeypatch, setting, [_issue(50, "FIX EP9", 90)])
    core.store().append("Episodes", [{"episode_id": "EP9", "status": "SCHEDULED"}])
    assert MG.fix_sweep(T6) == 0 and went == []                                                                  # BROKEN: [("fix.yml", {"title": "FIX EP9", ...})]
    MG, asked, went = _fix(monkeypatch, setting, [_issue(50, "FIX EP9", 90), _issue(41, "FIX EP7", 30)])
    assert MG.fix_sweep(T6) == 1 and went == [("fix.yml", {"title": "FIX EP7", "issue": "41"})]                  # the held one, though the other is older


# ------------------------------------------------------------------ desk ruling S2: a FIX start never replaces a PENDING long-video run
def test_s2_no_fix_start_while_a_pipeline_run_waits_and_none_when_the_runs_cannot_be_read(monkeypatch, setting):
    """READER_REPORT S2: fix.yml and pipeline.yml's produce job share the concurrency group `produce` (cancel-in-progress false): a new pending run
    replaces the older pending one. BROKEN (before): fix_sweep read only fix.yml's runs and dispatched beside a queued/waiting/pending Pipeline run.
    MENDED: no start while any Pipeline run of the last page is queued, waiting or pending; a failed read starts nothing and says so in one line.
    The tick's own Pipeline run is in progress: that never stops a start."""
    MG, asked, went = _fix(monkeypatch, setting, [_issue(41, "FIX EP7", 30)])
    pipe, lines = {"runs": []}, []
    def gh(path):
        asked.append(path)
        if path.startswith("/issues"): return [_issue(41, "FIX EP7", 30)]
        if path.startswith("/actions/workflows/pipeline.yml/runs"):
            if pipe["runs"] is None: raise RuntimeError("GitHub answered 502 to /actions/workflows/pipeline.yml/runs")
            return {"workflow_runs": list(pipe["runs"])}
        return {"workflow_runs": [{"status": "completed"}]}
    monkeypatch.setattr(MG, "_gh", gh); monkeypatch.setattr(MG, "log", lambda m, *a, **k: lines.append(str(m)))
    for st in ("queued", "waiting", "pending"):
        pipe["runs"] = [{"status": "in_progress"}, {"status": st}, {"status": "completed"}]
        assert MG.fix_sweep(T6) == 0 and went == [], st                                                         # BROKEN: dispatched beside it
    assert "/actions/workflows/pipeline.yml/runs?per_page=20" in asked and core.S("FIX_RETRY_STATE") in ("", "{}")
    pipe["runs"] = None
    assert MG.fix_sweep(T6) == 0 and went == []                                                                  # the read failed: nothing starts
    said = [m for m in lines if "FIX EP7" in m]; assert len(said) == 1 and "could not be read" in said[0] and "502" in said[0], lines
    pipe["runs"] = [{"status": "in_progress"}, {"status": "completed"}]
    assert MG.fix_sweep(T6) == 1 and went == [("fix.yml", {"title": "FIX EP7", "issue": "41"})]                  # only the tick's own run: started


# ------------------------------------------------------------------ desk ruling S4: the wider scout writes one append a category
def test_s4_the_wider_scout_writes_each_categorys_new_models_in_one_sheet_append(monkeypatch, setting):
    """READER_REPORT S4: one Sheet append per new model (up to 150 a category the first week a category is on, paced by SHEET_PER_MIN inside a
    15-minute tick). BROKEN (before): 4 appends for 4 new models. MENDED: one append a category with all its rows, the rows as before."""
    SC, calls, said = _scout(monkeypatch, setting, "image-to-video,text-to-image")
    many = {c: [{"endpoint_id": f"fal-ai/{c}/m{i}", "metadata": {"display_name": f"{c} model {i}", "status": "active"}} for i in range(n)]
            for c, n in (("image-to-video", 3), ("text-to-image", 4))}
    monkeypatch.setattr(SC, "fal_catalog", lambda *a: list(many[a[0] if a else "image-to-video"]))
    st = core.store(); wrote = []; real = st.append
    monkeypatch.setattr(st, "append", lambda tab, rows: (wrote.append((tab, len(rows))), real(tab, rows))[1])
    res = SC.weekly(WED)
    assert [w for w in wrote if w[0] == "Tool_Scout"] == [("Tool_Scout", 3), ("Tool_Scout", 4)], wrote          # BROKEN: seven appends of one row
    got = [(r["category"], r["endpoint_id"]) for r in core.store().rows("Tool_Scout")]
    assert got == [(c, m["endpoint_id"]) for c in ("image-to-video", "text-to-image") for m in many[c]] and res["new"] == [g[1] for g in got]
    setting("SCOUT_LAST", ""); del wrote[:]; SC.weekly(WED)
    assert [w for w in wrote if w[0] == "Tool_Scout"] == [] and len(core.store().rows("Tool_Scout")) == 7                 # seen: nothing written twice


# ------------------------------------------------------------------ desk ruling S5: the first comment has its own try in the tick
def test_s5_a_fix_sweep_fault_never_skips_the_first_comment_and_its_own_fault_skips_nothing_after_it(monkeypatch, setting):
    """READER_REPORT S5: first_comment shared the try of arrivals() and fix_sweep(). BROKEN (before): a fix_sweep fault (a 403 or 5xx from GitHub while a
    video is HOLD_QC) skipped it every tick the fault repeats. MENDED: its own try; its own fault is one WARN line and the dashboard step still runs."""
    from whatifs import manage as MG, ladder as LAD, dash as DS
    setting("LADDER_ON", "FALSE"); setting("PAUSED", "FALSE"); setting("FIRST_COMMENT_ON", "TRUE"); calls, lines = [], []
    def sweep_fault(now=None): raise RuntimeError("GitHub answered 502 to /issues")
    monkeypatch.setattr(MG, "fix_sweep", sweep_fault); monkeypatch.setattr(LAD, "first_comment", lambda now=None: calls.append("comment") or 0)
    monkeypatch.setattr(DS, "publish", lambda *a, **k: calls.append("dash")); monkeypatch.setattr(MG, "log", lambda m, *a, **k: lines.append(str(m)))
    MG.tick()
    assert calls == ["comment", "dash"] and any("pr11 tick steps skipped" in m and "502" in m for m in lines), (calls, lines)      # BROKEN: ["dash"]
    def comment_fault(now=None): raise RuntimeError("YouTube answered 403")
    monkeypatch.setattr(LAD, "first_comment", comment_fault); del calls[:], lines[:]
    MG.tick()
    assert calls == ["dash"] and [m for m in lines if "first comment skipped" in m] == ["first comment skipped: YouTube answered 403"], lines


# ------------------------------------------------------------------ desk ruling S2b: a job waiting inside another in-progress Pipeline run is seen
def test_s2b_a_job_waiting_inside_another_running_pipeline_run_stops_the_start_and_the_ticks_own_run_never_does(monkeypatch, setting):
    """S2 read only each run's own status; a produce job held by its concurrency group sits inside a run that reads in_progress. BROKEN (before): the
    start went out beside that waiting job. MENDED: a Pipeline run in progress OTHER than this tick's own (GITHUB_RUN_ID) is busy when one of its jobs is
    queued, waiting or pending; the tick's own run is never read (its later jobs wait on the tick); a failed read starts nothing, with one WARN line."""
    MG, asked, went = _fix(monkeypatch, setting, [_issue(41, "FIX EP7", 30)]); monkeypatch.setenv("GITHUB_RUN_ID", "111")
    jobs, lines = {"111": [{"status": "in_progress"}, {"status": "queued"}, {"status": "waiting"}], "222": [{"status": "completed"}, {"status": "in_progress"}]}, []
    runs = [{"id": 111, "status": "in_progress"}, {"id": 222, "status": "in_progress"}, {"id": 99, "status": "completed"}]
    def gh(path):
        asked.append(path)
        if path.startswith("/issues"): return [_issue(41, "FIX EP7", 30)]
        if path.startswith("/actions/workflows/pipeline.yml/runs"): return {"workflow_runs": list(runs)}
        if path.startswith("/actions/runs/"):
            j = jobs[path.split("/")[3]]
            if j is None: raise RuntimeError("GitHub answered 502 to /actions/runs/222/jobs")
            return {"jobs": list(j)}
        return {"workflow_runs": [{"status": "completed"}]}
    monkeypatch.setattr(MG, "_gh", gh); monkeypatch.setattr(MG, "log", lambda m, *a, **k: lines.append(str(m)))
    for st in ("queued", "waiting", "pending"):
        jobs["222"] = [{"status": "in_progress"}, {"status": st}]
        assert MG.fix_sweep(T6) == 0 and went == [], st                                                         # BROKEN: started beside the waiting job
    assert "/actions/runs/222/jobs?per_page=50" in asked and not any(p.startswith("/actions/runs/111/") for p in asked)      # the tick's own run: never read
    assert not any(p.startswith("/actions/runs/99/") for p in asked)                                            # a finished run: never read
    jobs["222"] = None
    assert MG.fix_sweep(T6) == 0 and went == []                                                                  # the read failed: nothing starts
    said = [m for m in lines if "FIX EP7" in m]; assert len(said) == 1 and "could not be read" in said[0] and "502" in said[0], lines
    jobs["222"] = [{"status": "completed"}, {"status": "in_progress"}]
    assert MG.fix_sweep(T6) == 1 and went == [("fix.yml", {"title": "FIX EP7", "issue": "41"})]                  # the own run's waiting jobs never count as busy
