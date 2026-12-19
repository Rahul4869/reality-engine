"""JOB 28 J4: planted faults on copies of OUR films; each changes only its own seconds; nothing is uploaded."""
import os, pytest
from whatifs import filmjudge as FJ
from tests.s1j_kit import make_film, frame_mean

@pytest.mark.parametrize("kind,secs", [("text", (22, 38)), ("slate", (58, 59)), ("fade", (59.7, 59.7))])
def test_each_plant_changes_only_its_own_seconds(tmp_path, kind, secs):
    src = make_film(tmp_path / "o.mp4", 60, shot=2.0); out = FJ.plant(src, kind, tmp_path / f"p_{kind}.mp4")
    for t in (3.0, 10.0, 15.0):          # before the fault: the same picture
        assert abs(frame_mean(src, t) - frame_mean(out, t)) < 3.0, (kind, t)
    t = (secs[0] + secs[1]) / 2 if kind == "text" else secs[0]
    assert abs(frame_mean(src, t) - frame_mean(out, t)) > 3.0, (kind, t)          # inside the fault: it shows
    assert abs(FJ._duration(src) - FJ._duration(out)) < 0.2

def test_a_plant_is_never_uploaded():
    """The plants are local copies made by ffmpeg in the run's work folder: the module holds no upload call, and the run deletes nothing of Drive or YouTube."""
    src = open(FJ.__file__, encoding="utf-8").read()
    for name in ("drive_upload", "yt_upload", "ig_reel", "fb_reel", "requests.post", "upload"):
        assert name not in src.replace("never uploaded", "").replace("is never uploaded", "").replace("uploaded.", ""), name

def test_an_unknown_plant_is_refused(tmp_path):
    with pytest.raises(ValueError): FJ.plant(tmp_path / "x.mp4", "blur", tmp_path / "y.mp4")

def test_the_flags_follow_the_plants():
    ok = {"captions_ok": True, "ends_clean": True}
    assert FJ.planted_flag("text", {}, dict(ok, captions_ok=False)) and not FJ.planted_flag("text", {}, ok)
    assert FJ.planted_flag("slate", {}, dict(ok, ends_clean=False)) and not FJ.planted_flag("slate", {}, ok)
    assert FJ.planted_flag("fade", {"fade": True}, ok) and not FJ.planted_flag("fade", {"fade": False}, ok)
    no_end = dict(ok, ends_clean=False)          # JOB 35 P4: the CODE's flag alone counts for a fade - the model is not asked to see a one-second end fade, and no look is needed
    assert FJ.planted_flag("fade", {"fade": True}, None) and FJ.planted_flag("fade", {"fade": True}, no_end) and not FJ.planted_flag("fade", {"fade": False}, no_end)
    assert not FJ.planted_flag("fade", {"fade": None}, no_end) and not FJ.planted_flag("fade", {}, None) and not FJ.planted_flag("slate", {"fade": True}, None)
    assert FJ.clean_passed(ok) and not FJ.clean_passed(dict(ok, captions_ok=False)) and not FJ.clean_passed(dict(ok, ends_clean=False)) and not FJ.clean_passed(dict(ok, ends_clean=None))      # JOB 33 Y3: a top's address look - no file, no fade

def test_a_base_is_clean_on_the_field_that_flags_its_plant():
    """JOB 33 Y4: text - the base's captions_ok yes in both looks; slate - its ends_clean yes in both; fade - its measured fade is False (not 'not read')."""
    y = {"captions_ok": True, "ends_clean": True}; base = lambda fade, *looks: {"m": {"fade": fade}, "a": list(looks)}
    assert FJ.base_clean("text", base(True, y, dict(y, ends_clean=False))) and not FJ.base_clean("text", base(False, y, dict(y, captions_ok=False))) and not FJ.base_clean("text", base(False, y, None))
    assert not FJ.base_clean("text", base(False, dict(y, captions_ok=None), y)) and not FJ.base_clean("text", base(False, y))
    assert FJ.base_clean("slate", base(True, dict(y, captions_ok=False), y)) and not FJ.base_clean("slate", base(False, dict(y, ends_clean=False), y)) and not FJ.base_clean("slate", base(False, None, y))
    assert FJ.base_clean("fade", base(False, None, None)) and FJ.base_clean("fade", base(False, dict(y, ends_clean=False), y)) and not FJ.base_clean("fade", base(True, y, y)) and not FJ.base_clean("fade", base(None, y, y))
