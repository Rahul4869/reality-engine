"""1 Jan 2027: three Shorts out of each of 20 long films go out: two of different films on one day, never more, and never two of one film. Offline; every title is invented."""
import datetime as dt

import pytest

from whatifs import core, release as REL, storyshort as STS

T = dt.datetime(2027, 1, 20, 14, 0, tzinfo=dt.timezone.utc)      # 19:30 India time


def _short(sid, film, status="APPROVED", out=None):
    core.store().append("Specials", [{"ts": core.iso(T - dt.timedelta(days=2)), "id": sid, "kind": "short", "slate": f"{STS.MARK}{film}.1", "turns": f"story_scene_of={film};story_scene=1",
                                      "status": status, "made": core.iso(T - dt.timedelta(days=2)), "yt_id": f"yt{sid}" if out else ""}])
    if out:
        REL._save(sid, "youtube", out, state=REL.DONE, native_id=f"yt{sid}")
        core.store().append("Ladder", [{"id": sid, "yt_id": f"yt{sid}", "posted": core.iso(out), "state": "POSTED"}])


@pytest.fixture
def days(setting):
    for k, v in (("STORY_FILMS_AHEAD", "0"), ("PUBLIC_GAP_H", "20"), ("SHORT_DAY_H", "20"), ("SHORTS_DAY_MOST", "2")): setting(k, v)


def held(sid, at): return REL._near(sid, at) or REL._same_day(sid, at)


def test_while_two_wait_a_short_of_another_film_goes_out_five_hours_later(days):
    _short("SHA", "SCone", "POSTED", T - dt.timedelta(hours=9)); _short("SHB", "SCtwo"); _short("SHC", "SCthree")
    assert held("SHB", T - dt.timedelta(hours=3)) is False and held("SHB", T - dt.timedelta(hours=5)) is True


def test_a_lone_short_of_another_film_goes_out_five_hours_later_too(days):
    """The practice life of 1 Jan 2027: a lone Short kept 20 hours, so it was never alone in time: each came 2 to 5 days after its film."""
    _short("SHA", "SCone", "POSTED", T - dt.timedelta(hours=9)); _short("SHB", "SCtwo")
    assert held("SHB", T - dt.timedelta(hours=5)) is True and held("SHB", T - dt.timedelta(hours=3)) is False


def test_a_follow_up_keeps_its_twenty_hours(days):
    _short("SHA", "SCone", "POSTED", T - dt.timedelta(hours=9)); _short("SHB", "SCtwo"); core.store().update("Specials", "id", "SHB", {"turns": "story_scene_of=SCtwo;story_scene=1;follow_up=SHX"})
    assert held("SHB", T - dt.timedelta(hours=3)) is True and held("SHB", T + dt.timedelta(hours=12)) is False


def test_a_short_whose_own_day_is_not_here_holds_no_other_back(days, monkeypatch):
    """The practice life of 9 Jan: the newest film's Short stood first in the evening, its own day had not come, and a ready one waited six hours behind it."""
    from whatifs import scenecut as SC, shown as SHOWN
    _short("SHA", "SCone"); _short("SHB", "SCtwo"); row = lambda i: next(r for r in core.store().rows("Specials") if r["id"] == i)
    monkeypatch.setattr(SHOWN, "may_follow", lambda now: (True, "")); wait = {"SHA": "its day is not here"}; monkeypatch.setattr(SC, "post_wait", lambda r, now=None: wait.get(r["id"], ""))
    assert REL._its_hour("SHA", row("SHA"), T) is False and REL._its_hour("SHB", row("SHB"), T) is True


def test_never_two_of_one_film_and_never_a_third_on_one_day(days):
    _short("SHA", "SCone", "POSTED", T - dt.timedelta(hours=9)); _short("SHB", "SCone"); _short("SHC", "SCthree")
    assert held("SHB", T) is True
    _short("SHD", "SCfour", "POSTED", T - dt.timedelta(minutes=5)); assert held("SHC", T + dt.timedelta(hours=4)) is True


NOW_CELLS = (("PUBLIC_GAP_H", "20"), ("LONG_SHORT_GAP_H", "6"), ("SHORT_DAY_H", "20"), ("SHORTS_DAY_MOST", "2"))
FILMS_25 = (("PUBLIC_GAP_H", "5"), ("LONG_SHORT_GAP_H", "3"), ("SHORT_DAY_H", "5"), ("SHORTS_DAY_MOST", "3"))      # NOTES/HELP_DESK/CELLS_FOR_25_FILMS.md


