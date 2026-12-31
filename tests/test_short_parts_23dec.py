"""Help desk 4's ruling 8 of 23 Dec 2026 (his item 1195, "no step left out"): a Short that is up without its own cover or its caption file is FLAWED, never good, and he is told in one line, once;
a cover that could not be drawn from its picture is drawn once more from the film's own frame. Fake mode, no keys, no network."""
import subprocess
import pytest
from whatifs import core, publicdoor as DOOR, publish as PUB, release as REL, seo as SEO, shorts2 as SH, storyrun as STR
from tests.test_story_run import first
from tests.test_v12_release import H, NOW, _quiet, _rc, _recs, _shipped_cells, _short

MADE = {"id": "SHPART", "kind": "short", "title": "What If Rain Fell Upward?", "script": "Rain falls upward.", "format": "D", "made": core.iso(NOW)}


@pytest.fixture(autouse=True)
def _clean(monkeypatch, setting):
    monkeypatch.setattr(DOOR, "LEGACY", True); _shipped_cells(setting); setting("SHORT_LOCALIZE_ON", "FALSE")
    PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()


def _told(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "short_part"]


def _extras(row, cov="", hours=0, first_=True):
    PUB._fake_put("youtube", "ytPART", sent={"snippet": {"title": "t"}, "status": {"privacyStatus": "public"}})
    return REL._extras_youtube("ytPART", {}, dict(MADE, **row), cov, dict(PUB.yt_read("ytPART"), processed=True), first_, NOW + hours * H)


# ------------------------------------------------------------------ what a missing part is called
def test_a_cover_that_was_never_made_is_bad_and_one_he_switched_off_is_not(setting):
    assert _extras({"cover": ""})["thumbnail"][0] == REL.REFUSED
    setting("SHORT_THUMB_ON", "FALSE"); assert _extras({"cover": ""})["thumbnail"][0] == REL.OFF


def test_a_kept_cover_that_could_not_be_fetched_is_asked_for_again_until_its_time_is_up(setting):
    assert _extras({"cover": "drive:abc"})["thumbnail"][0] == REL.WAITING
    assert _extras({"cover": "drive:abc"}, hours=core.S("RELEASE_SETTLE_H", float) + 1, first_=False)["thumbnail"][0] == REL.REFUSED


def test_no_caption_file_is_bad(monkeypatch):
    monkeypatch.setattr(SEO, "captions", lambda row, path: None); assert _extras({"cover": ""})["captions"][0] == REL.REFUSED


# ------------------------------------------------------------------ the whole road: flawed, and told once
def test_a_short_up_without_its_caption_file_is_flawed_and_told_in_one_line_once(monkeypatch, setting):
    monkeypatch.setattr(SEO, "captions", lambda row, path: None); r = _short(monkeypatch, setting, "SHPT1"); assert r["ok"]
    rec = _recs("SHPT1")["youtube"]; assert rec["state"] == REL.FLAWED and rec["native_id"], rec
    t = _told(); assert len(t) == 1 and "caption file" in t[0]["text"] and "cover" not in t[0]["text"] and "\n" not in t[0]["text"], t
    REL.settle(NOW + 2 * H); REL.short("SHPT1", now=NOW + 3 * H); assert len(_told()) == 1


def test_a_whole_short_is_done_and_nothing_is_told(monkeypatch, setting):
    _short(monkeypatch, setting, "SHPT2"); assert _rc("SHPT2", "youtube", "thumbnail")[0] == REL.SENT and _rc("SHPT2", "youtube", "captions")[0] == REL.SENT
    assert _recs("SHPT2")["youtube"]["state"] == REL.DONE and not _told()


# ------------------------------------------------------------------ the cover is drawn once more from the film's own frame
def _clips(tmp_path, n):
    c = str(tmp_path / "clip.mp4"); subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=216x384:rate=30:duration=2", "-pix_fmt", "yuv420p", c], check=True, timeout=60)
    return [c] * n


def test_a_cover_whose_picture_cannot_be_read_is_drawn_from_the_films_own_frame(tmp_path):
    from PIL import Image
    st = first(); n = sum(len(b["shots"]) for b in st["beats"]); bad = tmp_path / "bad.png"; bad.write_bytes(b"no picture")
    cov = STR.cover_file(st, {"pictures": [str(bad)] * n, "clips": _clips(tmp_path, n)}, "SHCOV", str(tmp_path))
    assert cov == str(tmp_path / "cover.jpg") and Image.open(cov).format == "JPEG" and Image.open(cov).size[1] > Image.open(cov).size[0]


def test_with_no_picture_and_no_clip_there_is_no_cover_and_nothing_breaks(tmp_path):
    st = first(); n = sum(len(b["shots"]) for b in st["beats"])
    assert STR.cover_file(st, {"pictures": [""] * n, "clips": [str(tmp_path / "none.mp4")] * n}, "SHCOV", str(tmp_path)) == ""


def test_a_readable_picture_is_the_cover_and_no_frame_is_taken(tmp_path, monkeypatch):
    from PIL import Image
    st = first(); n = sum(len(b["shots"]) for b in st["beats"]); pic = str(tmp_path / "p.png"); Image.new("RGB", (216, 384), (200, 90, 40)).save(pic); real = SH.cover; used = []
    monkeypatch.setattr(SH, "cover", lambda f, t, p: used.append(f) or real(f, t, p))
    assert STR.cover_file(st, {"pictures": [pic] * n, "clips": [""] * n}, "SHCOV", str(tmp_path)) and used == [pic]
