"""JOB 85: the comic check for a film of our own stage (rec["drawer"] == "stage"). Every film is made here by numpy and ffmpeg (grey boxes), every word invented and trivial; offline, nothing paid."""
import json, subprocess

import numpy as np
import pytest

from whatifs import comiccheck as CC, stagerows as SR, stagewrite as ST

W, H, FPS, SHOT = 480, 270, 25, 2.0
N = int(SHOT * FPS)      # frames a shot


def row(i, on="hero", kind="scene", **kw):
    who = [] if kind == "insert" else [{"person": "hero", "spot": "left", "to_spot": None, "action": "talk", "target": None, "faces": "you", "face": "calm", "holds": None}]
    r = {"line": i, "word": 0, "kind": kind, "place": "kitchen", "set": "kitchen", "light": "day", "camera": {"view": ("front", "left")[i % 2], "on": on if who else "all", "size": "waist" if who else "thing", "move": "still"},
         "who": who, "things": [], "beats": [{"at": 0.6, "who": 0, "action": None, "face": "happy", "faces": None}] if who else [], "insert": {"what": "note", "text": "ONE RULE", "with": ""} if kind == "insert" else None, "wants": "he wants the cup", "sound": ""}
    r.update(kw); return r


def rec(rows=None, **kw):
    rows = rows or [row(i) for i in range(4)]; words, lines = [], []
    for i in range(len(rows)):
        lines.append({"first": len(words), "last": len(words) + 1, "who": "hero"}); words += [{"w": "a", "t0": i * SHOT, "t1": i * SHOT + 0.5}, {"w": "b", "t0": i * SHOT + 0.5, "t1": (i + 1) * SHOT}]
    people = {str(i): 0.01 for i, r in enumerate(rows) if r["who"]}
    return dict({"id": "SC0001", "drawer": "stage", "seconds": len(rows) * SHOT, "rows": rows, "lines": [{"say": "a b", "who": "hero", "place": r["place"]} for r in rows], "clock": {"words": words, "lines": lines},
                 "life": people, "inside": {i: {"hero": 1.0} for i in people}, "sounds": [], "missed": []}, **kw)


def picture(n, color=True):
    """Frame n: each shot its own ground, a box that walks."""
    i = n // N; g = np.empty((H, W, 3), np.uint8); g[:] = ((40, 60, 200), (200, 170, 40), (60, 190, 70), (190, 60, 180))[i % 4] if color else ((70,) * 3, (180,) * 3)[i % 2]
    x = 40 + (n * 5) % 300; g[100:150, x:x + 50] = 250 if not color else (0, 220, 255); g[180:220, x:x + 50] = 20 if not color else (200, 20, 20); return g


def make(path, frames):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anoisesrc=color=pink:sample_rate=48000:seed=7",
                          "-af", "loudnorm=I=-14:TP=-3:LRA=7", "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", str(path)], stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f.tobytes())
    p.stdin.close(); assert p.wait() == 0; return str(path)


@pytest.fixture(autouse=True)
def small(monkeypatch):
    monkeypatch.setattr(CC, "LENGTH_S", (1.0, 70.0)); monkeypatch.setattr(CC, "SIZE", f"{W}x{H}")


def check(tmp_path, r, frames, name="f.mp4"):
    out, m = CC.code_faults(make(tmp_path / name, frames), r); return out, m


def texts(out): return [f for f, _m in out]


BASE = lambda n=4 * N: [picture(k) for k in range(n)]


def test_the_clean_film_of_the_stage_has_no_fault(tmp_path):
    out, m = check(tmp_path, rec(), BASE()); assert out == [] and m["soft"] == [], (out, m["soft"])


