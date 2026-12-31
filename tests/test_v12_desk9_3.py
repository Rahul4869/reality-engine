"""v12 B9 step 3 - THE CHECK owner_memos_honoured (DESIGN_B9 3.K.3; 03 line 131): recomputed from the tabs, it fails only on what cannot happen unless
the desk's code was skipped - a row a day past its grace with no answer and no late notice, a verdict without its reason, his "do it anyway" on the row
without its ticket. An organisation check, never a show metric. Times are passed as `now=` (the contract's own clock is the desk's `now_utc`, set here)."""
import datetime as dt
import pytest
from whatifs import core, contract as CON, notify as NT
from whatifs.org import desk as DESK, rnd as RND

@pytest.fixture(autouse=True)
def _clock_on(fresh_store, setting):
    setting("DESK_CLOCK_ON", "TRUE"); setting("STRATEGY_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")

def T(s): return core.parse_iso(s)
T0 = "2026-11-27T12:00:00Z"
H = dt.timedelta(hours=1)
def _rows(): return core.store().rows("Owner_Desk")
LABELS = {"kind": "other", "restated": "more of the night sky in every Short", "department": "none", "raises_breakout": False, "why": "a wish about the look",
          "needs_code": False, "new_arm": False}
def _waiting(monkeypatch, ref="c-1"):
    def boom(text): raise RuntimeError("the model did not answer")
    monkeypatch.setattr(DESK, "weigh", boom)
    DESK.take("More of the night sky in every Short, please.", "dashboard", ref=ref, now=T(T0)); return _rows()[-1]
def _answered(monkeypatch, ref="c-2"):
    monkeypatch.setattr(DESK, "weigh", lambda text: dict(LABELS))
    DESK.take("More of the night sky in every Short, please.", "dashboard", ref=ref, now=T(T0)); return _rows()[-1]
def _at(monkeypatch, t): monkeypatch.setattr(DESK, "now_utc", lambda: t)
def _money(monkeypatch, setting):
    """The month's money as tests/test_v12_strategy.py sets it for "Do it anyway": 4 long videos fit, a fifth does not."""
    from whatifs import governor as G
    setting("STANDARD_MAX_LONG_PER_MONTH", "4")
    monkeypatch.setattr(G, "budget_mode", lambda *a, **k: "standard"); monkeypatch.setattr(G, "slots", lambda now=None, left=False: 8)
    monkeypatch.setattr(G, "long_videos_this_month", lambda now=None: 0)
    monkeypatch.setattr(G, "month_fit", lambda n_long, n_short, extra_inr=0.0, now=None: {"room_inr": 5000, "long_inr": 600, "short_inr": 100, "reserve_inr": 0,
                        "need_inr": 600 * n_long, "free_inr": 5000 - 600 * n_long, "fits": n_long <= 4, "long_left": n_long, "short_left": n_short})
def _anyway(monkeypatch, setting, ref):
    """The row written by the REAL `_do`: a request parked on the money, then his "Do it anyway" tap."""
    _money(monkeypatch, setting)
    DESK.take("5 long videos a month", "dashboard", ref=ref, now=T(T0)); r = _rows()[-1]
    assert r["verdict"] == "PARKED" and r["action"] and r["due"], r
    assert str(NT.answer(r["action"], f"DESK DO {r['n']}")).startswith("done:")
    r = _rows()[-1]; assert r["verdict"] == "ADOPTED" and DESK.ANYWAY in r["how"] and r["ticket"] and DESK.issues(now=T(T0)) == [], r
    return r

def test_a_clean_desk_passes_and_says_how_many_were_answered(monkeypatch):
    _answered(monkeypatch); _at(monkeypatch, T(T0) + 3 * H)
    assert CON.p_owner_memos_honoured({}) == (CON.PASS, "1 of 1 inputs answered, 0 told late, 0 waiting inside their hour")

def test_a_silent_late_input_fails(monkeypatch):
    r = _waiting(monkeypatch); _at(monkeypatch, T(r["due"]) + 26 * H)          # a day and two hours past its hour: no verdict, no late notice
    assert CON.p_owner_memos_honoured({}) == (CON.FAIL, f"input {r['n']} has no answer a day after its hour and he was not told")

def test_inside_the_slack_a_late_row_not_yet_told_fails_nothing(monkeypatch):
    r = _waiting(monkeypatch)
    assert DESK.issues(now=T(r["due"]) + 3 * H) == []

def test_a_late_input_he_was_told_about_fails_nothing(monkeypatch):
    r = _waiting(monkeypatch); assert DESK.late(T(r["due"]) + 2 * H) == [r["n"]]
    assert DESK.issues(now=T(r["due"]) + 26 * H) == [] and "1 told late" in DESK.summary()

def test_a_verdict_without_its_reason_fails(monkeypatch):
    r = _answered(monkeypatch); core.store().update("Owner_Desk", "ref", r["ref"], {"how": ""}); _at(monkeypatch, T(T0) + H)
    assert CON.p_owner_memos_honoured({}) == (CON.FAIL, f"input {r['n']} has the verdict PARKED and no reason")

