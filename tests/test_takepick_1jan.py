"""The sorter of machine-made clips (whatifs/takepick.py): what it must throw out and what it must let through, on small clips drawn here. The real takes it was measured on are in no repository; the counts stand
in the file's own head."""
import cv2, numpy as np, pytest
from whatifs import takepick as TP

W, H, FPS = 320, 180, 24
SKIN, CLOTH, WHITE, INK = (140, 190, 240), (30, 170, 220), (250, 250, 250), (25, 20, 20)
SITS = "The girl on her crate looks up at the giant and chews."


def _place(seed=3):
    """A painted place: many small things with dark lines, nothing skin-coloured, nothing white."""
    r = np.random.default_rng(seed); f = np.full((H, W, 3), (90, 50, 20), np.uint8)
    for _ in range(90):
        x, y, w, h = (int(r.integers(0, k)) for k in (W, H, 30, 18)); c = tuple(int(k) for k in r.integers(20, 120, 3)); cv2.rectangle(f, (x, y), (x + w + 4, y + h + 4), c, -1); cv2.rectangle(f, (x, y), (x + w + 4, y + h + 4), INK, 1)
    return f

def _man(f, x, y, r=13, face=SKIN):
    """Somebody with a round head; y = the middle of the head."""
    cv2.ellipse(f, (x, y + 2 * r), (r, int(1.3 * r)), 0, 0, 360, CLOTH, -1); cv2.circle(f, (x, y), r, face, -1, cv2.LINE_AA); cv2.circle(f, (x, y), r, INK, 1, cv2.LINE_AA)
    for d in (-4, 4): cv2.circle(f, (x + d, y), 1, INK, -1)

def _clip(tmp_path, draw, n=72, place=None):
    """draw(frame, k) paints picture k; a small wave always moves in the corner."""
    p = str(tmp_path / "t.mp4"); wr = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H)); base = _place() if place is None else place
    for k in range(n):
        f = base.copy(); cv2.ellipse(f, (40 + k, 150), (26, 12), 0, 0, 360, (200, 120, 40), -1); g = draw(f, k); wr.write(g if isinstance(g, np.ndarray) else f)
    wr.release(); return p

def _up(k, a=24, b=36): return min(1.0, max(0.0, (k - a) / (b - a)))      # 0 before picture a, 1 after picture b


# ------------------------------------------------------------------ what it throws out
def test_a_clip_in_which_nothing_moves(tmp_path):
    still = _place(); r = TP.code(_clip(tmp_path, lambda f, k: still), {}); assert r["ok"] is False and r["why"] == ["still"]


def test_a_cut_to_another_picture(tmp_path):
    other = 255 - _place(9); r = TP.code(_clip(tmp_path, lambda f, k: other if k >= 40 else None), {})
    assert r["ok"] is False and r["why"] == ["cut"] and r["good_s"] == pytest.approx(40 / FPS, abs=0.05)


def _stands(tmp_path, by=26, **k): return _clip(tmp_path, lambda f, i: (_man(f, 90, 80), _man(f, 230, 90 - round(by * _up(i)))), **k)

def test_somebody_who_stands_up_though_nobody_ordered_it(tmp_path):
    r = TP.code(_stands(tmp_path), {"words": SITS}); assert r["ok"] is False and r["why"] == ["somebody stands up"] and 0.9 <= r["good_s"] <= 1.4
    assert TP.code(_stands(tmp_path), {"stays": True})["ok"] is False


def _field(f, x=200, y=40, text="O H ?"):
    cv2.rectangle(f, (x, y), (x + 64, y + 30), WHITE, -1); cv2.rectangle(f, (x, y), (x + 64, y + 30), INK, 2); cv2.putText(f, text, (x + 7, y + 21), cv2.FONT_HERSHEY_SIMPLEX, 0.5, INK, 2)

def test_a_bubble_with_letters(tmp_path):
    r = TP.code(_clip(tmp_path, lambda f, k: _field(f) if 30 <= k < 60 else None), {}); assert r["ok"] is False and r["why"] == ["letters"] and 1.1 <= r["good_s"] <= 1.5


def _vest(f, x=170, y=100): cv2.rectangle(f, (x, y), (x + 70, y + 34), (150, 200, 235), -1); cv2.rectangle(f, (x, y), (x + 70, y + 34), INK, 1)

def test_something_painted_that_is_gone_is_told_to_whoever_looks_next_and_is_never_a_no(tmp_path):
    base = _place(); drawn = base.copy(); _vest(drawn)
    def gone(f, k): return None if k < 24 else np.where(np.all(f == drawn, 2, keepdims=True), base, f)
    p = _clip(tmp_path, gone, place=drawn); r = TP.code(p, {"words": SITS}); assert r["ok"] is True and len(r["why"]) == 1 and r["why"][0].startswith("something painted seems gone from 1.") and r["why"][0].endswith("(middle)")
    for w in ("The vest slips off and sinks.", "He takes off the vest.", ""): assert TP.code(p, {"words": w}) == {"ok": True, "why": [], "good_s": 3.0}, w      # the order took it away, or nobody knows


