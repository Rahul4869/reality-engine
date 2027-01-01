"""Job 122: what a viewer meets in the finished files of a painted long film and its Shorts, each fault a test of its own. Offline, no key, no money."""
import os, subprocess

import numpy as np

from tests.test_paintfilm_28dec import road, clean_paint      # noqa: F401 (fixtures of the painted road, for point 4)
from whatifs import comicfilm as _CF
_MUSIC = [_CF.music]
import importlib as _il
_CC = [_il.import_module("whatifs.comiccheck")]


def _clip(path, colour, secs, sound=False):
    """A small clip of one colour at 30 frames a second (with a quiet sound when asked)."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={colour}:s=320x180:r=30:d={secs}"]
    if sound: cmd += ["-f", "lavfi", "-i", f"sine=f=220:r=24000:d={secs}", "-c:a", "aac", "-shortest"]
    subprocess.run(cmd + ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-frames:v", str(round(secs * 30)), str(path)], check=True, timeout=120)
    return str(path)


def _last_frames(path, n=3):
    """The last n frames of a file, as RGB arrays."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "scale=32:18", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 18, 32, 3)[-n:]


# 1. The long film: a bad second's cover that reaches the film's end covers its last frames too (the walk saw the old painting come back in the last 0.07 s)
def test_a_cover_over_the_last_shot_holds_to_the_last_frame(tmp_path):
    from whatifs import badsecond as BS
    base = _clip(tmp_path / "film.mp4", "red", 2.0, sound=True)      # 60 frames: the film runs two frames past its last shot (89.767 s of shots, 89.833 s of file)
    cover = _clip(tmp_path / "cover.mp4", "blue", 1.9)
    out = tmp_path / "out.mp4"; import shutil; shutil.copyfile(base, out)
    BS.compose(base, str(out), [{"a": 0.0, "b": 58 / 30, "clip": cover}])
    last = _last_frames(out).astype(int)
    assert (last[..., 2] > last[..., 0] + 60).all(), "the old picture comes back in the last frames"


# 2. A Short's cover (and a long film's drawn cover) never spends one of its two or three words on "A" or "The": the walk's street Short said "A YARD"
def test_cover_words_never_begin_with_an_article():
    from whatifs import scenecut as SC
    for t in ("A yard that glows", "The Painted Yard", "An owl in the kitchen", "What if the yard light never went out?", "A city with no doors"):
        got = SC.cover_words(t).split()
        assert got and got[0] not in ("A", "AN", "THE"), (t, got)
    assert SC.cover_words("A yard that glows") == "YARD THAT GLOWS" and SC.cover_words("What if your kettle could fly?") == "KETTLE COULD FLY"


# 3. A long film's still cover keeps its words off the face its moving clip shows at that second, not only off where the painting had it (the walk: the title lay on both heads)
def test_a_still_covers_words_keep_off_the_face_the_moving_clip_shows():
    from PIL import Image, ImageDraw
    from whatifs import paintfilm as PF, wordplace as WP
    script = {"painted": {"shots": [{"layers": [{"place": "flow_s001"}]}], "fields": {"flow_s001": {"face": [.5, .62]}},
                          "plans": [{"layers": [{"film": {"pic": "fields/a.mp4", "t0": 0.0, "skip": 0.0, "speed": 1.0}}], "cam": {"push": [1, 1]}}],
                          "faces": {"fields/a.mp4": [[0.0, .2, .14, .08], [1.0, .21, .14, .08], [2.0, .22, .14, .08]]}}}      # the camera moved: the head is high on the left now
    faces = PF._faces_of(script, 0, 1.0)
    im = Image.new("RGB", (1920, 1080), (90, 120, 200)); words = "PAINTED YARD"
    x, y, font = WP.on_cover(im, words, 190, 1780, False, faces)
    b = ImageDraw.Draw(im).textbbox((x, y), words, font=font, stroke_width=12)
    hx, hy, hr = .21 * 1920, .14 * 1080, .08 * 1080
    assert not (b[0] - hr < hx < b[2] + hr and b[1] - hr < hy < b[3] + hr), ("the words lie on the face the clip shows", b)


# 4. A long film's end: after its last word the sound goes out over the tail (paintfilm.music_goes); the filler of holes never lays the place's sound back into that fade (the walk: -27 dB to the last frame, then cut off)
def test_a_long_films_sound_goes_out_at_its_end_and_is_not_filled_again(road, monkeypatch):
    import json, soundfile as sf
    from tests import test_paintfilm_28dec as PT
    from whatifs import comicfilm as CF, paintfilm as PF
    monkeypatch.setattr(CF, "music", _MUSIC[0])      # the film's own music, as it ships (the painted road's fixture silences it)
    import sys, whatifs
    monkeypatch.setitem(sys.modules, "whatifs.comiccheck", _CC[0]); monkeypatch.setattr(whatifs, "comiccheck", _CC[0], raising=False)      # the real filler of holes (the fixture's stand-in check has none)
    monkeypatch.setattr(_CC[0], "verdict", lambda rec, path=None, *a, **k: ("pass", {"why": "", "faults": [], "mend": [], "not_checked": []}))
    script = PT.script_of(PT.lines9())
    for r in script["rows"]: r["set"] = "street"      # a place whose own sound we keep: the filler has something to lay into a hole
    p = PT.seed("SCPF122END", road.wd, script)
    try: CF.make(p, road.wd, PT.NOW, have={"script": {}})
    except CF.Waits: pass
    CF.make(p, road.wd, PT.NOW)
    script = json.load(open(os.path.join(road.wd, "script.json"))); v = json.load(open(os.path.join(road.wd, "voice.json")))
    assert PF.tail_to(script), "the film has no tail"
    x, r = sf.read(os.path.join(road.wd, "mix.wav"), dtype="float64", always_2d=True); m = x.mean(1)
    last = float(np.sqrt(np.mean(m[-int(.3 * r):] ** 2))); word = PF._last_word(v); after = m[int((word + .3) * r):int((word + 1.3) * r)]
    level = float(np.sqrt(np.mean(after ** 2)))
    assert level > 1e-4, "nothing lies under the tail"
    assert last <= level * 10 ** (-18 / 20), (20 * np.log10(last + 1e-12), 20 * np.log10(level + 1e-12))