def test_do_it_anyway_without_a_ticket_fails(monkeypatch, setting):
    r = _anyway(monkeypatch, setting, "c-3"); core.store().update("Owner_Desk", "ref", r["ref"], {"ticket": ""})
    assert DESK.issues(now=T(T0)) == [f"input {r['n']}: his 'do it anyway' is on the row without its ticket"]

def test_do_it_anyway_with_a_ticket_that_is_no_memo_fails(monkeypatch, setting):
    r = _anyway(monkeypatch, setting, "c-4"); core.store().update("Owner_Desk", "ref", r["ref"], {"ticket": "M-not-a-memo"})
    assert DESK.issues(now=T(T0)) == [f"input {r['n']}: his 'do it anyway' is on the row without its ticket"]

def test_a_refused_do_it_anyway_fails_nothing(monkeypatch, setting):
    _money(monkeypatch, setting)
    DESK.take("9 long videos a month", "dashboard", ref="c-5", now=T(T0)); r = _rows()[-1]
    assert r["verdict"] == "PARKED" and "outside what Strategy may set" in r["how"], r
    assert str(DESK._do(None, f"DESK DO {r['n']}")).startswith("not done:")
    r = _rows()[-1]; assert not r["ticket"] and DESK.ANYWAY not in r["how"] and DESK.issues(now=T(T0)) == [], r

def test_a_row_from_before_the_clock_is_not_judged(monkeypatch, setting):
    setting("DESK_CLOCK_ON", "FALSE"); r = _waiting(monkeypatch); assert not r.get("due"), r
    setting("DESK_CLOCK_ON", "TRUE")
    assert DESK.issues(now=T(T0) + dt.timedelta(days=30)) == []

def test_off_is_not_judged(monkeypatch, setting):
    r = _waiting(monkeypatch); _at(monkeypatch, T(r["due"]) + 26 * H); assert DESK.issues() != []
    setting("DESK_CLOCK_ON", "FALSE")
    assert CON.p_owner_memos_honoured({}) == (CON.NA, "the desk's clock is switched off (DESK_CLOCK_ON)")

def test_the_na_reason_names_the_cell_that_is_off(setting):
    """READERS_B9_tg 3: with only TWO_SCREENS_ON FALSE (the other two TRUE) the N/A reason names exactly that cell - not the DESK_CLOCK_ON fallback."""
    setting("TWO_SCREENS_ON", "FALSE")
    assert CON.p_owner_memos_honoured({}) == (CON.NA, "the desk's clock is switched off (TWO_SCREENS_ON)")

def test_it_is_an_org_check_never_a_show_metric():
    f = [x for x in CON.FEATURES if x[0] == "owner_memos_honoured"]
    assert len(f) == 1 and f[0][1] == "script" and f[0][2] is CON.p_owner_memos_honoured
    ids = [x[0] for x in CON.FEATURES]; assert ids.index("owner_memos_honoured") == ids.index("decisions_executed") + 1
    assert "owner_memos_honoured" in RND.ORG_CHECKS and "owner_memos_honoured" not in RND.metrics() and RND.SHOW_CHECKS == 82      # re-pinned (RUL-U3A): B9 pinned 62 on its own base; the U1 stack's 67 (rnd.py:23, counted by test_v12_rnd.py:436) - an ORG check leaves it unmoved  # GJ-J1 (v12 V5 step 12, miss 307): + evidence_first, moved by its MEASURED value  # MG-3: 72 -> 73 MEASURED on the merged tree (94 - 21; GJ-J7 13ff9b5 compilation_words, a show check)  # JOB 3: 75 -> 80 BY DESIGN (+ short_story, short_type, short_open_move, short_scenes, short_bed)

def test_the_clock_cell_says_it_needs_two_screens():
    """RULINGS_U3d 10: clock_on() needs TWO_SCREENS_ON too (FIX-B9a, CR-B9 item 4); DESK_CLOCK_ON's Settings text says so - one current truth."""
    t = core.DEFAULTS["DESK_CLOCK_ON"][1]
    assert core.DEFAULTS["DESK_CLOCK_ON"][0] == "TRUE" and "TWO_SCREENS_ON" in t and "with TWO_SCREENS_ON FALSE it is off whatever this cell says" in t, t

def test_two_screens_off_never_holds_a_film(monkeypatch, setting):
    """FIX-B9a (CR-B9 item 4): with TWO_SCREENS_ON off the old tick never calls late/unsaid - so the clock promises no hour there and a waiting input
    can never FAIL the HARD check owner_memos_honoured a day later (every episode held)."""
    setting("TWO_SCREENS_ON", "FALSE")
    _waiting(monkeypatch, "c-9")
    t = T(T0) + dt.timedelta(hours=core.S("DESK_ANSWER_H", float) + core.S("DESK_LATE_GRACE_H", float) + DESK.LATE_SLACK_H + 2)
    _at(monkeypatch, t); DESK.tick(t)
    assert CON.p_owner_memos_honoured({})[0] != CON.FAIL, CON.p_owner_memos_honoured({})
