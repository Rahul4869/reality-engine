"""DUET 20 finding 9: one money stop, one message. Once the month's money alarm was sent (governor.cap_reached_tell), the stall alarm ("Production
stopped ... the pipeline tries again at every run") is not sent for that month while the money still holds a new long video back - whatever became of
the money alarm (answered Keep, lapsed at 72 h, still open). When the money no longer holds it back (he raised his budget), a stall is told as
before. Fake mode."""
import datetime as dt
import pytest
from whatifs import core, governor as G
from whatifs.org import memos as M

Z = "%Y-%m-%dT%H:%M:%SZ"
MONEY = "Rs 12 left for production this month (Rs 200 of the cap is kept for maintenance), a minimum episode needs about Rs 900"


def _stall_rows(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "pipeline_stop"]


@pytest.fixture
def stopped(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(core, "_f9_clock", dt.datetime(2026, 12, 12, 10, 0, tzinfo=dt.timezone.utc), raising=False)      # UPDATE2 H1: the test holds its own clock (mid-month: "now + 80 h" stays in the alarm's month; on the real clock it was red in the last 80 hours of every month)
    monkeypatch.setattr(core.now_utc, "__code__", (lambda: _f9_clock).__code__)      # noqa: F821 - read in core's globals, where the line above put it (the door of tests/test_partb_to.py's clock)
    st = core.store(); now = core.now_utc(); old = (now - dt.timedelta(days=12)).strftime(Z)
    st.append("Episodes", [{"episode_id": "EPOLD", "status": "LIVE", "yt_id": "y1", "slot_et": old, "updated": old}])
    monkeypatch.setattr(G, "can_start_episode", lambda: (False, MONEY))
    aid = G.cap_reached_tell(MONEY); assert aid and core.S("BUDGET_MAIL_MONTH") == now.strftime("%Y-%m")
    return st, now, aid


@pytest.mark.parametrize("state", ["ANSWERED", "DEFAULTED", "EXPIRED", "OPEN"])
def test_after_the_months_money_alarm_no_stall_message_with_a_false_cause(stopped, state):
    st, now, aid = stopped
    st.update("Owner_Actions", "id", aid, {"status": state, "answer": "BUDGETSET KEEP" if state == "ANSWERED" else ""})
    assert M.stall(st, now) == "" and _stall_rows() == []
    assert M.stall(st, now + dt.timedelta(hours=80)) == "" and _stall_rows() == []          # past the alarm's 72 h


def test_the_cell_alone_still_counts_when_no_row_was_written(stopped, setting):
    st, now, aid = stopped
    st.update("Owner_Actions", "id", aid, {"dedupe_key": "money_stop|moved"})               # the alarm's row is not found: the month's stamp says it was told
    assert M.stall(st, now) == "" and _stall_rows() == []


def test_when_the_money_no_longer_holds_it_back_a_stall_is_told(stopped, monkeypatch):
    st, now, aid = stopped
    st.update("Owner_Actions", "id", aid, {"status": "ANSWERED", "answer": "BUDGETSET 6375"})
    monkeypatch.setattr(G, "can_start_episode", lambda: (True, "Rs 2000 left for production this month"))
    assert M.stall(st, now) and len(_stall_rows()) == 1
