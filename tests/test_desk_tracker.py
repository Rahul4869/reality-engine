"""Desk tracker (22 Dec 2026): every Short of the small channels' watch is re-read daily to day 20 - its views at seven ages in one row of tab Niche_Shorts -
and once a week four numbers are written. A rolling 21-day window, because YouTube lets nobody keep another channel's statistics past 30 days."""
import csv, datetime as dt, io, json, os, zipfile
import pytest
from whatifs import core, niche as NI, smallwatch as SW

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=UTC)
UC1, UC2, UC3 = ("UC" + c * 22 for c in "abc")      # made-up channel ids
DAY = dt.timedelta(days=1)


@pytest.fixture(autouse=True)
def _watch(setting, monkeypatch):
    from whatifs import drift as DR
    setting("SMALL_WATCH_ON", "TRUE"); setting("SMALL_WATCH_LIST", UC1); setting("NICHE_ON", "TRUE")
    monkeypatch.setattr(DR, "yt_allowed", lambda b: True); monkeypatch.setattr(DR, "yt_spend", lambda *a: None)


def _vid(i, born, length=40): return {"video_id": f"vid{i}", "title": f"What if title {i}", "length_s": length, "published": core.iso(born)}


def _channel(monkeypatch, vids, views=lambda v, age: int(100 * (age + 1)), broken=()):
    """The one daily answer of each channel: its uploads with the views they have at that hour. `broken(cid, now)` raises as a refusal does."""
    reads = []
    def read(cid, now):
        reads.append(cid)
        if (cid, now) in broken: raise RuntimeError("videos HTTP 500")
        return [dict(v, views=views(v, (now - core.parse_iso(v["published"])).total_seconds() / 86400)) for v in vids.get(cid, []) if core.parse_iso(v["published"]) <= now]
    monkeypatch.setattr(SW, "_read", read)
    return reads


def _shorts(): return [r for r in core.store().rows(NI.TAB) if r["kind"] == "short"]
def _weeks(): return [r for r in core.store().rows(NI.TAB) if r["kind"] == "week"]
def _marks(r): return {a: int(r[f"v{a}"]) for a in NI.AGES if r[f"v{a}"] != ""}


# ------------------------------------------------------------------ the marks
def test_a_channel_read_on_days_1_2_and_3_gives_one_row_with_three_marks(monkeypatch):
    _channel(monkeypatch, {UC1: [_vid(1, NOW)]})
    for d in (1, 2, 3): SW.run(NOW + d * DAY)
    rows = _shorts(); assert len(rows) == 1 and _marks(rows[0]) == {1: 200, 2: 300, 3: 400}, rows
    assert (rows[0]["channel"], rows[0]["video_id"], rows[0]["title"], rows[0]["published"]) == (UC1, "vid1", "What if title 1", core.iso(NOW))


def test_the_seven_ages_are_kept_from_the_daily_read_and_no_other(monkeypatch):
    _channel(monkeypatch, {UC1: [_vid(1, NOW - dt.timedelta(hours=5))]})
    for d in range(0, 21): SW.run(NOW + d * DAY)
    assert list(_marks(_shorts()[0])) == [1, 2, 3, 7, 10, 14, 20] and len(_shorts()) == 1


def test_a_mark_is_the_read_nearest_to_its_age_is_never_overwritten_and_never_made_up(monkeypatch):
    _channel(monkeypatch, {UC1: [_vid(1, NOW)]})
    for h in (30, 34, 24 * 5, 24 * 8 + 1): SW.run(NOW + dt.timedelta(hours=h))      # 1.25 and 1.42 days: the first one stays; 5 days is no mark; day 2, 3 and 7 were missed
    assert _marks(_shorts()[0]) == {1: 225}


def test_only_the_shorts_of_the_small_ring_are_kept(monkeypatch, setting):
    setting("SMALL_WATCH_LIST", f"{UC1}, grower:{UC2}, reference:{UC3}")
    reads = _channel(monkeypatch, {UC1: [_vid(1, NOW), _vid(2, NOW, length=600)], UC2: [_vid(3, NOW)], UC3: [_vid(4, NOW)]})
    SW.run(NOW + DAY); assert reads == [UC1, UC2, UC3] and [r["video_id"] for r in _shorts()] == ["vid1"]      # a grower was picked because it grew: counted, it would lift every share


def test_the_whole_day_is_one_write_however_many_shorts(monkeypatch):
    st = core.store(); wrote = []; real = st.replace; monkeypatch.setattr(st, "replace", lambda t, r: wrote.append(("replace", t)) or real(t, r))
    for name in ("append", "update"):
        monkeypatch.setattr(st, name, lambda t, *a, _f=getattr(st, name), _n=name: wrote.append((_n, t)) or _f(t, *a))
    _channel(monkeypatch, {UC1: [_vid(i, NOW) for i in range(40)]}); SW.run(NOW + DAY); SW.run(NOW + 2 * DAY)
    assert len(_shorts()) == 40 and [w for w in wrote if w[1] == NI.TAB] == [("replace", NI.TAB), ("append", NI.TAB)] * 2      # the offline store's replace appends inside; never an update a Short


