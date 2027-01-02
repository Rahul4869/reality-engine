"""THE CUTS A VIEWER SEES (22 Dec 2026). The trial Short (run 51131872007, SH202612221810) was planned at a new view every 1.6 s and held by its own file gate: median
shot 3.13 s, first cut 3.43 s, one shot of 7.4 s. The plan counted every later view as a cut; the film judge's ruler (filmjudge._cuts, ffmpeg's scene score over
SCENE_T) sees no cut where a clip runs on 1.2 times closer, and the scenes whose clip was not bought stood still from their second view on.
HERE A WHOLE form-D Short is made offline by the real run on REAL clips and pictures (the judge's banked clips, the launch slate's pictures), and the judge's own
measures are asked of the file. tests/test_s1d_whole.py had put a typed answer in their place because its plain pictures failed them."""
import glob, os, shutil, subprocess
import pytest
from whatifs import core, filmjudge as FJ, formats as FMT, governor as G, looks as LK, motion as MOT, samplekinds as SK, sellers as SL, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT
from tests.test_s1d_clips import _d_run

CLIPS = sorted(glob.glob(os.path.join(FJ.BASES_DIR, "base_heygen_*.mp4")))      # sold as the kind form D buys (clip_heygen_768_5s)
PICS = sorted(glob.glob(os.path.join(os.path.dirname(FJ.BASES_DIR), "slate", "[0-9]*.png")))
PACE = ("median_shot_s", "longest_shot_s", "third_rate_per_10s", "first_change_s", "last_shot_s", "fade")      # the gates the cut plan answers for; frame 1's light, the length and the words a second belong to the stand-in pictures and voice


SCENES = ("null", "hflip,hue=h=120", "hue=h=240,eq=brightness=0.10", "hflip,eq=brightness=0.20")      # one banked clip shown as four different scenes; its own motion and its still camera stay as the seller made them


def _clip(i, path):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", CLIPS[i % len(CLIPS)], "-vf", SCENES[i // len(CLIPS) % len(SCENES)] + ",format=yuv420p", "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16", path], check=True, timeout=120)


def _film(monkeypatch, tmp_path, setting, ep, fits=None):
    """The real run (shorts2.run) on real pictures and clips; fits = how many clips the trial's Rs 594 pay (None: no trial). Returns (the plan, the file's measures, the made file)."""
    _d_run(monkeypatch, tmp_path, setting); door, make = SL.buy, SH.make; n = {"pic": 0, "clip": 0}; got = {}
    def buy(kind, text, ep_, path, start=None, refs=(), voice=None, seed=None, model=None):
        door(kind, text, ep_, path, start=start, refs=refs, voice=voice, seed=seed); k = "clip" if path.endswith(".mp4") else "pic"; i = n[k]; n[k] += 1
        if k == "pic": shutil.copyfile(PICS[i % len(PICS)], path)
        else: _clip(i, path)
        return path
    def made(sc, v, pl, *a, **k):
        m = make(sc, v, pl, *a, **k); f = str(tmp_path / f"{ep}.mp4"); shutil.copyfile(m["path"], f); got.update(pl=pl, path=f, m=m); return m
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(SH, "make", made); monkeypatch.setattr(G, "d_clip_s", lambda now=None: 12.0 * LK.clip_s())      # the trial's plan: 12 clips
    if fits is not None: monkeypatch.setattr(SH, "_TRIAL", {ep}); monkeypatch.setattr(G, "trial_clips", lambda n_, inr, sounds=0.0: min(n_, fits))
    r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id=ep); assert got, r
    return got["pl"], FJ.measures(got["path"]), got


@pytest.mark.parametrize("fits", [None, 4])
def test_a_whole_short_is_cut_as_its_plan_says_and_never_stands_still(monkeypatch, tmp_path, setting, fits):
    pl, m, got = _film(monkeypatch, tmp_path, setting, "SHCUTALL" if fits is None else "SHCUTTRI", fits)
    if fits is not None: assert got["m"]["clips"] == fits, got["m"]
    print("MEASURED", fits, {k: m[k] for k in ("length_s", "cuts") + PACE}, "planned", len(pl["shots"]) - 1, "cuts", AB.pace_report(pl, "D")["median_s"], "s")
    assert AB.pace_report(pl, "D")["in_pace"], AB.pace_report(pl, "D")
    assert [k for k in FJ.code_gates(m) if k in PACE] == [], m
    still = MOT.short_report(got["path"])["still"]; assert not still, f"nothing moves at {still} s"


