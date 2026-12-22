"""Desk curve (22 Dec 2026): the countries a Short was watched in and its retention curve are kept at day 4 and at day 10 of its life, one Analytics
request each, in two cells of tab Lifetime - a refused or an empty answer changes nothing and stops nothing, and no Short is asked twice for one day mark."""
import datetime as dt, json
import pytest
from whatifs import core, breakout as BRK, lifetime as LIFE, publish as PUB

UTC = dt.timezone.utc
BORN = dt.datetime(2026, 12, 22, 18, 0, tzinfo=UTC)
COUNTRIES = [["US", 120, 70, 81.26], ["IN", 40, 10, 33.0]]
CURVE = [[round(i / 100, 2), round(1.5 - i / 100, 4)] for i in range(1, 101)]
MARKED = ("country", "elapsedVideoTimeRatio")


def _post(sid="S1", kind="short", born=BORN):
    core.store().append("Specials", [{"ts": core.iso(born), "id": sid, "kind": kind, "title": "T " + sid, "yt_id": "yt_" + sid, "status": "POSTED"}])


def _youtube(monkeypatch, **answers):
    """YouTube Analytics at its own door (requests.get), answered by the report's dimension; returns the list of (dimension, params) asked."""
    import requests
    asked = []
    given = {"country": {"rows": COUNTRIES}, "elapsedVideoTimeRatio": {"rows": CURVE}, "day": {"rows": [["2026-12-22", 200, 100, 60.0, 1, 0]]},
             "day,insightTrafficSourceType": {"rows": [["2026-12-22", "SHORTS", 200, 100]]}, **answers}

    class R:
        def __init__(s, body): s.body = body
        def json(s): return s.body

    def get(url, params=None, **kw):
        assert url == "https://youtubeanalytics.googleapis.com/v2/reports"
        asked.append((params["dimensions"], params)); a = given[params["dimensions"]]
        if isinstance(a, Exception): raise a
        return R(a)
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"})
    monkeypatch.setattr(BRK, "_views", lambda ids: {y: 200 for y in ids}); monkeypatch.setattr(requests, "get", get)
    return asked


def _live(a, b, every_h=1):
    """The half-hourly tick (here hourly) from day a to day b of the Short's life."""
    for h in range(int(a * 24), int(b * 24) + 1, every_h): LIFE.tick(BORN + dt.timedelta(hours=h))


def _row(sid="S1"): return next(r for r in core.store().rows(LIFE.TAB) if r["video_key"] == sid)


def _n(asked, dim): return len([1 for d, _p in asked if d == dim])


def test_the_countries_and_the_curve_land_in_their_two_cells_at_day_4_and_at_day_10(monkeypatch):
    _youtube(monkeypatch); _post(); _live(0, 3.9)
    assert (_row()["country"], _row()["curve"]) == ("", "")
    _live(3.95, 9.9); c, v = json.loads(_row()["country"]), json.loads(_row()["curve"])
    assert list(c) == ["4"] and list(v) == ["4"] and 4 <= c["4"][0] < 5 and v["4"][0] == c["4"][0]
    assert c["4"][1] == [["US", 120, 70, 81.3], ["IN", 40, 10, 33.0]] and len(v["4"][1]) == 100 and v["4"][1][0] == [0.01, 1.49]
    _live(10, 12); assert list(json.loads(_row()["country"])) == ["4", "10"] and 10 <= json.loads(_row()["curve"])["10"][0] < 11


def test_each_is_one_request_for_the_one_video_over_its_whole_life(monkeypatch):
    asked = _youtube(monkeypatch); _post(); _live(4, 5)
    by = {d: p for d, p in asked if d in MARKED}
    assert by["country"]["metrics"] == "views,engagedViews,averageViewPercentage" and by["elapsedVideoTimeRatio"]["metrics"] == "audienceWatchRatio"
    assert all((p["ids"], p["filters"], p["startDate"], p["endDate"]) == ("channel==MINE", "video==yt_S1", "2026-12-22", "2026-12-26") for p in by.values()), by


def test_no_short_is_asked_twice_for_the_same_day_mark(monkeypatch):
    asked = _youtube(monkeypatch); _post(); _live(0, 30)
    assert (_n(asked, "country"), _n(asked, "elapsedVideoTimeRatio")) == (2, 2)
    assert len({p["endDate"] for d, p in asked if d == "country"}) == 2      # one at each mark, not two at one