# ------------------------------------------------------------------ day 21
def test_at_day_21_nothing_of_the_short_is_left(monkeypatch):
    _channel(monkeypatch, {UC1: [_vid(1, NOW), _vid(2, NOW + 10 * DAY)]})
    for d in range(1, 21): SW.run(NOW + d * DAY)
    assert "vid1" in json.dumps(core.store().rows(NI.TAB))
    SW.run(NOW + 21 * DAY); left = json.dumps(core.store().rows(NI.TAB))
    assert "vid1" not in left and "title 1" not in left and core.iso(NOW) not in left and [r["video_id"] for r in _shorts()] == ["vid2"]


@pytest.mark.parametrize("why", ["tracker off", "watch off", "no quota", "no list"])
def test_day_21_comes_whatever_is_switched_off(monkeypatch, setting, why):
    from whatifs import drift as DR
    _channel(monkeypatch, {UC1: [_vid(1, NOW)]}); SW.run(NOW + DAY); assert _shorts()
    if why == "tracker off": setting("NICHE_ON", "FALSE")
    if why == "watch off": setting("SMALL_WATCH_ON", "FALSE")
    if why == "no quota": monkeypatch.setattr(DR, "yt_allowed", lambda b: False)
    if why == "no list": setting("SMALL_WATCH_LIST", "none")
    SW.run(NOW + 21 * DAY); assert core.store().rows(NI.TAB) == []


def test_the_weekly_backup_never_carries_the_tab(monkeypatch, tmp_path):
    from whatifs import caretaker as CT
    _channel(monkeypatch, {UC1: [_vid(1, NOW)]}); SW.run(NOW + DAY); monkeypatch.setenv("WI_WORK", str(tmp_path))      # eight weekly copies are kept: the window would last eight weeks in them
    z = zipfile.ZipFile(io.BytesIO(open(os.path.join(tmp_path, CT.backup(NOW + DAY)), "rb").read()))
    assert "Specials.csv" in z.namelist() and f"{NI.TAB}.csv" not in z.namelist()


# ------------------------------------------------------------------ it stops nothing, it costs nothing
def test_a_channel_that_fails_to_read_stops_nothing(monkeypatch, setting):
    setting("SMALL_WATCH_LIST", f"{UC1}, {UC2}")
    _channel(monkeypatch, {UC1: [_vid(1, NOW)], UC2: [_vid(2, NOW)]}, broken={(UC1, NOW + 2 * DAY)})
    out = [SW.run(NOW + d * DAY) for d in (1, 2, 3)]
    assert {r["video_id"]: sorted(_marks(r)) for r in _shorts()} == {"vid1": [1, 3], "vid2": [1, 2, 3]} and [o["missing"] for o in out] == [[], [UC1], []]


def test_a_fault_of_the_tracker_never_costs_the_watch_its_hits(monkeypatch):
    old = [_vid(i, NOW - (9 + i) * DAY) for i in range(4)]; _channel(monkeypatch, {UC1: old + [_vid(9, NOW - DAY)]}, views=lambda v, age: 900 if v["video_id"] == "vid9" else 100)
    st = core.store(); real = st.rows
    monkeypatch.setattr(st, "rows", lambda t: (_ for _ in ()).throw(RuntimeError("Sheets 400")) if t == NI.TAB else real(t))
    assert SW.run(NOW)["filed"] == 1