# ------------------------------------------------------------------ the plan's own arithmetic
def test_a_plan_counts_only_the_cuts_its_file_will_show(monkeypatch):
    """A clip that runs on a little closer is no cut: with the views of before the pace report says what the file said."""
    shots = [{"i": i, "beat": i, "start": 4.0 * i, "end": 4.0 * (i + 1), "type": "kling", "src": "picture", "figure": False} for i in range(14)]
    pl = {"seconds": 56.0, "shots": AB.views(shots, step=1.6)}; assert AB.pace_report(pl, "D")["median_s"] < 1.9, AB.pace_report(pl, "D")
    zs = [s.get("zoom") for s in pl["shots"][:3]]; assert zs == [None, AB.VIEW_ZOOM, 1.0], zs
    old = [dict(s, **({"zoom": round(1.0 + 0.2 * s["part"], 2)} if s.get("part") else {})) for s in pl["shots"]]
    r = AB.pace_report({"seconds": 56.0, "shots": old}, "D"); assert not r["in_pace"] and r["median_s"] == 4.0 and r["first_s"] == 4.0, r


def test_a_shot_without_its_clip_takes_its_later_views_with_it():
    shots = AB.views([{"i": i, "beat": i, "start": 5.0 * i, "end": 5.0 * (i + 1), "type": "kling", "src": "picture", "move": None} for i in range(2)], step=1.7)
    AB.as_still(shots, shots[3]); a, b = shots[:3], shots[3:]
    assert [s["type"] for s in a] == ["kling"] * 3 and [s["type"] for s in b] == ["still"] * 3, shots
    assert all(x["move"] != y["move"] for x, y in zip(b, b[1:])) and all(s["move"] in SEAT.STILL_MOVES for s in b) and [bool(s.get("detail")) for s in b] == [False, True, False] and not any("zoom" in s for s in b), b


def test_a_later_view_starts_early_enough_to_move_to_its_end(tmp_path):
    out = SH._closer(CLIPS[0], str(tmp_path / "v.mp4"), 5.0, 1.6, 1.8); assert FJ._duration(out) >= 1.8, FJ._duration(out)      # asked for from 5.0 s of a clip of 5.2 s


def _heads(path):
    import cv2
    c = cv2.VideoCapture(path); out = []
    while True:
        ok, f = c.read()
        if not ok: break
        out.append(SH._face(f))
    return out

@pytest.mark.parametrize("pic", PICS, ids=[os.path.basename(p)[:-4] for p in PICS])
def test_the_mans_head_stays_in_every_view_of_his_picture(tmp_path, pic):
    """SEEN on the offline film: the closer view of a tall man was his shirt and his knees."""
    for near in (False, True):
        out = SH._sight_still(pic, str(tmp_path / f"{near}.mp4"), {"i": 3, "start": 0.0, "end": 0.5, "move": SEAT.STILL_MOVES[0], "detail": near}, "SHCUTH")
        h = [x for x in _heads(out) if x]; assert len(h) >= 12 and all(0.08 <= y <= 0.55 for _x, y in h), (near, h)      # over the captions, inside the frame

def _pictures(path):
    import cv2, numpy as np
    c = cv2.VideoCapture(path); out = []
    while True:
        ok, f = c.read()
        if not ok: return np.stack(out).astype(np.int16)
        out.append(f)

def _step(pic):
    """A depth map with a step round the man, as the depth model draws one: near inside his outline (his face, the body under it), far outside."""
    import cv2, numpy as np
    im = cv2.imread(pic); h, w = im.shape[:2]; x, y = SH._face(im); d = np.full((h, w), 0.1, np.float32)
    cv2.ellipse(d, (int(x * w), int(y * h)), (int(w * 0.09), int(h * 0.07)), 0, 0, 360, 0.9, -1); cv2.rectangle(d, (int((x - 0.2) * w), int((y + 0.07) * h)), (int((x + 0.2) * w), int((y + 0.4) * h)), 0.9, -1); return d

@pytest.mark.parametrize("move", SEAT.STILL_MOVES + ("rack_focus",))
def test_a_picture_of_the_man_is_never_moved_by_depth(tmp_path, monkeypatch, move):
    """SEEN in the trial Short at 0:34: his face stood there twice. The mover slides near and far apart, and at his outline the edge of his face, arm or leg is
    drawn a second time - after every check of the picture. A step of depth round him must change NOTHING of the film, in the full view and in the closer one."""
    from whatifs import render as RN
    import numpy as np
    pic = next(p for p in PICS if "taller" in p)
    for near in (False, True):
        s = {"i": 3, "start": 0.0, "end": 0.8, "move": move, "detail": near, "figure": True}; films = []
        for name, d in (("step", _step(pic)), ("flat", None)):
            monkeypatch.setattr(RN, "depth_map", lambda p, d=d: d if d is not None else np.full((64, 36), 0.5, np.float32)); RN._LAST["move"] = None      # the mover never gives one move twice in a row
            films.append(_pictures(SH._sight_still(pic, str(tmp_path / f"{name}{near}.mp4"), s, "SHCUTD")))
        assert np.abs(films[0] - films[1]).max() == 0, (move, near, float(np.abs(films[0] - films[1]).mean()))
        assert np.abs(films[0][-1] - films[0][0]).mean() > 4, (move, near)      # it still moves: the whole picture, pushed or panned

