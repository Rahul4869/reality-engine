"""Reminders of an ending key: renewing a key to a new date brings back its 14-day and 3-day cards for the new date; the same date is never told twice. Offline."""
import datetime as dt
from whatifs import caretaker as CT, core, notify as NT, publish as PUB

UTC = dt.timezone.utc
ITEM = "GitHub merge key (GH_MERGE_TOKEN)"


def _setup(monkeypatch, expires):
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    core.store().append("Expiry_Calendar", [{"item": ITEM, "expires": expires, "renew": "Regenerate it", "reminded": ""}])


def _cards(status=None):
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "expiry" and (status is None or r.get("status") == status)]


def test_renewed_key_reminds_again_at_14_and_3_days_without_repeating_a_date(monkeypatch):
    _setup(monkeypatch, "2026-12-10")
    st = core.store()

    assert CT.expiry_check(dt.datetime(2026, 11, 25, 9, tzinfo=UTC)) == []
    assert CT.expiry_check(dt.datetime(2026, 11, 26, 9, tzinfo=UTC)) == [f"{ITEM}:14"]
    assert CT.expiry_check(dt.datetime(2026, 11, 27, 9, tzinfo=UTC)) == []
    assert CT.expiry_check(dt.datetime(2026, 12, 7, 9, tzinfo=UTC)) == [f"{ITEM}:3"]
    assert CT.expiry_check(dt.datetime(2026, 12, 8, 9, tzinfo=UTC)) == []
    assert len(_cards()) == 2

    st.update("Expiry_Calendar", "item", ITEM, {"expires": "2027-12-10"})
    assert CT.expiry_check(dt.datetime(2027, 11, 25, 9, tzinfo=UTC)) == []
    assert CT.expiry_check(dt.datetime(2027, 11, 26, 9, tzinfo=UTC)) == [f"{ITEM}:14"]
    assert CT.expiry_check(dt.datetime(2027, 11, 27, 9, tzinfo=UTC)) == []
    assert CT.expiry_check(dt.datetime(2027, 12, 7, 9, tzinfo=UTC)) == [f"{ITEM}:3"]
    assert CT.expiry_check(dt.datetime(2027, 12, 8, 9, tzinfo=UTC)) == []
    assert len(_cards()) == 4

    # Reverting to an already-reminded date does not tell that date twice.
    st.update("Expiry_Calendar", "item", ITEM, {"expires": "2026-12-10"})
    assert CT.expiry_check(dt.datetime(2026, 12, 8, 9, tzinfo=UTC)) == []
    assert len(_cards()) == 4


def test_done_stops_old_date_and_renewal_brings_both_new_reminders(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE")
    _setup(monkeypatch, "2026-12-10")
    st = core.store()

    assert CT.expiry_check(dt.datetime(2026, 11, 26, 9, tzinfo=UTC)) == [f"{ITEM}:14"]
    old_card = _cards("OPEN")[0]
    assert NT.answer(old_card["id"], "RENEWED") == f"noted: {ITEM} is renewed"
    assert CT.expiry_check(dt.datetime(2026, 12, 7, 9, tzinfo=UTC)) == []

    st.update("Expiry_Calendar", "item", ITEM, {"expires": "2027-12-10"})
    assert CT.expiry_check(dt.datetime(2027, 11, 26, 9, tzinfo=UTC)) == [f"{ITEM}:14"]
    new_card = _cards("OPEN")[0]
    assert "10 Dec 2027" in new_card["text"]
    assert NT.answer(new_card["id"], "RENEWED") == f"noted: {ITEM} is renewed"
    assert _cards("OPEN") == []
    assert CT.expiry_check(dt.datetime(2027, 12, 7, 9, tzinfo=UTC)) == []
