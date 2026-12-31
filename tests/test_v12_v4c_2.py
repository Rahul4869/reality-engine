"""v12 V4c step 2: THE WIDE ROOM, THE DOOR AND THE COVER - the credit's wide lanes (a call whose episode id starts CRD) run only at his confirmed
true zero, inside what would lapse, on Claude only and never in a batch; their rows are covered by their own cover and are never his money.
Planted Cost_Log rows, a fixed clock (core, finance and governor patched), no keys, no network."""
import datetime as dt
import inspect, json, re
import pytest
from whatifs import core, costguard as CG, governor as G, models as M
from whatifs.org import finance as FIN

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 11, 6, 0, tzinfo=UTC)               # day 10 of the line below: 20 days left
LINE = [{"usd": 200, "from": "2026-12-01", "until": "2026-12-31"}]      # 200 x 99 = Rs 19,800
CRD = "CRD-doctor-20261211-0"


def _open(setting, monkeypatch, lines=LINE, now=NOW):
    """The lanes open: the CEO on, the switch on, one line, his true zero confirmed; V4's three cells say the same line."""
    from whatifs import unwatched      # noqa: F401 (loaded before the clock stops: a module first loaded while it stands keeps the stopped clock for every later test)
    from whatifs.org import palace      # noqa: F401
    for mod in (core, FIN, G): monkeypatch.setattr(mod, "now_utc", lambda: now)          # core.month_spend reads core's own clock
    for k, v in {"STRATEGY_ON": "TRUE", "CREDIT_WIDE_ON": "TRUE", "CREDIT_TRUE_ZERO_OK": "TRUE", "USD_INR": "99", "CREDIT_FLOOR_INR": "2970",
                 "CLAUDE_CREDIT_LINES": json.dumps(lines), "CLAUDE_CREDIT_USD_MONTH": "200", "CLAUDE_CREDIT_FROM": "2026-12-01",
                 "CLAUDE_CREDIT_UNTIL": "2026-12-31", "CREDIT_COVER_MONTH_MAX_INR": "3300"}.items(): setting(k, v)
    FIN.forget()


def _plant(ep, inr, day="2026-12-05", provider="anthropic"):
    core.store().append("Cost_Log", [{"ts": f"{day}T08:00:00Z", "episode_id": ep, "item": "claude_writer", "provider": provider, "units": 1,
                                      "inr": inr, "basis": "list", "role": "writer"}]); FIN.forget(); core._base["v"] = None          # the month's spend is read again


class _Brief:
    memos = []
    def take(self): pass


def test_the_wide_lanes_open_only_at_his_true_zero(setting, monkeypatch):
    _open(setting, monkeypatch)
    assert FIN.wide_why() == "" and FIN.wide_open()
    assert M.ask("writer", "s", "p", want_json=False, episode=CRD) is not None             # all four conditions true: answered (fake)
    ended = [{"usd": 200, "from": "2026-10-01", "until": "2026-10-31"}]
    for key, bad, why in (("STRATEGY_ON", "FALSE", "the CEO is off"), ("CREDIT_WIDE_ON", "FALSE", "CREDIT_WIDE_ON is FALSE"),
                          ("CLAUDE_CREDIT_LINES", json.dumps(ended), "no credit line is open"),
                          ("CREDIT_TRUE_ZERO_OK", "FALSE", "your true zero is not confirmed (CREDIT_TRUE_ZERO_OK)")):
        _open(setting, monkeypatch); setting(key, bad); FIN.forget()
        assert FIN.wide_why() == why and not FIN.wide_open()
        with pytest.raises(M.LaneClosed, match=re.escape(why)): M.ask("writer", "s", "p", want_json=False, episode=CRD)
    assert M.ask("writer", "s", "p", want_json=False, episode="EP1") is not None           # an id that does not start CRD never meets the door


def test_a_credit_only_call_is_never_batched(setting, monkeypatch):
    _open(setting, monkeypatch)
    with pytest.raises(M.LaneClosed, match="always direct"): M.ask_batch("writer", "s", "p", episode="CRD-gold-20261211-0")