def test_a_picture_without_a_person_keeps_its_depth_and_a_face_is_found_without_being_told(tmp_path, monkeypatch):
    """The long videos' pictures come to the same mover with no word about who is in them: it looks for a face itself. A picture of a thing keeps its depth."""
    from whatifs import render as RN
    import cv2, numpy as np
    pic = next(p for p in PICS if "taller" in p); thing = str(tmp_path / "thing.png"); im = cv2.imread(pic); h = im.shape[0]; cv2.imwrite(thing, cv2.resize(im[int(h * 0.62):], (im.shape[1], h)))
    assert SH._face(cv2.imread(thing)) is None
    def film(p, d, n, **k): RN._LAST["move"] = None; return _pictures(RN.parallax_segment(p, str(tmp_path / f"{n}.mp4"), 14, "s", energy="high", move="orbit", depth=d, **k))
    flat = np.full((64, 36), 0.5, np.float32); step = _step(pic)
    for size in ({"size": (360, 640)}, {}):
        assert np.abs(film(pic, step, "a", **size) - film(pic, flat, "b", **size)).max() == 0, size
        assert np.abs(film(thing, step, "c", **size) - film(thing, flat, "d", **size)).max() > 20, size

def test_a_clips_closer_view_is_on_his_face_and_at_the_middle_without_one(tmp_path):
    out = SH._closer(CLIPS[0], str(tmp_path / "v.mp4"), 1.6, 1.6, 1.0); h = [x for x in _heads(out)[:8] if x]; assert h and all(0.25 <= y <= 0.5 for _x, y in h), h
    import numpy as np
    assert SH._aim(np.zeros((640, 360, 3), np.uint8), 0.625, True) == (0.5, 0.5) and SH._aim(None, 0.625, True) == (0.5, 0.5)


# ------------------------------------------------------------------ the correction of a picture made again
def _ordered(monkeypatch):
    sent, said = [], []; monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, **k: sent.append(text) or path)
    monkeypatch.setattr(core, "log", lambda msg, level="INFO", *a, **k: said.append(msg) if level == "WARN" else None); return sent, said

@pytest.mark.parametrize("last", [False, True])
def test_the_correction_is_said_first_and_never_cut(monkeypatch, last):
    """Picture 8 of the trial Short: four tries, and the words that said what to draw instead had been cut from three of them."""
    sent, said = _ordered(monkeypatch); show = "Draw dark thundercloud gloom obscuring the boots completely, only the upper half of the man visible in the murk above it"
    shot = {"i": 7, "figure": True, "picture": "the man hanging in near-black cloud, his white shoes fading into the darkness below, staring down at them, eyes wide, mouth tight with fear, seen level with him, close"}
    still = LK.buyer(shot, "sheet.png"); words, put = SH._mend_words(still, LK.words(shot) + SH.PICTURE_NOT_SHOWN.format(picture=shot["picture"]) + SH.PICTURE_NOT_CLEAN + (SH.PICTURE_SIMPLE if last else ""), show)
    still(words, "f7.png", "SHCUTW", seed="x", w=720, h=1280, **put); t = sent[0]
    assert show in t and shot["picture"] in t and t.index(show) < t.index(shot["picture"]) and len(t) <= SK.TEXT_MOST and t.count(shot["picture"]) == 1, t
    assert t.startswith("Realistic 3D render") and "the same face, hair and build" in t and "vertical 9:16 frame" in t, t      # the look's frame, light and the man himself never give way

def test_the_longest_picture_the_writer_may_send_keeps_its_correction(monkeypatch):
    sent, _said = _ordered(monkeypatch); show = ("the man " + "looking down " * 20)[:SH.SHOW_MOST].rstrip(); own = ("a man over the town " * 30)[:LK.picture_most()].rstrip(); shot = {"i": 3, "figure": True, "picture": own}
    still = LK.buyer(shot, "sheet.png"); words, put = SH._mend_words(still, LK.words(shot) + SH.PICTURE_NOT_CLEAN, show); still(words, "f.png", "SHCUTW", **put)
    assert LK.plain(show) in sent[0] and own in sent[0] and len(sent[0]) <= SK.TEXT_MOST, sent[0]

def test_another_maker_reads_the_correction_at_the_end_as_before():
    assert SH._mend_words(lambda *a, **k: None, "a boat.", "the boat upright") == ("a boat. the boat upright.", {}) and SH._mend_words(None, "a boat.", "") == ("a boat.", {})
