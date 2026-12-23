"""v12 B8 step 12 - miss 311, the traffic-source ledger: EVERY source of a video's 7 d / 28 d window is kept in tab Traffic (an unknown one by its
own name; a window once; no sources = no row and no zero); a long video's sources are pulled at ITS window, end = published + days (RULINGS_U2m 4);
a Short's own memos ledger theirs (R1 113 (i)); H-LADDER reads the share of the Shorts feed at 28 d. No clock, no randomness."""
import datetime as dt, inspect, json
import pytest
from whatifs import core
from whatifs.core import store, iso
from whatifs.org import learning as LRN

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAYS = lambda y, t, now: [{"i": i, "views": 10.0, "engaged": 5.0, "avp": 50.0, "shares": 0, "subs": 1} for i in range(12)]


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def _rows(y=None, name=None):
    return [r for r in store().rows("Traffic") if (y is None or r["yt_id"] == y) and (name is None or r["window"] == name)]


def test_every_source_is_kept_not_only_shorts():
    from whatifs import manage as MG
    rows = LRN.ledger("y1", "long", "28d", {"SHORTS": 60, "YT_SEARCH": 25, "RELATED_VIDEO": 15}, store(), NOW)
    assert [(r["source"], r["views"]) for r in rows] == [("the Shorts feed", 60), ("search", 25), ("suggested beside other videos", 15)], rows
    assert len(_rows("y1", "28d")) == 3
    a = MG._analytics("vidX", NOW)
    assert a["sources"] == {"SHORTS": a["from_shorts"], "SUBSCRIBER": a["views"] - a["from_shorts"]}, a


def test_an_unknown_source_keeps_its_name():
    rows = LRN.ledger("y2", "short", "7d", {"SHORTS": 5, "VIDEO_NEW_KIND": 3}, store(), NOW)
    assert [r["source"] for r in rows] == ["the Shorts feed", "other (VIDEO_NEW_KIND)"], rows


def test_a_window_is_ledgered_once():
    assert LRN.ledger("y3", "long", "7d", {"SHORTS": 5}, store(), NOW)
    assert LRN.ledger("y3", "long", "7d", {"SHORTS": 9, "YT_SEARCH": 1}, store(), NOW) is None and len(_rows("y3")) == 1
    assert LRN.ledger("y3", "long", "28d", {"SHORTS": 9}, store(), NOW) and len(_rows("y3")) == 2


def test_no_rows_is_no_ledger_and_no_zero():
    assert LRN.ledger("y4", "long", "7d", None, store(), NOW) is None and LRN.ledger("y4", "long", "7d", {}, store(), NOW) is None
    assert _rows() == []


def test_the_shares_of_a_video_add_up_to_one():
    rows = LRN.ledger("y5", "long", "28d", {"SHORTS": 1, "YT_SEARCH": 1, "EXT_URL": 1}, store(), NOW)
    assert abs(sum(r["share"] for r in rows) - 1.0) < 0.001 and {r["share"] for r in rows} == {0.3333}, rows


def test_the_ladder_question_counts_videos_made_from_a_short():
    """H-LADDER: the long videos made from a promoted Short (tab Ladder's episode_id) against the other long videos - the median share of their
    28 d views from the Shorts feed; n = the smaller side; a video with no 28 d row counts on neither side. The summary names the sources."""
    st = store()
    for k, sh in enumerate((60, 50, 40, 70, 10, 20, 30)):
        st.append("Episodes", [{"episode_id": f"E{k}", "yt_id": f"L{k}"}])
        LRN.ledger(f"L{k}", "long", "28d", {"SHORTS": sh, "YT_SEARCH": 100 - sh}, st, NOW)
    st.append("Episodes", [{"episode_id": "E9", "yt_id": "L9"}]); LRN.ledger("L9", "long", "7d", {"SHORTS": 99, "YT_SEARCH": 1}, st, NOW)
    st.append("Ladder", [{"episode_id": e} for e in ("E0", "E1", "E2", "E3", "E9")])
    r = LRN.READINGS["source"]({"reading": "source", "metric": "source_share"}, st, NOW)
    assert r["n"] == 3 and r["value"] == pytest.approx(0.55) and r["base"] == pytest.approx(0.2), r
    row = next(h for h in LRN.seed() if h["id"] == "H-LADDER")
    assert (row["reading"], row["metric"], row["min_n"], row["days"], row["kind"], row["tell"], row["direction"]) == ("source", "source_share", 4, 90, "long", "D14", "up")
    assert LRN.METRICS["source_share"] == "share of views from one source"
    assert "views came from: 53% search, 47% the Shorts feed" in LRN.summary(st, now=NOW), LRN.summary(st, now=NOW)


