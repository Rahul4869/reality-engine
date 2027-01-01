"""JOB 105 items 1, 2 and 4 (1 Jan 2027): which piece of a film goes to YouTube is decided when the piece BEGINS; an ordered follow-up and a follow7 extra
always go to YouTube and are not counted against the best two; a piece with no YouTube turn still counts as a post of its film on its day. Offline, WI_FAKE=1.
Every film, title and word here is invented."""
import datetime as dt, json

import pytest

from whatifs import core, publish as PUB, release as REL, scenecut as SC, storyshort as STS

NOW = dt.datetime(2027, 1, 20, 9, 0, tzinfo=dt.timezone.utc)
LID = "SC20270110090000"
M = dt.timedelta(minutes=5)


def _film():
    lines = [{"say": f"Line {k} of a made-up film about a talking kettle.", "place": "kitchen"} for k in range(12)]
    return {"drawer": "stage", "lines": lines, "rows": []}, {"clock": []}


def _cand(k):
    return {"i": 3 * k, "j": 3 * k + 2, "scene": k + 1, "s": k, "t0": 90.0 + 40 * k, "about": {"kind": "test"}}


@pytest.fixture
def world(setting, monkeypatch, tmp_path):
    """A public long film whose job is stopped right after its piece BEGINS (the door says no): what the piece was begun with is kept."""
    from whatifs import follow7 as F7, ladder as LAD, publicdoor as DOOR
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "3"); setting("PIECE_MARKS_ON", "FALSE"); setting("PIECE_LOOK_ON", "FALSE")
    long_ = {"id": LID, "yt_id": "vidKETTLE1", "title": "What if a kettle could talk back?", "ts": core.iso(NOW - dt.timedelta(days=8)), "status": "POSTED"}
    monkeypatch.setattr(SC, "films", lambda now=None: [long_])
    monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    script, voice = _film()

    def back(film, src, what):
        import os; os.makedirs(src, exist_ok=True)
        with open(os.path.join(src, f"{what}.json"), "w", encoding="utf-8") as f: json.dump(script if what == "script" else voice, f)
        return {what: True}
    monkeypatch.setattr(SC.SF, "_back", back); monkeypatch.setattr(SC.SF, "clean", lambda ep: None); monkeypatch.setattr(SC, "WORK", str(tmp_path))
    monkeypatch.setattr(SC, "pick_scenes", lambda script, voice, taken=(), **k: [c for c in map(_cand, range(3)) if c["scene"] not in taken])
    monkeypatch.setattr(SC, "look_pick", lambda script, voice, cands, lid, limit=2, **k: list(cands)[:limit])
    monkeypatch.setattr(SC, "scene_about", lambda *a, **k: {"kind": "test"})
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (False, "stopped here by the test"))
    monkeypatch.setattr(SC, "follow_due", lambda now: ""); monkeypatch.setattr(LAD, "open_orders", lambda: [])
    monkeypatch.setattr(F7, "extra", lambda lid: 0)
    return monkeypatch


def _begin(at):
    got = SC._run(LID, at); assert got.get("skipped") == "no room", got
    return SC._state(LID)["now"]


def _end(p, at, failed):
    SC._closed(LID, SC._state(LID), p, at, {"ok": not failed, "why": "a made-up fault" if failed else "", "id": p["ep"]}, failed=failed)


def _row(ep, turns):
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=5)), "id": ep, "kind": "short", "slate": f"story:{LID}.1", "turns": turns, "status": "POSTED", "made": core.iso(NOW)}])


# ------------------------------------------------------------------ 1. decided when the piece begins
def test_when_the_first_piece_fails_the_third_moves_up_and_youtube_still_gets_two(world):
    first = _begin(NOW); assert first["yt"] is True and first["scene"] == 1
    _end(first, NOW, failed=True)
    second = _begin(NOW + M); assert second["scene"] == 2 and second["yt"] is True
    _end(second, NOW + M, failed=False)
    third = _begin(NOW + 2 * M); assert third["scene"] == 3
    assert third["yt"] is True and SC.NO_YT not in SC.turns_of(LID, third)      # only one good piece went to YouTube: the third moves up


def test_with_two_good_pieces_on_youtube_the_third_is_instagram_and_facebook_only(world):
    for k in range(2):
        p = _begin(NOW + k * M); assert p["yt"] is True; _end(p, NOW + k * M, failed=False)
    third = _begin(NOW + 3 * M); assert third["yt"] is False and SC.turns_of(LID, third).endswith(SC.NO_YT)


