"""JOB 75: the comic films' ideas found by the pipeline itself - the long hits of the small channels, the wish behind each, twelve ideas of the closed words, the judge, the
taken titles and the weekly round. Every film, title and channel here is invented; no request leaves the machine."""
import datetime as dt

import pytest

from whatifs import core, smallwatch as SW

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)
UC = "UC" + "abcdefghijklmnopqrstuv"      # a made-up channel id


def vid(i, age_d, views, length=600, title=None):
    return {"video_id": f"v{i}", "title": title or f"A made-up film {i}", "length_s": length, "published": core.iso(NOW - dt.timedelta(days=age_d)), "views": views}


def plain(n=5, views=10_000):
    """n long uploads of a quiet channel: their middle is `views`."""
    return [vid(100 + k, 70 + k, views) for k in range(n)]


# ------------------------------------------------------------------ part 1: the long hits
def test_a_long_hit_needs_60000_views():
    got = SW.long_hits(plain() + [vid(1, 5, 60_000), vid(2, 5, 59_999)], NOW)
    assert [h["video_id"] for h in got] == ["v1"] and got[0]["age_d"] == 5.0, got


def test_a_long_hit_needs_three_times_the_middle_of_the_long_uploads_read():
    base = plain(views=30_000)      # middle 30,000: 90,000 is a hit, 89,999 is not (both over 60,000)
    got = SW.long_hits(base + [vid(1, 5, 90_000), vid(2, 5, 89_999)], NOW)
    assert [h["video_id"] for h in got] == ["v1"], got


def test_a_long_hit_is_at_most_60_days_old():
    got = SW.long_hits(plain() + [vid(1, 60, 500_000), vid(2, 61, 500_000)], NOW)
    assert [h["video_id"] for h in got] == ["v1"], got


def test_fewer_than_five_long_uploads_read_choose_none():
    four = plain(3) + [vid(1, 5, 900_000)]
    assert SW.long_hits(four, NOW) == [] and len(SW.long_hits(four + [vid(2, 80, 1_000)], NOW)) == 1


def test_a_short_is_never_a_long_hit_and_a_long_film_never_a_shorts_hit():
    vids = plain() + [vid(1, 2, 900_000, length=SW.SHORT_MAX_S), vid(2, 2, 900_000, length=SW.SHORT_MAX_S + 1)]
    assert [h["video_id"] for h in SW.long_hits(vids, NOW)] == ["v2"] and [h["video_id"] for h in SW.hits(vids, NOW)] == ["v1"]


def test_a_long_hit_carries_only_its_own_fields_and_asks_nobody(monkeypatch):
    import requests
    monkeypatch.setattr(requests, "get", lambda *a, **k: (_ for _ in ()).throw(AssertionError("a request")))
    lines = []; monkeypatch.setattr(SW, "log", lambda *a, **k: lines.append(a))
    got = SW.long_hits(plain(views=12_345) + [vid(1, 5, 900_000)], NOW)
    assert set(got[0]) == {"video_id", "title", "length_s", "published", "views", "age_d"} and not lines, (got, lines)
    assert "12345" not in repr(got) and "12,345" not in repr(got)      # the middle is nowhere in what comes out


def test_the_daily_read_files_the_same_shorts_rows_and_reads_each_channel_once(setting, monkeypatch):
    setting("SMALL_WATCH_ON", "TRUE"); setting("SMALL_WATCH_LIST", UC)
    from whatifs import drift as DR
    spent, reads = [], []
    monkeypatch.setattr(DR, "yt_allowed", lambda b: True); monkeypatch.setattr(DR, "yt_spend", lambda b, u, w: spent.append(u))
    films = plain() + [vid(1, 5, 900_000), vid(2, 2, 45_000, length=40, title="A made-up short")]
    monkeypatch.setattr(SW, "_read", lambda cid, now: reads.append(cid) or films)
    out = SW.run(NOW)
    rows = core.store().rows(SW.TAB)
    assert out == {"read": 1, "listed": 1, "filed": 1, "missing": []} and reads == [UC] and spent == [2], (out, reads, spent)
    assert [r["video_id"] for r in rows] == ["v2"] and [r["video_id"] for r in core.store().rows("Demand_Signals")] == ["v2"]
