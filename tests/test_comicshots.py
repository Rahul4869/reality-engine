"""Job 70: the comic shots (whatifs/comicshots.py). Rows of shots on the voice's clock become a film without sound. Made-up examples only (a man and a kettle).
comicfig is another job's file: these tests put a stand-in module under the name whatifs.comicfig (plain coloured round-head figures)."""
import copy, json, os, subprocess, sys, types

import pytest

from whatifs import comicshots as CS

K = CS.WORDS["kind"]; MV = CS.WORDS["move"]; CAM = CS.WORDS["camera"]; MO = CS.WORDS["motion"]; CROPS = CS.WORDS["crop"]


# ------------------------------------------------------------------ made-up clocks and rows
def clock(lines=30, per=5, step=0.4, who=("", "hero")):
    """A voice of `lines` lines of `per` words, a word every `step` s (0.35 s sounding, then quiet)."""
    words, out = [], []
    for i in range(lines):
        out.append({"first": len(words), "last": len(words) + per - 1, "who": who[i % len(who)]})
        for j in range(per): t = len(words) * step; words.append({"w": f"w{len(words)}", "t0": round(t, 3), "t1": round(t + step - 0.05, 3)})
    return {"words": words, "lines": out}

def row(i, **kw):
    r = {"line": i, "word": i % 3, "kind": K[i % len(K)], "place": "abc"[i % 3], "crop": CROPS[i % 4], "light": "day",
         "who": [{"person": "hero", "pose": "stand", "face": "calm", "at": [0.4, 0.9], "scale": 1.0}], "move": MV[i % len(MV)], "camera": CAM[i % len(CAM)],
         "thing": {"what": "kettle", "at": [0.65, 0.75], "motion": MO[i % len(MO)]} if i % 2 else None, "words": "a kettle" if i == 0 else "", "sound": "thud_soft" if i % 5 == 1 else "",
         "wants": "the man wants his kettle to boil", "draw": "", "beats": [{"at": 0.5, "who": 0, "face": "happy"}]}      # Job 80: a shot with a person moves inside
    r.update(kw); return r

def good(n=30): return [row(i) for i in range(n)]

def faults(rows, c=None): return CS.check(rows, c or clock())


# ------------------------------------------------------------------ part 1: the check
def test_words_are_the_interface():
    assert CS.WORDS == {"kind": ("pair", "face", "hand", "crowd", "walk", "map", "count", "split", "word", "sign", "thought", "picture"), "crop": ("whole", "left", "middle", "right"),
                        "light": ("day", "night", "dusk"), "move": ("walk", "run", "turn", "point", "grab", "lift", "throw", "fall", "jump", "hug", "shiver", "laugh", "hide", "freeze", "sneak", "panic", "celebrate"),
                        "camera": ("snap", "whip", "follow", "pull", "jolt", "drift"),
                        "motion": ("still", "comes", "goes", "flies", "drops", "leans", "nods", "hops", "shakes", "becomes", "blows", "bursts", "drains", "covers")}

def test_a_good_set_has_no_fault():
    assert faults(good()) == []

def _one(rows, c, word):
    got = faults(rows, c)
    assert got, f"no fault found, wanted: {word}"
    assert any(word in f for f in got), got
    assert all(f.startswith("row ") and " s: " in f for f in got), got
    return got

def test_a_word_not_in_words():
    for field, bad in (("kind", "chase"), ("crop", "top"), ("light", "noon"), ("move", "dance"), ("camera", "zoom")):
        rs = good(); rs[4][field] = bad; got = _one(rs, clock(), "not a word"); assert any(f.startswith("row 4 at ") for f in got)
    rs = good(); rs[3]["thing"]["motion"] = "spins"; _one(rs, clock(), "not a word")

def test_a_missing_field():
    rs = good(); del rs[6]["camera"]; got = _one(rs, clock(), "missing"); assert "row 6 at " in got[0]
    rs = good(); del rs[7]["who"][0]["at"]; _one(rs, clock(), "missing")
    rs = good(); del rs[5]["word"]; assert faults(rs) == []      # "word" may be absent: 0

def test_line_or_word_outside_the_clock():
    rs = good(); rs[29]["line"] = 30; _one(rs, clock(), "outside the clock")
    rs = good(); rs[8]["word"] = 5; _one(rs, clock(), "outside the clock")

def test_rows_out_of_order():
    rs = good(); rs[10], rs[11] = rs[11], rs[10]; got = _one(rs, clock(), "out of order"); assert any("row 11 at " in f for f in got)

def test_a_shot_over_four_and_a_half_seconds():
    rs = good(); del rs[12]; del rs[12]; got = _one(rs, clock(), "over 4.5"); assert any("row 11 at " in f for f in got)

def test_under_seventeen_changes_in_a_minute():
    c = clock(lines=40, per=5, step=0.4)                        # 80 s; a shot every 2 lines = 4 s: 15 changes a minute
    rs = [row(2 * i, word=0, words="") for i in range(20)]
    for i, r in enumerate(rs): r["kind"] = K[i % len(K)]; r["crop"] = CROPS[i % 4]; r["place"] = "abc"[i % 3]
    _one(rs, c, "changes in the minute")

def test_two_neighbours_with_the_same_kind_and_crop():
    rs = good(); rs[9]["kind"], rs[9]["crop"] = rs[8]["kind"], rs[8]["crop"]; got = _one(rs, clock(), "same kind and crop"); assert any("row 9 at " in f for f in got)
    rs = good(); rs[9]["kind"] = rs[8]["kind"]; assert faults(rs) == []      # the same kind in another crop is fine

def test_one_kind_over_35_per_cent():
    rs = good()
    for i in range(0, 30, 2): rs[i]["kind"] = "pair"
    _one(rs, clock(), "35 per cent")

def test_a_place_back_with_the_same_light_and_crop():
    rs = good(); rs[3]["crop"] = rs[0]["crop"]; rs[3]["kind"] = "map"; got = _one(rs, clock(), "comes back"); assert any("row 3 at " in f for f in got)
    rs[3]["light"] = "night"; assert faults(rs) == []

def test_words_on_the_picture_too_long():
    rs = good()
    for i in (3, 9, 15): rs[i]["words"] = "the kettle"
    _one(rs, clock(), "8 per cent")

def test_a_person_outside_the_frame():
    rs = good(); rs[13]["who"][0]["at"] = [1.2, 0.9]; got = _one(rs, clock(), "outside the frame"); assert "row 13 at " in got[0]

def test_a_sound_the_library_has_not():
    rs = good(); rs[14]["sound"] = "kettle_song_9"; got = _one(rs, clock(), "no recording"); assert "row 14 at " in got[0]

def test_the_second_is_the_rows_start():
    rs = good(); rs[13]["who"][0]["at"] = [-0.1, 0.9]; c = clock()
    t = c["words"][c["lines"][13]["first"] + 13 % 3]["t0"]
    assert faults(rs, c)[0].startswith(f"row 13 at {t:.2f} s: ")


# ------------------------------------------------------------------ a stand-in for whatifs.comicfig (Job 69's file is not here): plain coloured round-head figures
import numpy as np

COLOUR = {"hero": (210, 70, 60), "dog": (120, 90, 50)}

