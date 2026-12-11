"""DUET job 8 review, finding B2: a winner's follow-up whose Short is MADE and KEPT (FILE_HELD) leaves the order open - how many paid tries does one order get?"""
import datetime as dt
from whatifs import core, shorts2 as SH, ladder as LAD

def test_one_follow_up_order_is_paid_again_every_six_hours_while_its_shorts_are_kept(setting):
    NOW = dt.datetime(2026, 12, 11, 6, 0, tzinfo=dt.timezone.utc)
    st = core.store()
    st.append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=3)), "id": "SHW", "kind": "short", "format": "S1", "status": "POSTED", "made": core.iso(NOW - dt.timedelta(days=3)),
                            "premise": "What if the Moon left tonight?", "script": "x", "yt_id": "yt_SHW"}])
    LAD.order_followup("SHW", "yt_SHW", 9000, 1000, 24, NOW)
    tries, t = 0, NOW
    while t < NOW + dt.timedelta(hours=96):
        q = SH.order_due(t)
        if q:                                   # shorts2.run would now make (and PAY for) a whole follow-up Short; this one's file gate keeps it
            tries += 1; sid = f"BRK{t:%Y%m%d%H%M}"
            st.append("Specials", [{"ts": core.iso(t), "id": sid, "kind": "short", "format": "S1", "status": "FILE_HELD (short_stranger)", "made": core.iso(t),
                                    "premise": "What if the Moon left tonight? (follow-up)", "follow_of": "SHW", "script": "x"}])
            rec = {"status": "FILE_HELD (short_stranger)", "made": core.iso(t)}
            assert SH._kept(rec)
            LAD.order_tried("SHW", "made and kept, not posted: FILE_HELD (short_stranger)", t)       # shorts2.py:1122 for a kept breakout Short
        LAD.watch(t)
        t += dt.timedelta(hours=1)
    print("PAID FOLLOW-UP TRIES FOR ONE ORDER:", tries)
    assert tries <= 1, f"one follow-up order was made (and paid) {tries} times in 96 h while each Short was kept"
