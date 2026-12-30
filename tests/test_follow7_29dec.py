"""29 Dec 2026: a long film that runs is followed for seven days (whatifs/follow7.py): the follow's day rows on tab Stories (kind "follow7"), the Shorts it may cut beyond the scene limit, and the one plain card when the follow ends."""
import datetime as dt, importlib, json
from whatifs import breakout as B, comicfilm as CF, core, follow7 as F7, scenecut as SC, setplan as SPL

NOW = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)


def _film(fid):
    core.store().append("Specials", [{"ts": core.iso(NOW - 30 * D), "id": fid, "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "yt_" + fid, "title": "Film " + fid, "premise": "p"}])


def _idea(iid, ts, **d):
    d.setdefault("title", "Idea " + iid); d.setdefault("state", "waiting")
    SPL._row(CF.IDEA, iid, ts, json=json.dumps(d))


def _idea_json(iid):
    return json.loads(next(r for r in core.store().rows("Stories") if r.get("id") == iid and r.get("kind") == CF.IDEA)["json"])


def _follow(fid):
    return json.loads(next(r for r in core.store().rows("Stories") if r.get("id") == fid and r.get("kind") == F7.KIND)["json"])


def _walk(counts, fid="F1"):
    """One count a day from NOW; every day is a new job."""
    for i, v in enumerate(counts):
        importlib.reload(F7)
        F7.tick([], {"yt_" + fid: v}, NOW + i * D)


def _cards():
    return [str(r.get("text")) for r in core.store().rows("Owner_Actions") if "was followed for" in str(r.get("text"))]


def _hit():
    _film("F1"); _idea("CIown", NOW, hit="F1")


def test_the_off_cell_is_nothing():
    core.set_setting("FOLLOW_SEVEN_ON", "FALSE"); _film("F1")
    assert F7.tick([], {"yt_F1": 25000}, NOW) == []
    assert not [r for r in core.store().rows("Stories") if r.get("kind") == F7.KIND]
    assert F7.extra("F1") == 0


def test_the_watch_ends_on_day_five_with_three_extra_follow_ups_and_the_views_it_brought():
    _film("F1")
    _walk([20000, 31000, 45000, 58000])
    assert not _follow("F1")["ended"] and F7.extra("F1") == 3 and not _cards()
    _walk([20000, 31000, 45000, 58000, 60000])      # the first four days are read again and change nothing
    d = _follow("F1")
    assert d["ended"] and len(d["days"]) == 5 and d["best"] == 14000
    assert F7.extra("F1") == 3
    cards = _cards()
    assert len(cards) == 1 and "brought 40,000 views" in cards[0] and "Film F1" in cards[0], cards


def test_a_film_that_keeps_running_ends_on_day_seven_with_one_card():
    _film("F1")
    _walk([20000 + 1000 * i for i in range(9)])
    d = _follow("F1")
    assert d["ended"] and len(d["days"]) == 7
    assert F7.extra("F1") == 6 and len(_cards()) == 1 and "brought 6,000 views" in _cards()[0]


def test_a_followed_film_the_monitor_no_longer_reads_is_read_here(monkeypatch):
    _film("F1"); _walk([20000])
    monkeypatch.setattr(B, "_views", lambda ids: {y: 31000 for y in ids})
    F7.tick([], {}, NOW + D)
    assert [v for _d, v in _follow("F1")["days"]] == [20000, 31000]


def test_no_count_today_writes_nothing(monkeypatch):
    _film("F1"); _walk([20000])
    monkeypatch.setattr(B, "_views", lambda ids: {})
    F7.tick([], {}, NOW + D)
    assert len(_follow("F1")["days"]) == 1


def test_the_idea_and_the_written_paper_of_the_same_world_go_first():
    _hit()
    SPL._row(CF.PAPER, "F1", NOW - 9 * D, short_id="made", json=json.dumps({"id": "F1", "plan": {"world": "sea", "form": "a"}}))
    _idea("I1", NOW - 5 * D, world="sky", form="a"); _idea("I2", NOW - 4 * D, world="sea", form="b")
    for pid, world, age in (("P1", "sky", 3), ("P2", "sea", 2)):
        SPL._row(CF.PAPER, pid, NOW - age * D, json=json.dumps({"id": pid, "idea": "x" + pid, "step": "ready", "plan": {"world": world}}))
    assert [p["id"] for p in CF._ready()] == ["P1", "P2"]
    _walk([100])
    importlib.reload(CF)
    assert _idea_json("I2").get("first") is True and not _idea_json("I1").get("first")
    assert CF.ideas()[0][0]["id"] == "I2"
    assert [p["id"] for p in CF._ready()] == ["P2", "P1"]


def test_the_scene_job_takes_the_film_for_its_extra_short_one_a_day(monkeypatch):
    from whatifs import publish as PUB
    for k, v in (("SCENE_ON", "TRUE"), ("SCENE_SHORTS", "2")): core.set_setting(k, v)
    _hit()
    fake = [{"id": "F1", "yt_id": "yt_F1", "title": "Film F1", "ts": core.iso(NOW)}]
    monkeypatch.setattr(SC, "films", lambda now=None: fake); monkeypatch.setattr(SC, "on", lambda: True)
    monkeypatch.setattr(PUB, "yt_status", lambda vid: "public")
    two = [{"ep": "SH1", "at": core.iso(NOW - 3 * D)}, {"ep": "SH2", "at": core.iso(NOW - 2 * D)}]
    keep = lambda made: SPL._row(SC.KIND, "F1", NOW, json=json.dumps({"made": made, "now": None, "plan": [], "no": ""}))
    keep(two)
    assert SC.due(NOW) == "" and SC._run("F1", NOW)["skipped"] == "limit reached"      # no follow: the limit stands
    _walk([100, 250, 260])
    assert F7.extra("F1") == 1 and SC.due(NOW) == "F1"
    assert SC._run("F1", NOW).get("skipped") != "limit reached"
    keep(two + [{"ep": "SH3", "at": core.iso(NOW)}])
    assert SC.due(NOW) == "" and SC.due(NOW + D) == ""                                 # earned one, cut one
