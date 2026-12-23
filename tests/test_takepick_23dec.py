"""FELTP (23 Dec 2026): code alone throws out the takes that are no take, and finds the second in which it happens. Every clip here is made up; no labelled take is in the repository."""
import csv, subprocess, sys
import cv2, numpy as np, pytest
from pathlib import Path
from whatifs import takepick as T

ROOT = Path(__file__).resolve().parents[1]
RNG = np.random.default_rng(5)
WALL = cv2.GaussianBlur(RNG.integers(0, 255, (900, 700, 3), np.uint8), (0, 0), 7); WALL = cv2.normalize(WALL, None, 0, 255, cv2.NORM_MINMAX)

def frame(zoom=1.0, dx=0.0, dy=0.0, wall=WALL):
    """One frame of a camera over the made-up wall."""
    return cv2.warpAffine(wall, np.float32([[zoom, 0, 90 - 350 * zoom + dx], [0, zoom, 160 - 450 * zoom + dy]]), (180, 320), flags=cv2.INTER_LINEAR)

def clip(path, frames, fps=24):
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (frames[0].shape[1], frames[0].shape[0]))
    for f in frames: w.write(f)
    w.release(); return str(path)

def grows(n=97, step=0.012): return [frame(1.0 + step * i) for i in range(n)]


