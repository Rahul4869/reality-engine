"""Job 115 (hostile reading of update 3), finding: postlist.tick counts a look that broke against its TICK_MOST and writes no row for it, so the same broken post is asked again every tick, and three such
posts take every place of every tick: no later post is ever read back, while the page says nothing of it. RED until mended. No key, no network; every id is invented."""
import datetime as dt

from whatifs import manage as MG, postlist as PL, publish as PUB, shown as SHOWN
from whatifs.core import iso, store

NOW = dt.datetime(2027, 2, 3, 12, 0, tzinfo=dt.timezone.utc)


def test_three_broken_posts_do_not_keep_every_other_post_from_its_look(monkeypatch, setting):
    setting("POST_LIST_ON", "TRUE")
    store().append("Specials", [{"ts": iso(NOW - dt.timedelta(hours=5)), "id": f"FILM{k}", "kind": "setfilm", "format": "comic", "title": f"film {k}", "yt_id": f"VIDEO{k:06d}", "status": "POSTED"} for k in range(4)])
    monkeypatch.setattr(SHOWN, "public_hours", lambda rows, now: {f"FILM{k}": NOW - dt.timedelta(hours=3) for k in range(4)})
    monkeypatch.setattr(PUB, "old_channel_film", lambda r: False)
    monkeypatch.setattr(PUB, "by_person", lambda pid: False)
    monkeypatch.setattr(PL, "_units_left", lambda now: True)
    monkeypatch.setattr(MG, "paused", lambda: False)
    whole = {k: [PL.KEPT, "was there"] for k in PL.parts_of("yt_long")}
    def youtube(row, vid, kind, send=True, now=None):
        if row["id"] != "FILM3": raise RuntimeError("YouTube answered 500")
        return dict(whole)
    monkeypatch.setattr(PL, "youtube", youtube)
    for k in range(12):      # two hours of ticks
        PL.tick(NOW + dt.timedelta(minutes=10 * k))
    assert PL.done_looks("yt_long:VIDEO000003"), "the one post that can be read was never read back"