def test_a_credit_only_call_never_falls_back_off_claude():
    seen = 0
    for role in M.ROUTES:
        key = M.route(role)[0]
        got = M.chain_for(role, "CRD-exam-20261211-0")
        assert all(p == "c" for p, _ in got) and set(got) <= set(M.CHAINS[key]); seen += bool(got)
        assert M.chain_for(role, "EP1") == list(M.CHAINS[key])
    assert seen and "chain_for(" in inspect.getsource(M.ask)
    assert {p for ch in M.CHAINS.values() for p, _ in ch} == {"c", "g"}          # RULINGS_V4c1 R5: "c" is the only Claude code K6 reads


def test_a_credit_only_call_is_never_rerouted_to_a_batch(setting, monkeypatch):
    assert "not wide and _preprod_batch(" in inspect.getsource(M.ask)
    _open(setting, monkeypatch); setting("ROOM_BATCH_ON", "TRUE"); monkeypatch.setitem(M.PREPROD, "on", True)
    assert M.ask("writer", "s", "p", want_json=False, episode=CRD) is not None


def test_the_wide_room_is_what_would_lapse(setting, monkeypatch):
    _open(setting, monkeypatch); _plant("EP1", 990); _plant(CRD, 2000)
    assert FIN.wide_room(NOW) == 11860.0                            # 19,800 - 2,990 - 2,970 - 99 x 20 (the wide rows are in `left`, not in the pace)
    assert FIN.wide_room(dt.datetime(2027, 1, 1, 6, 0, tzinfo=UTC)) == 0.0                 # the day after `until`: no line is open


def test_the_wide_room_on_the_first_day_is_the_line_less_the_floor(setting, monkeypatch):
    first = dt.datetime(2026, 12, 1, 6, 0, tzinfo=UTC)
    _open(setting, monkeypatch, now=first)
    assert FIN.wide_room(first) == 19800 - 2970


def test_wide_money_is_never_his(setting, monkeypatch):
    _open(setting, monkeypatch); _plant("EP1", 1000)
    own0, fit0, long0 = G.own_spend_inr(NOW), G.month_fit(4, 12, now=NOW), CG.lines("long")
    _plant(CRD, 5000)
    assert G.own_spend_inr(NOW) == own0 and G.month_fit(4, 12, now=NOW) == fit0 and CG.lines("long") == long0
    assert FIN.wide_cover(NOW) == 5000
    setting("CREDIT_TRUE_ZERO_OK", "FALSE"); FIN.forget()
    assert G.own_spend_inr(NOW) == own0 and FIN.wide_cover(NOW) == 5000       # the rows are STILL covered ...
    with pytest.raises(M.LaneClosed): M.ask("writer", "s", "p", want_json=False, episode=CRD)       # ... and the next call is refused
    _open(setting, monkeypatch, lines=[{"usd": 200, "from": "2026-12-06", "until": "2027-01-05"}])       # LAST CLAUSE: a row outside every line is his
    base = G.own_spend_inr(NOW); _plant("CRD-doctor-20261203-0", 700, day="2026-12-03")
    assert G.own_spend_inr(NOW) - base == 700


def test_the_wide_cover_is_held_when_a_line_is_replaced(setting, monkeypatch):
    _open(setting, monkeypatch); _plant("EP1", 500); _plant(CRD, 2000)
    FIN.watch(_Brief())                                                    # D11's daily run writes the held figure
    assert json.loads(core.S("CREDIT_WIDE_COVERED")) == {"2026-12": 2000}
    _open(setting, monkeypatch, lines=[{"usd": 200, "from": "2027-01-01", "until": "2027-01-31"}])       # he replaces the ended line mid-month
    assert FIN.wide_cover(NOW) == 2000                                      # the held figure keeps what the credit did pay
    jan = dt.datetime(2027, 1, 11, 6, 0, tzinfo=UTC)
    assert FIN.wide_cover(jan) == 0.0