def test_youtube_is_asked_exactly_what_it_was_asked_before(monkeypatch, setting):
    import requests
    from whatifs import drift as DR, publish as PUB
    asked, spent = [], []
    class R:
        status_code = 200
        def __init__(s, b): s.b = b
        def json(s): return s.b
    def get(url, params=None, **kw):
        asked.append(url.rsplit("/", 1)[1])
        if asked[-1] == "playlistItems": return R({"items": [{"contentDetails": {"videoId": "vid1"}}]})
        return R({"items": [{"id": "vid1", "snippet": {"title": "t", "publishedAt": core.iso(NOW - DAY)}, "contentDetails": {"duration": "PT40S"}, "statistics": {"viewCount": "777"}}]})
    monkeypatch.setattr(SW, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(requests, "get", get)
    monkeypatch.setattr(DR, "yt_spend", lambda b, u, w: spent.append((b, u, w))); seen = {}
    for on in ("FALSE", "TRUE"):
        setting("NICHE_ON", on); asked.clear(); spent.clear(); SW.run(NOW); seen[on] = (list(asked), list(spent))
    assert seen["TRUE"] == seen["FALSE"] == (["playlistItems", "videos"], [("main", 2, "small_watch")]) and _marks(_shorts()[0]) == {1: 777}


def test_switched_off_it_keeps_nothing(monkeypatch, setting):
    setting("NICHE_ON", "FALSE"); _channel(monkeypatch, {UC1: [_vid(1, NOW)]}); SW.run(NOW + DAY)
    assert core.store().rows(NI.TAB) == [] and NI.numbers(NOW + DAY) is None


# ------------------------------------------------------------------ the four numbers
def _filed(n, first=0, **marks):
    core.store().append(NI.TAB, [{"id": f"N{first + i}", "kind": "short", "channel": UC1, "video_id": f"old{first + i}", "published": core.iso(NOW - 12 * DAY), **marks} for i in range(n)])


def test_once_a_week_the_four_numbers_are_written_and_one_function_gives_them(monkeypatch):
    _channel(monkeypatch, {})
    _filed(10, v1=300, v2=600, v3=900, v7=1000, v10=1100)                 # stops inside YouTube's first test
    _filed(5, 10, v1=700, v2=1499, v3=1499, v7=1499, v10=1499)            # 1,499 is still inside it, and not past 1,500 at 48 hours
    _filed(20, 20, v1=1000, v2=1500, v3=3000, v7=6000, v10=9000)          # past it
    _filed(5, 40, v1=5000, v2=10000, v3=15000, v7=18000, v10=20000)       # reaches 20,000
    SW.run(NOW); w = NI.numbers(NOW)
    assert (w["stopped_900_1499"], w["past_1500_at_48h"], w["reached_20000"]) == (0.375, 0.625, 0.125)
    assert w["growth"] == {"1-2": 1.75, "2-3": 1.75, "3-7": 1.6, "7-10": 1.3056, "10-14": None, "14-20": None}, w
    assert w["n"] == {"stopped": 40, "at_48h": 40} and w["ts"] == core.iso(NOW)
    assert NI.numbers(NOW) == w and len(_weeks()) == 1


def test_the_growth_from_one_age_to_the_next_is_the_middle_shorts_own(monkeypatch):
    _channel(monkeypatch, {}); _filed(7, v1=100, v2=110); _filed(7, 10, v1=100, v2=200); _filed(7, 20, v1=10, v2=900); _filed(9, 30, v2=50); _filed(1, 50, v1=0, v2=80)
    SW.run(NOW); assert NI.numbers(NOW)["growth"] == {"1-2": 2.0, "2-3": None, "3-7": None, "7-10": None, "10-14": None, "14-20": None}      # a Short with one of the two marks, or none at the first, says nothing


def test_a_short_still_in_its_first_ten_days_is_not_said_to_have_stopped(monkeypatch):
    _channel(monkeypatch, {}); _filed(30, v2=1000, v7=1200); SW.run(NOW); w = NI.numbers(NOW)
    assert (w["stopped_900_1499"], w["reached_20000"], w["n"]["stopped"], w["past_1500_at_48h"]) == (None, None, 0, 0.0)


def test_too_few_shorts_is_no_number_and_never_a_zero(monkeypatch):
    _channel(monkeypatch, {}); _filed(NI.MIN_SHORTS - 1, v1=1, v2=1000, v10=1000); SW.run(NOW); w = NI.numbers(NOW)
    assert (w["stopped_900_1499"], w["past_1500_at_48h"], w["reached_20000"], w["growth"]["1-2"]) == (None, None, None, None) and w["n"]["stopped"] == NI.MIN_SHORTS - 1


def test_the_numbers_are_written_weekly_only_the_newest_is_kept_and_it_is_gone_before_day_30_of_what_it_was_made_from(monkeypatch, setting):
    setting("SMALL_WATCH_GROW_ON", "FALSE")      # the stand-in channel is empty: with FOREVER 8 on it is dead after a day and the watch reads nobody
    _channel(monkeypatch, {}); wrote = []
    for d in range(0, 16): SW.run(NOW + d * DAY); assert len(_weeks()) == 1; wrote.append(_weeks()[0]["ts"])
    assert sorted(set(wrote)) == [core.iso(NOW + d * DAY) for d in (0, 7, 14)]
    assert NI.GONE_AT - 0.5 + NI.WEEK_GONE_AT < 30                         # a view read at half a day old (the earliest mark) is at most 20.5 days old when it is counted
    assert NI.numbers(NOW + 24 * DAY) is None                              # a reading nobody renewed is never given as this week's
    core.set_setting("NICHE_ON", "FALSE"); SW.run(NOW + 24 * DAY); assert core.store().rows(NI.TAB) == []


def test_no_number_of_the_platform_reaches_the_log(monkeypatch):
    said = []; monkeypatch.setattr(NI, "log", lambda m, *a: said.append(m)); _channel(monkeypatch, {}); _filed(40, v1=4321, v2=8642, v10=1234)      # the run log is kept for months
    SW.run(NOW); assert said and not any(x in " ".join(said) for x in ("4321", "8642", "1234", "old1", UC1, "%"))


def test_the_tab_and_the_switch_ship():
    assert core.TABS["Niche_Shorts"] == ["id", "kind", "channel", "video_id", "title", "published", "v1", "v2", "v3", "v7", "v10", "v14", "v20", "ts", "numbers"]
    assert core.DEFAULTS["NICHE_ON"][0] == "TRUE" and NI.GONE_AT == 21
