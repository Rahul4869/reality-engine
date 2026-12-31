"""STAGE 1, row 1 (24 Dec 2026): the first story of the shipped list goes the whole road offline. Its words may change up to the last hour: this is what tells whether the road still carries them."""
from whatifs import core, shorts2 as SH, storyshort as ST
from tests.test_s1d_joins import YES, _looks
from tests.test_story_run import _shorts, road      # noqa: F401 - fixture
from whatifs.storyshort import cast, first_list      # as they ship (tests/conftest.py)

def test_the_first_story_goes_the_whole_road_offline_to_his_card(road, monkeypatch, setting):
    """Every maker its own offline stand-in, the film judge's looks stood in; he is paused, nothing goes out."""
    monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list)
    _looks(monkeypatch, [YES]); setting("PAUSED", "TRUE"); setting("SHORTS_TRACK_ON", "FALSE"); SH.run(force=True, rehearse=True, now=core.parse_iso("2026-12-10T06:00:00Z")); r, = _shorts()      # a fixed hour: its id is the seed of its pushes and weather
    assert r["slate"] == ST.MARK + first_list()[0]["id"] and r["checks"] == "pass" and r["status"] == SH.TRIAL_KEPT and r["file"].startswith("drive:") and not r["yt_id"], r
