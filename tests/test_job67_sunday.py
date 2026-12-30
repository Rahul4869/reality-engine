"""Job 67 part 8 (25 Dec 2026): CLAUDE'S BALANCE IS EMPTY AND ONE FAILURE COSTS THE WHOLE WEEK.
(1) The Sunday steps of the daily learning job (manage.learn) each stand alone: one that fails writes one log line and every other step is still done, in
their order, with the pause rule as it was. (2) Next year's festival dates (occasions.refresh_lunar_dates) ask Claude alone; when Claude has no money or
gives no answer, Gemini's quick model (role "flash") is asked once; the month's money door saying no = nobody else is asked; no answer = the next Sunday
asks again, nothing raised. (3) The Review Board and the Council are not due while governor.claude_allowed() is no, and are due again after a recharge.
Fake mode, no keys, no network."""
import datetime as dt, json
import pytest
from whatifs import core, manage as MG, models as M, occasions as OC, governor as G

UTC = dt.timezone.utc
SUN = dt.datetime(2026, 12, 6, 12, 0, tzinfo=UTC)            # a Sunday
DEC3 = dt.datetime(2026, 12, 3, 9, 0, tzinfo=UTC)


# ------------------------------------------------------------------ (1) the Sunday steps, each alone
def _sunday(monkeypatch, paused=False):
    from whatifs import orchestra as OR, visual_lab as VL, specials as SPX, shortslab as SL, occasions as OCC, microscope as MSC, caretaker as CTK
    from whatifs import viewers as VWR, ypp as YPPW, steward as STWD
    monkeypatch.setattr(MG, "now_utc", lambda: SUN); monkeypatch.setattr(OR, "heavy_allowed", lambda *a, **k: True)
    calls, said = [], []
    def step(name):
        return lambda *a, **k: calls.append(name)
    def boom(name):
        def f(*a, **k): calls.append(name); raise RuntimeError(f"job67 test: {name} is down")
        return f
    for mod, fn, f in ((VL, "register", step("register")), (VL, "suggest", step("suggest")), (SPX, "record_views", step("record_views")),
                       (SL, "link_pack", boom("link_pack")), (OCC, "refresh_lunar_dates", step("lunar")), (MSC, "learn", step("microscope")),
                       (CTK, "backup", step("backup")), (CTK, "backup_proof", step("backup_proof")), (CTK, "advisor", boom("advisor")),
                       (VWR, "collect", step("viewers")), (YPPW, "check", step("ypp")), (STWD, "watch", step("watch")),
                       (STWD, "test_candidates", step("test_candidates")), (STWD, "scout_card", step("scout_card"))):
        monkeypatch.setattr(mod, fn, f)
    monkeypatch.setattr(MG, "_learn_hour", step("hour"))
    monkeypatch.setattr(MG, "paused", lambda *a, **k: paused)
    real = MG.log
    monkeypatch.setattr(MG, "log", lambda msg, *a, **k: (said.append(str(msg)), real(msg, *a, **k))[1])
    try: MG.learn()
    except Exception: pass
    return calls, said


ALL = ["register", "suggest", "record_views", "link_pack", "lunar", "microscope", "backup", "backup_proof", "advisor", "viewers", "ypp", "watch",
       "test_candidates", "scout_card", "hour"]


def test_the_link_card_and_the_advisor_raise_and_every_other_sunday_step_is_done_in_its_order(monkeypatch):
    calls, said = _sunday(monkeypatch)
    assert calls == ALL, calls                                                     # each step once, in the order of a5cc4b02; the backup is not lost
    bad = [s for s in said if "job67 test" in s]
    assert len(bad) == 2 and "link_pack is down" in bad[0] and "advisor is down" in bad[1], bad      # one log line for each step that failed
    assert not [s for s in said if s.startswith("weekly watch skipped")], said      # no failure takes the whole week away


def test_the_paid_model_test_still_never_runs_while_paused(monkeypatch):
    calls, _said = _sunday(monkeypatch, paused=True)
    assert calls == [c for c in ALL if c != "test_candidates"], calls              # the free scout card and the hour still run, as before


