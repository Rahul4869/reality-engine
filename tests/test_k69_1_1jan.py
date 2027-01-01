"""K69 1: a job killed between YouTube taking a day-two title and the record of it. The next job must put the SAME title on and keep the film's first title as the old one. Fake mode, no keys, no network."""
import datetime as dt, json
import pytest
from whatifs import core

NOW = dt.datetime(2027, 6, 10, 12, 0, tzinfo=dt.timezone.utc)
FIRST, B, ALT = "What If You Froze Time", "What If Every Clock Stopped For You", "What If Time Forgot You"


def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")


class Killed(BaseException): pass


@pytest.fixture(autouse=True)
def _on(setting, monkeypatch):
    from whatifs import daytwo as DT
    monkeypatch.setattr(DT, "_lawful", lambda t, words="": True)
    setting("DAY_TWO_ON", "TRUE"); setting("CLICK_RULES_ON", "TRUE"); setting("LONG_COLD_ON", "TRUE")


def plant(monkeypatch, takes=lambda t: True, words=True):
    """A long film two days old that is shown and not clicked, with two more titles; takes(title) = does YouTube take it; words = a no is about the words, else a passing fault. Returns the titles YouTube was asked for."""
    from whatifs import publish as PUB, setplan as SPL
    pub = NOW - dt.timedelta(hours=48); yt = "yt_K1"
    core.store().append("Specials", [{"id": "K1", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": yt, "ts": _iso(pub), "title": FIRST, "sec": 600,
                                      "premise": "to stop every clock", "stranger": json.dumps({"curve": {"7": {"ret30": 68.0, "drop15": 3}}})}])
    for off in (0, 1):
        d = (pub.date() + dt.timedelta(days=off)).isoformat()
        core.store().append("Reach", [{"key": f"{d}|{yt}", "date": d, "video_id": yt, "impressions": 60, "ctr": 0.05}])
    core.store().append("Analytics", [{"episode_id": "K1", "yt_id": yt, "avg_view_pct": 42.0}])
    SPL._row("comicclick", "K1", pub, json=json.dumps({"vid": yt, "posted": _iso(pub), "title_b": B, "alt_title": ALT}))
    titles = []
    monkeypatch.setattr(PUB, "yt_status", lambda vid: "public")
    monkeypatch.setattr(PUB, "yt_set_title", lambda vid, t: titles.append(t) or PUB.TITLE_ANSWER.update(no=words and not takes(t)) or takes(t))      # READ3: only a refusal of the words themselves burns the title
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, d: (None, None)); return titles


def test_a_title_youtube_refused_is_not_offered_again_and_the_next_one_is(monkeypatch):
    from whatifs import daytwo as DT, publish as PUB
    titles = plant(monkeypatch, lambda t: t != B); monkeypatch.setattr(PUB, "yt_read", lambda vid: {"title": FIRST, "privacy": "public"})
    DT.read(NOW); assert titles == [B] and "doing" not in DT.row("K1") and "change" not in DT.row("K1")
    DT.read(NOW + dt.timedelta(hours=3)); assert titles == [B, ALT]
    assert DT.row("K1")["change"]["old_title"] == FIRST and DT.row("K1")["change"]["new_title"] == ALT


@pytest.mark.parametrize("live", [{}, {"title": B, "privacy": "public"}, {"title": FIRST, "privacy": "private"}])
def test_where_youtube_may_have_taken_it_or_nobody_can_say_the_same_title_is_asked_again(monkeypatch, live):
    from whatifs import daytwo as DT, publish as PUB
    titles = plant(monkeypatch, lambda t: len(titles) > 1, words=False); monkeypatch.setattr(PUB, "yt_read", lambda vid: live)
    DT.read(NOW); assert titles == [B] and DT.row("K1")["doing"]["old_title"] == FIRST
    DT.read(NOW + dt.timedelta(hours=3)); assert titles == [B, B] and DT.row("K1")["change"]["old_title"] == FIRST and DT.row("K1")["change"]["new_title"] == B


def test_a_killed_title_change_is_not_a_second_title_and_keeps_the_first(monkeypatch):
    from whatifs import daytwo as DT
    titles = plant(monkeypatch)
    real = DT._save
    def killed(fid, data, now):
        if "change" in data: raise Killed()      # the job dies right before the change is on record
        return real(fid, data, now)
    monkeypatch.setattr(DT, "_save", killed)
    with pytest.raises(Killed): DT.read(NOW)
    assert titles == [B]
    monkeypatch.setattr(DT, "_save", real)
    DT.read(NOW + dt.timedelta(minutes=10))      # the next job
    assert set(titles) == {B}, f"a second new title went on the film: {titles}"
    rec = DT.row("K1")
    assert rec["change"]["old_title"] == FIRST and rec["change"]["new_title"] == B


@pytest.mark.parametrize("youtube, asked", [(True, [B, ALT]), (False, [B, B])])
def test_a_title_youtube_itself_refused_is_not_asked_again_and_any_other_failure_is(monkeypatch, youtube, asked):
    from whatifs import daytwo as DT, publish as PUB, setplan as SPL
    pub = NOW - dt.timedelta(hours=48); yt = "yt_K1"
    core.store().append("Specials", [{"id": "K1", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": yt, "ts": _iso(pub), "title": FIRST, "sec": 600,
                                      "premise": "to stop every clock", "stranger": json.dumps({"curve": {"7": {"ret30": 68.0, "drop15": 3}}})}])
    for off in (0, 1):
        d = (pub.date() + dt.timedelta(days=off)).isoformat()
        core.store().append("Reach", [{"key": f"{d}|{yt}", "date": d, "video_id": yt, "impressions": 60, "ctr": 0.05}])
    core.store().append("Analytics", [{"episode_id": "K1", "yt_id": yt, "avg_view_pct": 42.0}])
    SPL._row("comicclick", "K1", pub, json=json.dumps({"vid": yt, "posted": _iso(pub), "title_b": B, "alt_title": ALT}))
    titles = []
    monkeypatch.setattr(PUB, "yt_status", lambda vid: "public")
    monkeypatch.setattr(PUB, "yt_set_title", lambda vid, t: titles.append(t) or PUB.TITLE_ANSWER.update(no=youtube) or False)
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, d: (None, None))
    DT.read(NOW); DT.read(NOW + dt.timedelta(hours=24)); assert titles == asked and not DT.row("K1").get("change")
