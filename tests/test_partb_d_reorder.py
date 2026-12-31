"""TOOLS JOIN PART B, LIST D (D4) - an outside review (job 8, B2): a winner's follow-up order whose Short was MADE and KEPT stayed open, so it was
ordered again every ORDER_WAIT_H hours until the order lapsed (on the review's own rows: 16 paid Shorts in 96 hours; on the real road REVIEW1 S1
stopped it at two). MENDED: a follow-up made is the order's paid Short, kept or not - the order is closed with it, and the kept one says so on the
order. Real offline follow-up Shorts, each kept by its file gate; the clock walks 96 hours. No keys, no network."""
import datetime as dt
from whatifs import core, shorts2 as SH, ladder as LAD, stranger as STRG

NOW = dt.datetime(2026, 12, 16, 6, 0, tzinfo=dt.timezone.utc)


def test_d4_one_follow_up_order_pays_one_short_in_96_hours_when_its_short_is_kept(monkeypatch, setting):
    from tests.test_v12_ladder import _short, _quiet, _bench
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])           # the shipped clip and motion cells: the gate of the finished file runs
    _quiet(monkeypatch); _bench("What if gravity doubled?"); st = core.store()
    _short("SHW", "What if the Sun went out?", 1, now=NOW, script="The Sun just went out.\nYour street is black at noon.")
    LAD.order_followup("SHW", "yt_SHW", 9000, 1000, 24, NOW)
    monkeypatch.setattr(STRG, "look", lambda *a, **k: {"status": "fail", "why": "planted: a stranger did not get it", "line": "a stranger did not get it (planted)"})
    made, t = [], NOW + dt.timedelta(hours=1)
    while t < NOW + dt.timedelta(hours=96):
        LAD.watch(t)
        if SH.order_due(t):
            r = SH.run(force=True, publish=False, now=t); assert r.get("ok") and r["id"].startswith("BRK"), r
            assert SH._kept(next(x for x in st.rows("Specials") if x["id"] == r["id"])), r["status"]      # made, its pictures paid - and kept by its file gate
            made.append(r["id"])
        t += dt.timedelta(hours=1)
    assert len(made) == 1, f"one follow-up order paid {len(made)} made Shorts in 96 hours: {made}"          # FAILED before: 2 (REVIEW1 S1's stop), 16 on the review's rows
    q = st.rows("Breakout_Queue")[0]
    assert q["status"] == "DONE" and q["done"] == made[0] and "made and kept, not posted: FILE_HELD (short_stranger)" in q["plan"] and LAD.open_orders() == [], q
