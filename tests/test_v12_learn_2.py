"""v12 B8 step 2 - the three windows (48 h, 7 d, 28 d): a video's outcome reaches the departments that made it, metric named; a number that
cannot be read is no memo and no zero; an ordinary Short goes into ONE digest a window a kind a day; each window is written once (REVIEW_B8 2, 5)."""
import datetime as dt
import pytest
from whatifs import core, brain as BR
from whatifs.core import store, iso
from whatifs.org import learning as LRN, memos as MEM, registry as REG

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def _vid(y, kind="long", age=2.5, v48=500, now=NOW):
    store().append("Monitor48", [{"yt_id": y, "video_key": f"ep-{y}", "kind": kind, "published": iso(now - dt.timedelta(days=age)), "v24": "", "v48": v48, "updated": ""}])
    return {"yt_id": y, "video_key": f"ep-{y}", "kind": kind, "published": iso(now - dt.timedelta(days=age)), "v48": v48}


def _rows(n, views=10.0):
    return [{"i": i, "views": views, "engaged": views / 2, "avp": 50.0, "shares": 0, "subs": 1} for i in range(n)]


def _perf():
    return [m for m in MEM.rows() if m["type"] == "performance_memo"]


def _key(m): return (m.get("links") or {}).get("key")


def test_a_7d_memo_waits_for_seven_processed_days(monkeypatch):
    v = {"yt_id": "y7", "video_key": "ep-y7", "kind": "short", "published": iso(NOW)}
    monkeypatch.setattr(BR, "_short_days", lambda y, t, now: _rows(6))
    assert LRN._window_metrics(v, "7d", 7, True, store(), NOW + 8.5 * DAY) is None                   # 6 processed days: never a part under the window's name
    monkeypatch.setattr(BR, "_short_days", lambda y, t, now: _rows(9))
    m = LRN._window_metrics(v, "7d", 7, True, store(), NOW + 10 * DAY)
    assert m["days"] == 7 and m["views"] == 7 * 5                                                     # the first seven days only
    _vid("y8", age=9.5); assert LRN.windows(now=NOW)["written"] == 1 and {_key(m) for m in _perf()} == {"perf|y8|48h"}     # the 7d window is not owed before 7 + 3 days


def test_a_window_is_written_once():
    _vid("yA")
    assert LRN.windows(now=NOW)["written"] == 1
    assert LRN.windows(now=NOW + dt.timedelta(hours=1))["written"] == 0 and len(_perf()) == 1


def test_the_48h_memo_says_public_views():
    _vid("yA", v48=500); LRN.windows(now=NOW)
    m = _perf()[0]; mt = m["body"]["metrics"]
    assert m["body"]["window"] == "48h" and mt["metric"] == "public views" and mt["views"] == 500 and mt["kind"] == "long"
    assert m["evidence"][0]["source"] == "Monitor48:yA:v48" and m["from_dept"] == "D10"


def test_a_shorts_window_says_engaged_views(monkeypatch):
    monkeypatch.setattr(BR, "_short_days", lambda y, t, now: _rows(9))
    s = LRN._window_metrics({"yt_id": "s", "kind": "short", "published": iso(NOW)}, "7d", 7, True, store(), NOW + 10 * DAY)
    g = LRN._window_metrics({"yt_id": "g", "kind": "long", "published": iso(NOW)}, "7d", 7, True, store(), NOW + 10 * DAY)
    assert (s["metric"], s["views"]) == ("engaged views", 35) and (g["metric"], g["views"]) == ("views", 70)


def test_a_number_that_cannot_be_read_is_no_memo_and_no_zero(monkeypatch):
    _vid("yN", v48="")
    assert LRN.windows(now=NOW) == {"written": 0, "digests": 0, "waiting": 1} and _perf() == []
    monkeypatch.setattr(BR, "_short_days", lambda y, t, now: None)                                    # no answer from YouTube
    _vid("yM", age=11, v48="")
    assert LRN.windows(now=NOW) == {"written": 0, "digests": 0, "waiting": 3} and _perf() == []       # still owed: no memo, no zero


def test_an_ordinary_short_goes_into_the_digest():
    _vid("s1", kind="short", v48=100)
    assert LRN.windows(now=NOW) == {"written": 0, "digests": 1, "waiting": 0}
    d = _perf()[0]; assert d["links"]["keys"] == ["perf|s1|48h"] and d["body"]["metrics"]["each"] == {"s1": 100}
    assert d["body"]["video"] == f"digest {iso(NOW)[:10]} 48h" and d["body"]["metrics"]["kind"] == "short"


def test_an_outlier_short_gets_its_own_memo():
    for k in range(6): _vid(f"o{k}", kind="short", v48=5000)           # TINY NUMBERS (23 Dec 2026): films YouTube tested (900 views and more); under that a film has no memo of its own
    LRN.windows(now=NOW)
    later = NOW + DAY
    for y, n in (("hi", 25000), ("lo", 1000), ("mid", 5000), ("shy", 100)): _vid(y, kind="short", v48=n, now=later)
    assert LRN.windows(now=later) == {"written": 2, "digests": 1, "waiting": 0}                  # "shy" was never tested: in the digest, no flop
    own = {_key(m) for m in _perf() if "keys" not in m["links"]}; assert own == {"perf|hi|48h", "perf|lo|48h"}
    hi = next(m for m in _perf() if _key(m) == "perf|hi|48h"); assert hi["body"]["changes"] == ["5.0 times the usual 5000 (6 videos)"]


