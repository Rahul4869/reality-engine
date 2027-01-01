"""JOB 96 (31 Dec 2026): a Short's question stays on the picture from its first to its last frame, and no word-by-word captions burn over a painted film's Short. Offline."""
import os, subprocess
import numpy as np
import pytest
from PIL import Image
from whatifs import clickrules as CK, scenecut as SC
from tests.test_sceneshort_27dec import _rich_film

Q = "Wait, did you tell your boss you were sick today?"


def _frame(path, t, tmp):
    png = str(tmp / f"f{t:.2f}.png"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", png], check=True, timeout=120)
    return np.asarray(Image.open(png).convert("L"), float)


def _film(tmp, seconds=4.0):
    silent, wav = str(tmp / "silent.mp4"), str(tmp / "sound.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=gray:s=1080x1920:r=10:d={seconds}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", silent], check=True, timeout=300)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=frequency=330:duration={seconds}", "-ar", "48000", wav], check=True, timeout=120)
    return silent, wav


def test_the_question_stands_in_the_first_a_middle_and_the_last_picture_and_the_hook_stays_as_it_was(tmp_path):
    silent, wav = _film(tmp_path); png = str(tmp_path / "stand.png"); lines, box = SC.stand_overlay(Q, png)
    hook = str(tmp_path / "hook.png"); SC.hook_overlay("BRICKS FALL ON THE BOSS", hook)
    on = SC.join(silent, wav, None, str(tmp_path / "on.mp4"), 4.0, hook_png=hook, stand_png=png)
    off = SC.join(silent, wav, None, str(tmp_path / "off.mp4"), 4.0, hook_png=hook)
    x0, y0, x1, y1 = (int(v) for v in box)
    for t in (0.05, 2.0, 3.85):      # first, middle, last picture
        a, b = _frame(on, t, tmp_path)[y0:y1, x0:x1], _frame(off, t, tmp_path)[y0:y1, x0:x1]
        assert np.abs(a - b).mean() > 20, t                      # the line is there
    assert np.abs(_frame(on, 0.05, tmp_path)[1020:1300] - _frame(off, 0.05, tmp_path)[1020:1300]).mean() < 2      # the big hook stands as before
    assert np.abs(_frame(on, 3.0, tmp_path)[1020:1300] - _frame(off, 3.0, tmp_path)[1020:1300]).mean() < 2        # ... and is gone as before


def test_the_longest_two_line_question_stays_inside_the_band_and_above_a_face(tmp_path):
    longest = " ".join(["Wonderful"] * 20)[:SC.STAND_MOST].rsplit(" ", 1)[0]
    assert len(SC.stand_text({"question": longest + " and more words than may stand"})) <= SC.STAND_MOST
    lines, box = SC.stand_overlay(SC.stand_text({"question": longest + " and more"}), str(tmp_path / "s.png"))
    assert 1 <= len(lines) <= 2 and CK.upright_faults(SC.SIZE, [("the question", box)]) == []
    assert box[0] >= max(SC.EDGE, SC.RIGHT) - 13 and box[2] <= SC.SIZE[0] - max(SC.EDGE, SC.RIGHT) + 13 and box[3] < 0.32 * SC.SIZE[1]      # clear of the apps' column, above a staged head's eyes
    assert box[1] >= SC.FIND_TOP + SC.FIND_SIZE      # under the search words
    assert SC.stand_text({"question": "", "hook": "BRICKS FALL"}) == "BRICKS FALL" and SC.stand_text({"question": Q, "hook": "X"}) == Q


def _painted_script(setting):
    setting("PAINTED_ON", "TRUE")
    script, voice = _rich_film(); script["painted"] = {"plans": [{}]}
    c = SC.pick_scenes(script, voice, n=1, learned=[])[0]
    return script, voice, c, SC.units(script, voice, c)