def test_a_long_videos_ledger_row_names_the_window_it_asked(monkeypatch):
    """RULINGS_U2m 4: a long video's sources are pulled at ITS 7 d window, end = published + 7 days; its memo names the three largest; a window
    already ledgered asks nothing; a pending reply writes no row and is asked again; `learn` writes no Traffic row."""
    from whatifs import brain as BR, manage as MG
    from whatifs.org import memos as MEM
    store().append("Monitor48", [{"yt_id": "L1", "video_key": "ep-long-1", "kind": "long", "published": iso(NOW - dt.timedelta(days=10.5)), "v24": "", "v48": "", "updated": ""}])
    store().append("Analytics", [{"episode_id": "ep-long-1", "yt_id": "L1", "pulled": iso(NOW), "views": 100}])      # RULINGS_U3e 7: learn has pulled this video's curve
    monkeypatch.setattr(BR, "_short_days", DAYS)
    calls, reply = [], {"views": 100, "sources": {"SHORTS": 60, "YT_SEARCH": 30, "NEW_ONE": 10}}
    def pull(y, t, dur=None, end=None):
        calls.append((y, end - t)); return dict(reply)
    monkeypatch.setattr(MG, "_analytics", pull)
    LRN.windows(now=NOW)
    assert calls == [("L1", dt.timedelta(days=7))] and [r["source"] for r in _rows("L1", "7d")] == ["the Shorts feed", "search", "other (NEW_ONE)"], calls
    memo = next(m for m in MEM.rows() if (m.get("links") or {}).get("key") == "perf|L1|7d")
    assert memo["body"]["metrics"]["from"] == "60% the Shorts feed, 30% search, 10% other (NEW_ONE)", memo["body"]["metrics"]
    LRN.windows(now=NOW); v = next(r for r in store().rows("Monitor48") if r["yt_id"] == "L1")
    assert LRN._long_ledger(v, "7d", 7, store(), NOW) is None and len(calls) == 1, calls          # a window already ledgered asks nothing
    reply = {"pending": True}
    assert LRN._long_ledger(v, "28d", 28, store(), NOW) is None and _rows("L1", "28d") == [] and calls[-1] == ("L1", dt.timedelta(days=28))
    assert LRN._long_ledger(v, "28d", 28, store(), NOW + dt.timedelta(days=1)) is None and len(calls) == 3, calls      # not readable: asked again
    src = inspect.getsource(MG.learn)
    assert ".ledger(" not in src and "Traffic" not in src


def test_a_shorts_own_memos_ledger_their_sources(monkeypatch):
    """R1 113 (i): a Short's own 7 d memo ledgers the sources of the ONE pull step 11 makes there (no request added); its own 28 d memo pulls its
    sources once, to public + 28 days."""
    from whatifs import brain as BR, manage as MG
    lm = json.dumps([[0.0, 3.0, 0, "kling", False, "line 0"], [3.0, 6.0, 1, "kling", False, "line 1"]])
    for y, age in (("s7", 10.5), ("s28", 31.5)):
        store().append("Monitor48", [{"yt_id": y, "video_key": "SH-" + y, "kind": "short", "published": iso(NOW - dt.timedelta(days=age)), "v24": "", "v48": "900", "updated": ""}])      # TINY NUMBERS: tested by YouTube, else it has no memo of its own
        store().append("Specials", [{"id": "SH-" + y, "kind": "short", "sec": "45.0", "line_map": lm}])
    monkeypatch.setattr(BR, "_short_days", DAYS)
    monkeypatch.setattr(LRN, "_usual", lambda *a, **k: (1000.0, 6))
    calls = []
    def pull(y, t, dur=None, end=None):
        calls.append((y, (end - t).days)); return {"views": 35, "sources": {"SHORTS": 30, "YT_SEARCH": 5}}
    monkeypatch.setattr(MG, "_analytics", pull)
    LRN.windows(now=NOW)
    assert sorted(calls) == [("s28", 28), ("s7", 7)], calls
    assert [r["window"] for r in _rows("s7")] == ["7d", "7d"] and [r["window"] for r in _rows("s28")] == ["28d", "28d"], _rows()
    assert {r["kind"] for r in _rows()} == {"short"}