def test_the_breaker_of_v4_is_untouched(setting, monkeypatch):
    _open(setting, monkeypatch); _plant("EP1", 1000)
    c0 = FIN.cover(NOW)
    _plant(CRD, 5000)
    assert FIN.cover(NOW) == c0 == 1000 and FIN.cover(NOW) <= core.S("CREDIT_COVER_MONTH_MAX_INR", float)
    assert FIN.credit(NOW)["spent_inr"] == 6000                             # the line still counts every row


def test_the_breaker_of_v4_is_untouched_on_the_three_cells(setting, monkeypatch):
    _open(setting, monkeypatch); setting("CLAUDE_CREDIT_LINES", ""); FIN.forget(); _plant("EP1", 1000)          # V4b: empty = V4's three cells as one line (credit()'s own path)
    c0 = FIN.cover(NOW)
    _plant(CRD, 5000)
    assert FIN.cover(NOW) == c0 == 1000 and FIN.cover(NOW) <= core.S("CREDIT_COVER_MONTH_MAX_INR", float)
    assert FIN.credit(NOW)["spent_inr"] == 6000                             # the line still counts every row


def test_a_lane_runs_only_inside_its_day(setting, monkeypatch):
    _open(setting, monkeypatch); _plant("EP1", 990); _plant(CRD, 2000)
    day = FIN.wide_day(NOW); assert day == pytest.approx(11860 / 17, abs=0.01)
    called = []
    assert FIN.wide_run("doctor", day + 1, lambda: called.append(1), NOW)[0] == "no room" and not called
    assert FIN.wide_run("doctor", 10, lambda: "x", NOW) == ("ran", "x")
    def boom(): raise ValueError("the call broke")
    assert FIN.wide_run("gold", 10, boom, NOW)[0] == "failed" and json.loads(core.S("CREDIT_WIDE_FAILED")) == {"gold": "2026-12-11"}
    assert FIN.wide_run("gold", 10, lambda: called.append(2), NOW)[0] == "failed" and not called          # not again that day
    setting("CREDIT_WIDE_CALLS_DAY", "2"); _plant("CRD-exam-20261211-0", 1, day="2026-12-11"); _plant("CRD-exam-20261211-1", 1, day="2026-12-11")
    assert FIN.wide_run("exam", 3, lambda: called.append(3), NOW)[0] == "quota" and not called
    setting("CREDIT_TRUE_ZERO_OK", "FALSE")
    assert FIN.wide_run("exam", 3, lambda: called.append(4), NOW) == ("closed", "your true zero is not confirmed (CREDIT_TRUE_ZERO_OK)") and not called


def test_every_wide_call_is_a_line(setting):
    assert {l["key"] for l in CG.lines("credit")} == set(FIN.LANES)
    assert not {l["key"] for l in CG.lines("long")} & set(FIN.LANES)


def test_v4bs_credit_lines_are_the_shape_the_wide_lanes_read(setting, monkeypatch):
    """RULINGS_V4c1 R1: V4b's names as step 2 reads them, on V4b's own code - red without V4b's credit-lines step and red on the scratch shim."""
    from whatifs.org import strategy as STR
    for k, v in (("CLAUDE_CREDIT_LINES", ""), ("CREDIT_TRUE_ZERO_OK", "FALSE"), ("CREDIT_SWEEP_H", "72")):
        assert k in core.DEFAULTS and str(core.DEFAULTS[k][0]) == v, k
    assert {"CLAUDE_CREDIT_LINES", "CREDIT_TRUE_ZERO_OK"} <= set(STR.OWNER_ONLY)         # the CEO can never confirm his true zero itself
    ended = {"usd": 100, "from": "2026-11-01", "until": "2026-11-30"}
    _open(setting, monkeypatch, lines=LINE + [ended]); _plant(CRD, 700); _plant("EP1", 300)
    assert [str(l["until"])[:10] for l in FIN._lines(NOW)] == ["2026-11-30", "2026-12-31"]          # an ended line too, the oldest expiry first
    dec = next(l for l in FIN.line_state(NOW) if str(l["until"])[:10] == "2026-12-31")
    assert dec["spent_inr"] == pytest.approx(1000) and dec["left_inr"] == pytest.approx(18800)        # a CRD row uses its line
    setting("CLAUDE_CREDIT_LINES", ""); FIN.forget()
    assert [(str(l["from"])[:10], str(l["until"])[:10]) for l in FIN._lines(NOW)] == [("2026-12-01", "2026-12-31")]   # "" = V4's three cells as one line


