"""UPDATE2 D2 (Duet 20D finding 2): in a month whose long-video count is met before its last slot, no false "Production stopped" alarm.
Case: PUBLISH_DAYS Sat, STANDARD_MAX_LONG_PER_MONTH 4, January 2027 (Saturdays 2, 9, 16, 23, 30). Made 2, 9, 16, 23 Jan; the 30 Jan slot is
refused for 'count' by design, so on 30 Jan evening (and on 1 Feb, while that slot is still inside the 7 days) the stall alarm is not sent.
A slot that was really due and not made is still told. Fake mode; time planted."""
import datetime as dt
import pytest
from whatifs import core, governor as G
from whatifs.org import memos as M

Z = "%Y-%m-%dT%H:%M:%SZ"
UTC = dt.timezone.utc


def _stall_rows(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "pipeline_stop"]


@pytest.fixture
def january(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); setting("PUBLISH_DAYS", "Sat"); setting("STANDARD_MAX_LONG_PER_MONTH", "4"); setting("BUDGET_MODE", "standard")
    st = core.store()
    def made(days):
        rows = []
        for d in days:
            slot = dt.datetime(2027, 1, d, 15, 0, tzinfo=UTC); up = (slot - dt.timedelta(days=1)).strftime(Z)
            rows.append({"episode_id": f"EPJAN{d:02d}", "status": "LIVE", "yt_id": f"y{d}", "slot_et": slot.strftime(Z), "updated": up, "uploaded_at": up})
        st.append("Episodes", rows)
    def at(t): monkeypatch.setattr(G, "now_utc", lambda: t); return t
    return st, made, at


def test_count_met_on_30_jan_no_stall_alarm(january):
    st, made, at = january
    made([2, 9, 16, 23])
    now = at(dt.datetime(2027, 1, 30, 23, 0, tzinfo=UTC))
    assert G.long_videos_this_month() == 4 and not G.can_start_episode()[0] and G.start_reason(G.can_start_episode()[1]) == "count"
    assert M.stall(st, now) == "" and _stall_rows() == [], _stall_rows()
    assert not any("No long video was made in 7 days" in str(r.get("text")) for r in core.store().rows("Owner_Actions"))


def test_on_1_feb_the_count_met_january_slot_is_still_not_due(january):
    st, made, at = january
    made([2, 9, 16, 23])
    now = at(dt.datetime(2027, 2, 1, 12, 0, tzinfo=UTC))            # 30 Jan is inside the 7 days; February's count is 0
    assert M.stall(st, now) == "" and _stall_rows() == [], _stall_rows()


def test_a_slot_really_due_and_not_made_is_still_told(january):
    st, made, at = january
    made([2, 9, 16])                                                 # 3 of 4: the 23 Jan slot was due and not made
    now = at(dt.datetime(2027, 1, 25, 12, 0, tzinfo=UTC))
    assert M.stall(st, now) and len(_stall_rows()) == 1
    assert "No long video was made in 7 days" in _stall_rows()[0]["text"]


def test_february_slot_not_made_is_told(january):
    st, made, at = january
    made([2, 9, 16, 23])
    now = at(dt.datetime(2027, 2, 7, 12, 0, tzinfo=UTC))             # 6 Feb was due (February's count 0) and not made
    assert M.stall(st, now) and len(_stall_rows()) == 1
