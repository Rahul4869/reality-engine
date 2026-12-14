"""DUET 20 finding 2: an on-and-off outage never buys a slot's tries without end. A try an OUTSIDE service failed stays free (JOB 19 (2)), but at most
OUTAGE_FREE_TRIES_MAX (3) of them a slot - shared by every failed row of the slot (a try that failed before the first checkpoint starts a new row) - so a
slot has at most 2 + 3 paid tries. Fake mode."""
import datetime as dt
from whatifs import core, manage as MG, checkpoint as CK

OUT = "fal submit 403: Exhausted balance | outside={o} | attempts={a}"


def _row(o, a, ep="EPX", slot="2027-01-02T14:00:00Z"): return {"episode_id": ep, "slot_et": slot, "status": "FAILED", "notes": OUT.format(o=o, a=a)}


def test_the_cell_is_seeded_with_three():
    assert core.DEFAULTS["OUTAGE_FREE_TRIES_MAX"][0] == "3" and core.S("OUTAGE_FREE_TRIES_MAX", int) == 3


def test_one_rows_free_tries_stop_at_the_cap():
    assert CK.counted(_row(3, 3)) == 0                 # three outages: still free
    assert CK.counted(_row(5, 5)) == 2                 # the fourth and fifth count: the slot's two are used up


def test_the_cell_moves_the_cap(setting):
    setting("OUTAGE_FREE_TRIES_MAX", "1")
    assert CK.counted(_row(2, 2)) == 1
    setting("OUTAGE_FREE_TRIES_MAX", "0")
    assert CK.counted(_row(2, 2)) == 2


def test_the_switch_off_still_counts_every_try(setting):
    setting("OUTAGE_FREE_TRIES_ON", "FALSE")
    assert CK.counted(_row(1, 1)) == 1


def _at(monkeypatch, hours_ahead):
    now = core.now_utc(); slot = MG.next_slots(1, after=now + dt.timedelta(hours=40))[0]
    monkeypatch.setattr(MG, "now_utc", lambda: slot - dt.timedelta(hours=hours_ahead))
    monkeypatch.setattr(MG, "next_slots", lambda n=3, after=None: [slot, slot + dt.timedelta(days=7)])
    monkeypatch.setattr(MG.G, "can_start_episode", lambda: (True, ""))
    return slot.strftime("%Y-%m-%dT%H:%M:%SZ")


def _stored(s, n):
    """n failed tries of slot s, each a NEW row (each failed in the writers' room, before any checkpoint), each an outside failure."""
    st = core.store(); st.append("Episodes", [{"episode_id": f"EPF{i}", "slot_et": s, "status": "FAILED", "notes": OUT.format(o=1, a=1), "updated": core.iso()} for i in range(n)])
    return st.rows("Episodes")


def test_three_outage_rows_keep_the_slot(monkeypatch):
    s = _at(monkeypatch, 10)
    rows = _stored(s, 3)
    assert sum(CK.counted(e) for e in rows) == 0 and MG._produce_slot(rows) == s


def test_five_outage_rows_use_the_slot_up(monkeypatch):
    s = _at(monkeypatch, 10)
    rows = _stored(s, 5)
    assert [CK.counted(e) for e in rows] == [0, 0, 0, 1, 1]
    assert MG._produce_slot(rows) != s                 # 2 + 3 tries: the slot is given up, as two failures of our own give it up


def test_another_slots_outages_are_not_shared(monkeypatch):
    s = _at(monkeypatch, 10)
    st = core.store(); st.append("Episodes", [{"episode_id": f"EPO{i}", "slot_et": "2027-03-01T14:00:00Z", "status": "FAILED", "notes": OUT.format(o=1, a=1)} for i in range(4)])
    rows = _stored(s, 3)
    assert sum(CK.counted(e) for e in rows if e["slot_et"] == s) == 0 and MG._produce_slot(rows) == s
