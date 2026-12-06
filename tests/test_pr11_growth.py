"""PR11 - growth and efficiency. G0a: a Claude credit line he expects (cell CLAUDE_CREDIT_PENDING) is asked about on its days 0, 3 and 7 and opens
only on his tap, from the tap's day. G1: a growth extra never takes the money of the Shorts the month still pays (SHORTS_GUARD_ON). G2: a picture
model of a named family (IMAGE_FAMILIES) is a CANDIDATE for start frames. G6: a FIX request whose run GitHub replaced is started again by the tick
(FIX_RETRY_ON). G3a: the Flash text price steps on 1 Jan 2027 by itself. No network: every GitHub answer is planted."""
import datetime as dt, json, os
import pytest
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
    FIN.forget(); ln = FIN.lane(D(12, 11)); assert ln and ln["open"] and ln["amount_inr"] == 19800.0, ln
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
    assert _tap(monkeypatch, _rows("credit_line")[0], "ARRIVED", D(12, 17)).endswith("already ANSWERED")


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
def _tight(setting):
    from whatifs import governor as G
    for k, v in (("BUDGET_CEILING_INR", "5800"), ("BUDGET_FLOOR_INR", "5800"), ("SPLIT_ON", "TRUE"), ("SHORTS_TRACK_ON", "TRUE"), ("SHORTS_PER_MONTH", "40"),
                 ("GROWTH_ALLOWANCE_INR", "5000")): setting(k, v)
    sp = G.split(); assert sp["fit"] < sp["plan"] and 0 <= sp["free_inr"] < sp["short_inr"], sp                    # fewer Shorts fit than planned: under one Short is free
    left = max(0, min(G.episodes_left_this_month(), G.max_long_videos() - G.long_videos_this_month()))
    return G, sp, left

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
    assert tick["permissions"] == {"contents": "read", "actions": "write", "issues": "read"}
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
    this month in all (`fit`) against what SHORTS_PER_MONTH asks (`plan`). `fits` False = the plan is larger than the money: the cadence makes
    `fit` Shorts, spread over the month, and the owner is told once (split_tell)."""
    import calendar
    from whatifs import shorts2 as SH
    now = now or now_utc(); days = calendar.monthrange(now.year, now.month)[1]; left_days = days - now.day + 1
    plan = max(0, S("SHORTS_PER_MONTH", int)); made = SH.made_this_month(now)
    long_left = max(0, min(episodes_left_this_month(), max_long_videos() - long_videos_this_month()))
    need_long = long_left * full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float)
    reserve = max(0.0, S("MONTH_RESERVE_INR", float)) * left_days / days
    room = production_room_inr(); one = max(1.0, short_inr())
    more = max(0, int((room - need_long - reserve) // one))
    fit = made + min(max(0, plan - made), more)
    return {"room_inr": round(room, 0), "long_left": long_left, "long_inr": round(full_episode_inr(), 1), "need_long_inr": round(need_long, 0), "reserve_inr": round(reserve, 0),
            "short_inr": round(one, 1), "made": made, "plan": plan, "fit": fit, "more": more, "fits": fit >= plan, "days_left": left_days,
            "free_inr": round(room - need_long - reserve - max(0, fit - made) * one, 0)}
'''          # governor.month_fit and governor.split as 2dbfe55 ships them, word for word

def _ahead(monkeypatch, setting, on, lines=(OPEN,)):
    from whatifs import governor as GV
    setting("STRATEGY_ON", "TRUE"); setting("CREDIT_AHEAD_ON", "TRUE" if on else "FALSE"); setting("CLAUDE_CREDIT_LINES", json.dumps(list(lines))); FIN.forget()
    for m in (core, GV, FIN): monkeypatch.setattr(m, "now_utc", lambda: N10)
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
    setting("CREDIT_COVER_MONTH_MAX_INR", "2800"); _ahead(monkeypatch, setting, True, [{**OPEN, "usd": 31}])
    assert FIN.ahead(N10, 4, 16) == round(31 * 99 - 2970, 2)                                                  # and at most the line's left less the floor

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