def test_a_painted_films_short_burns_no_caption_while_the_cell_is_off_and_is_as_before_when_on(setting, tmp_path):
    script, voice, c, said = _painted_script(setting)
    small = [(3.0, 7.0, "liar bricks", SC.EDGE, SC.FIND_TOP, 7), (20.0, 21.2, "Would you lie?", 540, SC.FIND_TOP, 8)]
    assert SC._painted(script)
    setting("SCENE_CAPTIONS_ON", "FALSE")
    text = open(SC.caption_file(script, said, str(tmp_path / "off.ass"), small), encoding="utf-8").read()
    assert "Dialogue: 1," not in text and text.count("Dialogue: 0,") == 2      # no spoken word, only the small writing and the end line
    setting("SCENE_CAPTIONS_ON", "TRUE")
    a = open(SC.caption_file(script, said, str(tmp_path / "on.ass"), small), "rb").read(); b = open(SC.captions(said, str(tmp_path / "old.ass"), small=small), "rb").read()
    assert a == b and b"Dialogue: 1," in a      # as before, byte for byte
    setting("SCENE_CAPTIONS_ON", "FALSE"); setting("PAINTED_ON", "FALSE")      # a Short of the stage road keeps its captions
    assert not SC._painted(script) and b"Dialogue: 1," in open(SC.caption_file(script, said, str(tmp_path / "stage.ass"), small), "rb").read()


class _Joined(Exception):
    pass


def _finish_to_join(monkeypatch, tmp_path, script, voice, p):
    """SC._finish run as a job runs it up to its join(): what join() is handed (the words file's text, the standing picture, the hook). Sound and Drive are stood in for."""
    from whatifs import voiceheard as VH
    got = {}
    monkeypatch.setattr(SC.SF, "_back", lambda *a, **k: {}); monkeypatch.setattr(SC, "cut_sound", lambda src, parts, out, **k: out)
    monkeypatch.setattr(VH, "duck_file", lambda *a, **k: None); monkeypatch.setattr(VH, "check_file", lambda *a, **k: None)
    monkeypatch.setattr(SC, "small_writing", lambda *a, **k: [])
    def join(silent, sound, ass, out, seconds, hook_png=None, back=False, stand_png=None):
        got.update(ass=open(ass, encoding="utf-8").read(), stand=stand_png, hook=hook_png); raise _Joined
    monkeypatch.setattr(SC, "join", join)
    wd = tmp_path / p["ep"]; wd.mkdir()
    with pytest.raises(_Joined): SC._finish("SC20261228090000", {}, p, {"title": "What if every lie turned into a brick?"}, script, voice, str(wd), str(wd), str(wd / "silent.mp4"), None)
    return got


def _ink(png):
    return np.asarray(Image.open(png).convert("RGBA"))[..., 3].astype(float)


def test_the_shorts_file_is_made_with_its_standing_line_and_its_words_file(setting, monkeypatch, tmp_path):
    script, voice, c, _said = _painted_script(setting)
    p = dict(c, ep="SHQ1", question=Q, hook="BRICKS FALL ON THE BOSS")
    setting("SCENE_QUESTION_ON", "TRUE"); setting("SCENE_CAPTIONS_ON", "FALSE")
    on = _finish_to_join(monkeypatch, tmp_path, script, voice, dict(p, ep="SHQ1"))
    SC.stand_overlay(Q, str(tmp_path / "want.png"))
    assert on["stand"] and os.path.isfile(on["stand"]) and (_ink(on["stand"]) == _ink(str(tmp_path / "want.png"))).all() and _ink(on["stand"]).max() > 0      # the question itself stands on the file
    assert on["hook"] and os.path.isfile(on["hook"])
    assert "Dialogue: 1," not in on["ass"]      # a painted film's Short with the cell off: no spoken word burnt in
    setting("SCENE_CAPTIONS_ON", "TRUE")
    assert "Dialogue: 1," in _finish_to_join(monkeypatch, tmp_path, script, voice, dict(p, ep="SHQ2"))["ass"]      # the cell on: the words as before
    setting("SCENE_QUESTION_ON", "FALSE")
    assert _finish_to_join(monkeypatch, tmp_path, script, voice, dict(p, ep="SHQ3"))["stand"] is None      # the cell off: nothing stands
