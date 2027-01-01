"""JOB 96, joined 1 Jan 2027: once a Short's big hook is gone its question stands in its place to the last frame. Offline."""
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


def test_the_question_stands_from_the_hooks_end_to_the_last_picture_and_never_beside_the_hook(tmp_path):
    silent, wav = _film(tmp_path); ass = SC.captions([], str(tmp_path / "c.ass")); png = str(tmp_path / "stand.png"); lines, box = SC.stand_overlay(Q, png)
    hook = str(tmp_path / "hook.png"); SC.hook_overlay("BRICKS FALL ON THE BOSS", hook); x0, y0, x1, y1 = (int(v) for v in box)
    def differs(a, b, t): return np.abs(_frame(a, t, tmp_path)[y0:y1, x0:x1] - _frame(b, t, tmp_path)[y0:y1, x0:x1]).mean()
    for back in (False, True):
        on = SC.join(silent, wav, ass, str(tmp_path / f"on{back}.mp4"), 4.0, hook_png=hook, stand_png=png, back=back)
        off = SC.join(silent, wav, ass, str(tmp_path / f"off{back}.mp4"), 4.0, hook_png=hook, back=back)
        assert differs(on, off, 0.05) < 2 and differs(on, off, 2.3) < 2, back      # the hook alone
        assert differs(on, off, 2.8) > 20 and differs(on, off, 3.85) > 20, back    # then the question, to the end
    bare, alone = SC.join(silent, wav, ass, str(tmp_path / "bare.mp4"), 4.0), SC.join(silent, wav, ass, str(tmp_path / "alone.mp4"), 4.0, stand_png=png)
    assert all(differs(alone, bare, t) > 20 for t in (0.05, 2.0, 3.85))            # no hook: it stands from the first picture


def test_a_long_question_stays_inside_the_band_and_one_that_does_not_fit_is_never_torn(tmp_path):
    long_ = "Would you tell your boss the truth if a brick falls for each lie?"; png = str(tmp_path / "s.png"); assert 60 < len(long_) <= SC.STAND_MOST
    lines, box = SC.stand_overlay(long_, png)
    assert " ".join(lines) == long_ and len(lines) == 2 and CK.upright_faults(SC.SIZE, [("the question", box)]) == []
    assert box[0] >= max(SC.EDGE, SC.RIGHT) - 13 and box[2] <= SC.SIZE[0] - max(SC.EDGE, SC.RIGHT) + 13 and box[3] < 0.32 * SC.SIZE[1]      # clear of the apps' column, above a staged head's eyes
    assert SC.stand_overlay("WONDERFUL " * 14, png)[0] == []                     # too wide for two lines at the least size: nothing, never half of it
    assert SC.stand_texts({"question": long_ + " And then?", "hook": "BRICKS FALL"}) == ["BRICKS FALL"] and SC.stand_texts({"question": Q, "hook": "X"}) == [Q, "X"] and SC.stand_texts({}) == []


def _painted_script(setting):
    setting("PAINTED_ON", "TRUE")
    script, voice = _rich_film(); script["painted"] = {"plans": [{}]}
    c = SC.pick_scenes(script, voice, n=1, learned=[])[0]
    return script, voice, c, SC.units(script, voice, c)


class _Joined(Exception):
    pass


def _finish_to_join(monkeypatch, tmp_path, script, voice, p):
    """SC._finish run as a job runs it up to its join(): what join() is handed (the words file's text, the standing picture, the hook). Sound and Drive are stood in for."""
    from whatifs import filmteaser as TEASE, voiceheard as VH
    got = {}
    monkeypatch.setattr(SC.SF, "_back", lambda *a, **k: {}); monkeypatch.setattr(SC, "cut_sound", lambda src, parts, out, **k: out)
    monkeypatch.setattr(VH, "duck_file", lambda *a, **k: None); monkeypatch.setattr(VH, "check_file", lambda *a, **k: None)
    monkeypatch.setattr(SC, "small_writing", lambda *a, **k: []); monkeypatch.setattr(SC, "hook_on", lambda text, _film, png, eyes=(): SC.hook_overlay(text, png))
    monkeypatch.setattr(TEASE, "add", lambda lid, st, p, long_, script, voice, wd, src, silent, mix, voices, said, parts, total, **k: (silent, mix, voices, said, total))      # its own tests: tests/test_filmteaser_1jan.py
    def join(silent, sound, ass, out, seconds, hook_png=None, back=False, stand_png=None, stand_to=None, **_k):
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
    setting("SCENE_QUESTION_ON", "TRUE")
    on = _finish_to_join(monkeypatch, tmp_path, script, voice, dict(p, ep="SHQ1"))
    SC.stand_overlay(Q, str(tmp_path / "want.png"))
    assert on["stand"] and os.path.isfile(on["stand"]) and (_ink(on["stand"]) == _ink(str(tmp_path / "want.png"))).all() and _ink(on["stand"]).max() > 0      # the question itself stands on the file
    assert on["hook"] and os.path.isfile(on["hook"])
    assert "Dialogue: 1," in on["ass"]      # the spoken words stand on it too, as before (job 96's second switch is not taken)
    setting("SCENE_QUESTION_ON", "FALSE")
    assert _finish_to_join(monkeypatch, tmp_path, script, voice, dict(p, ep="SHQ3"))["stand"] is None      # the cell off: nothing stands
