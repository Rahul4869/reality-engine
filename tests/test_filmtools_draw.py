"""FILM_AGENT (23 Dec 2026), PART K: what code draws for the film-making agent and never a model (whatifs/filmtools.py): marks that grow on the man and go with him, a fall, a rise, the dark, dyed clothes, black
with a clock, a shaken camera, a close-up, the strain, a colour layer, words, sounds, and the joined draft. Every claim here is measured on the pixels or the samples; whether it LOOKS right is an eye's word."""
import os
import cv2, numpy as np, pytest, soundfile as sf
from whatifs import filmtools as T
from tests.test_filmtools import FPS, H, W, _clip, _frame, cloth, do, frames, job, skin      # noqa: F401 - fixture

FACE = [0.2, 0.15, 0.75, 0.42]; BODY = [0.2, 0.4, 0.85, 0.8]
red = lambda c: float(c[2] - (c[0] + c[1]) / 2)
light = lambda c: float(np.mean(c))
def sand(f): return f[8:40, 8:60].reshape(-1, 3).mean(0)


# ------------------------------------------------------------------ marks
def test_a_flush_grows_on_the_skin_alone_and_goes_with_him(job):
    r = do(job, "mark", file="a.mp4", kind="flush", box=FACE, amount=[0.0, 1.0]); v, fps = frames(job, r["files"][0]); a, _ = frames(job, "a.mp4"); assert r["ok"] and len(v) == 48 and fps == FPS, r
    n = len(v) - 1; k = n * 0.4; d = [red(skin(v[i], i * .4)) - red(skin(a[i], i * .4)) for i in (0, n // 2, n)]; assert abs(d[0]) < 4 and d[2] > d[1] > .5 and d[2] > 14, d
    assert abs(red(cloth(v[n], k)) - red(cloth(a[n], k))) < 5 and abs(red(sand(v[n])) - red(sand(a[n]))) < 5


@pytest.mark.parametrize("kind,box,look", [("white", FACE, lambda a, b: light(b) - light(a) > 8 and red(b) < red(a) - 15), ("rime", BODY, lambda a, b: light(b) - light(a) > 20), ("wet", BODY, lambda a, b: light(a) - light(b) > 5), ("dirt", BODY, lambda a, b: abs(b - a).max() > 10)])
def test_each_mark_does_what_its_name_says(job, kind, box, look):
    r = do(job, "mark", file="a.mp4", kind=kind, box=box, amount=[0.0, 1.0]); v, _ = frames(job, r["files"][0]); a, _ = frames(job, "a.mp4"); at = skin if box is FACE else cloth
    assert r["ok"] and look(at(a[-1], 18.8), at(v[-1], 18.8)), (at(a[-1], 18.8), at(v[-1], 18.8)); assert abs(sand(v[-1]) - sand(a[-1])).max() < 6      # nothing outside its box


def test_welts_are_thin_lines_and_a_mark_can_be_put_on_a_picture(job):
    r = do(job, "mark", file="p.png", kind="welts", box=FACE, amount=[0.0, 1.0]); assert r["ok"] and r["files"][0].endswith(".png"); v, a = frames(job, r["files"][0])[0][0], frames(job, "p.png")[0][0]
    d = np.abs(v.astype(int) - a).max(2)[60:120, 60:110]; assert .02 < (d > 25).mean() < .5, (d > 25).mean()


def test_a_mark_moves_as_the_man_moves(job):
    """The man goes 19 pixels to the right: what was drawn on his jumper is found that much further right at the end."""
    r = do(job, "mark", file="a.mp4", kind="rime", box=BODY, amount=[0.8, 0.8]); v, a = frames(job, r["files"][0])[0], frames(job, "a.mp4")[0]
    m = [cv2.GaussianBlur(np.abs(v[i].astype(np.float32) - a[i]).max(2), (0, 0), 2) for i in (0, 47)]; q = cv2.matchTemplate(m[1], m[0][150:230, 50:120], cv2.TM_CCOEFF_NORMED); _l, best, _p, at = cv2.minMaxLoc(q); assert best > .5 and abs(at[0] - 50 - 18.8) < 4 and abs(at[1] - 150) < 4, (best, at)


# ------------------------------------------------------------------ the clip itself
def test_a_fall_goes_into_the_dark_from_its_moment(job):
    r = do(job, "fall", file="a.mp4", at=1.0, seconds=0.5); v, fps = frames(job, r["files"][0]); a, _ = frames(job, "a.mp4"); assert len(v) == round(1.5 * fps) and np.abs(v[20].astype(int) - a[20]).mean() < 4
    assert v[-1].mean() < 22 < 60 < v[23].mean() and v[-6].mean() > v[-3].mean() > v[-1].mean()


def test_a_rise_is_the_clip_backwards(job):
    r = do(job, "rise", file="a.mp4"); v, a = frames(job, r["files"][0])[0], frames(job, "a.mp4")[0]; assert len(v) == len(a) and np.abs(v[0].astype(int) - a[-1]).mean() < 4 and np.abs(v[-1].astype(int) - a[0]).mean() < 4


def test_the_dark_drains_and_closes_in(job):
    r = do(job, "dark", file="a.mp4", amount=[0.0, 0.6], drain=[0.0, 0.9], tunnel=[0.0, 1.0]); v, a = frames(job, r["files"][0])[0], frames(job, "a.mp4")[0]; sat = lambda f: cv2.cvtColor(f, cv2.COLOR_BGR2HSV)[..., 1].mean()
    assert np.abs(v[0].astype(int) - a[0]).mean() < 4 and v[-1].mean() < .5 * a[-1].mean() and v[-1][:30, :30].mean() < 12 and v[-1][130:190, 60:120].mean() > 10
    r = do(job, "dark", file="a.mp4", drain=[0.0, 1.0]); v = frames(job, r["files"][0])[0]; assert sat(v[-1]) < .2 * sat(a[-1]) and abs(v[-1].mean() - a[-1].mean()) < 12      # drained, no darker


def test_a_wrong_garment_is_dyed_and_nothing_else_is(job):
    r = do(job, "dye", file="a.mp4", point=[0.4, 0.7], to="black"); v, a = frames(job, r["files"][0])[0], frames(job, "a.mp4")[0]
    for i in (0, 47): c = cloth(v[i], i * .4); assert c.max() - c.min() < 12 and c.mean() < 45, c; assert np.abs(skin(v[i], i * .4) - skin(a[i], i * .4)).max() < 6 and np.abs(sand(v[i]) - sand(a[i])).max() < 6


def test_a_picture_that_stands_in_moves_all_the_same(job):
    r = do(job, "shake", file="p.png", seconds=1.5, strength=1.0, zoom=[1.0, 1.25], hit=0.5); v, fps = frames(job, r["files"][0]); assert fps == 30 and len(v) == 45
    d = [np.abs(v[i + 1].astype(int) - v[i]).mean() for i in range(44)]; assert min(d) > .5 and max(d) == max(d[13:17]), (min(d), int(np.argmax(d)))      # it never stands still, and the blow is where it was asked
    r = do(job, "shake", file="a.mp4", strength=0.0); assert not r["ok"] or np.abs(frames(job, r["files"][0])[0][10].astype(int) - frames(job, "a.mp4")[0][10]).mean() < 5


def test_a_close_up_is_a_part_of_the_clip_and_never_a_smear(job):
    r = do(job, "crop", file="a.mp4", box=[0.25, 0.15, 0.7, 0.45]); v = frames(job, r["files"][0])[0]; assert abs(v[0].shape[0] / v[0].shape[1] - 16 / 9) < .02 and red(v[0][v[0].shape[0] // 2 - 20:v[0].shape[0] // 2 + 20, v[0].shape[1] // 2 - 20:v[0].shape[1] // 2 + 20].reshape(-1, 3).mean(0)) > 40
    r = do(job, "crop", file="a.mp4", box=[0.5, 0.5, 0.6, 0.6]); assert not r["ok"] and "small" in r["note"]


def test_the_strain_goes_back_and_forth_over_a_good_moment(job):
    r = do(job, "strain", file="a.mp4", start=0.5, width=0.5, seconds=2.0); v, fps = frames(job, r["files"][0]); assert len(v) == round(2.0 * fps); a = frames(job, "a.mp4")[0]; w = 12
    near = [int(np.argmin([np.abs(f.astype(int) - g).mean() for g in a])) for f in v[::3]]; assert min(near) >= 9 and max(near) <= 12 + w + 2 and any(x > y for x, y in zip(near, near[1:])) and any(x < y for x, y in zip(near, near[1:])), near


# ------------------------------------------------------------------ words and sound
def _joined(job, *lines): return frames(job, do(job, "join", cuts=[{"file": "a.mp4"}], captions=list(lines))["files"][0])[0]


def test_words_stand_only_while_they_are_said_and_inside_the_frame(job):
    v, a = _joined(job, {"text": "The harder you pull, the harder it holds you", "from": 0.4, "to": 1.6}), _joined(job); d = [np.abs(x.astype(int) - y).max(2) for x, y in zip(v, a)]; h, w = d[0].shape
    assert (d[8] > 60).mean() < .002 and (d[20] > 60).mean() > .004 and (d[40] > 60).mean() > .004 and (d[54] > 60).mean() < .002; ys, xs = np.nonzero(d[20] > 90); assert xs.min() > .03 * w and xs.max() < .97 * w and ys.min() > .5 * h and ys.max() < .8 * h
    r = do(job, "join", cuts=[{"file": "a.mp4"}], captions=[{"text": "blood and gore", "from": 0, "to": 1}]); assert not r["ok"], r


def test_what_a_viewer_should_do_stands_in_a_second_colour_at_the_same_height(job):
    """Order 6 of 23 Dec: the words that tell him what to DO are told apart at a glance; all words keep one height, clear of the lowest fifth."""
    v, a = _joined(job, {"text": "Lean back", "from": 0.0, "to": 0.9}, {"text": "Lean back", "from": 1.0, "to": 1.8, "do": True}), _joined(job); on = [np.abs(v[i].astype(int) - a[i]).max(2) > 90 for i in (10, 40)]
    lit = [v[i][m & (v[i][..., 1] > 200)].mean(0) for i, m in zip((10, 40), on)]; assert lit[0][0] > 200 and lit[1][1] > 220 and lit[1][0] < 150 and lit[1][2] < 150, lit      # the letters, without their dark edge
    y = [np.nonzero(m)[0] for m in on]; assert abs(y[0].min() - y[1].min()) <= 2 and max(x.max() for x in y) < .8 * v[0].shape[0]


def test_a_sound_is_one_of_the_list_or_a_tone_of_ours(job, monkeypatch):
    from whatifs import realsounds as RS
    assert set(T.SOUNDS) == set(RS.SHELF) and all(n in T.TOOLS["sound"]["schema"]["properties"]["name"]["description"] for n in RS.SHELF); r = do(job, "sound", name="breath", seconds=2.0); assert r["ok"] and "no ear" in r["note"] and RS.used(job.wd) == ["breath"]
    monkeypatch.setattr(RS, "path", lambda n: None); r = do(job, "sound", name="gasp-1", seconds=1.0); assert not r["ok"] and "cannot be had" in r["note"]      # it did not come: said, never raised
    for n in ["low-hit", "crack", "wind", "rising"]: r = do(job, "sound", name=n, seconds=2.0); x, sr = sf.read(os.path.join(job.wd, r["files"][0])); assert r["ok"] and sr == 48000 and np.abs(x).max() > .1 and np.isfinite(x).all() and len(x) <= 2.05 * sr, n
    r = do(job, "sound", name="a siren", seconds=1.0); assert not r["ok"] and "low-hit" in r["note"]
    r = do(job, "sound", name="body", seconds=10.0, worst=[7.0, 9.0]); assert r["ok"]      # his heart and breath under a whole film (part M's bodytrack)


# ------------------------------------------------------------------ the draft
def test_a_cut_list_becomes_a_film_with_its_sheet(job):
    snd = do(job, "sound", name="low-hit", seconds=1.0)["files"][0]
    r = do(job, "join", cuts=[{"file": "a.mp4", "from": 0.5, "to": 1.5}, {"file": "p.png", "to": 0.8}, {"file": "a.mp4", "from": 0.0, "to": 2.0, "speed": 2.0}], sounds=[{"file": snd, "at": 1.0, "db": 0.0}], captions=[{"text": "It grips", "from": 0.2, "to": 0.9}]); assert r["ok"] and r["files"][0].endswith(".mp4") and r["files"][1].endswith(".jpg"), r
    v, fps = frames(job, r["files"][0]); assert v[0].shape[:2] == (1920, 1080) and fps == 30 and len(v) == 30 + 24 + 30 and "2.8 s" in r["note"]
    x = T.wave(os.path.join(job.wd, r["files"][0])); e = lambda a, b: float(np.sqrt((x[int(a * 48000):int(b * 48000)] ** 2).mean())); assert abs(len(x) / 48000 - 2.8) < .1 and e(1.0, 1.3) > 20 * max(e(.3, .9), 1e-5) and np.abs(x).max() < 1.0
    s = cv2.imread(os.path.join(job.wd, r["files"][1])); assert max(s.shape) <= T.SHEET_SIDE
    a = frames(job, "a.mp4")[0]; g = cv2.resize(v[60 + 5 - 6], (W, H), interpolation=cv2.INTER_AREA); assert np.abs(g[200:300].astype(int) - a[8 + 2][200:300]).mean() < 14      # twice as fast


@pytest.mark.parametrize("cut,why", [({"file": "a.mp4", "from": 1.0, "to": 9.0}, "2.0 s"), ({"file": "a.mp4", "from": 1.0, "to": 0.5}, "before"), ({"file": "p.png"}, "to")])
def test_a_cut_that_is_not_there_is_named(job, cut, why): r = do(job, "join", cuts=[{"file": "a.mp4"}, cut]); assert not r["ok"] and "cut 2" in r["note"] and why in r["note"], r


def test_the_sheet_shows_the_takes_and_says_which_is_which(job):
    _clip(os.path.join(job.wd, "b.mp4"), 30); r = do(job, "sheet", files=["a.mp4", "b.mp4"]); s = cv2.imread(os.path.join(job.wd, r["files"][0])); assert r["ok"] and max(s.shape) <= T.SHEET_SIDE and "A = a.mp4" in r["note"] and "B = b.mp4" in r["note"]
    assert do(job, "sheet", files=["p.png"])["ok"] and not do(job, "sheet", files=["p.png", "a.mp4"])["ok"]


def test_measure_knows_a_dead_take(job):
    _clip(os.path.join(job.wd, "go.mp4"), step=1.0); r = do(job, "measure", file="go.mp4"); assert r["ok"] and "2.0 s" in r["note"] and "dead: no" in r["note"], r
    T.write([_frame()] * 48, FPS, os.path.join(job.wd, "still.mp4")); T.write([np.zeros((H, W, 3), np.uint8)] * 48, FPS, os.path.join(job.wd, "black.mp4"))
    for f in ("still.mp4", "black.mp4"): assert "dead: yes" in do(job, "measure", file=f)["note"], f


def test_a_sharpened_take_has_harder_edges_and_the_same_colours(job):
    r = do(job, "sharpen", files=["a.mp4"]); v, a = frames(job, r["files"][0])[0], frames(job, "a.mp4")[0]; assert v[0].shape[:2] == (640, 360) and len(v) == len(a); plain = cv2.resize(a[9], (360, 640), interpolation=cv2.INTER_LINEAR)
    e = lambda f: cv2.Laplacian(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var(); assert e(v[9]) > 1.3 * e(plain) and np.abs(v[9].reshape(-1, 3).mean(0) - plain.reshape(-1, 3).mean(0)).max() < 3