@pytest.mark.parametrize("cells", [NOW_CELLS, FILMS_25])
def test_sixty_shorts_of_twenty_films_go_out_in_a_month(days, setting, monkeypatch, cells):
    """Twenty long films are public at 15:00 on twenty of the days; their hour is never touched: no Short goes out near it."""
    from whatifs import comicfilm as CF
    for k, v in cells: setting(k, v)
    out = []; films = {f"SC{n:02d}": dt.datetime(2027, 1, 1, 15, 0, tzinfo=dt.timezone.utc) + dt.timedelta(days=n * 3 // 2) for n in range(20)}
    for i, at in films.items(): core.store().append("Specials", [{"ts": core.iso(at), "id": i, "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": f"yt{i}"}])
    monkeypatch.setattr(CF, "hours", lambda: {i: core.iso(at) for i, at in films.items()})
    for n in range(60): _short(f"SH{n:02d}", f"SC{n % 20:02d}")
    t, end = dt.datetime(2027, 1, 1, 0, 30, tzinfo=dt.timezone.utc), dt.datetime(2027, 2, 1, 0, 30, tzinfo=dt.timezone.utc); wait = [f"SH{n:02d}" for n in range(60)]
    while t < end and wait:
        sid = wait[0]
        if not held(sid, t):
            out.append(t); wait.pop(0); REL._save(sid, "youtube", t, state=REL.DONE, native_id=f"yt{sid}"); core.store().update("Specials", "id", sid, {"status": "POSTED", "yt_id": f"yt{sid}"})
            core.store().append("Ladder", [{"id": sid, "yt_id": f"yt{sid}", "posted": core.iso(t), "state": "POSTED"}])
        t += dt.timedelta(hours=1)
    assert len(out) >= 58, len(out)
    lg = float(dict(cells)["LONG_SHORT_GAP_H"]); assert all(abs((t - at).total_seconds()) >= lg * 3600 for t in out for at in films.values())
    assert min((b - a).total_seconds() for a, b in zip(out, out[1:])) >= 5 * 3600


def test_in_the_evening_the_newest_films_short_goes_first_and_else_the_oldest(days):
    for n in (1, 2, 3): _short(f"SH{n}", f"SC2027010{n}")
    made = {r["id"]: r for r in core.store().rows("Specials")}; order = [(f"SH{n}", {}) for n in (1, 2, 3)]; at = lambda h: dt.datetime(2027, 1, 20, h, 30, tzinfo=dt.timezone.utc)
    assert [x[0] for x in REL._evening_first(order, made, at(23))] == ["SH3", "SH2", "SH1"] and REL._evening_first(order, made, at(14)) == order


@pytest.mark.parametrize("rests, hours, turn", [(True, 7, False), (True, 9, True), (False, 8.5, False), (False, 9.5, True)])
def test_a_short_gets_its_job_also_while_the_eldest_film_never_rests(monkeypatch, rests, hours, turn):
    """With twenty films a month one is always at work: a Short waited for its rest and could wait for ever."""
    from whatifs import comicfilm as CF, scenecut as SC, setfilm as SF
    monkeypatch.setattr(CF, "due", lambda now: "film"); monkeypatch.setattr(CF, "current", lambda: {"id": "SC1"}); monkeypatch.setattr(CF, "asleep", lambda p, now: rests); monkeypatch.setattr(SC, "due", lambda now=None, but=(): "SC0")
    monkeypatch.setattr(SF.ST, "rows", lambda kind: [{"ts": core.iso(T - dt.timedelta(hours=hours))}])
    assert SF._scene_turn(T) is turn


@pytest.mark.parametrize("card, asked", [("DEFAULTED", 1), ("OPEN", 0)])
def test_a_short_his_silence_let_out_has_the_uploads_asked_open(days, setting, monkeypatch, card, asked):
    """The practice life of 1 Jan 2027 with no hand posting: uploads were never proven open, because only a Short already handed to Publishing had them asked; every Short of ten days stood still."""
    from whatifs import launch as LA
    setting("UPLOAD_LOCK", "unknown"); setting("UPLOAD_CHECK_AT", ""); _short("SHA", "SCone", "AWAITING_APPROVAL"); got = []
    core.store().append("Owner_Actions", [{"id": "A1", "kind": "special_ready", "episode_id": "SHA", "status": card}])
    monkeypatch.setattr(LA, "free_check", lambda: got.append(1)); REL.settle(T)
    assert len(got) == asked
