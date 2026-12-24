"""Drive full forecast: from measured use of the last 30 days, warn once with the plain full day when 30 days or less remain; nothing deleted; 100 GB free gets no card. Offline."""
import datetime as dt
import time_machine
from whatifs import core, notify as NT, preflight as PF, publish as PUB

UTC = dt.timezone.utc


def _drive_cards(status=None):
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "drive_full" and (status is None or r.get("status") == status)]


def _walk_weeks(monkeypatch, start, readings):
    out = []
    for weeks, left_gb in readings:
        with time_machine.travel(start + dt.timedelta(weeks=weeks), tick=False):
            monkeypatch.setattr(PF, "drive_left_gb", lambda g=left_gb: g)
            out.append(PF.drive_room())
    return out


def test_one_gb_per_week_with_4_gb_free_warns_once_with_plain_day(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    deleted = []
    monkeypatch.setattr(PUB, "drive_delete", lambda *a, **k: deleted.append(a))

    start = dt.datetime(2026, 12, 1, 9, tzinfo=UTC)
    results = _walk_weeks(monkeypatch, start, [(0, 8.0), (1, 7.0), (2, 6.0), (3, 5.0)])
    assert results == [True, True, True, True]
    assert _drive_cards() == []

    # Week 4 (29 Dec 2026): 4.0 GB free at 1 GB/week -> full in 28 days = 26 January 2027.
    now = start + dt.timedelta(weeks=4)
    with time_machine.travel(now, tick=False):
        monkeypatch.setattr(PF, "drive_left_gb", lambda: 4.0)
        assert PF.drive_room() is True
    cards = _drive_cards("OPEN")
    assert len(cards) == 1
    assert "26 January 2027" in cards[0]["text"]
    assert "4.0 GB" in cards[0]["text"]
    assert "1.0 GB a week" in cards[0]["text"]
    assert deleted == []

    # While open, the same card is not sent again.
    with time_machine.travel(now + dt.timedelta(days=1), tick=False):
        monkeypatch.setattr(PF, "drive_left_gb", lambda: 3.9)
        assert PF.drive_room() is True
    assert len(_drive_cards()) == 1

    # Freeing space closes the warning card.
    with time_machine.travel(now + dt.timedelta(days=2), tick=False):
        monkeypatch.setattr(PF, "drive_left_gb", lambda: 100.0)
        assert PF.drive_room() is True
    assert _drive_cards("OPEN") == []
    assert _drive_cards()[0]["status"] == "ANSWERED"


def test_one_gb_per_week_with_100_gb_free_sends_no_card(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)

    start = dt.datetime(2026, 12, 1, 9, tzinfo=UTC)
    results = _walk_weeks(monkeypatch, start, [(0, 104.0), (1, 103.0), (2, 102.0), (3, 101.0), (4, 100.0)])
    assert results == [True, True, True, True, True]
    assert _drive_cards() == []


def test_one_heavy_day_is_no_pace(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    start = dt.datetime(2026, 12, 1, 9, tzinfo=UTC)
    for d, left in ((0, 14.0), (1, 13.0), (2, 12.9)):
        with time_machine.travel(start + dt.timedelta(days=d), tick=False):
            monkeypatch.setattr(PF, "drive_left_gb", lambda g=left: g)
            assert PF.drive_room() is True
    assert _drive_cards() == []


def test_readings_older_than_30_days_do_not_trigger_a_card(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)

    start = dt.datetime(2026, 11, 1, 9, tzinfo=UTC)
    with time_machine.travel(start, tick=False):
        monkeypatch.setattr(PF, "drive_left_gb", lambda: 20.0)
        assert PF.drive_room() is True
    with time_machine.travel(start + dt.timedelta(days=40), tick=False):
        monkeypatch.setattr(PF, "drive_left_gb", lambda: 4.0)
        assert PF.drive_room() is True
    assert _drive_cards() == []