@pytest.mark.parametrize("answer", [{"error": {"code": 403}}, {"rows": []}, {}, OSError("the line dropped"), {"rows": [["US"]]}], ids=["refused", "empty", "no rows", "no line", "another shape"])
def test_a_refused_or_an_empty_answer_changes_nothing_stops_nothing_and_is_not_asked_again(monkeypatch, answer):
    asked = _youtube(monkeypatch, country=answer, elapsedVideoTimeRatio=answer); _post(); _post("S2"); _live(0, 6)
    r = _row(); assert (r["country"], r["curve"]) == ("", "") and json.loads(r["days"]) and json.loads(r["sources"]) and r["verdict"].startswith("Still growing")
    assert _n(asked, "country") == _n(asked, "elapsedVideoTimeRatio") == 2 and json.loads(_row("S2")["days"])      # one a Short, and the next Short is read as well


def test_a_refusal_is_said_in_the_log_and_an_empty_answer_is_not(monkeypatch):
    said = []; monkeypatch.setattr(LIFE, "log", lambda m, lvl="INFO": said.append((lvl, m)))
    _youtube(monkeypatch, country={"error": {"code": 400, "message": "The query is not supported."}}, elapsedVideoTimeRatio={"rows": []}); _post(); _live(4, 5)
    assert [m for lvl, m in said if lvl == "WARN"] == ["lifetime: the country of yt_S1 was not read: The query is not supported."]


def test_a_refused_day_10_keeps_what_day_4_gave_and_one_refused_report_never_costs_the_other(monkeypatch):
    _youtube(monkeypatch); _post(); _live(0, 6); was = _row()
    _youtube(monkeypatch, country={"error": {"code": 500}}); _live(6, 12)
    assert _row()["country"] == was["country"] and list(json.loads(_row()["curve"])) == ["4", "10"]


def test_a_refused_daily_series_does_not_cost_the_mark(monkeypatch):
    asked = _youtube(monkeypatch, day={"error": {"code": 500}}); _post(); _live(4, 5)
    assert list(json.loads(_row()["country"])) == ["4"] and _n(asked, "country") == 1


def test_a_short_first_met_late_is_asked_once_for_its_newest_mark_with_its_true_age(monkeypatch):
    asked = _youtube(monkeypatch); _post(); _live(40, 60, 12)
    assert list(json.loads(_row()["country"])) == ["10"] and json.loads(_row()["country"])["10"][0] == 40.0 and _n(asked, "country") == 1


def test_a_long_video_is_not_asked(monkeypatch):
    asked = _youtube(monkeypatch); _post("CASE", kind="casefiles"); _live(0, 12)
    assert _n(asked, "day") > 5 and not [d for d, _p in asked if d in MARKED]


def test_a_videos_life_gives_its_countries_and_its_curve_back(monkeypatch):
    _youtube(monkeypatch); _post(); _live(0, 11); v = LIFE.life("S1")
    assert v["countries"][4]["rows"] == [{"country": "US", "views": 120, "engaged": 70, "watched_pct": 81.3}, {"country": "IN", "views": 40, "engaged": 10, "watched_pct": 33.0}]
    assert sorted(v["countries"]) == sorted(v["curve"]) == [4, 10] and v["curve"][10]["points"][-1] == [1.0, 0.5] and 10 <= v["curve"][10]["age_days"] < 11


def test_a_row_written_before_the_two_cells_existed_still_reads(monkeypatch):
    st = core.store(); st.append(LIFE.TAB, [{"yt_id": "old", "video_key": "OLD", "kind": "short", "published": core.iso(BORN), "covered": 3}])
    for r in st.d[LIFE.TAB]: r.pop("country", None); r.pop("curve", None)
    assert LIFE.life("OLD")["countries"] == {} and LIFE.life("OLD")["curve"] == {}


def test_the_rehearsal_has_a_stand_in_for_both(monkeypatch):
    monkeypatch.setattr(BRK, "_views", lambda ids: {y: 200 for y in ids}); _post(); _live(4, 5)      # fake mode: no line to YouTube
    v = LIFE.life("S1"); assert v["countries"][4]["rows"] and len(v["curve"][4]["points"]) == 100


def test_the_two_cells_are_the_last_of_their_tab():
    assert core.TABS["Lifetime"][-3:] == ["closed", "country", "curve"]      # append-only: a live Sheet's columns never move