def test_the_advisor_is_still_called_once_and_inside_the_sunday_block():
    import ast, inspect
    tree = ast.parse(inspect.getsource(MG.learn))
    sunday = [n for n in ast.walk(tree) if isinstance(n, ast.If) and 'in ("Sun",)' in ast.unparse(n.test).replace("'", '"')]
    assert len(sunday) == 1
    names = [ast.unparse(n.func) for n in ast.walk(sunday[0]) if isinstance(n, ast.Call)]
    assert names.count("CTK.advisor") == 1 and names.count("CTK.backup") == 1 and names.count("STWD.scout_card") == 1 and names.count("_learn_hour") == 1


# ------------------------------------------------------------------ (2) next year's festival dates
def _asked(monkeypatch, fail=()):
    roles = []; real = getattr(M.ask, "real", M.ask)                       # the true ask, also when a test plants a second stand-in
    def ask(role, *a, **k):
        roles.append(role)
        if role in fail: raise RuntimeError(f"all models failed for {role}: job67 test, no answer")
        return real(role, *a, **k)
    ask.real = real; monkeypatch.setattr(M, "ask", ask)
    return roles


def test_with_no_claude_money_the_dates_come_from_the_quick_google_model(monkeypatch, setting):
    setting("OCCASION_DATES", "{}"); monkeypatch.setattr(G, "claude_allowed", lambda: False); roles = _asked(monkeypatch)
    assert OC.refresh_lunar_dates(DEC3) is True and roles == ["flash"], roles      # Claude is not asked with no money; Gemini's quick model once
    assert OC.dates_for_year(2027)["diwali"] == dt.date(2027, 10, 29)


def test_when_claude_gives_no_answer_the_quick_google_model_is_asked_once(monkeypatch, setting):
    setting("OCCASION_DATES", "{}"); monkeypatch.setattr(G, "claude_allowed", lambda: True); roles = _asked(monkeypatch, fail=("occasions_check",))
    assert OC.refresh_lunar_dates(DEC3) is True and roles == ["occasions_check", "flash"], roles
    assert "2027" in json.loads(core.S("OCCASION_DATES"))["diwali"]


def test_the_months_money_door_says_no_and_nobody_else_is_asked(monkeypatch, setting):
    setting("OCCASION_DATES", "{}"); setting("RING_FENCE_ON", "TRUE"); setting("BUDGET_MAINT_RESERVE_INR", "0")      # this month's overhead money is used
    for allowed in (True, False):
        monkeypatch.setattr(G, "claude_allowed", lambda a=allowed: a); roles = _asked(monkeypatch)
        assert OC.refresh_lunar_dates(DEC3) is False and "flash" not in roles, roles
        assert json.loads(core.S("OCCASION_DATES") or "{}") == {}


def test_no_answer_from_either_raises_nothing_and_the_next_sunday_asks_again(monkeypatch, setting):
    setting("OCCASION_DATES", "{}"); monkeypatch.setattr(G, "claude_allowed", lambda: True)
    roles = _asked(monkeypatch, fail=("occasions_check", "flash"))
    assert OC.refresh_lunar_dates(DEC3) is False and roles == ["occasions_check", "flash"] and json.loads(core.S("OCCASION_DATES") or "{}") == {}
    roles = _asked(monkeypatch)
    assert OC.refresh_lunar_dates(DEC3 + dt.timedelta(days=7)) is True and roles == ["occasions_check"]      # a week later: asked again, Claude first


# ------------------------------------------------------------------ (3) the Review Board and the Council wait for Claude's money
def test_the_board_and_the_council_wait_while_claude_has_no_money_and_are_due_after_a_recharge(monkeypatch, setting):
    from whatifs.org import board as BRD, council as COUNCIL, memos as MEM
    setting("STORY_ON", "FALSE"); setting("COUNCIL_ON", "TRUE"); setting("AUTO_RELOAD_ON", "FALSE")
    monkeypatch.setattr(MEM, "find", lambda *a, **k: [{"type": "research_memo", "to_depts": ["D3"], "level": 0}])
    monkeypatch.setattr(COUNCIL, "_work", lambda *a: ([{"urgency": "P0"}], 0))
    assert BRD.due() and COUNCIL.due()                                             # guard: something waits for both
    setting("ANTHROPIC_FUNDED_USD", "0.1"); assert G.claude_allowed() is False      # Claude's balance is empty
    assert BRD.due() is False and COUNCIL.due() is False
    setting("ANTHROPIC_FUNDED_USD", "25"); assert G.claude_allowed() is True        # he recharged
    assert BRD.due() and COUNCIL.due()