def test_a_line_below_the_floor_is_open_but_has_no_room(setting, monkeypatch):
    """RULINGS_V4c1 R3: "open" is by the line's dates (V4b); below the floor the lanes are open, the room is 0 and no lane runs."""
    dec31 = dt.datetime(2026, 12, 31, 6, 0, tzinfo=UTC)                                # the last day: no pace term, only the floor
    _open(setting, monkeypatch, now=dec31); _plant("EP1", 19800 - 2000)                # Rs 2,000 left, under the floor of 2,970
    called = []
    assert FIN.wide_why() == "" and FIN.wide_room(dec31) == 0.0
    assert FIN.wide_run("doctor", 1, lambda: called.append(1), dec31)[0] == "no room" and not called


def test_a_wide_lanes_n_is_the_months_count(setting, monkeypatch):
    """RULINGS_V4c1 R4: n of the doctor (long videos still to make x share / 100) and of the explore rounds (rounds a week x the weeks left)."""
    _open(setting, monkeypatch); setting("DOCTOR_SHARE_PCT", "50"); setting("EXPLORE_ROUNDS_WEEK", "7")
    monkeypatch.setattr(G, "episodes_left_this_month", lambda now=None: 4)
    n = {l["key"]: l["n"] for l in CG.lines("credit")}
    assert n["doctor"] == pytest.approx(2.0) and n["explore"] == pytest.approx(21.0)          # 11 Dec: 21 days with today, 7 a week


def test_the_wide_door_is_the_first_statement_of_ask_and_ask_batch():
    """RULINGS_V4c1 R6: the door stands before the fake branch and before any door V4b's final adds - checked on the merged tree."""
    import ast, textwrap
    def first(fn):
        body = ast.parse(textwrap.dedent(inspect.getsource(fn))).body[0].body
        if isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant): body = body[1:]
        return ast.unparse(body[0])
    assert first(M.ask) == "wide = _wide_door(episode)" and first(M.ask_batch) == "_wide_door(episode, batch=True)"


def test_a_lane_reads_todays_rows_afresh(setting, monkeypatch):
    """RULINGS_V4c1 R7: wide_run reads Cost_Log afresh, so a row the last job wrote inside the cache's 600 s counts against the day."""
    _open(setting, monkeypatch); setting("CREDIT_WIDE_CALLS_DAY", "1"); FIN.wide_day(NOW)                 # the rows are cached now
    core.store().append("Cost_Log", [{"ts": "2026-12-11T05:00:00Z", "episode_id": "CRD-exam-20261211-0", "item": "claude_writer",
                                      "provider": "anthropic", "units": 1, "inr": 1, "basis": "list", "role": "writer"}])   # no forget()
    assert FIN.wide_run("exam", 1, lambda: "x", NOW)[0] == "quota"


def test_a_failed_wide_job_is_logged(setting, monkeypatch):
    """F1: a job that raises inside wide_run shuts its lane AND writes one WARN naming the lane."""
    _open(setting, monkeypatch); logged = []
    monkeypatch.setattr(FIN, "log", lambda msg, lvl="INFO", *a, **k: logged.append((lvl, str(msg))))
    def boom(): raise ValueError("the call broke")
    assert FIN.wide_run("gold", 10, boom, NOW)[0] == "failed"
    assert len([1 for lv, m in logged if lv == "WARN" and "the wide lane gold failed" in m]) == 1, logged


def test_a_credit_call_never_leaves_claude(setting, monkeypatch):
    """F6: with every Claude model failing, a credit-only call raises LaneClosed (never RuntimeError, never another provider)."""
    _open(setting, monkeypatch)
    def boom(*a, **k): raise OSError("planted")
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_claude", boom); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    with pytest.raises(M.LaneClosed, match="no Claude model answered"): M.ask("writer", "s", "p", want_json=False, episode=CRD)
