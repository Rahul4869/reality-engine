"""v12 B9 step 1 - THE PROMISED HOUR (DESIGN_B9 3.K.1): every input of his is acknowledged with the day its answer is due, and that hour is on the
record (tab Owner_Desk, column `due`). Times are passed as `now=`; no clock and no randomness."""
import pytest
from whatifs import core
from whatifs.org import desk as DESK

@pytest.fixture(autouse=True)
def _clock_on(fresh_store, setting):
    setting("DESK_CLOCK_ON", "TRUE"); setting("STRATEGY_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")

def T(s): return core.parse_iso(s)
def _rows(): return core.store().rows("Owner_Desk")
def _fail(monkeypatch):
    def boom(text): raise RuntimeError("the model did not answer")
    monkeypatch.setattr(DESK, "weigh", boom)
LABELS = {"kind": "other", "restated": "more of the night sky in every Short", "department": "none", "raises_breakout": False, "why": "a wish about the look",
          "needs_code": False, "new_arm": False}

def test_the_ack_names_the_hour_of_the_next_morning_message(monkeypatch):
    _fail(monkeypatch)
    n, line = DESK.take("More of the night sky in every Short, please.", "dashboard", ref="a-1", now=T("2026-11-27T12:00:00Z"))
    assert line == f"Saved word for word as your input {n}. You will have the answer with the morning message of Sat 28 Nov.", line
    assert T(_rows()[-1]["due"]) == T("2026-11-28T03:30:00Z"), _rows()[-1]

def test_an_input_after_the_hour_is_due_the_next_day():
    assert DESK.due(T("2026-11-27T03:30:00Z"), 9, 24) == T("2026-11-28T03:30:00Z")          # 09:00 India time: the morning message has gone
    assert DESK.due(T("2026-11-27T18:20:00Z"), 9, 24) == T("2026-11-28T03:30:00Z")          # 23:50 India time
    assert DESK.due(T("2026-11-27T02:00:00Z"), 9, 24) == T("2026-11-27T03:30:00Z")          # 07:30 India time: this morning's message is more than an hour away

def test_in_the_hour_before_the_days_bound_wins_and_no_morning_words(monkeypatch):
    _fail(monkeypatch)
    n, line = DESK.take("More of the night sky in every Short, please.", "dashboard", ref="a-2", now=T("2026-11-27T03:00:00Z"))      # 08:30 India time
    assert T(_rows()[-1]["due"]) == T("2026-11-28T03:00:00Z"), _rows()[-1]
    assert line.endswith("You will have the answer on Sat 28 Nov.") and "morning message" not in line, line

def test_due_crosses_a_month_end():
    d = DESK.due(T("2026-11-30T12:00:00Z"), 9, 24)
    assert d == T("2026-12-01T03:30:00Z") and DESK.ack(5, d) == "Saved word for word as your input 5. You will have the answer with the morning message of Tue 01 Dec."

def test_over_the_cap_the_ack_names_the_first_of_the_month(setting):
    setting("DESK_MONTHLY_CAP_INR", "0")
    n, line = DESK.take("Night sky in the Shorts, please.", "dashboard", ref="a-3", now=T("2026-11-27T12:00:00Z"))
    assert "You will have the answer with the morning message of Tue 01 Dec. (this month's money" in line and line.endswith("is used, so it is read on 01 Dec.)"), line
    assert T(_rows()[-1]["due"]) == T("2026-12-01T03:30:00Z") and DESK.CAPPED in _rows()[-1]["how"], _rows()[-1]

def test_off_the_ack_is_todays_words(monkeypatch, setting):
    setting("DESK_CLOCK_ON", "FALSE"); _fail(monkeypatch)
    n, line = DESK.take("More of the night sky in every Short, please.", "dashboard", ref="a-4", now=T("2026-11-27T12:00:00Z"))
    assert line == DESK.ACK.format(n=n), line

def test_off_the_row_has_no_due(monkeypatch, setting):
    setting("DESK_CLOCK_ON", "FALSE"); setting("DESK_MONTHLY_CAP_INR", "0")
    DESK.take("Night sky in the Shorts, please.", "dashboard", ref="a-5", now=T("2026-11-27T12:00:00Z"))
    assert not _rows()[-1].get("due") and not DESK.clock_on(), _rows()[-1]

def test_the_default_bound_is_a_day():
    assert core.DEFAULTS["DESK_ANSWER_H"][0] == "24" and core.DEFAULTS["DESK_CLOCK_ON"][0] == "TRUE"

def test_an_input_answered_at_once_gets_its_answer_not_a_promise(monkeypatch):
    monkeypatch.setattr(DESK, "weigh", lambda text: dict(LABELS))
    n, line = DESK.take("More of the night sky in every Short, please.", "dashboard", ref="a-6", now=T("2026-11-27T12:00:00Z"))
    r = _rows()[-1]; assert r["verdict"] == "PARKED" and line == DESK._line(r) and "You will have the answer" not in line and r["due"], (line, r)
    real = DESK.weigh_row          # the same-second race of R17 (10 e): the tick weighed the row first, so take's own weighing finds a verdict and returns None
    monkeypatch.setattr(DESK, "weigh_row", lambda ref, now=None, waiting=False: (real(ref, now), None)[1])
    n2, line2 = DESK.take("Fewer numbers on screen in the Shorts.", "dashboard", ref="a-7", now=T("2026-11-27T12:00:00Z"))
    r2 = _rows()[-1]
    assert r2["verdict"] and line2.startswith(f"Saved word for word as your input {n2}; read as:") and "You will have the answer" not in line2 and r2["due"], (line2, r2)

def test_a_second_capping_keeps_the_first_due(setting):
    setting("DESK_MONTHLY_CAP_INR", "0")
    DESK.take("Night sky in the Shorts, please.", "dashboard", ref="a-8", now=T("2026-11-27T12:00:00Z"))
    d1 = _rows()[-1]["due"]; assert T(d1) == T("2026-12-01T03:30:00Z")
    assert DESK.weigh_row(_rows()[-1]["ref"], T("2026-12-01T05:00:00Z")) is None                        # the 1st, still over the cap
    r = _rows()[-1]; assert r["due"] == d1 and DESK.CAPPED in r["how"] and not r["verdict"], r