HIM = cv2.cvtColor(np.uint8([[[8, 230, 230]]]), cv2.COLOR_HSV2BGR)[0, 0].tolist()
GREY = cv2.cvtColor(cv2.cvtColor(WALL, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
def flier(sizes, step=0.012):
    """A man in orange of these sizes before grey clouds that rush at the lens."""
    out = []
    for i, z in enumerate(sizes): f = frame(1.0 + step * i, wall=GREY); cv2.rectangle(f, (int(90 - z), int(160 - z)), (int(90 + z), int(160 + z)), HIM, -1); out.append(f)
    return out


def test_a_good_take_passes_and_its_second_lies_inside_the_margins(tmp_path):
    r = T.code(clip(tmp_path / "a.mp4", flier(np.linspace(10, 60, 97))), {"view": "medium", "way": "forward"})
    assert r["ok"] and r["why"] == [] and r["m"]["way"] > 0
    a, b = r["second"]; assert a >= T.HEAD / 24 and b <= (97 - T.TAIL) / 24 + 0.01 and 1.0 <= round(b - a, 2) <= 2.0

def test_a_take_that_is_none_is_broken_and_says_how(tmp_path):
    (tmp_path / "x.mp4").write_bytes(b"no film")
    for name, path in (("unreadable", str(tmp_path / "x.mp4")), ("unreadable", str(tmp_path / "gone.mp4")), ("frozen", clip(tmp_path / "f.mp4", [frame()] * 97)),
                       ("flat", clip(tmp_path / "g.mp4", [np.full((320, 180, 3), 90, np.uint8)] * 97)), ("short", clip(tmp_path / "s.mp4", grows(15)))):
        r = T.code(path, {}); assert not r["ok"] and r["why"] == ["broken"] and r["m"]["broken"] == name, (name, r)

def test_a_take_that_stands_still_in_the_part_the_cut_needs_is_still(tmp_path):
    p = clip(tmp_path / "s.mp4", grows(40) + [frame(1.0 + 0.012 * 39)] * 57)
    assert "still" in T.code(p, {"cut_s": 2.5})["why"]
    assert T.code(p, {"cut_s": 1.0})["ok"]                       # the moving second alone is fine: only what is cut counts

@pytest.mark.parametrize("view,way,step,wrong", [("own-eyes-down", "up", 0.012, True),
                                                  ("own-eyes-down", "up", -0.006, False), ("own-eyes-down", "down", -0.006, True), ("own-eyes-up", "up", 0.012, False), ("own-eyes-up", "down", 0.012, True)])
def test_the_wrong_way_out_of_his_own_eyes(tmp_path, view, way, step, wrong):
    r = T.code(clip(tmp_path / "w.mp4", [frame(1.7 + step * i) for i in range(97)]), {"view": view, "way": way}); assert ("wrong_way" in r["why"]) is wrong, r

@pytest.mark.parametrize("view", ["medium", "tiny-in-wide"])
@pytest.mark.parametrize("way,a,b,wrong", [("forward", 60, 12, True), ("forward", 12, 60, False), ("back", 60, 12, False), ("back", 12, 60, True)])
def test_the_wrong_way_at_the_lens_is_his_own_size_not_the_clouds(tmp_path, view, way, a, b, wrong):
    r = T.code(clip(tmp_path / "w.mp4", flier(np.linspace(a, b, 97))), {"view": view, "way": way}); assert ("wrong_way" in r["why"]) is wrong, r

@pytest.mark.parametrize("way,wrong", [("down", False), ("up", True)])
def test_the_wrong_way_of_a_body_before_a_wall(tmp_path, way, wrong):
    def at(i): f = frame(1.0, 0, -1.6 * i); f[90:230, 50:130] = WALL[300:440, 300:380]; return f      # the wall streams up behind him: he falls
    r = T.code(clip(tmp_path / "b.mp4", [at(i) for i in range(97)]), {"view": "medium", "way": way}); assert ("wrong_way" in r["why"]) is wrong, r

def test_a_way_nobody_can_see_is_said_never_held(tmp_path):
    p = clip(tmp_path / "a.mp4", grows())
    for k in ({"view": "extreme-close", "way": "in"}, {"view": "tiny-in-wide", "way": "up"}): r = T.code(p, k); assert r["ok"] and "wrong_way" in r["m"]["not_checked"]

def test_a_jump_is_cut_around_and_held_only_when_it_is_in_the_cut(tmp_path):
    other = cv2.flip(255 - WALL, 1); p = clip(tmp_path / "j.mp4", grows(50, 0.004) + [frame(1.0 + 0.004 * i, wall=other) for i in range(47)])
    r = T.code(p, {}); assert r["ok"] and r["m"]["jumps"] == [49] and not (r["second"][0] * 24 <= 49 < r["second"][1] * 24 - 1.01)
    assert "jump" in T.code(p, {"cut_s": 2.6})["why"]

def test_a_flash_of_lightning_is_no_jump(tmp_path):
    f = grows(97, 0.004); f[40] = np.full_like(f[40], 255); f[41] = cv2.addWeighted(f[41], 0.4, f[40], 0.6, 0); assert T.code(clip(tmp_path / "l.mp4", f), {"cut_s": 2.6})["m"]["jumps"] == []

def test_the_second_is_where_it_happens(tmp_path):
    z, v = 1.0, []
    for i in range(97): z += 0.02 if 48 <= i < 72 else 0.0015; v.append(frame(z))
    a, b = T.code(clip(tmp_path / "h.mp4", v), {})["second"]; assert min(b, 3.0) - max(a, 2.0) >= 0.9

def test_another_man_and_a_bleached_shirt(tmp_path, monkeypatch):
    him, other = np.eye(4)[0], np.eye(4)[1]; who = {"e": him}
    monkeypatch.setattr(T, "_tools", lambda: (1, 1)); monkeypatch.setattr(T, "_face", lambda f: ((150.0, 60.0, 90.0, 60.0), who["e"])); monkeypatch.setattr(T, "_ref", lambda p: (him, 10))
    hsv = cv2.cvtColor(np.uint8([[[10, 220, 220]]]), cv2.COLOR_HSV2BGR)[0, 0]
    def shirt(i, fade): f = frame(1.0 + 0.012 * i); f[60:160] = (f[60:160] * 0.15 + (hsv if not fade else np.array([225, 225, 225])) * 0.85).astype(np.uint8); return f
    good = clip(tmp_path / "g.mp4", [shirt(i, False) for i in range(97)]); pale = clip(tmp_path / "p.mp4", [shirt(i, i > 8) for i in range(97)])
    assert T.code(good, {"view": "medium"}, "ref")["ok"] and T.code(pale, {"view": "medium"}, "ref")["why"] == ["wrong_gear"]
    who["e"] = other; r = T.code(good, {"view": "medium"}, "ref"); assert r["why"] == ["wrong_man"]
    n = iter([him] * 7 + [other] * 9); monkeypatch.setattr(T, "_face", lambda f: ((150.0, 60.0, wide[0], 60.0), next(n)))
    wide = [90.0]; r = T.code(good, {"view": "medium"}, "ref"); assert r["why"] == ["wrong_man"] and r["m"]["same_man"] > 0.9 > r["m"]["same_man_end"]      # he turns into another by the end
    for w in (50.0, 350.0): n = iter([other] * 20); wide[0] = w; r = T.code(good, {"view": "medium"}, "ref"); assert r["ok"] and "wrong_man" in r["m"]["not_checked"]      # too small, too near: says nothing
    monkeypatch.setattr(T, "_face", lambda f: ((150.0, 60.0, 90.0, 60.0), other))
    assert T.code(good, {"view": "inside"}, "ref")["ok"]          # a face of glass is not asked
    assert T.code(good, {"view": "medium"})["ok"]                 # no reference, no question

def test_the_two_face_files_are_the_ones_named_and_can_be_read():
    import hashlib
    for name, sha in ((T.YUNET, "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"), (T.SFACE, "fb143eea07838aa532d1c95df5f69899974ea0140e1fba05e94204be13ed74ee")):
        assert hashlib.sha256((ROOT / "whatifs" / "data" / "faces" / name).read_bytes()).hexdigest() == sha
    assert T._tools() is not None and T._face(np.full((640, 360, 3), 90, np.uint8)) is None
    e = T._tools()[1].feature(np.full((112, 112, 3), 90, np.uint8)); assert e.size == 128

def test_without_the_face_files_it_says_not_checked(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "FACES", str(tmp_path)); r = T.choose([clip(tmp_path / "a.mp4", grows())], {"view": "medium"}, ref="none.jpg")
    assert r["i"] == 0 and r["each"][0]["m"]["not_checked"] == ["wrong_man", "wrong_gear"] and "not checked: wrong_gear, wrong_man" in r["why"]

def test_choose_takes_the_first_that_passes_and_asks_no_look(tmp_path, monkeypatch):
    bad, a, b = clip(tmp_path / "0.mp4", [frame()] * 97), clip(tmp_path / "1.mp4", grows()), clip(tmp_path / "2.mp4", grows(97, 0.013)); asked = []
    look = lambda ps, kind, ref: asked.append(list(ps)) or 1
    r = T.choose([bad, a, b], {}, None, look); assert T.look_proven() is False and r["i"] == 1 and len(r["each"]) == 3 and not asked
    r = T.choose([bad], {}); assert r["i"] is None and "broken" in r["why"]; assert T.choose([], {})["i"] is None
    monkeypatch.setattr(T, "look_proven", lambda: True); assert T.choose([bad, a, b], {}, None, look)["i"] == 2 and asked == [[a, b]]
    for wrong in (lambda *x: 7, lambda *x: None, lambda *x: 1 / 0): assert T.choose([bad, a, b], {}, None, wrong)["i"] == 1

def test_it_stands_alone_without_the_pipeline():
    r = subprocess.run([sys.executable, "-c", "import importlib.util as U, sys\ns = U.spec_from_file_location('takepick', sys.argv[1]); m = U.module_from_spec(s); s.loader.exec_module(m)\n"
                        "assert not [x for x in sys.modules if x.startswith('whatifs')]; assert m.choose([], {})['i'] is None", str(ROOT / "whatifs" / "takepick.py")], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr

def test_the_bars_are_the_rulings_own(): assert T.BARS == {"kept_out": 1 / 20, "caught": 0.70, "shots": 20} and T.CATCH == ("still", "wrong_way", "wrong_man", "broken_body")

def test_the_exam_counts_only_named_faults_and_is_void_when_small(tmp_path):
    (tmp_path / "clips").mkdir(); (tmp_path / "pictures").mkdir(); rows = []
    def put(name, shot, v, kept, fault, a="", b=""): clip(tmp_path / "clips" / name, v); rows.append([f"clips/{name}", shot, "", "", kept, a, b, fault, ""])
    put("c5_a_1.mp4", "a", grows(), "yes", "none", 1.0, 2.0); put("c5_b_1.mp4", "b", grows(), "yes", "none", 0.5, 3.4); put("c5_b_2.mp4", "b", [frame()] * 97, "no", "still"); put("c5_b_3.mp4", "b", grows(), "no", "none")
    with open(tmp_path / "LABELS.csv", "w", newline="\n", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow("file,shot,first_picture_of_the_clip,order_words,kept,used_from_s,used_to_s,fault,why".split(",")); w.writerows(rows)
    odd, even = T.exam(str(tmp_path), "odd"), T.exam(str(tmp_path))
    assert odd["clips"]["kept"] == [0, 1] and even["clips"]["kept"] == [0, 1] and even["clips"]["faults"]["still"] == [1, 1] and even["clips"]["caught"] == [1, 1] and even["clips"]["spares"] == [0, 1]
    assert even["clips"]["shots"] == 1 and even["said"].startswith("VOID") and even["clips"]["overlap"]["any"] == [1, 1]
