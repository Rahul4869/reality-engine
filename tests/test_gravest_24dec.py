"""24 Dec 2026, the two gravest decisions, on the story road with his cards on (asked for by an outside reader): (a) a film without a real pass for its own file is never made public, by no road, his silence included;
(b) one that passed every check is made public without a tap or a cell of his. The real making, card, silence, door and sending; the platforms are offline stand-ins, the film judge's word is put on record here."""
import datetime as dt, subprocess
import pytest, time_machine
from whatifs import core, launch as LA, notify as NT, publicdoor as DOOR, release as REL, shorts2 as SH, specials as SP
from tests import test_story_run as TR
from tests.test_story_run import quick, road      # noqa: F401 - fixtures
from tests.test_v12_release import _count, _shipped_cells

H = lambda h: dt.timedelta(hours=h)
def _row(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)
def _card(sid): return [r for r in core.store().rows("Owner_Actions") if r.get("episode_id") == sid and r["kind"] == "special_ready"]

@pytest.fixture
def film(quick, monkeypatch, setting, tmp_path):
    """One story film, made and on his card; clock(h) = h hours after it was made."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=1080x1920:r=30:d=20", "-f", "lavfi", "-i", "sine=f=300:d=20", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(tmp_path / "f.mp4")], check=True)      # a real file: Publishing measures it
    _shipped_cells(setting); monkeypatch.setattr(DOOR, "LEGACY", False)
    with time_machine.travel(TR.NOW) as hand:      # the whole clock, its making too: the card counted its end from the real day, and from 25 Dec 2026 on it ran out after the last hour asked for here
        r = TR.go(); sid = r["id"]
        from whatifs import publish as PUB
        PUB.FAKE_FAULTS["youtube"] = {"channel": "UC-one", "channel_old": "UC-old", "channel_name": "Our films"}; setting("YT_CHANNEL_MARK", PUB.channel_print())      # the channel is marked: without it no story goes anywhere (A8), and the judge would not be asked here at all
        def clock(h): hand.move_to(TR.NOW + H(h)); return TR.NOW + H(h)
        f = type("F", (), {})(); f.id, f.clock, f.sha, f.n = sid, clock, _row(sid)["sha"], _count(monkeypatch); assert _row(sid)["status"] == "AWAITING_APPROVAL" and len(_card(sid)) == 1; yield f

def _days(f, n=3):
    """Every road his silence and the ticks have, for n days: the card runs out, Publishing looks again and again."""
    for h in range(1, 24 * n, 5): now = f.clock(h); NT.expire_defaults(now); REL.settle(now); SP.ready_sweep()

UNPROVEN = {"no word of the judge": lambda f: None,
            "the judge said fail": lambda f: DOOR.record(f.id, "fail", {"why": "a flop"}, f.sha, "j1"),
            "a void answer": lambda f: DOOR._put(f.id, DOOR.VERDICT, "void", {"why": "not read", "digest": f.sha}),
            "an answer nobody can read": lambda f: DOOR._put(f.id, DOOR.VERDICT, "", {}),
            "a pass for another file": lambda f: DOOR.record(f.id, "pass", {}, "0" * 64, "j1"),
            "a pass without a file": lambda f: DOOR.record(f.id, "pass", {}, "", "j1"),
            "its checks never ran": lambda f: core.store().update("Specials", "id", f.id, {"checks": ""})}

@pytest.mark.parametrize("what", UNPROVEN)
def test_a_film_without_a_real_pass_is_never_public_by_no_road(film, what, monkeypatch):
    monkeypatch.setattr(DOOR, "_judge", lambda: None); UNPROVEN[what](film); _days(film); assert film.n == {"youtube": 0, "instagram": 0, "facebook": 0} and _row(film.id)["status"] != "POSTED", what
    for kind in ("short", "long", "carousel"):
        for road_ in DOOR.ROADS: assert not DOOR.may_go_public(film.id, road_, None, kind, film.clock(80))[0], (what, road_, kind)
    SP.approve(film.id); REL.settle(film.clock(81)); assert film.n["youtube"] == 0, what      # not even his own Good lets it out

def test_a_film_that_passed_everything_is_public_without_a_tap_or_a_cell_of_his(film):
    DOOR.record(film.id, "pass", {"marks": [5]}, film.sha, "j1"); before = {r["key"]: r["value"] for r in core.store().rows("Settings")}; _days(film)
    assert film.n["youtube"] == 1 and _row(film.id)["status"] == "POSTED" and _card(film.id)[0]["status"] == "DEFAULTED"      # decided by his silence, no tap
    assert before.get("SCENE_FELT_OK", "FALSE") == "FALSE"      # the older road's cell, never his "felt" word, stands between a story and the public