def test_over_the_days_cap_a_memo_joins_the_digest():
    core.set_setting("PERF_MEMOS_DAY", "2")
    for y in ("a", "b", "c"): _vid(y)
    assert LRN.windows(now=NOW) == {"written": 2, "digests": 1, "waiting": 0}
    d = next(m for m in _perf() if "keys" in m["links"]); assert len(d["links"]["keys"]) == 1 and d["body"]["metrics"]["kind"] == "long"


def test_every_window_memo_passes_the_schema():
    store().append("Analytics", [{"episode_id": "ep-w7", "yt_id": "w7", "pulled": iso(NOW), "views": 70}])      # RULINGS_U3e 7: learn has pulled this long video's curve, so its 7d memo no longer waits
    _vid("w48"); _vid("w7", age=11); _vid("w28", age=31.5); _vid("ws", kind="short", v48=50)
    out = LRN.windows(now=NOW)
    assert out["written"] == 4 and out["digests"] == 1                                               # w48 48h, w7 48h + 7d, w28 28d; the Short's digest
    assert {m["body"]["window"] for m in _perf()} == {"48h", "7d", "28d"} and all(m["type"] == "performance_memo" and m["from_dept"] == "D10" for m in _perf())


def test_a_window_is_no_longer_owed_after_ten_days():
    store().append("Analytics", [{"episode_id": "ep-old", "yt_id": "old", "pulled": iso(NOW), "views": 70}])      # RULINGS_U3e 7: learn has pulled this long video's curve, so its 7d memo no longer waits
    _vid("old", age=13); LRN.windows(now=NOW)
    keys = {_key(m) for m in _perf()}; assert "perf|old|48h" not in keys and "perf|old|7d" in keys


def test_no_memo_of_the_loop_addresses_an_episode_department():
    store().append("Analytics", [{"episode_id": "ep-x7", "yt_id": "x7", "pulled": iso(NOW), "views": 70}])      # RULINGS_U3e 7: learn has pulled this long video's curve, so its 7d memo no longer waits
    _vid("x1"); _vid("x7", age=11); _vid("x28", age=31.5); _vid("xs", kind="short")
    LRN.windows(now=NOW); assert len(_perf()) == 5
    for m in _perf(): assert all(REG.DEPTS[d]["cadence"] in ("daily", "tick") for d in m["to_depts"]), m["to_depts"]
    assert LRN._to(["D4", "D5", "D9", "D14"]) == ["D1"]


def test_a_week_without_a_video_raises_no_unread_problem_memo():
    _vid("q1"); _vid("q7", age=11); _vid("qs", kind="short")
    LRN.windows(now=NOW)
    for m in _perf():
        for d in m["to_depts"]:
            if REG.DEPTS[d]["cadence"] in ("daily", "tick"): MEM.ack(m["id"], d, now=NOW + dt.timedelta(hours=1))      # a department that runs every day loads its inbox; one that runs only with an episode does not in a week without a video
    MEM.watchdog(now=NOW + dt.timedelta(hours=25))
    assert [m for m in MEM.rows() if m["type"] == "problem_memo"] == []


def test_the_usual_number_grows_from_digests_so_an_outlier_can_be_found():
    assert LRN._usual("short", "48h", store()) == (None, 0)
    for k in range(6): _vid(f"u{k}", kind="short", v48=1000)
    LRN.windows(now=NOW); assert LRN._usual("short", "48h", store()) == (1000.0, 6)                # no seeded memo: the digest feeds the usual number
    _vid("star", kind="short", v48=3000, now=NOW + DAY)
    assert LRN.windows(now=NOW + DAY)["written"] == 1 and "perf|star|48h" in {_key(m) for m in _perf()}


def test_a_digested_short_is_not_owed_again():
    _vid("d1", kind="short")
    assert LRN.windows(now=NOW)["digests"] == 1
    assert LRN.windows(now=NOW + DAY) == {"written": 0, "digests": 0, "waiting": 0} and len(_perf()) == 1


def test_a_long_videos_7d_counts_seven_days_not_the_days_to_the_pull(monkeypatch):
    monkeypatch.setattr(BR, "_short_days", lambda y, t, now: _rows(20))
    store().append("Analytics", [{"episode_id": "ep-L", "yt_id": "L", "pulled": iso(NOW), "views": 99999, "avg_view_pct": 41.0, "ret30": 55.0}])
    _vid("L", age=11, v48=""); LRN.windows(now=NOW)
    m = next(m for m in _perf() if _key(m) == "perf|L|7d"); mt = m["body"]["metrics"]
    assert mt["views"] == 70 and mt["days"] == 7 and mt["to_date"]["pulled"] == iso(NOW)[:10]                     # the Sheet gives text: compared as numbers
    assert (float(mt["to_date"]["avg_view_pct"]), float(mt["to_date"]["ret30"])) == (41.0, 55.0)


def test_a_digest_never_mixes_kinds():
    core.set_setting("PERF_MEMOS_DAY", "1")
    _vid("l1"); _vid("l2"); _vid("s1", kind="short", v48=90)
    assert LRN.windows(now=NOW) == {"written": 1, "digests": 2, "waiting": 0}
    for d in [m for m in _perf() if "keys" in m["links"]]:
        kinds = {next(r["kind"] for r in store().rows("Monitor48") if r["yt_id"] == y) for y in d["body"]["metrics"]["each"]}
        assert kinds == {d["body"]["metrics"]["kind"]}