# 1 cuts come from the paper
def test_a_camera_that_turns_fast_is_no_cut_and_a_row_that_was_not_drawn_is_found(tmp_path):
    frames = BASE()
    for k in range(N // 2, N): frames[k] = 255 - frames[k]      # a turn: the whole picture changes inside shot 0
    out, m = check(tmp_path, rec(), frames); assert m["changes"] == 3 and out == []
    frames = BASE()
    for k in range(N, 2 * N): frames[k] = picture(k % N)      # row 1 was never drawn: the picture of row 0 goes on
    frames[2 * N - 1] = picture(N - 1); got = texts(check(tmp_path, rec(), frames, "g.mp4")[0]); assert any("row 1 was not drawn" in f for f in got), got


def test_a_shot_over_4_5_s_and_fewer_than_17_changes_a_minute(tmp_path):
    r = rec([row(0), row(1)]); r["clock"]["words"][2]["t0"] = 6.0; r["clock"]["words"][3].update(t0=6.5, t1=8.0); r["clock"]["words"][1]["t1"] = 6.0
    frames = [picture(0 if k < 150 else N + k) for k in range(200)]; got = texts(check(tmp_path, r, frames)[0])
    assert any("row 0: the shot runs 6.0 s, over 4.5" in f for f in got) and any("picture changes" in f for f in got), got


# 2 frozen at 0.8 s; an insert may stand
def test_frozen_over_0_8_s_but_an_insert_may_stand_all_along(tmp_path):
    frames = BASE()
    for k in range(10, 36): frames[k] = frames[10]      # 1.04 s
    got = texts(check(tmp_path, rec(), frames)[0]); assert any("frozen" in f and "over 0.8" in f for f in got), got
    frames = BASE()
    for k in range(N, 2 * N): frames[k] = frames[N]
    r = rec([row(0), row(1, kind="insert"), row(2), row(3)]); out = texts(check(tmp_path, r, frames, "g.mp4")[0]); assert not [f for f in out if "frozen" in f or "still" in f], out


# 3 a dead figure behind a moving camera is found by the drawer's note
def test_nobody_moves_is_found_by_the_note_and_a_row_without_a_note_is_not_checked(tmp_path):
    r = rec(); r["life"] = {"0": 0.01, "1": 0.0005, "3": 0.01}
    out, _m = check(tmp_path, r, BASE()); assert [(f, m) for f, m in out] == [("at 2 s: nobody moves in row 1", {"scene": 0, "row": 1})]
    nc = CC.not_checked(r); assert any("nobody moves" in x and "row 2" in x for x in nc), nc
    assert not [x for x in CC.not_checked(rec()) if "row" in x]


# 4 no trembling edge is left out
def test_a_movement_at_the_very_edge_counts_for_the_stage(tmp_path):
    frames = []
    for k in range(4 * N):
        g = np.full((H, W, 3), (70, 180)[(k // N) % 2], np.uint8); g[0:9, (k * 17) % 400:(k * 17) % 400 + 60] = 255; frames.append(g)
    out = texts(check(tmp_path, rec(), frames)[0]); assert not [f for f in out if "frozen" in f], out


# 5 black or empty pictures
def test_six_black_frames_are_found_and_the_scene_is_named_and_drawn_again(tmp_path):
    r = rec([row(0), row(1), row(2, place="hall", set="hall"), row(3, place="hall", set="hall")])
    frames = BASE()
    for k in range(2 * N + 10, 2 * N + 16): frames[k] = np.zeros_like(frames[k])
    out = [x for x in check(tmp_path, r, frames)[0] if "black or empty" in x[0]]
    assert out == [("at 4 s: black or empty: the scene of row 2 is not drawn", {"scene": 2, "row": 2})], out


def test_one_colour_is_empty_but_not_in_an_insert_or_the_last_second(tmp_path):
    frames = BASE()
    for k in list(range(N + 5, N + 10)) + list(range(4 * N - 12, 4 * N)): frames[k] = np.full_like(frames[k], 128)
    out = texts(check(tmp_path, rec([row(0), row(1, kind="insert"), row(2), row(3)]), frames)[0]); assert not [f for f in out if "black or empty" in f], out
    frames = BASE()
    for k in range(5, 8): frames[k] = np.full_like(frames[k], 128)
    out = texts(check(tmp_path, rec(), frames, "g.mp4")[0]); assert any("black or empty: the scene of row 0" in f for f in out), out


# 6 strong colour: a note, it holds nothing
def test_a_grey_film_gets_a_soft_note_and_no_fault(tmp_path):
    out, m = check(tmp_path, rec(), [picture(k, color=False) for k in range(4 * N)]); assert out == [] and any("colour" in s for s in m["soft"]), (out, m["soft"])


# 7 the camera: stagewrite's own counts, soft
def test_the_camera_counts_are_stagewrites_and_hold_nothing(tmp_path, monkeypatch):
    r = rec([row(i, camera={"view": "front", "on": "hero", "size": "whole", "move": "push_in"}) for i in range(4)])
    seen = []; real = ST.count_faults; monkeypatch.setattr(ST, "count_faults", lambda *a, **k: seen.append(a) or real(*a, **k))
    out, m = check(tmp_path, r, BASE())
    assert seen and out == [] and all(any(w in s for s in m["soft"]) for w in ("camera move of the writer's", "are near", "same view and size")), (out, m["soft"])


def test_no_count_demands_an_insert_on_either_clock():
    r = rec([row(i) for i in range(12)]); lines = r["lines"]
    assert not any("no insert" in f or "without a card" in f for f in ST.count_faults(r["rows"], lines, clock=r["clock"]))
    assert not any("no insert" in f or "without a card" in f for f in ST.count_faults(r["rows"], lines))


# 8 face and hands in the picture
def test_the_one_the_camera_is_on_must_be_in_the_picture(tmp_path):
    r = rec(); r["inside"] = {"0": {"hero": 1.0}, "1": {"hero": 0.5}, "2": {"hero": 0.9}}
    out, _m = check(tmp_path, r, BASE()); assert out == [("at 2 s: row 1: hero is only 50 per cent inside the picture, under 90", {"scene": 0, "row": 1})], out
    assert any("in the picture" in x and "row 3" in x for x in CC.not_checked(r))


# 9 the words of an insert
def carded(path_frames, word, at, px=64):
    from PIL import Image, ImageDraw
    from whatifs import drawn as DR
    f = DR.font(px); x0, y0, x1, y1 = f.getbbox(word); im = Image.new("RGB", (x1 - x0 + 30, y1 - y0 + 30), (250, 250, 245)); ImageDraw.Draw(im).text((15 - x0, 15 - y0), word, font=f, fill=(20, 20, 20))
    a = np.asarray(im)[:, :, ::-1]; h, w = a.shape[:2]
    for k in at: path_frames[k][60:60 + h, 40:40 + w] = a
    return path_frames


def test_the_words_of_an_insert_are_read_and_their_size_is_the_notes(monkeypatch):
    seen = []; monkeypatch.setattr(CC, "_frame_at", lambda path, t: np.zeros((1080, 1920, 3), np.uint8))
    def read(frame, s, turns=(0,), most=260, least=20): seen.append(s); return {"found": s != "HIDDEN", "score": 0.9, "box": (0, 100, 200, 200), "px": 80, "contrast": 9.0}
    monkeypatch.setattr(CC, "read_words", read)
    ins = lambda i, what, text: row(i, kind="insert", insert={"what": what, "text": text, "with": ""})
    r = rec([ins(0, "number", "300 spoons"), ins(1, "clock", "9:41 too late"), ins(2, "note", "HIDDEN"), ins(3, "list", "first; second")])
    r["texts"] = {"3": {"text": "first; second", "px": 20}}
    got = [(i, f) for _t, i, f in CC.insert_faults("x", r["rows"], r["clock"], r["texts"])]
    assert "300" in seen and "too late" in seen and "first" in seen
    assert [i for i, f in got if "cannot be read" in f] == [2] and [i for i, f in got if "20 pixels high" in f] == [3], got


def test_the_words_on_a_real_frame_of_an_insert_are_read(tmp_path):
    r = rec([row(0), row(1, kind="insert"), row(2), row(3)])
    frames = carded(BASE(), "ONE RULE", range(N, 2 * N), px=40)
    r["texts"] = {"1": {"text": "ONE RULE", "px": 160}}
    assert not CC.insert_faults(make_big(tmp_path / "w.mp4", [np.repeat(np.repeat(f, 4, axis=0), 4, axis=1) for f in frames]), r["rows"], r["clock"], r["texts"])


def make_big(path, frames):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f.tobytes())
    p.stdin.close(); assert p.wait() == 0; return str(path)


# 10 the rows go to stagewrite's own check, not to comicshots'
def test_a_row_the_drawer_cannot_draw_is_a_fault(tmp_path):
    r = rec(); r["rows"][2]["who"][0]["spot"] = "roof"
    out, _m = check(tmp_path, r, BASE()); assert any(f.startswith("at 4 s: row 2: spot 'roof'") and m == {"scene": 0, "row": 2} for f, m in out), out


def test_without_the_word_stage_the_limits_are_todays(tmp_path):
    path = make(tmp_path / "f.mp4", BASE()); r = rec(); r.pop("drawer")
    assert CC.FROZEN_S == 1.5 and CC.EDGE == 0.04
    assert "soft" not in CC.code_faults(path, dict(r, rows=[{"line": i, "word": 0, "kind": "pair", "place": "a"} for i in range(4)]))[1]