# ------------------------------------------------------------------ what it lets through
def test_what_is_hidden_for_a_moment_or_moves_a_little_is_not_gone(tmp_path):
    def hidden(f, k): _vest(f); cv2.rectangle(f, (6 * k - 90, 90), (6 * k - 10, 150), (40, 90, 60), -1)
    def moved(f, k): _vest(f, 170 + round(10 * _up(k)), 100 + round(4 * np.sin(k / 4)))
    for d in (hidden, moved): assert TP.code(_clip(tmp_path, d), {"words": SITS}) == {"ok": True, "why": [], "good_s": 3.0}


def test_a_hand_that_goes_up_is_nobody_standing_up(tmp_path):
    hand = lambda f, k: (cv2.circle(f, (230, 100 - round(30 * _up(k))), 13, SKIN, -1), _man(f, 90, 80)); assert TP.code(_clip(tmp_path, hand), {"words": SITS})["ok"] is True


def test_a_rise_that_was_ordered_or_that_nobody_can_judge_goes_through(tmp_path):
    p = _stands(tmp_path)
    for w in ("The girl stands up on her crate.", "She gets to her feet.", "He rises slowly.", "She climbs on the crate.", "He pushes himself up from the planks.", "The man straightens up to his full height."): assert TP.code(p, {"words": w})["ok"] is True, w
    r = TP.code(p, {}); assert r["ok"] is True and r["why"] == ["a head goes up, no order to hold it against"] and r["good_s"] > 0.9      # doubt is a yes with a word


def test_a_hop_a_nod_and_a_step_nearer_go_through(tmp_path):
    hop = lambda f, k: _man(f, 230, 90 - round(26 * np.sin(np.pi * min(1, max(0, (k - 20) / 24))))); near = lambda f, k: _man(f, 230, 100 - round(20 * _up(k)), 13 + round(9 * _up(k))); nod = lambda f, k: _man(f, 230 + k // 6, 90 + round(4 * np.sin(k / 5)))
    for d in (hop, near, nod): assert TP.code(_clip(tmp_path, d), {"words": SITS}) == {"ok": True, "why": [], "good_s": 3.0}


def test_a_camera_that_sinks_is_nobody_standing_up(tmp_path):
    def pan(f, k): _man(f, 90, 80); _man(f, 230, 90); return np.roll(f, -round(24 * _up(k)), 0)
    assert TP.code(_clip(tmp_path, pan), {"words": SITS})["ok"] is True


def test_light_and_a_flash_and_great_water_go_through(tmp_path):
    def bolt(f, k):
        _man(f, 90, 80)
        if 30 <= k < 44: cv2.line(f, (200, 0), (170, 120), (255, 240, 200), 16); return cv2.convertScaleAbs(f, alpha=1.0, beta=20)
    def wave(f, k): _man(f, 90, 80); cv2.ellipse(f, (240, 180), (70, round(150 * _up(k, 12, 50))), 0, 180, 360, (250, 235, 210), -1)
    def dusk(f, k): return cv2.convertScaleAbs(f, alpha=1 - 0.6 * _up(k, 10, 60))
    for d, w in ((bolt, SITS), (dusk, SITS), (wave, "A great wave rushes up behind him.")): assert TP.code(_clip(tmp_path, d), {"words": w})["ok"] is True


def test_an_empty_plate_a_passing_sign_and_a_sign_that_was_painted_go_through(tmp_path):
    sign = _place(); _field(sign)
    for d, place in ((lambda f, k: _field(f, text="") if k > 30 else None, None), (lambda f, k: _field(f, x=4 + 6 * (k - 20)) if 20 <= k < 60 else None, None), (lambda f, k: None, sign)): assert TP.code(_clip(tmp_path, d, place=place), {"words": SITS})["ok"] is True


def test_a_file_that_cannot_be_read_is_not_thrown_out(tmp_path):
    p = tmp_path / "t.mp4"; p.write_bytes(b"no clip"); assert TP.code(str(p), {}) == {"ok": True, "why": ["not read"], "good_s": 0.0}      # a reader that lacks a codec would throw out every take


def test_it_needs_nothing_of_the_pipeline_and_its_lines_are_the_desks():
    """It runs alone on the clip machine; what it calls still or cut is what the desk would refuse at home by the same numbers."""
    import ast
    from whatifs import paintalive as PA
    said = {(a.name if isinstance(n, ast.Import) else n.module) for n in ast.walk(ast.parse(open(TP.__file__, encoding="utf-8").read())) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    assert said == {"re", "cv2", "numpy", "__future__"} and (TP.STILL, TP.CUT) == (PA.STILL, PA.CUT)


def test_the_machine_hands_the_sorter_the_order_so_that_it_can_hold_the_take_against_it(tmp_path, monkeypatch):
    from whatifs import cloud_motion as CM
    import sys
    monkeypatch.setitem(sys.modules, "takepick", TP); monkeypatch.setattr(CM, "fault", lambda *a: ""); mp4 = open(_stands(tmp_path), "rb").read(); monkeypatch.setattr(CM, "_mp4", lambda *a, **k: mp4)
    sift = lambda words: CM._sift([1] * 9, None, {"n": 9, "kind": {}, "words": words}, 0, str(tmp_path / "t.mp4"))
    assert sift(SITS)["ok"] is False and sift(SITS)["why"] == ["somebody stands up"] and sift("The girl stands up on her crate.")["ok"] is True
