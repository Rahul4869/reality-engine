"""K69 2: a day-two change judged worse whose putting back YouTube refuses once. It must be put back on a later read, not written down as judged with the worse thing left on. Fake mode, no keys, no network."""
import datetime as dt, json, os
import pytest
from whatifs import core

NOW = dt.datetime(2027, 6, 10, 12, 0, tzinfo=dt.timezone.utc)


def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.fixture(autouse=True)
def _on(setting, monkeypatch):
    from whatifs import daytwo as DT
    monkeypatch.setattr(DT, "_lawful", lambda t, words="": True)
    setting("DAY_TWO_ON", "TRUE"); setting("CLICK_RULES_ON", "TRUE"); setting("LONG_COLD_ON", "TRUE")


def _reach(yt, day, imp, ctr): core.store().append("Reach", [{"key": f"{day}|{yt}", "date": day, "video_id": yt, "impressions": imp, "ctr": ctr}])


def test_a_worse_cover_refused_once_is_put_back_the_next_day(monkeypatch):
    from whatifs import daytwo as DT, publish as PUB, setfilm as SF, setplan as SPL
    pub = NOW - dt.timedelta(hours=48); yt = "yt_K2"
    core.store().append("Specials", [{"id": "K2", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": yt, "ts": _iso(pub), "title": "What If Old Pair", "sec": 600,
                                      "premise": "to keep a pair", "stranger": json.dumps({"curve": {"7": {"ret30": 68.0, "drop15": 3}}})}])
    for off in (0, 1): _reach(yt, (pub.date() + dt.timedelta(days=off)).isoformat(), 600, 0.024)
    core.store().append("Analytics", [{"episode_id": "K2", "yt_id": yt, "avg_view_pct": 42.0}])
    SPL._row("comicclick", "K2", pub, json=json.dumps({"vid": yt, "posted": _iso(pub), "title_b": "What If Worse Pair"}))
    thumbs, refuse = [], {"cover1.jpg": 1}
    def thumb(vid, p):
        name = os.path.basename(p); thumbs.append(name)
        if refuse.get(name): refuse[name] -= 1; return False      # YouTube refuses the old cover once
        return True
    monkeypatch.setattr(PUB, "yt_status", lambda vid: "public")
    monkeypatch.setattr(PUB, "yt_set_title", lambda vid, t: True)
    monkeypatch.setattr(PUB, "yt_thumbnail", thumb)
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, d: (None, None))
    def back(p, wd, *what):
        for n in ("cover1.jpg", "cover2.jpg"): open(os.path.join(wd, n), "wb").write(b"x")
        return {"covers"}
    monkeypatch.setattr(SF, "_back", back)
    assert DT.read(NOW) == [("K2", "b")] and thumbs == ["cover2.jpg"]
    for off in (3, 4): _reach(yt, (pub.date() + dt.timedelta(days=off)).isoformat(), 500, 0.010)
    DT.read(NOW + dt.timedelta(hours=49))
    assert thumbs == ["cover2.jpg", "cover1.jpg"]      # refused
    DT.read(NOW + dt.timedelta(hours=73))      # the next day
    assert thumbs[-1] == "cover1.jpg" and thumbs.count("cover1.jpg") == 2, f"the worse cover stays on the film: {thumbs}"
    rec = DT.row("K2")
    assert rec["result"]["verdict"] == "worse" and rec["result"]["reverted"] is True
