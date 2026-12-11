"""JOB 17 part O (duet/roles-check): failing tests for the faults found in PART O (branch week-10dec-roles-o, head 0eda565).
Each test states what a viewer must get; it fails on the head named above. Fake mode only; no real service is called."""
import datetime as dt
from whatifs import core, shorts2 as SH

T0 = dt.datetime(2026, 12, 15, 6, 0, tzinfo=dt.timezone.utc)


def test_o1_his_topic_never_breaks_the_open_series_a_viewer_was_promised():
    """O1: a format-B Short ends on 'what tomorrow brings' (formats.SHORTS['B'] ending next_day) and the next B Short is that series' next day
    (shorts2._series). His topic is taken before the series (shorts2.py:281, before :284): the viewer promised day 2 gets his topic instead,
    and since `_series` reads the newest made B Short, the open series is never told again. His topic belongs in the next Short that is not a
    promised next day."""
    st = core.store()
    st.append("Specials", [{"ts": core.iso(T0 - dt.timedelta(days=1)), "id": "SHB1", "kind": "short", "format": "B", "premise": "a day without the sun",
                            "status": "POSTED", "made": core.iso(T0 - dt.timedelta(days=1)), "script": "Hour one.\nTomorrow the sea freezes."}])
    st.append("Premise_Bench", [{"bench_id": "BOWN1", "added": core.iso(T0), "status": "READY", "premise": "what if the Moon stopped turning",
                                 "headline": "Moon", "combined": "", "source": "owner_input|7", "src": "owner", "demand_json": "{}"}])
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("STRATEGY_ON", "TRUE"), ("OWNER_READBACK_ON", "FALSE")): core.set_setting(k, v)
    before = SH.pick_topic(None, T0, "B")
    assert before and before.get("series") == 2 and before["premise"] == "a day without the sun", before          # the series' day 2, as before
    core.set_setting("OWNER_READBACK_ON", "TRUE")
    t = SH.pick_topic(None, T0, "B")
    assert t.get("series") == 2 and t["premise"] == "a day without the sun", f"his topic took the promised day 2 of the open series: {t}"
