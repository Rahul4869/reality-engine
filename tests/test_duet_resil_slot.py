"""JOB 19 item 2 (job 15 F4): A ONE-HOUR OUTAGE NEVER LOSES A LONG VIDEO. A try an OUTSIDE service failed (steward.outside_cause) is marked on its row
(outside=N) and is not counted against the slot's two tries while the slot can still be made (manage.SLOT_MAKE_H hours ahead); our own failures count
as before; the switch OUTAGE_FREE_TRIES_ON FALSE counts every try. The red case of job 15 is tests/test_duet_outage_production.py. Fake mode."""
import datetime as dt
import pytest
from whatifs import core, manage as MG, checkpoint as CK, steward as ST


def _row(notes, status="FAILED"): return {"episode_id": "EPX", "slot_et": "2027-01-02T14:00:00Z", "status": status, "notes": notes}


@pytest.mark.parametrize("notes,n", [("all models failed for bench: Claude 401 | attempts=1", 0), ("YouTube start 503: offline fault | attempts=2", 1),
                                     ("KeyError: 'id' | attempts=1", 1), ("timed out | attempts=2", 2), ("a check failed | outside=1 | attempts=2", 1),
                                     ("fal submit 403: Exhausted balance | outside=2 | attempts=2", 0)])
def test_only_our_own_failures_are_counted(notes, n):
    assert CK.counted(_row(notes)) == n


def test_the_switch_off_counts_every_try(setting):
    setting("OUTAGE_FREE_TRIES_ON", "FALSE")
    assert CK.counted(_row("YouTube start 503: offline fault | outside=1 | attempts=2")) == 2


def _at(monkeypatch, hours_ahead):
    now = core.now_utc(); slot = MG.next_slots(1, after=now + dt.timedelta(hours=40))[0]
    monkeypatch.setattr(MG, "now_utc", lambda: slot - dt.timedelta(hours=hours_ahead))
    monkeypatch.setattr(MG, "next_slots", lambda n=3, after=None: [slot, slot + dt.timedelta(days=7)])
    monkeypatch.setattr(MG.G, "can_start_episode", lambda: (True, ""))
    return slot.strftime("%Y-%m-%dT%H:%M:%SZ")


def _rows(s, notes, n=2): return [{"episode_id": f"EPF{i}", "slot_et": s, "status": "FAILED", "notes": notes, "updated": core.iso()} for i in range(n)]


def test_two_outage_tries_with_time_left_keep_the_slot(monkeypatch):
    s = _at(monkeypatch, 10)
    assert MG._produce_slot(_rows(s, "fal submit 403: Exhausted balance | outside=1 | attempts=1")) == s


def test_two_failures_of_our_own_still_give_the_slot_up(monkeypatch):
    s = _at(monkeypatch, 10)
    assert MG._produce_slot(_rows(s, "a check failed: the film opens on a card | attempts=1")) != s


def test_too_close_to_the_slot_every_try_counts(monkeypatch):
    s = _at(monkeypatch, MG.SLOT_MAKE_H - 1)
    assert MG._produce_slot(_rows(s, "YouTube start 503: offline fault | outside=1 | attempts=1")) != s


@pytest.mark.parametrize("err,mark", [("all models failed for room: Claude 529 overloaded", "outside=1"), ("KeyError: 'shots'", None)])
def test_a_failed_try_writes_its_outside_mark(monkeypatch, err, mark):
    """episode.produce's failure path, run for real up to the plan stage: a try an outside service failed carries outside=1 and counts 0; our own
    failure carries no mark and counts 1."""
    from whatifs import episode as EP
    def boom(*a, **k): raise RuntimeError(err)
    monkeypatch.setattr(EP, "_stage_plan", boom)
    slot = (core.now_utc() + dt.timedelta(hours=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    with pytest.raises(RuntimeError): EP.produce(slot)
    row = next(e for e in core.store().rows("Episodes") if e.get("slot_et") == slot)
    assert row["status"] == "FAILED" and err in row["notes"], row
    assert (mark in row["notes"]) if mark else ("outside=" not in row["notes"]), row
    assert CK.counted(row) == (0 if mark else 1), row
