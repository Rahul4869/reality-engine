"""Job 89 part 4: a Cost_Log row written twice (its answer was lost and the same row went again: the same cid) is one payment to a film's own money stop, as it is to the month's (core._spend_base). Offline, WI_FAKE=1."""
from whatifs import comicfilm as CF, core


def _row(cid, inr, ep="SC202701030700001"): return {"ts": "2027-01-03T07:00:00Z", "episode_id": ep, "item": "eleven_tts", "provider": "fal", "inr": str(inr), "cid": cid}


def test_a_row_written_twice_is_paid_once_by_the_film(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "FAKE", True); monkeypatch.setattr(core, "WORK", str(tmp_path)); st = core.LocalStore(); monkeypatch.setattr(core, "_store", st)
    st.append("Cost_Log", [_row("a1", 100), _row("a1", 100), _row("b2", 50), _row("", 7), _row("", 7), _row("c3", 30, ep="SC202701030700001|short"), _row("z9", 999, ep="SC999")])
    assert CF._spent("SC202701030700001") == 100 + 50 + 7 + 7 + 30      # a row with no cid of its own is never taken for another