# ------------------------------------------------------------------ 2. an ordered follow-up and a follow7 extra always go to YouTube, never counted
def test_an_ordered_follow_up_goes_to_youtube_even_after_the_best_two(world):
    from whatifs import ladder as LAD
    _row("SH1", f"story_scene_of={LID};story_scene=1"); _row("SH2", f"story_scene_of={LID};story_scene=2")
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 1, "at": core.iso(NOW)}, {"ep": "SH2", "scene": 2, "at": core.iso(NOW)}], "now": None, "no": ""}, NOW)
    order = {"video_key": "SH1"}
    world.setattr(SC, "follow_due", lambda now: LID); world.setattr(SC, "follow_order", lambda now=None, lid="": order); world.setattr(LAD, "open_orders", lambda: [order])
    p = _begin(NOW); assert p["follow_up"] == "SH1"
    assert p["yt"] is True and SC.NO_YT not in SC.turns_of(LID, p)


def test_a_follow_up_made_already_does_not_count_against_the_two(world):
    _row("SH1", f"story_scene_of={LID};story_scene=1"); _row("SH2", f"story_scene_of={LID};story_scene=2;follow_up=SH1")
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 1, "at": core.iso(NOW)}, {"ep": "SH2", "scene": 2, "at": core.iso(NOW)}], "now": None, "no": ""}, NOW)
    p = _begin(NOW); assert p["scene"] == 3 and p["yt"] is True      # one ordinary piece on YouTube: the next one is YouTube's too


def test_a_follow7_extra_goes_to_youtube(world):
    from whatifs import follow7 as F7
    core.set_setting("SCENE_SHORTS", "2"); world.setattr(F7, "extra", lambda lid: 1)
    _row("SH1", f"story_scene_of={LID};story_scene=1"); _row("SH2", f"story_scene_of={LID};story_scene=2")
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 1, "at": core.iso(NOW)}, {"ep": "SH2", "scene": 2, "at": core.iso(NOW)}], "now": None, "no": ""}, NOW)
    p = _begin(NOW); assert p["scene"] == 3
    assert p["yt"] is True and SC.NO_YT not in SC.turns_of(LID, p)
    _end(p, NOW, failed=False)
    assert SC._yt_count(SC._state(LID)) == 2      # the extra is not one of the two


# ------------------------------------------------------------------ 4. the same film never twice on one day: a piece with no YouTube turn counts
T = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)      # 11:30 India time

def _piece(sid, n, extra="", status="MADE"):
    core.store().append("Specials", [{"ts": core.iso(T - dt.timedelta(days=6)), "id": sid, "kind": "short", "slate": f"{STS.MARK}{LID}.{n}",
                                      "turns": f"story_scene_of={LID};story_scene={n}{extra}", "status": status, "made": core.iso(T - dt.timedelta(days=6))}])


@pytest.fixture
def days(setting):
    setting("STORY_FILMS_AHEAD", "0"); setting("PUBLIC_GAP_H", "1")


def test_a_piece_posted_today_on_youtube_holds_its_sibling_to_the_next_day(days):
    _piece("SHK2", 2, status="POSTED"); _piece("SHK3", 3)
    REL._save("SHK2", "youtube", T - dt.timedelta(hours=3), state=REL.DONE, native_id="ytSHK2")
    core.store().append("Ladder", [{"id": "SHK2", "yt_id": "ytSHK2", "posted": core.iso(T - dt.timedelta(hours=3)), "state": "POSTED"}])
    assert REL._same_day("SHK3", T) is True and REL._same_day("SHK3", T + dt.timedelta(days=1)) is False      # planned day 5, it goes on day 6


def test_a_piece_with_no_youtube_turn_still_counts_as_a_post_of_its_film(days):
    _piece("SHK3", 3, f";{SC.NO_YT}", status="POSTED"); _piece("SHK4", 4, ";follow_up=SHK1")
    for p in ("instagram", "facebook"): REL._save("SHK3", p, T - dt.timedelta(hours=3), state=REL.DONE, native_id=f"N_{p}")
    REL._save("SHK3", "youtube", T - dt.timedelta(hours=3), state=REL.SKIPPED)
    assert REL._same_day("SHK4", T) is True and REL._same_day("SHK4", T + dt.timedelta(days=1)) is False
