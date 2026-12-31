"""UPDATE2 D6 (Duet 20D finding 6): the stall alarm's newest-made time falls back for a MADE row uploaded before `uploaded_at` existed (a
`yt_id`, no `uploaded_at`): its `public_at`, then its `slot_et` - never "never made", and still never `updated` (DUET 20 (8)). And a stall
alarm still open under the old key (the newest `updated`, before the F8 mend) is not sent a second time under the new key at the merge.
Fake mode; time planted."""
import datetime as dt
import pytest
from whatifs import core, governor as G, notify as NT
from whatifs.org import memos as M

Z = "%Y-%m-%dT%H:%M:%SZ"
UTC = dt.timezone.utc
NOW = dt.datetime(2027, 1, 13, 12, 0, tzinfo=UTC)                     # a Wednesday; Saturday 9 Jan's slot is inside the 7 days


def _stall_rows(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "pipeline_stop"]


@pytest.fixture
def st(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); setting("PUBLISH_DAYS", "Sat")
    monkeypatch.setattr(G, "now_utc", lambda: NOW)
    return core.store()


def test_a_made_row_with_no_uploaded_at_counts_as_made_by_its_public_at(st):
    st.append("Episodes", [{"episode_id": "EPOLD", "status": "LIVE", "yt_id": "y0", "slot_et": "2026-12-19T15:00:00Z", "updated": "2026-12-19T15:00:00Z"},
                           {"episode_id": "EPPRE", "status": "LIVE", "yt_id": "y1", "slot_et": "2027-01-09T15:00:00Z", "public_at": "2027-01-09T15:00:00Z",
                            "updated": "2026-12-20T10:00:00Z"}])
    assert M._made_at(st.rows("Episodes")[1]) == dt.datetime(2027, 1, 9, 15, 0, tzinfo=UTC)
    assert M.stall(st, NOW) == "" and _stall_rows() == [], _stall_rows()          # made on 9 Jan: no "No long video was made in 7 days"


def test_the_key_is_the_old_videos_own_time_not_never(st):
    st.append("Episodes", [{"episode_id": "EPOLD", "status": "LIVE", "yt_id": "y0", "slot_et": "2026-12-26T15:00:00Z", "updated": "2026-12-26T15:00:00Z"}])
    assert M.stall(st, NOW) and [r["dedupe_key"] for r in _stall_rows()] == [M.STALL_KEY + "2026-12-26T15:00:00Z"]


def test_a_row_never_uploaded_still_counts_as_not_made():
    assert M._made_at({"status": "LIVE", "yt_id": "", "slot_et": "2027-01-09T15:00:00Z", "public_at": "2027-01-09T15:00:00Z"}) is None
    assert M._made_at({"status": "PLANNING", "yt_id": "y", "slot_et": "2027-01-09T15:00:00Z"}) is None
    assert M._made_at({"status": "LIVE", "yt_id": "y", "updated": "2027-01-12T15:00:00Z"}) is None       # never `updated`


def test_an_alarm_open_under_the_old_key_is_not_sent_again(st):
    st.append("Episodes", [{"episode_id": "EPOLD", "status": "LIVE", "yt_id": "y0", "slot_et": "2026-12-26T15:00:00Z", "updated": "2027-01-02T09:00:00Z",
                            "uploaded_at": "2026-12-25T15:00:00Z"}])
    old_key = M.STALL_KEY + "2027-01-02T09:00:00Z"                    # main's key: the newest `updated` of a made row
    assert NT.send("pipeline_stop", "No long video was made in 7 days (sent before the merge).", tier="now", dedupe_key=old_key)
    assert len(_stall_rows()) == 1 and _stall_rows()[0]["status"] in ("OPEN", "QUEUED")
    assert M.stall(st, NOW) == "" and len(_stall_rows()) == 1, _stall_rows()
