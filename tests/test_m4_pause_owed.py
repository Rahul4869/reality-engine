"""JOB 26 T5 (plan of 18 Dec, F10, F11, F68): lost means lost. A long video DROPPED after its upload (contract._drop_unposted writes the row with
its yt_id) is a lost place of its month, made up once; a Short kept by the release rule ('HELD (') is neither made nor lost, in the cadence's count
and in the make-up's count alike. The pause tally of T5 is replaced by P1 (the desk, 18 Dec): its tests are P1's. Fake mode, no keys."""
from tests.test_roles_b3 import T, eps, SUN, plan, iso      # noqa: F401 - plan is the make-up's fixture
from whatifs import core, makeup as MU, governor as G, shorts2 as SH, specials as SP
import datetime as dt
import time_machine


def test_a_real_dropped_long_video_is_lost_and_replaced_once(plan, monkeypatch):
    monkeypatch.setattr(G, "now_utc", lambda: SUN); monkeypatch.setattr(MU, "now_utc", lambda: SUN)
    eps(("2026-12-05T15:00:00Z", "DROPPED", "abcDEF12345"), ("2026-12-12T15:00:00Z", "LIVE", "y2"), ("2026-12-19T15:00:00Z", "LIVE", "y3"),
        ("2026-12-26T15:00:00Z", "SCHEDULED", "y4"))
    assert G.long_videos_this_month() == 3                                              # the dropped film frees its place
    assert MU.long_lost("2026-12", now=SUN) == 1 and MU.long_left_over("2026-12", now=SUN) == 1
    assert MU.long_slots(now=SUN) == [T("2026-12-21 15:00")]                          # ONE replacement, on the next free day
    core.store().append("Episodes", [{"episode_id": "EPR", "slot_et": "2026-12-21T15:00:00Z", "status": "PRODUCING", "yt_id": ""}])
    assert MU.long_slots(now=SUN) == []                                               # never a second one


def test_a_kept_short_is_neither_made_nor_lost_in_both_counts(plan):
    st = SP.kept_status("not every gate ran (short_look)"); assert st.startswith("HELD (")
    core.store().append("Specials", [{"ts": iso(T("2026-12-06 12:00")), "id": "SHK6", "kind": "short", "status": st, "made": iso(T("2026-12-06 12:20"))}])
    r = core.store().rows("Specials")[-1]; assert SH._kept(r)
    now = T("2026-12-10 12:00")
    assert SH.made_this_month(now) == 0                                                # the cadence: not made (K3)
    assert MU.short_made("2026-12") == 0 and MU.short_lost("2026-12") == 0            # the make-up: the same - neither made nor lost


@time_machine.travel(dt.datetime(2026, 12, 16, 12, 0, tzinfo=dt.timezone.utc), tick=False)          # JOB 47 item 3, the same clock: from 12:00 UTC 20 Dec the slot 7 hours back fell on 20 Dec
# (US Eastern), so Saturday 19 Dec had no row and makeup.long_missed counted it - the month read 2 lost places where this test wants its 1
def test_a_timed_out_upload_is_told_and_made_up(monkeypatch, setting):
    """T5b (F56): a long video whose job died after its upload (a VISUALS row with a real yt_id, untouched 7 hours) is made private, told to him
    ONCE in one plain line, marked lost_after_upload, and its place is a lost place of the month (makeup.long_lost) - the make-up decides as for any other."""
    import datetime as dt
    from whatifs import manage as MG, publish as PUB
    monkeypatch.setattr(MG, "audit_gate", lambda eps: (False, "stop here"))
    priv = []; monkeypatch.setattr(PUB, "yt_set_privacy", lambda vid, p: priv.append((vid, p)) or True)
    setting("MAKEUP_ON", "TRUE")
    now = core.now_utc(); old = (now - dt.timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Episodes", [{"episode_id": "EPU", "slot_et": old, "status": "VISUALS", "yt_id": "abcDEF12345", "title": "The Glass Sea", "notes": "attempts=1", "updated": old}])
    MG._produce_slot(core.store().rows("Episodes")); r = core.store().rows("Episodes")[0]
    assert priv == [("abcDEF12345", "private")] and r["status"] == "FAILED" and "lost_after_upload" in r["notes"] and r["notes"].startswith("timed out"), r
    MG._produce_slot(core.store().rows("Episodes"))
    told = [a for a in core.store().rows("Owner_Actions") if "stopped after its upload" in str(a.get("text") or "")]
    assert len(told) == 1 and told[0]["text"].startswith("The Glass Sea stopped after its upload; it is kept private"), told
    assert MU.long_lost(old[:7], now=now) == 1


@time_machine.travel(dt.datetime(2026, 12, 16, 12, 0, tzinfo=dt.timezone.utc), tick=False)          # JOB 47 item 3 (the desk): the clock is pinned - on the real calendar, from 19 Dec
# (a Saturday after LONG_OWED_FROM 2026-12-14 that passed with no row: makeup.long_missed counts it, rightly) the month read 2 lost places; on a Wednesday before any such day it is this test's 1
def test_a_room_check_that_breaks_starts_no_long_video_and_writes_a_skipped_row(monkeypatch, setting):
    """T5c (F64, DC): the machine-time room check raises - the long video due now is NOT started (a check that cannot count is not an open gate):
    its slot gets an Episodes row SKIPPED, 'machine time could not be counted', and that slot is a lost place of its month (makeup.long_lost)."""
    import datetime as dt
    from whatifs import manage as MG, machine_time as MT, ladder as LAD
    setting("MAKEUP_ON", "TRUE")
    now = core.now_utc(); slot = (now + dt.timedelta(hours=2)).replace(second=0, microsecond=0)
    monkeypatch.setattr(MG, "next_slots", lambda n=3, after=None: [slot]); monkeypatch.setattr(MG, "_makeup_slots", lambda eps: [])
    monkeypatch.setattr(MG, "audit_gate", lambda eps: (True, "")); monkeypatch.setattr(G, "can_start_episode", lambda *a, **k: (True, ""))
    monkeypatch.setattr(LAD, "gate", lambda *a, **k: (True, "", None))
    monkeypatch.setattr(MT, "room", lambda kind, now=None: (_ for _ in ()).throw(RuntimeError("the Sheet hiccuped")))
    s = slot.strftime("%Y-%m-%dT%H:%M:%SZ")
    assert MG._produce_slot(core.store().rows("Episodes")) is None
    rows = [e for e in core.store().rows("Episodes") if e.get("slot_et") == s]
    assert len(rows) == 1 and rows[0]["status"] == "SKIPPED" and rows[0]["notes"] == "machine time could not be counted", rows
    assert MU.long_lost(s[:7], now=slot + dt.timedelta(hours=1)) == 1
    monkeypatch.setattr(MT, "room", lambda kind, now=None: (True, ""))
    assert MG._produce_slot(core.store().rows("Episodes")) is None                     # the skipped slot stays skipped: never started late