def standin():
    m = types.ModuleType("whatifs.comicfig"); m.MISSING = []; m.CALLS = []
    def draw(person, pose, face, mouth, scale, flip=False, lib=None):
        import cv2
        m.CALLS.append((person, pose, face, mouth)); h = max(16, int(round(648 * scale))); w = max(8, h // 2); a = np.zeros((h, w, 4), np.uint8); c = COLOUR.get(person, (60, 120, 200))
        cv2.rectangle(a, (w // 4, int(0.3 * h)), (3 * w // 4, int(0.97 * h)), (*c, 255), -1)
        cv2.circle(a, (w // 2, int(0.16 * h)), int(0.13 * h), (250, 235, 215, 255), -1)
        arm = (hash(pose) % 7 - 3) * h // 20; cv2.line(a, (w // 4, int(0.4 * h)), (0, int(0.4 * h) + arm), (*c, 255), max(2, h // 40))
        if face == "blink": cv2.line(a, (w // 2 - h // 20, int(0.13 * h)), (w // 2 + h // 20, int(0.13 * h)), (0, 0, 0, 255), 2)
        else: cv2.circle(a, (w // 2 - h // 30, int(0.13 * h)), max(1, h // 80), (0, 0, 0, 255), -1); cv2.circle(a, (w // 2 + h // 30, int(0.13 * h)), max(1, h // 80), (0, 0, 0, 255), -1)
        mh = {"shut": 1, "half": h // 60, "open": h // 30}[mouth]; cv2.ellipse(a, (w // 2, int(0.21 * h)), (h // 25, mh), 0, 0, 360, (90, 20, 20, 255), -1)
        if flip: a = np.ascontiguousarray(a[:, ::-1])
        return a, (w // 2, h - 1)
    def people(lib): return {"poses": {"hero": ["stand", "walk1", "walk2"], "dog": ["stand"]}, "faces": ["calm", "happy", "blink"]}
    def move(kind, t, dur):
        u = max(0.0, min(1.0, t / max(1e-6, dur)))
        return {"dx": 0.4 * u if kind in ("walk", "run") else 0.0, "dy": -0.3 * math.sin(math.pi * u) if kind == "jump" else 0.0, "angle": 80.0 * u if kind == "fall" else 0.0,
                "lean": 8.0 * math.sin(6 * t) if kind == "laugh" else 0.0, "squash": 1.0 - 0.1 * math.sin(math.pi * u) if kind == "lift" else 1.0}
    def alive(t, seed): return {"breath": 1.0 + 0.012 * math.sin(2 * math.pi * t / 3.1 + seed), "blink": (t + seed) % 3.7 < 0.12}
    def crowd(n, seed, lib): return [draw("p%d" % (k % 3), "stand", "calm", "shut", 0.6) for k in range(n)]
    m.draw, m.people, m.move, m.alive, m.crowd = draw, people, move, alive, crowd
    return m

import math

@pytest.fixture
def fig(monkeypatch):
    m = standin(); monkeypatch.setitem(sys.modules, "whatifs.comicfig", m); return m

def places(tmp, names="abc"):
    import cv2
    out, cols = {}, [(40, 40, 200), (200, 80, 30), (40, 160, 40), (180, 180, 40)]
    for k, n in enumerate(names):
        im = np.zeros((720, 1280, 3), np.uint8); im[:] = cols[k % 4]; cv2.rectangle(im, (100, 400), (500, 700), (255, 255, 255), -1); cv2.circle(im, (900, 200), 120, (0, 0, 0), -1)
        p = os.path.join(str(tmp), f"{n}.png"); cv2.imwrite(p, im); out[n] = p
    return out

def diff(a, b): return float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())


# ------------------------------------------------------------------ part 2: the frame and the cut
def test_the_cut_falls_on_the_words_frame(fig, tmp_path):
    c = clock(); rs = good(12)
    for r in rs: r["camera"] = "drift"; r["move"] = "freeze"; r["thing"] = None; r["kind"] = "pair" if r["kind"] != "pair" else "pair"
    pl = places(tmp_path)
    for k in (1, 4, 7):
        f = round(CS._start(rs[k], c) * 30)
        before, at, after = (CS.picture(rs, pl, c, str(tmp_path), n) for n in (f - 1, f, f + 1))
        assert before.shape == (1080, 1920, 3)
        assert diff(before, at) > 25, k                 # the new place is there on the word's very frame
        assert diff(at, after) < 6, k                   # and not a frame later

def test_the_first_shot_runs_from_the_first_frame(fig, tmp_path):
    c = clock(); rs = good(4); rs[0]["word"] = 2; pl = places(tmp_path)
    assert CS.spans(rs, c, 30)[0][0] == 0
    assert diff(CS.picture(rs, pl, c, str(tmp_path), 0), CS.picture(rs, pl, c, str(tmp_path), 5)) < 25

def test_spans_end_on_the_clocks_end():
    c = clock(); sp = CS.spans(good(), c, 30)
    assert sp[-1][1] == round(CS.end(c) * 30) and all(a < b for a, b in sp) and all(sp[k][1] == sp[k + 1][0] for k in range(len(sp) - 1))
    assert [a for a, _ in sp[1:]] == [round(CS._start(r, c) * 30) for r in good()[1:]]

def test_the_mouth_of_the_running_line(fig):
    c = clock(who=("hero",))                               # every line is the hero's
    w = c["words"][7]; mid, gap = (w["t0"] + w["t1"]) / 2, w["t1"] + 0.02
    assert CS.mouth("hero", c, mid) in ("half", "open") and CS.mouth("hero", c, gap) == "shut" and CS.mouth("dog", c, mid) == "shut"
    seen = {CS.mouth("hero", c, w["t0"] + k / 15) for k in range(5)}; assert seen == {"half", "open"}
    n = clock(who=("",)); assert CS.mouth("hero", n, mid) == "shut"      # the narrator's line moves nobody's mouth

def test_the_drawn_mouths_follow_the_voice(fig, tmp_path):
    c = clock(who=("hero",)); rs = good(6)
    for r in rs: r["who"] = [{"person": "hero", "pose": "stand", "face": "calm", "at": [0.3, 0.9], "scale": 1.0}, {"person": "dog", "pose": "stand", "face": "calm", "at": [0.7, 0.9], "scale": 0.6}]; r["kind"] = "pair" if r["kind"] in ("crowd", "face") else r["kind"]
    w = c["words"][3]; w["t1"] = round(w["t0"] + 0.2, 3); fig.CALLS.clear(); CS.picture(rs, places(tmp_path), c, str(tmp_path), int(((w["t0"] + w["t1"]) / 2) * 30))
    got = {p: mo for p, _, _, mo in fig.CALLS}; assert got["hero"] in ("half", "open") and got["dog"] == "shut"
    fig.CALLS.clear(); CS.picture(rs, places(tmp_path), c, str(tmp_path), int((w["t1"] + 0.05) * 30) + 1)      # a frame in the quiet between two words
    assert {p: mo for p, _, _, mo in fig.CALLS}["hero"] == "shut"

def test_a_place_without_a_picture_is_flat_and_noted(fig, tmp_path):
    c = clock(); rs = good(3); notes = []
    im = CS.picture(rs, {}, c, str(tmp_path), 3, notes=notes)
    assert any("no picture" in x and "place a" in x for x in notes)
    assert im[40:100, 40:240].reshape(-1, 3).std(0).max() < 4      # a corner of plain colour, inside the panel ink line

def test_night_and_dusk_tint_the_place(fig, tmp_path):
    c = clock(); pl = places(tmp_path); ims = {}
    for light in WORDS_LIGHT:
        rs = good(3)
        for r in rs: r["light"] = light; r["who"] = []; r["thing"] = None; r["kind"] = "pair"; r["camera"] = "drift"
        ims[light] = CS.picture(rs, pl, c, str(tmp_path), 2)
    assert ims["night"].mean() < ims["dusk"].mean() < ims["day"].mean() + 1e-9 and diff(ims["night"], ims["day"]) > 20

WORDS_LIGHT = ("day", "night", "dusk")

def test_comicfig_is_imported_inside_the_functions():
    src = open(CS.__file__, encoding="utf-8").read(); top = src.split("\ndef ", 1)[0]
    assert "comicfig" not in top.replace("whatifs.comicfig (Job 69)", "")


# ------------------------------------------------------------------ part 3: the eleven kinds
def _kind_rows(kind, who=True, thing=True):
    rs = good(3)
    for r in rs:
        r.update(kind=kind, place="a", crop="whole", light="day", camera="drift", move="point", words="", sound="")      # Job 80: a freeze now stands still, so the plain move here is a point
        r["who"] = [{"person": "hero", "pose": "stand", "face": "calm", "at": [0.35, 0.92], "scale": 1.0}, {"person": "dog", "pose": "stand", "face": "happy", "at": [0.7, 0.92], "scale": 0.5}] if who else []
        r["thing"] = {"what": "kettle", "at": [0.6, 0.6], "motion": "still"} if thing else None
    return rs

@pytest.mark.parametrize("who,thing", [(True, True), (False, False), (True, False), (False, True)])
def test_each_kind_gives_its_own_frame(fig, tmp_path, who, thing):
    c = clock(); pl = places(tmp_path); n = round(CS._start(good(3)[1], c) * 30) + 20
    ims = {k: CS.picture(_kind_rows(k, who, thing), pl, c, str(tmp_path), n) for k in K}
    for a in K:
        assert ims[a].shape == (1080, 1920, 3)
        for b in K:
            if a < b: assert diff(ims[a], ims[b]) > 2.0, (a, b, diff(ims[a], ims[b]))

def test_count_runs_its_number(fig, tmp_path):
    c = clock(); rs = _kind_rows("count", False, False)
    for r in rs: r["words"] = "300 kettles"
    a, b = (CS.picture(rs, places(tmp_path), c, str(tmp_path), round(CS._start(rs[1], c) * 30) + d) for d in (1, 30))
    assert diff(a, b) > 1.0
    assert CS.number("300 kettles") == (300.0, "kettles") and CS.number("12 days")[0] == 12 and CS.number("")[0] > 0 and CS.calendar("12 days") and not CS.calendar("300 kettles")

def test_map_moves_its_mark(fig, tmp_path):
    c = clock(); rs = _kind_rows("map", False, False); f = round(CS._start(rs[1], c) * 30)
    a, b = (CS.picture(rs, places(tmp_path), c, str(tmp_path), f + d) for d in (2, 40))
    assert diff(a, b) > 0.3


# ------------------------------------------------------------------ part 4: movement
def _frames(rs, c, pl, lib, a, b, step=1):
    st = CS.Stage(rs, pl, c, lib, 30); return [st.frame(n) for n in range(a, b, step)]

def _still_rows(kind, light="day"):
    rs = _kind_rows(kind, False, False)
    for r in rs: r["light"] = light
    return rs

@pytest.mark.parametrize("kind", K)
def test_nothing_stands_still_for_over_one_and_a_half_seconds(fig, tmp_path, kind):
    c = clock(); rs = _still_rows(kind)                    # the worst case: nobody, no thing, a slow drift over the place (a freeze named by the paper stands still: Job 80)
    pl = places(tmp_path); pl.update({f"pic:{i}": pl["a"] for i in range(len(rs))})      # Job 80: the panel's line no longer trembles, so a FLAT place with nobody in it would stand: the film's check finds that
    fr = _frames(rs, c, pl, str(tmp_path), 0, 150)
    assert CS.stands(fr, 30) <= 1.5, kind

def test_a_made_film_never_stands_still(fig, tmp_path):
    c = clock(lines=6); rs = good(6)
    for r in rs: r["camera"] = "drift"; r["thing"] = {"what": "kettle", "at": [0.6, 0.7], "motion": "still"}; r["move"] = "point"      # Job 80: no freeze (a freeze stands still)
    out = CS.film(rs, places(tmp_path), c, str(tmp_path / "f.mp4"), str(tmp_path), procs=1) if hasattr(CS, "film") else None
    fr = CS.read(out) if out else _frames(rs, c, places(tmp_path), str(tmp_path), 0, round(CS.end(c) * 30))
    assert CS.stands(fr, 30) <= 1.5

def test_stands_finds_a_still_stretch():
    a = np.zeros((1080, 1920, 3), np.uint8); b = a.copy(); b[:300, :600] = 200
    assert CS.stands([a] * 60 + [b] * 10, 30) == pytest.approx(2.0, abs=0.05) and CS.stands([a, b] * 30, 30) <= 0.05

def _mid(rs, c, pl, lib, *dt):
    f = round(CS._start(rs[1], c) * 30); st = CS.Stage(rs, pl, c, lib, 30); return [st.frame(f + d) for d in dt]

@pytest.mark.parametrize("mv", MV)
def test_each_figure_move_moves(fig, tmp_path, mv):
    c = clock(); pl = places(tmp_path); rs = _kind_rows("pair", True, False)
    for r in rs: r["move"] = mv; r["camera"] = "drift" if mv != "walk" else "snap"
    a, b = _mid(rs, c, pl, str(tmp_path), 2, 26)
    base = _mid([dict(r, move="freeze") for r in rs], c, pl, str(tmp_path), 26)[0]
    if mv == "freeze":      # Job 80: a freeze stands still from its beat, pixel for pixel
        a, b = _mid([dict(r, beats=[]) for r in rs], c, pl, str(tmp_path), 2, 26); assert diff(a, b) == 0.0; return
    assert diff(a, b) > 0.15, mv
    assert diff(b, base) > 0.05, mv

def test_moves_take_their_poses(fig):
    for mv in MV: assert isinstance(CS.pose_of(mv, 0.3, 2.0, "stand"), str)
    assert CS.pose_of("walk", 0.0, 2.0, "stand") != CS.pose_of("walk", 0.3, 2.0, "stand")
    assert CS.pose_of("jump", 0.05, 2.0, "stand") == "crouch" and CS.pose_of("jump", 0.8, 2.0, "stand") == "jump"
    fig.pose_at = lambda kind, t, dur: "hug"; assert CS.pose_of("walk", 0.3, 2.0, "stand") == "hug"      # comicfig's own pose_at wins where it has one

@pytest.mark.parametrize("mo", MO)
def test_each_thing_motion_moves(fig, tmp_path, mo):
    c = clock(); pl = places(tmp_path); rs = _kind_rows("pair", False, True)
    for r in rs: r["thing"]["motion"] = mo
    a, b = _mid(rs, c, pl, str(tmp_path), 3, 11)
    s = _mid([dict(r, thing=dict(r["thing"], motion="still")) for r in rs], c, pl, str(tmp_path), 11)[0]
    assert diff(a, b) > 0.05, mo
    if mo != "still": assert diff(b, s) > 0.05, mo

def test_a_thing_arrives_with_a_jump_and_settles():
    st = [CS.thing_motion("comes", t / 30, 2.0) for t in range(60)]
    assert abs(st[0]["dx"]) > 0.5 and abs(st[-1]["dx"]) < 0.01 and min(s["dy"] for s in st) < -0.03
    assert any(s["dx"] > 0.005 for s in st)                # it goes a little past its place and comes back
    d = [CS.thing_motion("drops", t / 30, 2.0) for t in range(60)]; assert d[0]["dy"] < -0.5 and abs(d[-1]["dy"]) < 0.01

@pytest.mark.parametrize("cam", CAM)
def test_each_camera_word_moves_the_camera(fig, tmp_path, cam):
    st = CS.Stage(good(3), {}, clock(), str(tmp_path), 30); r = dict(good(3)[1], camera=cam)
    ms = [st.camera(r, t / 30, 2.4) for t in range(0, 40)]
    assert max(float(np.abs(m - ms[0]).max()) for m in ms) > 1.0, cam
    if cam != "drift":
        d = [st.camera(dict(r, camera="drift"), t / 30, 2.4) for t in range(0, 40)]
        assert max(float(np.abs(m - n).max()) for m, n in zip(ms, d)) > 5.0, cam
    if cam in ("snap", "whip", "pull", "jolt"):            # quick: most of it happens in the first half second
        far = lambda m: float(np.abs(m - ms[-1]).max()); assert far(ms[15]) < 0.5 * far(ms[0]) + 3, cam


# ------------------------------------------------------------------ part 5: the film, fast
def frames_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return int(out.stdout.strip())

def _scened(n=9):
    rs = good(n)
    for i, r in enumerate(rs): r["place"] = "abc"[(i // 3) % 3]; r["crop"] = CROPS[i % 4]      # three scenes of three rows
    return rs

def test_scenes_are_rows_in_a_row_with_one_place():
    assert CS.scenes(_scened()) == [[0, 1, 2], [3, 4, 5], [6, 7, 8]]
    rs = good(5); assert CS.scenes(rs) == [[0], [1], [2], [3], [4]]

def test_the_film_is_as_long_as_the_clock_to_the_frame(fig, tmp_path):
    c = clock(lines=9); rs = _scened(); out = CS.film(rs, places(tmp_path), c, str(tmp_path / "film.mp4"), str(tmp_path))
    assert os.path.isfile(out) and frames_of(out) == round(CS.end(c) * 30)
    assert sorted(CS.LAST["drawn"]) == [0, 1, 2] and CS.LAST["kept"] == []
    assert len([n for n in os.listdir(out + ".scenes") if n.endswith(".mp4")]) == 3

def test_a_killed_run_goes_on_where_it_stopped(fig, tmp_path, monkeypatch):
    c = clock(lines=9); rs = _scened(); pl = places(tmp_path); out = str(tmp_path / "film.mp4"); done = []
    def killed(i):
        done.append(i)
        if len(done) == 1: raise KeyboardInterrupt("killed after one scene")
    monkeypatch.setattr(CS, "_after_scene", killed)
    with pytest.raises(KeyboardInterrupt): CS.film(rs, pl, c, out, str(tmp_path), procs=1)
    assert not os.path.exists(out)
    monkeypatch.setattr(CS, "_after_scene", lambda i: None)
    CS.film(rs, pl, c, out, str(tmp_path))
    assert CS.LAST["kept"] == [0] and sorted(CS.LAST["drawn"]) == [1, 2] and frames_of(out) == round(CS.end(c) * 30)
    rs[4]["move"] = "jump"; CS.film(rs, pl, c, out, str(tmp_path))      # a changed row: only its scene is drawn again
    assert CS.LAST["drawn"] == [1] and sorted(CS.LAST["kept"]) == [0, 2] and frames_of(out) == round(CS.end(c) * 30)

def test_the_figures_are_drawn_fifteen_times_a_second(fig, tmp_path):
    seen = []; was = fig.alive; fig.alive = lambda t, seed: (seen.append(round(t, 4)), was(t, seed))[1]
    st = CS.Stage(good(3), {}, clock(), str(tmp_path), 30)
    for n in range(30): st.frame(n)
    assert len(set(seen)) == 15

def test_four_scenes_at_a_time(fig, tmp_path, monkeypatch):
    got = {}
    class Pool:
        def __init__(self, max_workers=None, mp_context=None): got["n"] = max_workers
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def map(self, f, xs): return [f(x) for x in xs]
    monkeypatch.setattr(CS, "_Pool", Pool)
    c = clock(lines=15); rs = good(15)
    for i, r in enumerate(rs): r["place"] = "abcde"[(i // 3) % 5]
    CS.film(rs, places(tmp_path, "abcde"), c, str(tmp_path / "f.mp4"), str(tmp_path))
    assert got["n"] == 4 and CS.PROCS == 4


# ------------------------------------------------------------------ part 6: the proof and the time
def test_the_demo_rows_hold_everything_and_pass_the_check():
    rs, c = CS.demo_set(); assert CS.check(rs, c) == []
    assert {r["kind"] for r in rs} == set(K) and {r["move"] for r in rs} == set(MV) and {r["camera"] for r in rs} == set(CAM)
    assert {(r["thing"] or {}).get("motion") for r in rs} >= set(MO) and 39 <= CS.end(c) <= 41

def test_a_demo_library_follows_the_interface(tmp_path):
    lib = CS.demo_library(str(tmp_path / "lib")); d = json.load(open(os.path.join(lib, "library.json")))
    poses = {p["pose"] for p in d["pieces"] if p["person"] == "hero"}; assert poses == set(CS.POSE_NAMES)
    assert {(f["face"], f["mouth"]) for f in d["faces"]} == {(f, m) for f in CS.FACE_NAMES for m in ("shut", "half", "open")}
    import cv2
    p = d["pieces"][0]; im = cv2.imread(os.path.join(lib, p["file"]), cv2.IMREAD_UNCHANGED); assert im.shape[2] == 4 and len(p["head"]) == 3 and p["facing"] in ("left", "right", "front")

def test_the_stand_in_figures_keep_the_interface(tmp_path):
    lib = CS.demo_library(str(tmp_path / "lib")); f = CS.standin_fig()
    a, (ax, ay) = f.draw("hero", "run", "happy", "open", 1.0, lib=lib); assert a.shape[2] == 4 and abs(a.shape[0] - 648) <= 2 and 0 <= ax < a.shape[1] and ay >= a.shape[0] - 3
    f.draw("hero", "dance", "calm", "shut", 0.5, lib=lib); assert any("dance" in m for m in f.MISSING)
    assert set(f.people(lib)["poses"]["hero"]) == set(CS.POSE_NAMES) and len(f.crowd(5, 1, lib)) == 5
    assert set(f.move("jump", 0.3, 1.0)) == {"dx", "dy", "angle", "lean", "squash"} and set(f.alive(1.0, 3)) == {"breath", "blink"}

def test_python_m_demo_makes_the_film(tmp_path):
    out = str(tmp_path / "demo.mp4"); stills = str(tmp_path / "stills")
    r = subprocess.run([sys.executable, "-m", "whatifs.comicshots", "demo40", out, stills], capture_output=True, text=True, timeout=900, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # Job 80: "demo" is the 20 s scene now
    assert r.returncode == 0, r.stderr[-2000:]
    rs, c = CS.demo_set(); assert frames_of(out) == round(CS.end(c) * 30) and "check: no fault" in r.stdout
    assert len([n for n in os.listdir(stills) if n.endswith(".png")]) == 8
    assert CS.stands(CS.read(out), 30) <= 1.5

def test_python_m_time_prints_seconds_a_frame(tmp_path):
    r = subprocess.run([sys.executable, "-m", "whatifs.comicshots", "time", "--seconds", "3"], capture_output=True, text=True, timeout=600, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert r.returncode == 0, r.stderr[-2000:]
    assert "seconds a frame on one processor:" in r.stdout and "1920x1080" in r.stdout

def test_the_eight_stills_are_kept_small():
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "DUET", "job70_stills"); ps = sorted(n for n in os.listdir(d) if n.endswith(".png"))
    assert len(ps) == 8 and all(os.path.getsize(os.path.join(d, n)) < 400_000 for n in ps)


# ------------------------------------------------------------------ Job 72 part 1: the figure and the shots meet (the real whatifs.comicfig, its own words)
from whatifs import comicfig as CFIG

def _real(tmp):
    CFIG.forget(); return CS.demo_library(str(tmp / "lib"))

def _low(dst):
    ys = np.nonzero(dst.any(axis=2))[0]; return int(ys.max()) if len(ys) else -1

@pytest.mark.parametrize("mv", MV)
def test_every_move_through_the_real_figure_keeps_its_feet(tmp_path, mv):
    lib = _real(tmp_path); c = clock(); r = dict(good(3)[1], move=mv, kind="pair"); p = {"person": "hero", "pose": "stand", "face": "calm", "at": [0.5, 0.9], "scale": 0.6}
    st = CS.Stage([r], {}, c, lib, 30); C = CS._aff(); dur = 2.0; hp = 0.6 * CS.PIECE_PX; ground = 0.9 * CS.H; lows = []
    for i in range(31):
        tau = dur * i / 30; dst = np.zeros((CS.H, CS.W, 3), np.uint8); st.person(dst, C, r, 1, 0, p, tau, tau, dur); lows.append(_low(dst))
    assert min(lows) > 0, mv                                                                       # the figure is drawn all the shot long
    if mv in ("walk", "laugh", "point", "freeze"): assert all(abs(y - ground) <= 0.03 * hp + 4 for y in lows), (mv, lows)      # stand (freeze), walk, laugh, point: on the ground line
    if mv == "jump": assert min(lows) < ground - 0.3 * hp and abs(lows[0] - ground) <= 4 and abs(lows[-1] - ground) <= 0.03 * hp + 4, lows      # up off it, and back

def test_the_body_follows_comicfig_squash_lean_and_dy():
    m = {"dx": 0.1, "dy": -0.2, "angle": 8.0, "lean": 10.0, "squash": 0.8}
    ang, sx, sy, shear, dx, dy = CS.body(m, 1.0, 1.0)
    assert sy == pytest.approx(0.8) and sx == pytest.approx(1 / 0.8) and shear == pytest.approx(math.tan(math.radians(10))) and ang == 8.0 and dx == 0.1 and dy == -0.2      # 1 / squash, not its root
    l = CS.body(m, -1.0, 1.0); assert l[0] == -8.0 and l[3] == pytest.approx(-shear) and l[4] == -0.1 and l[5] == -0.2      # facing left (or flipped): lean, angle and dx mirror; dy < 0 is up either way

def test_lean_goes_toward_where_the_figure_faces_and_mirrors_with_flip(tmp_path):
    lib = _real(tmp_path); c = clock(); r = dict(good(3)[1], move="grab", kind="pair"); st = CS.Stage([r], {}, c, lib, 30); C = CS._aff()
    def top_x(flip):
        tau = 0.7; dst = np.zeros((CS.H, CS.W, 3), np.uint8); st.person(dst, C, r, 1, 0, {"person": "hero", "pose": "stand", "face": "calm", "at": [0.5, 0.95], "scale": 0.8, "flip": flip}, tau, tau, 2.0)
        ys, xs = np.nonzero(dst.any(axis=2)); top = xs[ys < ys.min() + 40]; return float(top.mean())
    assert top_x(False) > 0.5 * CS.W + 5 and top_x(True) < 0.5 * CS.W - 5      # the head leans right, flipped left

def test_turn_mirrors_at_half(fig, tmp_path):
    c = clock(); r = dict(good(3)[1], move="turn"); st = CS.Stage([r], {}, c, str(tmp_path), 30); p = r["who"][0]
    flips = []
    for tau in (0.98, 1.02):
        fig.CALLS.clear(); got = st.figure(r, 1, 0, p, tau, tau, 2.0); flips.append(got[4])
    assert flips == [False, True]


# ------------------------------------------------------------------ Job 72 part 3: three more moves (sneak, panic, celebrate) with their poses
@pytest.mark.parametrize("mv", ("sneak", "panic", "celebrate"))
def test_the_three_new_moves_take_their_own_pose_and_face(tmp_path, mv):
    lib = _real(tmp_path); assert mv in CS.WORDS["move"] and mv in CS.POSE_NAMES and CS.FACE_OF[mv] in CS.FACE_NAMES
    assert CS.pose_of(mv, 1.0, 2.0, "stand") == mv                                                      # the real comicfig's pose_at: its own pose in the middle
    r = dict(good(3)[1], move=mv, kind="pair"); st = CS.Stage([r], {}, clock(), lib, 30); p = r["who"][0]
    spr, feet, br, pose, flip = st.figure(r, 1, 0, p, 1.0, 1.0, 2.0); assert pose == mv and spr.shape[2] == 4
    d = json.load(open(os.path.join(lib, "library.json"))); assert {q["pose"] for q in d["pieces"] if q["person"] == "hero"} >= {mv}      # the demo art has it


# ------------------------------------------------------------------ Job 72 part 4: places in layers, with light
def _layered(tmp, lights=True):
    """A far sky with upright bars, a mid with bars at its middle rows (open above and below), a near with bars at its bottom rows (open above): 1920 x 1080."""
    import cv2
    far = np.zeros((1080, 1920, 3), np.uint8); far[:] = (90, 60, 40)
    for x in range(0, 1920, 120): far[:, x:x + 40] = (200, 180, 160)
    mid = np.zeros((1080, 1920, 4), np.uint8)
    for x in range(30, 1920, 150): mid[420:700, x:x + 60] = (40, 140, 60, 255)
    near = np.zeros((1080, 1920, 4), np.uint8)
    for x in range(0, 1920, 200): near[900:1080, x:x + 110] = (20, 50, 30, 255)
    out = {}
    for n, im in (("far", far), ("mid", mid), ("near", near)): p = str(tmp / f"lay_{n}.png"); cv2.imwrite(p, im); out[n] = p
    if lights: out["lights"] = {"night": {"from": [0.95, 0.2], "glow": "#ffcc88", "dark": "#102040", "strength": 0.8}, "day": {"from": [0.05, 0.1], "glow": "#ffffff", "dark": "#404040", "strength": 0.6}}
    return out

def _marked(tmp):
    """Three layers, each with one mark of its own colour: far a white bar, mid a blue one at its middle rows, near a red one at its bottom rows."""
    import cv2
    far = np.zeros((1080, 1920, 3), np.uint8); far[:] = (90, 60, 40); far[:, 900:940] = 255
    mid = np.zeros((1080, 1920, 4), np.uint8); mid[420:700, 1000:1060] = (255, 0, 0, 255)
    near = np.zeros((1080, 1920, 4), np.uint8); near[900:1080, 1100:1180] = (0, 0, 255, 255)
    out = {}
    for n, im in (("far", far), ("mid", mid), ("near", near)): p = str(tmp / f"mark_{n}.png"); cv2.imwrite(p, im); out[n] = p
    return out

def _mark_x(im, y0, y1, ch):
    band = im[y0:y1, 60:1860].astype(np.int16); other = [c for c in range(3) if c != ch]
    score = (band[:, :, ch] - band[:, :, other].max(axis=2)).mean(axis=0) if ch is not None else band.min(axis=2).mean(axis=0)
    return 60 + float(np.argmax(score))

def test_layers_move_apart_with_the_camera(fig, tmp_path):
    c = clock(); pl = {k: _marked(tmp_path) for k in "abc"}; rs = good(3)
    for r in rs: r.update(kind="pair", who=[], thing=None, words="", camera="drift", light="day", crop="whole")
    f0 = round(CS._start(rs[1], c) * 30); n = CS.spans(rs, c, 30)[1][1] - f0 - 1; st = CS.Stage(rs, pl, c, str(tmp_path), 30)
    a, b = st.frame(f0), st.frame(f0 + n)
    far, mid, near = (abs(_mark_x(b, y0, y1, ch) - _mark_x(a, y0, y1, ch)) for y0, y1, ch in ((100, 380, None), (470, 650, 0), (960, 1040, 2)))
    assert 5 < far < mid < near, (far, mid, near)                                                 # the far moves least, the near most

def test_the_near_layer_stands_in_front_of_the_people_and_is_soft(fig, tmp_path):
    c = clock(); pl = {k: _layered(tmp_path, lights=False) for k in "abc"}; rs = good(3)
    for r in rs: r.update(kind="pair", thing=None, words="", camera="drift", move="freeze", light="day", crop="whole"); r["who"] = [{"person": "hero", "pose": "stand", "face": "calm", "at": [0.5, 0.99], "scale": 1.2}]
    im = CS.picture(rs, pl, c, str(tmp_path), 3)
    band = im[950:1040, 700:1220].reshape(-1, 3).astype(int)
    assert (np.abs(band - (20, 50, 30)).sum(1) < 30).mean() > 0.15                                # near's colour over the hero's legs: in front
    col = im[850:960, 1450:1470].astype(int).mean(axis=1); steps = np.abs(np.diff(col, axis=0)).max(1)
    assert np.abs(col[-1] - col[0]).max() > 60 and steps.max() < 30                              # soft: the top of a near bar fades in over many rows, no hard step

def _lit_person(tmp, places, place="a", light="night", x=0.5, grey=128):
    lib = _real(tmp); c = clock(); r = dict(good(3)[1], kind="pair", place=place, light=light, move="freeze")
    p = {"person": "hero", "pose": "stand", "face": "calm", "at": [x, 0.8], "scale": 0.8}; st = CS.Stage([r], places, c, lib, 30)
    dst = np.full((CS.H, CS.W, 3), grey, np.uint8); st.person(dst, CS._aff(), r, 1, 0, p, 0.5, 0.5, 2.0); return dst, int(x * CS.W), int(0.8 * CS.H)

def test_a_figure_is_lit_on_the_side_of_the_light_and_darker_away(tmp_path):
    pl = {"a": _layered(tmp_path)}
    def halves(light):
        d, cx, fy = _lit_person(tmp_path, pl, light=light, grey=0); m = d.any(axis=2); m[fy - 2:] = False; g = d.astype(float).sum(2)
        return g[:, :cx][m[:, :cx]].mean(), g[:, cx:][m[:, cx:]].mean()
    l, r = halves("night"); assert r > l * 1.15, (l, r)                                            # night's light comes from the right
    l, r = halves("day"); assert l > r * 1.15, (l, r)                                              # day's from the left
    d0, cx, fy = _lit_person(tmp_path, {"a": "none.png"}, grey=0); m = d0.any(axis=2); m[fy - 2:] = False; g = d0.astype(float).sum(2)
    assert abs(g[:, :cx][m[:, :cx]].mean() - g[:, cx:][m[:, cx:]].mean()) < 0.1 * g[m].mean()     # a place of one file: no side light, as today

def test_a_soft_shadow_lies_at_the_feet_away_from_the_light(tmp_path):
    pl = {"a": _layered(tmp_path)}; d, cx, fy = _lit_person(tmp_path, pl, light="night"); hp = 0.8 * CS.PIECE_PX
    below = d[fy + 4:fy + int(0.04 * hp), :, :].astype(float).mean(axis=(0, 2))
    left, right = below[cx - int(0.4 * hp):cx - int(0.1 * hp)].mean(), below[cx + int(0.1 * hp):cx + int(0.4 * hp)].mean()
    assert left < 120 and left < right - 6, (left, right)                                          # the light is on the right: the shadow lies left
    d1, _, _ = _lit_person(tmp_path, {"a": "none.png"}); assert (d1[fy + 4:fy + int(0.04 * hp)] == 128).all()      # one file: no shadow

def test_the_library_art_is_never_lit(tmp_path):
    lib = _real(tmp_path); ref = CFIG.draw("hero", "stand", "calm", "shut", 0.8, lib=lib)[0].copy()
    _lit_person(tmp_path, {"a": _layered(tmp_path)}); assert np.array_equal(CFIG.draw("hero", "stand", "calm", "shut", 0.8, lib=lib)[0], ref)

def test_a_layered_place_without_far_is_flat_and_noted_and_film_keys_it(fig, tmp_path):
    c = clock(); rs = good(3); notes = []; lay = _layered(tmp_path); bad = {k: v for k, v in lay.items() if k != "far"}
    im = CS.picture(rs, {"a": bad}, c, str(tmp_path), 3, notes=notes); assert any("place a" in x for x in notes) and im[40:100, 40:240].reshape(-1, 3).std(0).max() < 4
    sp = CS.spans(rs, c, 30); k1 = CS._key(rs, [0], sp, c, {"a": lay}, str(tmp_path), 30)
    lay2 = dict(lay, lights={}); assert CS._key(rs, [0], sp, c, {"a": lay2}, str(tmp_path), 30) != k1      # another light: another key


# ------------------------------------------------------------------ Job 72 part 5: a twelfth kind "picture" and the mix of a long film
def _pic(tmp, i, bgr=(30, 200, 240)):
    import cv2
    im = np.zeros((900, 1600, 3), np.uint8); im[:] = bgr; cv2.circle(im, (500, 400), 150, (20, 20, 20), -1); cv2.rectangle(im, (1000, 200), (1400, 700), (240, 240, 240), -1)
    p = str(tmp / f"pic{i}.png"); cv2.imwrite(p, im); return p

def test_a_picture_row_shows_its_whole_picture_large_with_the_camera_moving_and_no_figure(fig, tmp_path):
    c = clock(); rs = good(3); rs[1].update(kind="picture", camera="drift", words="", thing={"what": "kettle", "at": [0.6, 0.6], "motion": "still"})
    pl = dict(places(tmp_path), **{"pic:1": _pic(tmp_path, 1)}); f = round(CS._start(rs[1], c) * 30); st = CS.Stage(rs, pl, c, str(tmp_path), 30)
    fig.CALLS.clear(); a = st.frame(f + 1); assert fig.CALLS == []                                # no figure laid on it
    b = st.frame(f + 50); mid = a[200:880, 200:1720].reshape(-1, 3).astype(int)
    assert (np.abs(mid - (30, 200, 240)).sum(1) < 40).mean() > 0.4 and diff(a, b) > 1.0             # its picture fills the frame, and the camera moves over it

def test_a_missing_picture_is_a_flat_colour_and_noted(fig, tmp_path):
    c = clock(); rs = good(3); rs[1].update(kind="picture", words=""); notes = []
    im = CS.picture(rs, places(tmp_path), c, str(tmp_path), round(CS._start(rs[1], c) * 30) + 3, notes=notes)
    assert any("pic:1" in x for x in notes) and im[200:880, 200:1720].reshape(-1, 3).std(0).max() < 4

BASE = ("pair", "face", "crowd", "walk", "hand", "map", "count", "split", "thought", "word")      # face + hand + thought = 30 per cent

def long_set(n=151, pics=(20, 60, 100, 140), kinds=BASE):
    """302 s: a shot every 2 s, a mix of kinds, pictures at the rows given."""
    rs = [row(i, word=0) for i in range(n)]
    for i, r in enumerate(rs): r["kind"] = "picture" if i in pics else kinds[i % len(kinds)]
    for i, r in enumerate(rs):
        if r["move"] == "freeze" and i > 40: r["move"] = "turn"      # Job 80: three freezes a film at most
    return rs, clock(lines=n)

def test_a_long_film_with_a_good_mix_has_no_fault():
    rs, c = long_set(); assert CS.end(c) >= 300 and faults(rs, c) == []

def test_faces_hands_and_thoughts_together_twenty_to_thirty_five_per_cent():
    few = ("pair", "face", "crowd", "walk", "map", "count", "split", "word", "sign", "pair")       # 10 per cent
    rs, c = long_set(kinds=few); _one(rs, c, "face, hand and thought")
    many = ("face", "pair", "hand", "thought", "walk", "face", "crowd", "hand", "thought", "split")       # 60 per cent
    rs, c = long_set(kinds=many); _one(rs, c, "face, hand and thought")

def test_three_to_six_pictures_in_a_long_film():
    rs, c = long_set(pics=(20, 100)); _one(rs, c, "pictures")
    rs, c = long_set(pics=(10, 30, 50, 70, 90, 110, 130)); _one(rs, c, "pictures")
    rs, c = long_set(pics=(10, 30, 50)); assert faults(rs, c) == []
    rs, c = long_set(pics=(10, 30, 50, 70, 90, 110)); assert faults(rs, c) == []

def test_pictures_at_most_twelve_per_cent_of_the_time():
    n = 70; rs = [row(i, word=0) for i in range(n)]; c = clock(lines=2 * n, per=5, step=0.43)      # 301 s, shots of 4.3 s
    for i, r in enumerate(rs): r["line"] = 2 * i; r["kind"] = "picture" if i % 7 == 3 else BASE[i % len(BASE)]
    got = faults(rs, c); assert any("of the time" in f and "picture" in f for f in got), got

def test_never_two_pictures_side_by_side():
    rs, c = long_set(pics=(20, 21, 100)); got = _one(rs, c, "two pictures"); assert any(f.startswith("row 21 at ") for f in got)
    rs = good(); rs[4]["kind"] = rs[5]["kind"] = "picture"; rs[5]["crop"] = "whole" if rs[4]["crop"] != "whole" else "left"; _one(rs, clock(), "two pictures")      # a short film too

def test_a_film_under_five_minutes_keeps_no_mix_bounds():
    rs = good(); assert sum(r["kind"] == "picture" for r in rs) <= 3 and faults(rs) == []


# ------------------------------------------------------------------ Job 72 part 6: the check names a row with somebody in it that does not say what somebody wants
def test_the_check_reports_a_missing_wants():
    rs = good(); rs[7]["wants"] = ""; got = _one(rs, clock(), "wants"); assert any(f.startswith("row 7 at ") for f in got)
    rs = good(); del rs[10]["wants"]; _one(rs, clock(), "wants")
    rs = good(); rs[5]["kind"] = "count"; rs[5]["wants"] = ""; assert faults(rs) == []                 # count, map, word and sign are free of it
    rs = good(); rs[6]["who"] = []; rs[6]["wants"] = ""; assert faults(rs) == []                       # so is a row with nobody in it


# ------------------------------------------------------------------ Job 72 part 7: the proof with layers and light, the stills, the time
def test_the_demo_has_a_place_in_three_layers_with_night_light(tmp_path):
    rs, c = CS.demo_set(); pl = CS.demo_places(str(tmp_path), rs); park = pl["park"]
    assert isinstance(park, dict) and all(os.path.isfile(park[k]) for k in ("far", "mid", "near")) and {"day", "dusk", "night"} <= set(park["lights"])
    assert any(r["place"] == "park" and r["light"] == "night" and r["who"] for r in rs) and all(f"pic:{i}" in pl for i, r in enumerate(rs) if r["kind"] == "picture")
    k = next(k for k in CS.STILLS if rs[k]["place"] == "park" and rs[k]["light"] == "night"); assert rs[k]["kind"] in ("pair", "crowd", "walk", "thought")      # a still of three layers at night

def test_the_eight_job72_stills_are_kept_small():
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "DUET", "job72_stills"); ps = sorted(n for n in os.listdir(d) if n.endswith(".png"))
    assert len(ps) == 8 and all(os.path.getsize(os.path.join(d, n)) < 400_000 for n in ps) and any("night" in n and "park" in n for n in ps)


# ------------------------------------------------------------------ Job 80 part 1: beats (a pose and a face change inside a shot, never a bare swap)
def _beat_row(beats, mv="point", **kw):
    r = dict(good(3)[1], kind="pair", move=mv, thing=None, words="", beats=beats, **kw); r["who"] = [{"person": "hero", "pose": "stand", "face": "calm", "at": [0.5, 0.9], "scale": 0.6}]; return r

def _alone(st, r, tau, dur=3.0, j=0):
    """One person of row r drawn alone on black at its second tau (no camera)."""
    dst = np.zeros((CS.H, CS.W, 3), np.uint8); st._tau = tau; st.person(dst, CS._aff(), r, 1, j, r["who"][j], tau, tau, dur); return dst

def _top(dst):
    ys = np.nonzero(dst.any(axis=2))[0]; return int(ys.min())

def test_a_beat_dips_before_and_comes_in_stretched_then_settles():
    r = _beat_row([{"at": 0.5, "who": 0, "face": "surprised", "pose": None, "look": None}]); tb = 1.5
    sq = lambda t: CS.beat_at(r, 0, t, 3.0)[3]
    assert sq(tb - 0.2) == 1.0 and sq(tb - 0.081) == 1.0 and sq(tb - 0.001) == pytest.approx(0.94, abs=0.002) and sq(tb) == pytest.approx(1.06) and sq(tb + 0.25) == 1.0
    assert sq(tb - 0.04) < 1.0 and 1.0 < sq(tb + 0.12) < 1.06                                       # down before it, in stretched, settling
    assert CS.beat_at(r, 0, tb + 0.01, 3.0)[1] is None and CS.beat_at(r, 0, tb + 0.051, 3.0)[1] == "surprised"      # the head arrives 0.05 s after the body
    assert CS.beat_at(r, 1, tb + 1, 3.0) == (None, None, None, 1.0)                                  # the other person is not touched

def test_the_bodys_height_curve_has_the_dip_and_the_face_area_changes(tmp_path):
    lib = _real(tmp_path); r = _beat_row([{"at": 0.5, "who": 0, "face": "surprised", "pose": "point"}], mv=""); st = CS.Stage([r], {}, clock(), lib, 30); tb = 1.5
    top = {t: _top(_alone(st, r, t)) for t in (tb - 0.4, tb - 0.01, tb + 0.02, tb + 0.6)}
    assert top[tb - 0.01] > top[tb - 0.4] + 10 and top[tb + 0.02] < top[tb - 0.4] - 10 and abs(top[tb + 0.6] - top[tb - 0.4]) <= 6, top      # lower, then taller, then as before
    a, b = _alone(st, r, tb - 0.3), _alone(st, r, tb + 0.3); x0 = int(0.5 * CS.W - 0.6 * CS.PIECE_PX * 0.3); y0 = top[tb - 0.4]
    head = lambda im: im[y0:y0 + int(0.25 * 0.6 * CS.PIECE_PX), x0:x0 + int(0.6 * CS.PIECE_PX * 0.6)]
    plain = _beat_row([], mv=""); st0 = CS.Stage([plain], {}, clock(), lib, 30)
    assert diff(head(a), head(b)) > 4 * diff(head(_alone(st0, plain, tb - 0.3)), head(_alone(st0, plain, tb + 0.3))) + 1      # the face changed, not only the jitter

def test_three_beats_in_one_shot_are_three_changes_at_the_right_frames(tmp_path, monkeypatch):
    lib = _real(tmp_path); c = clock(lines=2, per=10)
    r = _beat_row([{"at": 0.2, "who": 0, "face": "happy"}, {"at": 0.5, "who": 0, "face": "angry"}, {"at": 0.8, "who": 0, "face": "sad"}], mv="", line=0, word=0)
    st = CS.Stage([r], {}, c, lib, 30); seen = []; was = CS.Stage.piece
    monkeypatch.setattr(CS.Stage, "piece", lambda self, person, pose, face, *a: (seen.append(face), was(self, person, pose, face, *a))[1])
    a, b = st.sp[0]; dur = (b - a) / 30; got = []
    for n in range(a, b):
        seen.clear(); st.frame(n); got.append(next(f for f in seen))
    faces = [f for f in got if f != "blink"]; changes = [i for i in range(1, len(got)) if got[i] != got[i - 1] and "blink" not in (got[i], got[i - 1])]
    assert [got[i] for i in changes] == ["happy", "angry", "sad"]
    assert changes == [math.ceil(round((u * dur + CS.HEAD_LAG) * 30, 6)) for u in (0.2, 0.5, 0.8)], (changes, dur)

def test_beats_outside_the_interface_are_faults():
    base = good()
    for bad, why in (([{"who": 0, "face": "happy"}], "no \"at\""), ([{"at": 0.6, "who": 0}, {"at": 0.2, "who": 0}], "do not rise"), ([{"at": 0.5, "who": 1}], "who 1"),
                     ([{"at": 0.5, "who": 0, "pose": "cartwheel"}], "pose 'cartwheel'"), ([{"at": 0.5, "who": 0, "face": "bored"}], "face 'bored'"),
                     ([{"at": 0.5, "who": 0, "look": "up"}], "look 'up'"), ([{"at": u / 6, "who": 0} for u in range(5)], "0 to 4")):
        rs = copy.deepcopy(base); rs[4]["beats"] = bad; assert any(f.startswith("row 4 ") and why in f for f in faults(rs)), (bad, faults(rs))
    rs = copy.deepcopy(base); rs[4]["beats"] = [{"at": 0.3, "who": 0, "pose": "point", "face": "happy", "look": "you"}]; assert faults(rs) == faults(base)

def test_a_row_without_the_new_fields_is_drawn_byte_for_byte_as_with_them_empty(fig, tmp_path):
    rs, c = CS.demo_set(8.0); pl = places(tmp_path, ["kitchen", "street", "park"])
    bare = [{k: v for k, v in r.items() if k not in ("beats", "props")} for r in rs]; empty = [dict(r, beats=[], props=[]) for r in bare]
    for r in empty:
        if r.get("thing"): r["thing"] = dict(r["thing"], path=None)
    a, b = CS.Stage(bare, pl, c, str(tmp_path), 30), CS.Stage(empty, pl, c, str(tmp_path), 30)
    for n in range(0, round(CS.end(c) * 30), 7): assert np.array_equal(a.frame(n), b.frame(n)), n


# ------------------------------------------------------------------ Job 80 part 2: a walk that goes somewhere, the planted foot stands
def test_the_steps_come_from_the_distance_and_the_step_length_never_from_a_rate():
    hp = 0.6 * CS.PIECE_PX
    for kind in CS.GOES:
        n = lambda d, dur: CS.stride(kind, (200, 900), (200 + d, 900), 1.0, dur, hp)["steps"]
        assert n(900, 3.0) == round(900 / (CS.STEP_OF[kind] * hp)) and n(900, 3.0) == n(900, 6.0) and n(1800, 3.0) in (2 * n(900, 3.0) - 1, 2 * n(900, 3.0), 2 * n(900, 3.0) + 1), kind
    assert CS.STEP_OF["run"] > CS.STEP_OF["walk"] > CS.STEP_OF["sneak"]

def test_the_body_is_highest_at_mid_step_and_lowest_at_contact():
    hp = 0.6 * CS.PIECE_PX; g = lambda t: CS.stride("walk", (200, 900), (1400, 900), t, 4.0, hp); n = g(1.0)["steps"]; a, b = 0.15, 4.0 - 0.25; T = (b - a) / n
    contact, mid = g(a + 2 * T + 1e-6), g(a + 2.5 * T)
    assert contact["high"] == pytest.approx(1 - CS.BOB["walk"]) and mid["high"] == pytest.approx(1 + CS.BOB["walk"]) and contact["step"] == mid["step"] == 2
    assert g(0.05)["pose"] == g(3.9)["pose"] == "stand" and g(3.9)["plant"] == (1400, 900)

def _walk_frames(tmp_path, monkeypatch, kind, at, to, dur=3.0):
    lib = _real(tmp_path); p = {"person": "hero", "pose": "stand", "face": "calm", "at": at, "to": to, "scale": 0.6}
    r = dict(good(3)[1], kind="pair", move=kind, thing=None, words=""); r["who"] = [p]; st = CS.Stage([r], {}, clock(), lib, 30); laid = []; was = CS._lay
    monkeypatch.setattr(CS, "_lay", lambda dst, spr, M: (laid.append((spr, np.float32(M))), was(dst, spr, M))[1])
    out = []
    for i in range(int(dur * 30)):
        tau = i / 30; laid.clear(); dst = np.zeros((CS.H, CS.W, 3), np.uint8); st._tau = tau; st.person(dst, CS._aff(), r, 1, 0, p, tau, tau, dur)
        go = st.going(r, 0, p, tau, dur); spr, M = laid[-1]; pose = go["pose"]; px, py = st.plant_px("hero", pose, spr, (0, 0), go["flip"])
        assert spr[min(spr.shape[0] - 1, int(py)) - 12, int(px), 3] > 0 or spr[min(spr.shape[0] - 1, int(py)) - 12, max(0, int(px) - 6):int(px) + 7, 3].any(), (kind, pose)      # the plant is on a foot
        out.append((go["step"] if go["step"] < go["steps"] else -1, pose, M @ np.float32([px, py, 1]), dst))
    return out

@pytest.mark.parametrize("kind", CS.GOES)
@pytest.mark.parametrize("way", ("right", "left"))
def test_the_planted_foot_stands_while_it_carries_the_weight(tmp_path, monkeypatch, kind, way):
    at, to = ([0.15, 0.9], [0.85, 0.9]) if way == "right" else ([0.85, 0.9], [0.15, 0.9])
    got = _walk_frames(tmp_path, monkeypatch, kind, at, to); steps = {}
    for k, pose, xy, _d in got:
        if 0 <= k: steps.setdefault(k, []).append(xy)
    assert len(steps) >= 3, steps.keys()
    for k, xs in steps.items():
        xs = np.array(xs); assert float(np.abs(xs - xs[0]).max()) <= 4.0, (kind, way, k, xs.min(0), xs.max(0))      # at most 4 pixels at 1080 while it carries the weight
    firsts = [steps[k][0][0] for k in sorted(steps)]; assert all((b - a) * (1 if way == "right" else -1) > 20 for a, b in zip(firsts, firsts[1:]))      # and the steps go somewhere
    poses = {pose for k, pose, _x, _d in got if k >= 0}
    assert poses == {"walk": {"walk1", "walk2", "walk3", "walk4"}, "run": {"run", "run2"}, "sneak": {"sneak", "sneak2"}}[kind], poses      # the in-betweens the library has

def test_the_follow_camera_keeps_up_with_a_walk_that_goes_somewhere():
    p = {"person": "hero", "pose": "stand", "face": "calm", "at": [0.2, 0.9], "to": [0.8, 0.9], "scale": 0.6}; r = dict(good(3)[1], move="walk", camera="follow"); r["who"] = [p]
    st = CS.Stage([r], {}, clock(), None, 30); lead = [st.lead(r, t, 3.0) for t in (0.0, 1.0, 2.0, 3.0)]
    assert lead[0] == 0.0 and lead[1] < lead[2] < lead[3] and lead[3] == pytest.approx(0.6 * CS.W)


# ------------------------------------------------------------------ Job 80 part 3: still means still
def test_a_freeze_stands_still_pixel_for_pixel_from_its_beat_to_its_end(tmp_path):
    lib = _real(tmp_path); c = clock(lines=2, per=10); pl = CS.demo_places(str(tmp_path / "pl"))
    for place, kind in (("park", "pair"), ("kitchen", "face"), ("street", "thought")):
        r = dict(good(3)[1], line=0, word=0, kind=kind, place=place, camera="drift", move="freeze", thing=None, words="", beats=[{"at": 0.4, "who": 0, "face": "surprised"}])
        r["who"] = [{"person": "hero", "pose": "stand", "face": "calm", "at": [0.4, 0.92], "scale": 0.7}, {"person": "dog", "pose": "stand", "face": "happy", "at": [0.75, 0.95], "scale": 0.5}]
        st = CS.Stage([r], pl, c, lib, 30); a, b = st.sp[0]; f0 = a + math.ceil(round(0.4 * (b - a), 6))      # its beat
        first = st.frame(f0)
        for n in range(f0 + 1, b): assert np.array_equal(st.frame(n), first), (place, n)
        assert not np.array_equal(st.frame(a), st.frame(a + 6)), place                                # before its beat it was alive

def test_only_shiver_panic_and_a_hit_shake_the_figures_and_the_frame(tmp_path, monkeypatch):
    st = CS.Stage([], {}, clock(), None, 30)
    for mv in CS.WORDS["move"]: assert st.shaking({"move": mv}, 1.0, 2.0) == (mv in ("shiver", "panic")), mv
    a, b = (np.zeros((CS.H, CS.W, 3), np.uint8) for _ in range(2)); st._shake = False; st.border(a, 3); st.border(b, 4); assert np.array_equal(a, b)
    st._shake = True; st.border(a, 5); st.border(b, 6); assert not np.array_equal(a, b)
    lib = _real(tmp_path); laid = []; was = CS._lay; monkeypatch.setattr(CS, "_lay", lambda dst, spr, M: (laid.append(np.float32(M)), was(dst, spr, M))[1])
    for mv, same in (("freeze", True), ("shiver", False)):
        r = dict(good(3)[1], kind="pair", move=mv); st = CS.Stage([r], {}, clock(), lib, 30); got = []
        for tq in (0.6, 0.6 + 1 / 15):
            laid.clear(); st._tau = 0.6; st.person(np.zeros((CS.H, CS.W, 3), np.uint8), CS._aff(), r, 1, 0, r["who"][0], tq, 0.6, 2.0); got.append(laid[-1])
        assert np.array_equal(got[0], got[1]) == same, mv                                              # the same second, another figure frame: no jitter unless it shakes


# ------------------------------------------------------------------ Job 80 part 4: a second actor without a library (a thing on a path, its states pictures)
LEAP = [{"at": 0.0, "xy": [0.2, 0.9], "state": "sit", "motion": "leap"}, {"at": 0.4, "xy": [0.55, 0.45], "state": "fly", "motion": "hang"},
        {"at": 0.7, "xy": [0.55, 0.45], "state": "fly", "motion": "leap"}, {"at": 1.0, "xy": [0.85, 0.9], "state": "sit", "motion": "stop"}]

def test_a_leap_crouches_flies_a_true_arc_stretched_and_lands_with_a_squash():
    dur = 4.0; g = lambda t: CS.path_at(LEAP, t, dur)
    assert g(0.06)["sy"] < 0.9 and g(0.06)["x"] == 0.2 and not g(0.06)["air"]                       # the crouch, 0.12 s, on its place
    c0, c1 = CS.CROUCH_S, 0.4 * dur; us = np.linspace(0.05, 0.95, 19); pts = [g(c0 + (c1 - c0) * u) for u in us]
    xs, ys = np.array([p["x"] for p in pts]), np.array([p["y"] for p in pts]); straight = 0.9 + (0.45 - 0.9) * us
    assert np.allclose(np.diff(xs, 2), 0, atol=1e-9) and np.allclose(np.diff(ys, 2), np.diff(ys, 2)[0], atol=1e-9) and np.diff(ys, 2)[0] > 0      # x even, y a parabola: a true arc
    assert (ys < straight - 0.01).all() and all(p["sx"] > 1.0 and p["air"] for p in pts)                  # above the straight way, stretched along it, in the air
    assert pts[0]["ang"] < -5 and abs(pts[-1]["ang"]) < abs(pts[0]["ang"])                                  # the angle follows the way: up first, then less
    assert g(0.75 * dur + 0.02)["y"] < 0.9 and CS.landing(LEAP, 0.4 * dur + 0.03, dur) == 1.0             # a leap that ends in the air does not land
    lp = [{"at": 0.0, "xy": [0.2, 0.9], "state": "sit", "motion": "leap"}, {"at": 0.5, "xy": [0.6, 0.9], "state": "sit", "motion": "stop"}]
    sq = [CS.landing(lp, 1.0 + e, 2.0) for e in (0.0, 0.05, 0.1, 0.3)]; assert sq[0] < 0.85 and sq[1] < 1.0 and sq[-1] == 1.0      # squash and settle on landing

def test_the_shadow_stays_on_the_floor_and_grows_smaller_with_height():
    dur = 4.0; hs = [(CS.path_at(LEAP, t, dur)["high"], CS.shade(CS.path_at(LEAP, t, dur)["high"])[0]) for t in np.linspace(0.13, 1.6, 30)]
    assert all(CS.path_at(LEAP, t, dur)["ground"] == 0.9 for t in (0.0, 1.0, 2.0, 3.9)) and CS.shade(0.0) == (1.0, 1.0)
    order = sorted(hs); assert all(a[1] >= b[1] for a, b in zip(order, order[1:])) and order[-1][1] < 0.5          # higher = smaller

def test_hang_stays_still_in_the_air_and_the_state_shown_is_that_of_the_last_key():
    dur = 4.0; a, b = CS.path_at(LEAP, 1.7, dur), CS.path_at(LEAP, 2.7, dur)
    assert (a["x"], a["y"], a["high"]) == (b["x"], b["y"], b["high"]) == (0.55, 0.45, pytest.approx(0.45)) and a["state"] == "fly"
    assert [CS.path_at(LEAP, t, dur)["state"] for t in (0.0, 1.5, 1.61, 2.9, 3.9, 4.0)] == ["sit", "sit", "fly", "fly", "fly", "sit"]
    hop = [{"at": 0.0, "xy": [0.1, 0.9], "state": "sit", "motion": "hop"}, {"at": 1.0, "xy": [0.5, 0.9], "state": "sit", "motion": "stop"}]
    ys = [CS.path_at(hop, t, 2.0)["y"] for t in np.linspace(0, 2.0, 200)]; tops = sum(1 for p, q, r_ in zip(ys, ys[1:], ys[2:]) if q < p and q <= r_)
    assert tops == round(0.4 / CS.EVERY["hop"]) and min(ys) > 0.9 - 2 * CS.ARC["hop"]                       # small and repeated
    run = [{"at": 0.0, "xy": [0.1, 0.9], "state": "run", "motion": "run"}, {"at": 1.0, "xy": [0.5, 0.9], "state": "run", "motion": "stop"}]
    assert min(CS.path_at(run, t, 2.0)["y"] for t in np.linspace(0, 2, 200)) > 0.9 - 2 * CS.ARC["run"] and CS.path_at(run, 1.9, 2.0)["dir"] == 1.0      # low arcs

def _things(lib):
    import cv2
    os.makedirs(os.path.join(lib, "things"), exist_ok=True)
    for st, col in (("sit", (0, 0, 255)), ("fly", (255, 0, 0))):
        a = np.zeros((120, 160, 4), np.uint8); cv2.ellipse(a, (80, 60), (75, 55), 0, 0, 360, (*col, 255), -1); cv2.imwrite(os.path.join(lib, "things", f"mouse_{st}.png"), a)

def test_the_state_picture_is_drawn_on_its_place_with_its_shadow(tmp_path):
    lib = _real(tmp_path); _things(lib); c = clock(lines=2, per=10); pl = places(tmp_path)
    r = dict(good(3)[1], line=0, word=0, kind="pair", place="a", camera="snap", move="point", words="", thing={"what": "mouse", "at": [0.2, 0.9], "motion": "still", "path": LEAP, "scale": 0.5})
    r["who"] = []; st = CS.Stage([r], pl, c, lib, 30); a, b = st.sp[0]; dur = (b - a) / 30
    def colour_at(t):
        dst = np.zeros((CS.H, CS.W, 3), np.uint8); dst[:] = 128; st.actor(dst, CS._aff(), r, r["thing"], t, dur); g = CS.path_at(LEAP, t, dur)
        x, y = int(g["x"] * CS.W), int(g["y"] * CS.H - 0.25 * 160); return dst[y, x].tolist(), dst[int(0.9 * CS.H), x].tolist()
    (sit, floor0), (fly, floor1) = colour_at(0.0), colour_at(0.5 * dur)
    assert sit == [0, 0, 255] and fly == [255, 0, 0] and floor0[0] < 128 and floor1[0] < 128             # the state's own picture; a shadow under it on the floor
    assert not any("no picture things/mouse" in n for n in st.notes)

def test_a_path_outside_the_interface_is_a_fault():
    base = good(); ok = dict(base[3]["thing"] or {"what": "mouse", "at": [0.5, 0.5], "motion": "still"}, path=LEAP)
    rs = copy.deepcopy(base); rs[3]["thing"] = ok; assert faults(rs) == faults(base)
    for bad, why in ((LEAP[:1], "2 to 10"), (LEAP * 3, "2 to 10"), ([LEAP[1], LEAP[0]], "do not rise"), ([LEAP[0], dict(LEAP[1], motion="swim")], "'swim'"),
                     ([LEAP[0], dict(LEAP[1], state="")], "no state"), ([LEAP[0], dict(LEAP[1], xy=[1.4, 0.2])], "inside the frame")):
        rs = copy.deepcopy(base); rs[3]["thing"] = dict(ok, path=bad); assert any(f.startswith("row 3 ") and why in f for f in faults(rs)), (why, faults(rs))


# ------------------------------------------------------------------ Job 80 part 5: hits and reaches
def test_a_reach_goes_back_first_then_fast_past_the_end_and_back_and_holds_at_the_hit():
    assert CS.reach(-0.1) == (0.0, "") and CS.reach(0.15 - 1e-9)[0] == pytest.approx(-6.0, abs=1e-3) and CS.reach(0.07)[1] == "windup"      # back 6 degrees in 0.15 s
    assert CS.reach(0.15 + 0.04)[1] == "end" and CS.reach(0.23 - 1e-9)[0] == pytest.approx(5.0, abs=1e-3)                                 # then fast, 0.08 s, past the end
    assert CS.reach(0.23)[0] == CS.reach(0.23 + 0.049)[0] == 5.0                                                                        # 0.05 s of hold at the hit
    assert 0 < CS.reach(0.23 + 0.05 + 0.12)[0] < 5.0 and CS.reach(0.23 + 0.05 + 0.25)[0] == 0.0                                          # and back
    assert CS.give(0.0) == CS.give(0.049) == 0.0 and CS.give(0.13) > 0.5 and CS.give(1.2) == 0.0

def test_the_hit_lands_on_time_for_a_throw_and_for_a_slap_and_shakes_for_its_time():
    throw = dict(good(3)[1], move="throw"); slap = dict(good(3)[1], move="", beats=[{"at": 0.5, "who": 0, "pose": "hit", "face": "angry"}])
    assert CS.hit_at(throw, 2.0) == pytest.approx(0.3 + 0.23) and CS.hit_at(throw, 4.0) == pytest.approx(0.4 + 0.23) and CS.hit_at(slap, 2.0) == pytest.approx(1.0 + 0.23)
    assert CS.hit_at(dict(throw, move="hug"), 2.0) is None
    st = CS.Stage([], {}, clock(), None, 30); h = CS.hit_at(slap, 2.0)
    assert [st.shaking(slap, h + d, 2.0) for d in (-0.01, 0.0, 0.29, 0.31)] == [False, True, True, False]

def test_the_reach_shows_the_windup_then_its_end_pose_and_the_thing_hit_gives_way(tmp_path, monkeypatch):
    lib = _real(tmp_path); r = dict(good(3)[1], kind="pair", move="", thing={"what": "note", "at": [0.7, 0.6], "motion": "still"}, beats=[{"at": 0.5, "who": 0, "pose": "hit"}])
    st = CS.Stage([r], {}, clock(), lib, 30); poses = []; was = CS.Stage.piece
    monkeypatch.setattr(CS.Stage, "piece", lambda self, person, pose, *a: (poses.append(pose), was(self, person, pose, *a))[1])
    seen = []
    for t in (0.9, 1.05, 1.24, 1.5):
        poses.clear(); st._tau = t; st.person(np.zeros((CS.H, CS.W, 3), np.uint8), CS._aff(), r, 1, 0, r["who"][0], t, t, 2.0); seen.append(poses[-1])
    assert seen == ["stand", "windup", "hit", "hit"], seen
    laid = []; wl = CS._lay; monkeypatch.setattr(CS, "_lay", lambda dst, spr, M: (laid.append(np.float32(M)), wl(dst, spr, M))[1]); h = CS.hit_at(r, 2.0)
    def where(t): laid.clear(); st.thing(np.zeros((CS.H, CS.W, 3), np.uint8), CS._aff(), r, t, 2.0); return laid[-1][:, 2]
    assert np.allclose(where(h), where(h + 0.04), atol=2.0) and where(h + 0.13)[0] > where(h)[0] + 30                               # held (a still thing breathes), then it gives way, away from who hit it


# ------------------------------------------------------------------ Job 80 part 6: what carries the idea stays in view
NOTE = {"what": "note", "at": [0.8, 0.62], "scale": 0.4, "keep": True}

def test_a_paper_whose_kept_note_is_out_of_the_picture_is_reported_and_a_good_one_is_not():
    c = clock(); c["words"][c["lines"][9]["first"] + 1]["w"] = "notes"; rs = good()
    rs[2]["props"] = [NOTE]; rs[5]["wants"] = "the man wants the note gone before dawn"
    bad = faults(rs, c); hit = [f for f in bad if "the note, the object that carries the idea" in f]
    assert [f.split(" at ")[0] for f in hit] == ["row 5", "row 9"], hit                                    # its wants names it; its line says it
    rs[5]["props"] = [dict(NOTE, keep=False)]; rs[9]["thing"] = {"what": "note", "at": [0.5, 0.5], "motion": "still"}
    assert not [f for f in faults(rs, c) if "carries the idea" in f]
    rs[9] = dict(rs[9], kind="picture", who=[], thing=None, draw="the note pinned to a door"); assert not [f for f in faults(rs, c) if "carries the idea" in f]      # a picture row: in its draw

def test_props_outside_the_interface_are_faults():
    base = good()
    for bad, why in (([NOTE] * 3, "0 to 2"), ([dict(NOTE, what="")], "names nothing"), ([dict(NOTE, at=[1.2, 0.5])], "outside the frame"), ([dict(NOTE, scale=0)], "scale"), ([dict(NOTE, keep="yes")], "keep")):
        rs = copy.deepcopy(base); rs[4]["props"] = bad; assert any(f.startswith("row 4 ") and why in f for f in faults(rs)), (why, faults(rs))
    rs = copy.deepcopy(base); rs[4]["who"][0]["to"] = [1.3, 0.9]; assert any("goes to" in f for f in faults(rs))

def test_a_prop_is_drawn_where_it_stands_and_a_paper_writes_itself_on_the_spoken_words(fig, tmp_path):
    c = clock(); pl = places(tmp_path); r = dict(good(3)[1], kind="pair", move="point", camera="drift", thing=None, words="", props=[dict(NOTE, what="paper", text="NO LIES")])
    st = CS.Stage([good(3)[0], r], pl, c, str(tmp_path), 30); a, b = st.sp[1]; dur = (b - a) / 30
    plain = CS.Stage([good(3)[0], dict(r, props=[])], pl, c, str(tmp_path), 30)
    box = lambda im: im[int(0.62 * CS.H) - 140:int(0.62 * CS.H), int(0.8 * CS.W) - 140:int(0.8 * CS.W) + 140]
    assert diff(box(st.frame(a + 2)), box(plain.frame(a + 2))) > 5                                        # it is there
    shares = [st.spoken(r, 1, t) for t in (0.0, 0.41, dur - 0.01)]; assert shares[0] < shares[1] < shares[2] == 1.0
    early, late = st.frame(a + 1), st.frame(b - 1); assert diff(box(early), box(late)) > 2                   # more letters later


# ------------------------------------------------------------------ Job 80 part 7: more motion asked for
def test_sixty_per_cent_of_the_long_shots_with_a_person_move_inside():
    rs = good(); long_ = [i for i, d in enumerate(np.diff([CS._start(r, clock()) for r in rs] + [CS.end(clock())])) if d > 2.0]
    for i in long_[:int(0.4 * len(long_))]: rs[i]["beats"] = []
    assert not [f for f in faults(rs) if "a beat, a path" in f]
    rs[long_[int(0.4 * len(long_)) + 1]]["beats"] = []; got = [f for f in faults(rs) if "a beat, a path" in f]; assert len(got) == 1 and "under 60 per cent" in got[0], got
    rs[long_[0]]["who"][0]["to"] = [0.9, 0.9]; assert not [f for f in faults(rs) if "a beat, a path" in f]                # a "to" counts too

def test_no_two_neighbours_with_the_same_place_crop_and_pose():
    rs = good(); rs[5].update(place=rs[4]["place"], crop=rs[4]["crop"], kind="face" if rs[4]["kind"] != "face" else "pair")
    assert any(f.startswith("row 5 ") and "same place, crop and pose" in f for f in faults(rs))
    rs[5]["who"] = [dict(rs[5]["who"][0], pose="sit")]; assert not any("same place, crop and pose" in f for f in faults(rs))

def test_at_most_three_freezes_each_still_at_most_one_and_a_half_seconds():
    rs = good()
    for i in (3, 9, 15): rs[i].update(move="freeze", beats=[{"at": 0.6, "who": 0, "face": "surprised"}])      # with row 13: four
    assert rs[13]["move"] == "freeze" and any(f.startswith("row 15 ") and "4 freezes, over 3" in f for f in faults(rs))
    rs[15]["move"] = "turn"; assert not any("freezes" in f for f in faults(rs))
    rs[3]["beats"] = [{"at": 0.1, "who": 0}]; assert any(f.startswith("row 3 ") and "stands still" in f and "over 1.5 s" in f for f in faults(rs))

def test_still_share_counts_frames_where_nothing_moves_the_named_freezes_aside():
    a = np.zeros((1080, 1920, 3), np.uint8); b = a.copy(); b[:300, :600] = 200; moving = [a, b] * 45
    assert CS.still_share(moving) == 0.0 and CS.still_share(moving[:60] + [a] * 30) == pytest.approx(29 / 90)
    assert CS.still_share(moving[:60] + [a] * 30, skip=range(60, 90)) == 0.0 and CS.still_share([a] * 5 + moving) == 0.0      # a short rest is no still time
    rs, c = CS.demo_set(); fz = CS.freeze_frames(rs, c); sp = CS.spans(rs, c)
    assert fz and all(any(a_ <= n < b_ and rs[k]["move"] == "freeze" for k, (a_, b_) in enumerate(sp)) for n in fz) and len(fz) <= 3 * 1.5 * 30 * (len(rs) / 15 + 1)

def test_a_paper_made_before_the_new_interface_is_not_held_to_the_motion_counts_and_any_new_field_opens_them():
    old = [{k: v for k, v in r.items() if k != "beats"} for r in good()]
    assert not CS.job80(old) and not [f for f in faults(old) if "a beat, a path" in f]
    old[7]["props"] = []; assert CS.job80(old) and [f for f in faults(old) if "a beat, a path" in f]


# ------------------------------------------------------------------ Job 80 part 9: see it - the 20 s scene and its strips
def test_the_scene_holds_every_new_movement_and_passes_the_check():
    rs, c = CS.demo_scene(); assert CS.check(rs, c) == [] and 19.5 <= CS.end(c) <= 20.5
    assert rs[0]["move"] == "sneak" and rs[0]["who"][0]["to"] and rs[0]["kind"] == "pair"                                    # a sneak across a room
    assert len({b["face"] for b in rs[1]["beats"]}) == 2                                                                       # a face that changes twice
    assert [k["motion"] for k in rs[2]["thing"]["path"]][:2] == ["leap", "hang"]                                              # a small animal that leaps and hangs in the air
    assert rs[3]["beats"][0]["pose"] == "hit" and rs[3]["thing"]["what"] == "note" and rs[3]["thing"]["path"][-1]["xy"][0] > 0.8      # a slap that puts a note on a door
    assert rs[4]["move"] == "freeze" and rs[5]["props"][0]["keep"] and "note" in rs[5]["wants"]                                 # a freeze; the note in view when the rule strikes

def test_python_m_demo_makes_the_scene_with_its_strips_and_still_under_two_per_cent(tmp_path):
    out = str(tmp_path / "scene.mp4"); strips = str(tmp_path / "strips")
    r = subprocess.run([sys.executable, "-m", "whatifs.comicshots", "demo", out, strips], capture_output=True, text=True, timeout=900, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert r.returncode == 0, r.stderr[-2000:]
    rs, c = CS.demo_scene(); assert frames_of(out) == round(CS.end(c) * 30) and "check: no fault" in r.stdout and "still 0" in r.stdout
    got = sorted(n for n in os.listdir(strips) if n.endswith(".png")); assert len(got) == 6
    import cv2
    assert all(cv2.imread(os.path.join(strips, n)).shape == (135, 8 * 240, 3) for n in got)
    fr = list(CS.read(out)); assert CS.still_share(fr, 30, CS.freeze_frames(rs, c)) <= CS.STILL_MOST

def test_the_six_job80_strips_are_kept_small():
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "DUET", "job80_strips"); ps = sorted(n for n in os.listdir(d) if n.endswith(".png"))
    assert len(ps) == 6 and all(os.path.getsize(os.path.join(d, n)) < 400_000 for n in ps)

def test_the_follow_camera_never_goes_past_the_edge_of_the_place():
    p = {"person": "hero", "pose": "stand", "face": "calm", "at": [0.1, 0.9], "to": [0.9, 0.9], "scale": 0.6}; r = dict(good(3)[1], move="walk", camera="follow"); r["who"] = [p]
    st = CS.Stage([r], {}, clock(), None, 30)
    for t in (0.5, 1.5, 2.9):
        C = st.camera(r, t, 3.0); left = C @ np.float32([0, 0, 1]); right = C @ np.float32([CS.W, 0, 1]); assert left[0] <= 1e-3 and right[0] >= CS.W - 1e-3, (t, left, right)


# ------------------------------------------------------------------ Job 81: hands, leaps, states, the jolt, light, the thing's drawings, texts, a face that shows what he sees, the check, memory
import math

def _scene81(tmp_path):
    lib = _real(tmp_path); pl = CS.scene_art81(lib, str(tmp_path)); rs, c = CS.demo_scene81(); return rs, c, lib, pl

def _seg(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b; dx, dy = bx - ax, by - ay; u = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / max(1e-9, dx * dx + dy * dy))); return math.hypot(px - ax - u * dx, py - ay - u * dy)

def _inside(p, q):
    s = [(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) for a, b in zip(q, q[1:] + q[:1])]; return all(v >= 0 for v in s) or all(v <= 0 for v in s)

def test_job81_a_held_thing_sits_at_the_hands_follows_the_body_and_never_covers_the_head(tmp_path):
    rs, c, lib, pl = _scene81(tmp_path); st = CS.Stage(rs, pl, c, lib, 30); seen = []
    for k in (0, 2):
        a, b = st.sp[k]; rel = CS.release(rs[k], 0, rs[k]["who"][0], (b - a) / 30)
        for n in range(a, b, 2):
            if rel is not None and (n - a) / 30 >= rel: break
            st.frame(n); h = st.last_held; q = h["quad"]; d = min(_seg(h["hand"], x, y) for x, y in zip(q, q[1:] + q[:1])); seen.append(h["hand"])
            assert d <= 12.0, (k, n, d)                                                                         # the thing's edge on the hand, at 1080
            (hx, hy), hr = h["head"]; assert not _inside((hx, hy), q) and min(_seg((hx, hy), x, y) for x, y in zip(q, q[1:] + q[:1])) >= hr / 1.15 - 1, (k, n)      # never over the head
    assert len({(round(x), round(y)) for x, y in seen}) > 3                                                     # it follows the body's moves

def test_job81_a_slapped_thing_stays_on_the_place_from_the_hit_frame_with_the_palm_over_it(tmp_path):
    rs, c, lib, pl = _scene81(tmp_path); st = CS.Stage(rs, pl, c, lib, 30); a, b = st.sp[2]; dur = (b - a) / 30; hit = CS.hit_at(rs[2], dur)
    assert CS.release(rs[2], 0, rs[2]["who"][0], dur) == hit and CS.reach_of(rs[2], dur)[1] == "hit"
    put = []
    for n in range(a + math.ceil(hit * 30), b, 5):
        st.frame(n); C = np.vstack([st.camera(rs[2], (n - a) / 30, dur), [0, 0, 1]]); q = np.float32([[x, y, 1] for x, y in st.last_held["quad"]]) @ np.linalg.inv(C).T; put.append(q[:, :2])
    assert all(np.allclose(put[0], x, atol=0.5) for x in put)                                                    # on the place, the camera aside
    lay = []; was = st.held; st.held = lambda *a_: (lay.append("thing"), was(*a_))[1]; wb = st.body_of; st.body_of = lambda *a_, **k_: (lay.append("body") if a_[0] is not None else None, wb(*a_, **k_))[1]
    st.frame(a + math.ceil((hit + 0.1) * 30)); assert lay[-2:] == ["thing", "body"]                              # under the body (the palm over it)
    lay.clear(); st.frame(a + 2); assert lay[:2] == ["body", "thing"]                                           # before the hit: over the body

def test_job81_the_fingers_lie_over_the_held_thing_when_the_library_has_them(tmp_path):
    import cv2, json
    rs, c, lib, pl = _scene81(tmp_path); d = json.load(open(os.path.join(lib, "library.json"))); hold = next(p for p in d["pieces"] if p["person"] == "hero" and p["pose"] == "hold")
    im = cv2.imread(os.path.join(lib, hold["file"]), cv2.IMREAD_UNCHANGED); f = np.zeros_like(im); h, w = im.shape[:2]; cv2.circle(f, (int(CS.HANDS["hold"][0] * (w - 1)), int(CS.HANDS["hold"][1] * (h - 1))), 40, (0, 255, 0, 255), -1)
    cv2.imwrite(os.path.join(lib, "hero_hold_fingers.png"), f); d["pieces"].append(dict(hold, pose="hold_fingers", file="hero_hold_fingers.png")); json.dump(d, open(os.path.join(lib, "library.json"), "w")); CFIG.forget()
    st = CS.Stage(rs, pl, c, lib, 30); dst = st.frame(st.sp[0][0] + 10); x, y = (int(v) for v in st.last_held["hand"]); px = dst[y, x].astype(int)
    assert px[1] > 200 and px[0] < 80 and px[2] < 80, px                                                        # the green fingers over the board

def test_job81_a_row_without_the_new_fields_is_drawn_byte_for_byte_as_with_them_empty(fig, tmp_path):
    rs, c = CS.demo_set(8.0); pl = places(tmp_path, ["kitchen", "street", "park"])
    bare = [copy.deepcopy(r) for r in rs]; empty = copy.deepcopy(rs)
    for r in empty:
        r.update(focus=None, place_state=None); r["props"] = [dict(q, states=[]) for q in r.get("props") or []]
        for p in r["who"]: p.update(holds=None)
        if r.get("thing"): r["thing"] = dict(r["thing"], loop=None)
    a, b = CS.Stage(bare, pl, c, str(tmp_path), 30), CS.Stage(empty, pl, c, str(tmp_path), 30)
    for n in range(0, round(CS.end(c) * 30), 7): assert np.array_equal(a.frame(n), b.frame(n)), n

def test_job81_a_leap_crouches_flies_a_true_arc_in_its_dive_lands_with_a_squash():
    dur, hp = 2.6, 486.0; at, to = (300.0, 1040.0), (1300.0, 1040.0); g = lambda t: CS.leap_at(at, to, t, dur, hp)
    assert g(0.07)["pose"] == "crouch" and g(0.07)["sy"] < 0.95 and g(0.07)["x"] == at[0]
    fl = [g(t) for t in np.linspace(0.16, g(0)["land"] - 0.01, 30)]; assert all(x["pose"] == "dive" and x["air"] for x in fl)
    ys = [x["y"] for x in fl]; k = int(np.argmin(ys)); assert 10 <= k <= 20 and min(ys) < at[1] - 0.45 * hp           # a true arc, highest in the middle
    xs = [x["x"] for x in fl]; assert all(b_ > a_ for a_, b_ in zip(xs, xs[1:]))
    assert fl[5]["ang"] > 10 and abs(fl[k]["ang"]) > 40                                                         # the body along the way of flight
    land = g(g(0)["land"] + 0.05); assert land["pose"] == "crouch" and land["sy"] < 0.95 and land["x"] == to[0]; assert g(dur - 0.01)["pose"] == "stand"
    z0, _ = CS.shade(0.0); z1, _ = CS.shade(fl[k]["high"] / CS.H); assert z1 < 0.7 * z0                          # the shadow smaller with height

def test_job81_a_freeze_in_the_air_stands_still_from_its_beat(tmp_path):
    rs, c, lib, pl = _scene81(tmp_path); st = CS.Stage(rs, pl, c, lib, 30); a, b = st.sp[5]; dur = (b - a) / 30; f0 = a + math.ceil(round(0.52 * (b - a), 6))
    assert CS.leap_at((0, 0), (1, 0), 0.52 * dur, dur, 1.0)["air"]
    first = st.frame(f0)
    for n in range(f0 + 1, b, 3): assert np.array_equal(st.frame(n), first), n                                   # the difference is 0
    assert not np.array_equal(st.frame(a + 6), st.frame(a + 12))

def test_job81_a_prop_changes_its_drawing_at_its_moment_with_a_pop(tmp_path, monkeypatch):
    q = {"what": "sock.png", "states": [{"at": 0.0, "state": "whole"}, {"at": 0.55, "state": "holed"}]}
    assert CS.prop_state(q, 0.5, 2.2)[0] == "whole" and CS.prop_state(q, 1.3, 2.2)[0] == "holed" and CS.prop_state({"what": "x"}, 1.0, 2.0) == (None, None)
    rs, c, lib, pl = _scene81(tmp_path); st = CS.Stage(rs, pl, c, lib, 30); got = []; was = CS._lay; a, b = st.sp[4]
    monkeypatch.setattr(st, "state_sprite", lambda what, state, light, h: (got.append(state), CS.Stage.state_sprite(st, what, state, light, h))[1])
    zs = []; monkeypatch.setattr(CS, "_lay", lambda dst, spr, M: (zs.append(abs(np.linalg.det(np.float32(M)[:, :2]))), was(dst, spr, M))[1])
    t = 0.55 * (b - a) / 30; n1 = a + math.ceil(t * 30) + 1; st.frame(n1 - 4); z_before = zs[-1]; st.frame(n1); z_pop = zs[-1]
    assert "whole" in got[:3] and got[-1] == "holed" and z_pop > 1.05 * z_before                                # a small pop

def test_job81_a_place_with_states_changes_by_a_hard_cut_between_two_shots(tmp_path, monkeypatch):
    rs, c, lib, pl = _scene81(tmp_path); st = CS.Stage(rs, pl, c, lib, 30); seen = {}; was = st.ground
    monkeypatch.setattr(st, "ground", lambda place, light, state=None: (seen.setdefault(st._k, set()).add(state), was(place, light, state))[1])
    wf = st.frame; st.frame = lambda n: (setattr(st, "_k", max(0, __import__("bisect").bisect_right(st.starts, n) - 1)), wf(n))[1]
    a5, b5 = st.sp[5]; a6, b6 = st.sp[6]
    for n in list(range(a5, b5, 4)) + [b5 - 1, a6] + list(range(a6, b6, 4)): st.frame(n)
    assert seen[5] == {"shut"} and seen[6] == {"open"}                                                          # one state a shot: the change is the cut
    assert not np.array_equal(st.ground("yard", "day", "shut"), st.ground("yard", "day", "open"))

def test_job81_the_jolt_starts_at_the_hit_frame_or_at_a_landing(tmp_path):
    rs, c, lib, pl = _scene81(tmp_path); st = CS.Stage(rs, pl, c, lib, 30); r = rs[2]; a, b = st.sp[2]; dur = (b - a) / 30; hit = CS.hit_at(r, dur)
    calm = lambda tau: CS._aff(z=1.0 + 0.025 * tau / max(0.5, dur) + 0.05, at=(CS.W / 2, CS.H / 2), to=(CS.W / 2, CS.H / 2))
    for n in range(0, math.floor(hit * 30) + 1): assert np.allclose(st.camera(r, n / 30, dur), calm(n / 30), atol=1e-4), n      # nothing before the hit frame
    n = math.floor(hit * 30) + 2; assert not np.allclose(st.camera(r, n / 30, dur), calm(n / 30), atol=0.5)
    lp = dict(rs[5], camera="jolt", move=""); land = CS.jolt_at(lp, dur); assert land == pytest.approx(CS.leap_at((0, 0), (1, 0), 0, dur, 1)["land"])
    old = dict(good(3)[1], camera="jolt", move="walk", beats=[]); assert CS.jolt_at(old, 2.0) is None
    assert not np.allclose(st.camera(old, 0.2, 2.0), calm(0.2), atol=0.5)                                       # without either: as before

def test_job81_the_ink_stays_ink_in_night_light_and_the_glow_lies_on_the_lit_side(tmp_path):
    lib = _real(tmp_path); a, _ = CFIG.draw("hero", "stand", "calm", "shut", 0.6, lib=lib); spr = np.ascontiguousarray(a[:, :, [2, 1, 0, 3]])
    L = {"from": (1800.0, 100.0), "glow": CS._hex("#b8d0ff"), "dark": CS._hex("#0c1430"), "s": 0.85}; out = CS._lit(spr, L, 1.0)
    ink = (spr[:, :, :3].max(axis=2) < 60) & (spr[:, :, 3] > 200); assert ink.sum() > 500
    v0, v1 = spr[:, :, :3].max(axis=2)[ink].astype(float), out[:, :, :3].max(axis=2)[ink].astype(float); assert np.all(v1 < 60) and np.all(np.abs(v1 - v0) <= 0.1 * np.maximum(v0, 10))
    nog = CS._lit(spr, dict(L, glow=np.float32([0, 0, 0])), 1.0); w = spr.shape[1]; assert np.array_equal(out[:, : w // 2], nog[:, : w // 2]) and not np.array_equal(out[:, w // 2:], nog[:, w // 2:])

def test_job81_a_place_painted_in_the_light_comes_out_equal_to_its_file(tmp_path):
    import cv2
    rs, c, lib, pl = _scene81(tmp_path); st = CS.Stage(rs, pl, c, lib, 30); dst = np.empty((CS.H, CS.W, 3), np.uint8)
    st.back(dict(rs[0], crop="whole"), CS._aff(), dst); assert np.array_equal(dst, cv2.imread(pl["yard"]["states"]["shut"]))
    night = dict(pl, yard=dict(pl["yard"], painted=[])); st2 = CS.Stage(rs, night, c, lib, 30); st2.back(dict(rs[0], crop="whole", light="night"), CS._aff(), dst)
    assert not np.array_equal(dst, cv2.imread(pl["yard"]["states"]["shut"]))                                     # not painted at night: tinted

def test_job81_a_path_of_ten_keys_a_loop_no_second_squash_and_a_thing_that_faces_left():
    keys = [{"at": i / 10, "xy": [0.1 + 0.08 * i, 0.9], "state": "sit", "motion": "hop"} for i in range(10)]; r = dict(good(3)[1], thing={"what": "goat", "at": [0.5, 0.9], "motion": "still", "path": keys})
    assert not [f for f in CS.check([r] + good(3)[1:], clock()) if "path" in f]
    lp = {"states": ["chew1", "chew2"], "every": 0.2, "from": 0.1, "to": 0.9}; got = [CS.loop_state(lp, t, 2.0) for t in (0.1, 0.25, 0.45, 0.65, 0.85, 1.9)]
    assert got == [None, "chew1", "chew2", "chew1", "chew2", None]
    leap = [{"at": 0.0, "xy": [0.2, 0.9], "state": "crouch", "motion": "leap"}, {"at": 0.5, "xy": [0.6, 0.9], "state": "land", "motion": "stop"}]
    assert CS.path_at(leap, 0.05, 2.0)["sy"] == 1.0 and CS.landing(leap, 1.05, 2.0) == 1.0                     # a crouch and a land drawing are not squashed again
    assert CS.path_at([dict(leap[0], state="sit"), leap[1]], 0.05, 2.0)["sy"] < 0.95                          # another drawing is
    fly = [{"at": 0.0, "xy": [0.2, 0.9], "state": "fly", "motion": "leap"}, {"at": 0.6, "xy": [0.7, 0.9], "state": "sit", "motion": "stop"}]
    assert CS.path_at(fly, 0.6, 2.0)["sx"] == 1.0 and CS.path_at([dict(fly[0], state="sit"), fly[1]], 0.6, 2.0)["sx"] > 1.05
    st = [{"at": 0.0, "xy": [0.5, 0.9], "state": "sit", "motion": "stop", "flip": True}]; assert CS.path_at(st, 1.0, 2.0)["dir"] == -1.0 and CS.path_at([dict(st[0], flip=False)], 1.0, 2.0)["dir"] == 1.0

@pytest.mark.parametrize("n", [1, 12, 28, 60])
def test_job81_a_text_of_up_to_three_lines_never_cut_at_the_largest_size(n):
    words = "WE ALL LIKE A GOOD WARM SOCK ON A COLD DAY BUT NOT THE GOAT WHO EATS THEM".split(); s = ""
    for w_ in words * 3:
        if len(s) >= n: break
        s = (s + " " + w_).strip()
    s = s[:n] if n == 1 else s; lines, px = CS.text_layout(s, 560.0, 300.0)
    assert 1 <= len(lines) <= 3 and " ".join(lines) == s and px > 0                                              # broken at spaces, never cut
    from whatifs import drawn as DR
    f = DR.font(px); assert all(f.getbbox(x)[2] - f.getbbox(x)[0] <= 560 * (1 - 2 * CS.TEXT_MARGIN) + 2 for x in lines) and len(lines) * px * CS.TEXT_LEAD <= 300 * (1 - 2 * CS.TEXT_MARGIN) + 1
    if n <= 12: assert CS.letters_px(px) >= CS.TEXT_LEAST

def test_job81_a_text_writes_itself_letter_by_letter_with_the_breaks_fixed_from_the_first_letter(tmp_path, monkeypatch):
    from PIL import ImageDraw
    calls = []; was = ImageDraw.ImageDraw.text; monkeypatch.setattr(ImageDraw.ImageDraw, "text", lambda self, xy, t, **k: (calls.append((tuple(round(v, 2) for v in xy), t)), was(self, xy, t, **k))[1])
    st = CS.Stage([], {}, clock(), None, 30); spr = np.zeros((300, 420, 4), np.uint8); s = "DO NOT EAT MY LAST SOCK"
    st.labelled(spr, s); full = [xy for xy, _ in calls]; assert len(full) in (2, 3)      # two lines in the film's own font, three in a machine's stand-in
    for n in (1, 5, 9, 14, 18):
        calls.clear(); st.labelled(spr, s, n=n); assert sum(len(t.replace(" ", "")) for _, t in calls) == n
        p = [xy for xy, _ in calls]; assert p == full[:len(p)]                                                 # each line where it stands from the first letter on

def test_job81_check_reports_letters_too_small_to_read():
    rs, c = CS.demo_scene81(); r = copy.deepcopy(rs); r[7]["props"][0]["scale"] = 0.4; r[7]["props"][0]["text"] = "a rule of sixty letters that no goat will ever read in a hurry"
    assert any("under 40" in f and f.startswith("row 7 ") for f in CS.check(r, c))
    r = copy.deepcopy(rs); r[7]["props"][0]["text"] = "NO GOATS"; assert CS.check(r, c) == []

def test_job81_a_face_shot_keeps_what_he_sees_in_the_picture_beside_the_head(tmp_path):
    for focus in ([0.86, 0.8], [0.1, 0.2], [0.5, 0.5], [0.95, 0.95]):
        for side in (1.0, -1.0):
            F = CS.face_focus(focus, (0.5 * CS.W, 0.4 * CS.H, 0.16 * CS.H), side); x, y = F["at"]
            assert 0 <= x <= CS.W and 0 <= y <= CS.H and not (abs(x - 0.5 * CS.W) < 0.16 * CS.H and abs(y - 0.4 * CS.H) < 0.16 * CS.H), (focus, side)
            M = np.vstack([F["M"], [0, 0, 1]]); assert np.allclose(M @ np.float32([focus[0] * CS.W, focus[1] * CS.H, 1]), [x, y, 1], atol=1e-2)
            for cx, cy in ((0, 0), (CS.W, CS.H)): pass
            lo = M @ np.float32([0, 0, 1]); hi = M @ np.float32([CS.W, CS.H, 1]); assert lo[0] <= 1e-3 and lo[1] <= 1e-3 and hi[0] >= CS.W - 1e-3 and hi[1] >= CS.H - 1e-3      # the place fills the frame
    rs, c, lib, pl = _scene81(tmp_path); st = CS.Stage(rs, pl, c, lib, 30); a, b = st.sp[1]; st.frame((a + b) // 2); F = st.last_focus; (hx, hy, hr), (x, y) = F["head"], F["at"]
    assert x > hx and not (abs(x - hx) < hr and abs(y - hy) < hr)                                                # he looks right: it stands right of the head

def test_job81_check_tells_the_truth():
    rs, c = CS.demo_scene81(); assert CS.check(rs, c) == [] and rs[0]["move"] == "" and rs[0]["thing"]["loop"]   # an empty move, a loop: no false report
    r = copy.deepcopy(rs); r[0]["who"][0].update(at=[0.3, 1.4], crop="waist", scale=2.0); assert CS.check(r, c) == []        # cut off at the feet on purpose
    r[0]["who"][0].pop("crop"); assert any("outside the frame" in f for f in CS.check(r, c))
    r = copy.deepcopy(rs); r[0]["who"][0]["scale"] = 0.7; assert any(f.startswith("row 0 ") and "speaks" in f and "65 per cent" in f for f in CS.check(r, c))
    r = copy.deepcopy(rs); r[0]["who"][0]["pose"] = "stand"; r[0]["beats"] = [{"at": 0.4, "who": 0, "face": "angry"}]; assert any("without a pose that has hands" in f for f in CS.check(r, c))
    r = copy.deepcopy(rs); r[3]["crop"] = r[4]["crop"] = r[5]["crop"]; r[4]["kind"] = "pair"; r[4]["who"] = copy.deepcopy(r[5]["who"]); r[4]["who"][0].pop("by"); r[4]["who"][0].pop("to"); r[4]["beats"] = [{"at": 0.4, "who": 0, "face": "sad"}]; r[4]["wants"] = "he must stop the goat"
    assert any("three shots running" in f for f in CS.check(r, c))
    for bad, why in (({"what": ""}, "holds nothing"), ({"what": "sign", "until": 2}, "until"), ({"what": "sign", "scale": 0}, "scale")):
        r = copy.deepcopy(rs); r[0]["who"][0]["holds"] = bad; assert any(why in f for f in CS.check(r, c)), why
    r = copy.deepcopy(rs); r[5]["who"][0]["by"] = "fly"; assert any("only \"leap\"" in f for f in CS.check(r, c))
    r = copy.deepcopy(rs); r[0]["thing"]["loop"]["states"] = ["a"]; assert any("no two states" in f for f in CS.check(r, c))
    r = copy.deepcopy(rs); r[4]["props"][0]["states"] = [{"at": 0.6, "state": "a"}, {"at": 0.2, "state": "b"}]; assert any("do not rise" in f for f in CS.check(r, c))
    r = copy.deepcopy(rs); r[1]["focus"] = [1.3, 0.2]; assert any("focus" in f for f in CS.check(r, c))
    assert CS.check(good(), clock()) == [] and not CS.job81(good())                                             # what was made before is checked as before

def test_job81_the_peak_memory_of_a_20_second_scene_with_a_library_of_60_drawings_of_1024_pixels(tmp_path):
    import time
    out = str(tmp_path / "m.mp4"); cmd = ["/usr/bin/time", "-v", sys.executable, "-m", "whatifs.comicshots", "memory", out] if os.path.exists("/usr/bin/time") else [sys.executable, "-m", "whatifs.comicshots", "memory", out]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); peak = 0
    def tree(pid):
        try: kids = open(f"/proc/{pid}/task/{pid}/children").read().split()
        except OSError: return []
        return [pid] + [q for k in kids for q in tree(int(k))]
    def rss(pid):
        try: return next(int(l.split()[1]) for l in open(f"/proc/{pid}/status") if l.startswith("VmRSS")) * 1024
        except (OSError, StopIteration): return 0
    while p.poll() is None: peak = max(peak, sum(rss(q) for q in tree(p.pid))); time.sleep(0.2)
    so, se = p.communicate(); assert p.returncode == 0, se[-2000:]
    m = [l for l in se.splitlines() if "Maximum resident set size" in l]; print(f"peak of the whole tree {peak / 2 ** 20:.0f} MB; /usr/bin/time: {m}")
    assert "library: 60 drawings" in so and peak < 800 * 2 ** 20, peak      # 723 MB measured on GitHub's machine (26 Dec); the smallest it runs on has 8 GB

def test_job81_python_m_demo81_makes_the_scene_with_six_strips(tmp_path):
    out = str(tmp_path / "s.mp4"); strips = str(tmp_path / "strips")
    r = subprocess.run([sys.executable, "-m", "whatifs.comicshots", "demo81", out, strips], capture_output=True, text=True, timeout=900, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert r.returncode == 0, r.stderr[-2000:]
    rs, c = CS.demo_scene81(); assert frames_of(out) == round(CS.end(c) * 30) and "check: no fault" in r.stdout and 19.5 <= CS.end(c) <= 20.5
    import cv2
    got = sorted(n for n in os.listdir(strips) if n.endswith(".png")); assert len(got) == 6 and all(cv2.imread(os.path.join(strips, n)).shape == (135, 8 * 240, 3) for n in got)

def test_job81_the_six_strips_are_kept_small():
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "DUET", "job81_strips"); ps = sorted(n for n in os.listdir(d) if n.endswith(".png"))
    assert len(ps) == 6 and all(os.path.getsize(os.path.join(d, n)) < 400_000 for n in ps)

def test_job81_the_scene_holds_what_the_job_asks():
    rs, c = CS.demo_scene81(); assert CS.check(rs, c) == []
    assert rs[0]["who"][0]["holds"]["text"] and rs[2]["camera"] == "jolt" and rs[2]["beats"][0]["pose"] == "hit"      # he holds a sign and writes on it; slaps it, the jolt on the slap
    assert rs[4]["thing"]["loop"] and rs[4]["props"][0]["states"] and rs[5]["who"][0]["by"] == "leap" and rs[5]["move"] == "freeze"      # a goat chews a thing that changes; he dives and freezes
    assert rs[5]["place_state"] != rs[6]["place_state"] and rs[1]["focus"] and "cake" not in json.dumps(rs) and "mouse" not in json.dumps(rs)

def test_job81_a_frame_on_one_processor_takes_at_most_0_12_s():
    whole, _ = CS.timing(8.0); assert whole <= 0.12, whole
