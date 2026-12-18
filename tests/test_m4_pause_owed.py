"""JOB 26 T5 (plan of 18 Dec, F10, F11, F68): lost means lost. A long video DROPPED after its upload (contract._drop_unposted writes the row with
its yt_id) is a lost place of its month, made up once; a Short kept by the release rule ('HELD (') is neither made nor lost, in the cadence's count
and in the make-up's count alike. The pause tally of T5 is replaced by P1 (the desk, 18 Dec): its tests are P1's. Fake mode, no keys."""
from tests.test_roles_b3 import T, eps, SUN, plan, iso      # noqa: F401 - plan is the make-up's fixture
from whatifs import core, makeup as MU, governor as G, shorts2 as SH, specials as SP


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
