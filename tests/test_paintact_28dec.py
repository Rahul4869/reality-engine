"""PAINTED FIGURES ACT, THEY NEVER TREMBLE (28 Dec 2026): the held breath after an order, the motion law of a painted pose, and the refusal of shaking or fast-repeating movement on a being. See docs/CURRENT/SYSTEM.md."""
import json
import cv2, numpy as np, pytest
from whatifs import paintlive as PL, paintplan as PP, paintshot as PS, poses as PO

W, H, FPS = 480, 270, 60


def _pics(folder):
    back = np.full((H, W, 3), (70, 80, 100), np.uint8)
    for k in range(0, W, 24):
        back[:, k:k + 6] = (120, 110, 90)
    cv2.imwrite(str(folder / "back.png"), back)
    im = np.zeros((160, 160, 3), np.uint8); im[:] = (20, 220, 30)
    cv2.rectangle(im, (58, 14), (102, 58), (220, 190, 160), -1)
    cv2.rectangle(im, (44, 58), (116, 122), (40, 70, 220), -1)
    cv2.rectangle(im, (50, 122), (76, 158), (30, 50, 170), -1)
    cv2.rectangle(im, (84, 122), (110, 158), (30, 50, 170), -1)
    cv2.imwrite(str(folder / "man.png"), im)
    for name, box, c in (("a.png", (58, 40, 102, 158), (40, 60, 230)),
                         ("b.png", (54, 82, 106, 158), (230, 80, 40)),
                         ("c.png", (48, 60, 112, 158), (40, 200, 90))):
        q = np.zeros((160, 160, 3), np.uint8); q[:] = (20, 220, 30)
        cv2.rectangle(q, box[:2], box[2:], c, -1)
        cv2.imwrite(str(folder / name), q)


def _man(moves=()):
    return PS.living("man.png", green=1, breath=[.5, .56], moves=moves)


def _draw(P, folder):
    layers = PL.stage(P, str(folder))
    return lambda n: PL.draw(P, layers, n)


# ---------------------------------------------------------------- 1. the held breath

def test_held_freezes_the_whole_picture_and_old_tremble_is_read_as_held(tmp_path):
    _pics(tmp_path)
    place = PS.place("back.png", moves=[{"kind": "pull", "at": [.5, .5], "r": .6, "d": [.02, 0], "when": {"f": .5}}])
    man = PS.living("man.png", green=1, hair={"still": [[.3, .2], [.7, .2], [.7, .5], [.3, .5]]},
                    breath=[.5, .56])
    P = PS.film([place, PS.piece("sky"), man], secs=2, fps=FPS, camera={"push": [1.02, 1.1]}, held=.5)
    Q = PS.film([place, PS.piece("sky"), man], secs=2, fps=FPS, camera={"push": [1.02, 1.1]})
    old = dict(P, held=0, tremble=.5)
    f, g, fold = _draw(P, tmp_path), _draw(Q, tmp_path), _draw(old, tmp_path)
    assert np.array_equal(f(0), f(6)) and np.array_equal(f(6), f(18)), "the held breath moves"
    assert np.array_equal(f(0), f(29)) and np.array_equal(f(0), f(30)), "the picture jumps at the end of the hold"
    assert np.array_equal(f(45), g(30)), "after the hold the picture does not catch up"
    assert np.array_equal(f(60), g(60)) and np.array_equal(f(96), g(96)) and np.array_equal(f(119), g(119)), "after two breaths the picture is not on its words again, or the end is lost"
    assert np.array_equal(fold(18), f(18)) and np.array_equal(fold(36), f(36)), "old tremble is not read as held"
    shot = {"n": 1, "secs": 2, "camera": "still", "layers": [{"place": "back"}, {"alive": "man", "size": "whole", "at": "centre", "tremble": .5}]}
    files = {"back": {"pic": str(tmp_path / "back.png")},
             "man": {"pic": str(tmp_path / "man.png"), "ground": "green", "chest": [.5, .56], "hair": [.3, .2]}}
    for key in ("tremble", "held"):
        s = dict(shot, layers=[{"place": "back"}, {"alive": "man", "size": "whole", "at": "centre", key: .5}])
        s.pop("tremble", None) if key == "held" else None
        s[key] = .5
        plan = PP.plan(s, files)
        assert plan["held"] == .5 and "shake" not in json.dumps(plan)
        if key == "tremble":
            assert plan["held"] == .5


def test_papers_and_prompts_say_held_after_an_order():
    sheets = [
        {"id": "fig_keeper", "kind": "figure", "of": "keeper", "fields": [{"name": "keeper_stand", "text": "keeper standing"}, {"name": "keeper_laughs", "text": "keeper laughing"}]},
        {"id": "faces_keeper", "kind": "faces", "of": "keeper", "fields": [{"name": "keeper_face", "text": "keeper still face"}]},
        {"id": "place_shore", "kind": "place", "of": "shore", "fields": [{"name": "shore_as", "text": "shore as it is"}]},
    ]
    paper = [
        {"n": 1, "who": "keeper", "place": "shore", "say": "Open the door now.", "seen": "keeper laughs"},
        {"n": 2, "who": "keeper", "place": "shore", "say": "The night is quiet.", "seen": "keeper stands"},
    ]
    shots = [
        {"n": 1, "secs": 2, "layers": [{"place": "shore_as"}, {"poses": ["keeper_laughs", "keeper_stand"], "when": [0, 1]}], "camera": "push", "words": "keeper", "hits": []},
        {"n": 2, "secs": 2, "layers": [{"place": "shore_as"}, {"face": "keeper_face", "speaks": False}], "camera": "still", "words": "keeper", "hits": []},
    ]
    bad = PP.shot_faults(shots, paper, sheets)
    assert any("shot 2:" in f and "held" in f and "tremble" in f for f in bad), bad
    for key in ("held", "tremble"):
        good = json.loads(json.dumps(shots))
        good[1][key] = .5
        assert not any("shot 2:" in f and ("held" in f or "tremble" in f) for f in PP.shot_faults(good, paper, sheets))
    sys = PP.shots_system(sheets); clock_sys = PP._clock_system(sheets)
    for text in (sys, clock_sys):
        assert "held" in text and 'tremble": 0.5' not in text
    safe = PP._safe_shot(paper[1], sheets, follows_order=True)
    assert safe.get("held") == .5 and "tremble" not in safe


# ---------------------------------------------------------------- 3. shake and fast repeats refused

def _plan(moves, words=None):
    man = PS.living("man.png", green=1, moves=moves, breath=[.5, .5])
    P = PS.film([PS.place("back.png"), man], secs=2, fps=FPS)
    if words is not None:
        P["words"] = words
    return P


def test_shake_and_fast_repeating_turn_or_pull_on_a_being_are_refused():
    shake = {"kind": "pull", "at": [.5, .45], "r": .15, "d": [.004, 0], "when": {"shake": 1.0}}
    with pytest.raises(ValueError, match="shake"):
        PS.check(_plan([shake]))
    with pytest.raises(ValueError, match="once a second"):
        PS.check(_plan([{"kind": "pull", "at": [.5, .5], "r": .15, "d": [.004, 0], "when": {"f": 2.0}}]))
    with pytest.raises(ValueError, match="once a second"):
        PS.check(_plan([{"kind": "turn", "at": [.5, .5], "r": .15, "deg": 10, "when": {"f": 1.5}}]))
    allowed = PS.film([PS.place("back.png", moves=[{"kind": "pull", "at": [.5, .5], "r": .5, "d": [.02, 0], "when": {"f": 3.0}}]),
                       PS.living("man.png", green=1)], secs=2, fps=FPS)
    assert PS.check(allowed) is True
    fast_ok = _plan([{"kind": "pull", "at": [.5, .5], "r": .15, "d": [.004, 0], "when": {"f": 1.0}}])
    assert PS.check(fast_ok) is True
    raw = {"n": 1, "secs": 2, "camera": "still", "words": "keeper",
           "layers": [{"place": "back"}, {"alive": "man", "size": "whole", "at": "centre",
                                          "fields": [{"kind": "pull", "at": [.5, .5], "r": .15, "d": [.004, 0], "when": {"f": 3.0}}]}]}
    assert any("once a second" in f for f in PP._view_faults(raw, 1, {}, {}, {}, {}, {}, words=""))


def test_shiver_exception_needs_words_shoulders_once_and_at_most_06_seconds():
    def shiver(**k):
        f = {"kind": "pull", "at": [.5, .42], "r": .1, "d": [.004, 0], "when": {"shake": 1.0, "t0": .5, "t1": 1.0}}
        f.update(k)
        return _plan([f])
    assert PS.check(shiver(), words="He shivers with cold.") is True
    fears = shiver(); fears["words"] = "fear makes him shiver"
    assert PS.check(fears) is True
    with pytest.raises(ValueError, match="shake"):
        PS.check(shiver())
    with pytest.raises(ValueError, match="0.6"):
        PS.check(shiver(when={"shake": 1.0, "t0": .5, "t1": 1.2}), words="he is cold and shivers")
    with pytest.raises(ValueError, match="shoulders"):
        PS.check(shiver(at=[.5, .1], r=.3, when={"shake": 1.0, "t0": .5, "t1": 1.0}), words="he shivers with cold")
    two = PS.film([PS.place("back.png"), PS.living("man.png", green=1, moves=[
        {"kind": "pull", "at": [.5, .42], "r": .1, "d": [.004, 0], "when": {"shake": 1.0, "t0": .5, "t1": 1.0}},
        {"kind": "pull", "at": [.55, .42], "r": .1, "d": [.004, 0], "when": {"shake": 1.0, "t0": 1.0, "t1": 1.5}}])],
        secs=2, fps=FPS)
    with pytest.raises(ValueError, match="once"):
        PS.check(two, words="he shivers with cold")


# ---------------------------------------------------------------- 2. motion law and 4. measure

def _acting(folder, **k):
    L = {"poses": [{"pic": "a.png", "green": 1, "foot": [.5, .94], "to": [.25, .9], "size": .6},
                   {"pic": "b.png", "green": 1, "foot": [.5, .94], "to": [.7, .9], "size": .6, "t": 1.0, "take": .15, **k}]}
    return PO.Acts(L, str(folder), H, W)


def test_every_pose_change_winds_up_overshoots_and_settles_within_a_quarter_second(tmp_path):
    _pics(tmp_path)
    A = _acting(tmp_path)
    neg = [n for n in range(60) if A.where(n / FPS).u is None and A.where(n / FPS).lean < -1e-4]
    assert 3 <= len(neg) <= 5, neg
    P = PS.film([PS.place("back.png"),
                 PS.poses({"pic": "a.png", "green": 1, "foot": [.5, .94], "to": [.25, .9], "size": .6},
                          {"pic": "b.png", "green": 1, "foot": [.5, .94], "to": [.7, .9], "size": .6, "t": 1.0, "take": .15})],
                secs=2, fps=FPS, camera={"push": [1, 1]})
    f = _draw(P, tmp_path)
    def mid(t):
        im = f(round(t * FPS)).astype(int)
        m = (im[..., 0] > 170) & (im[..., 2] < 100)
        return float(np.where(m)[1].mean())
    final = mid(1.9)
    after = [mid(1.0 + k / FPS) for k in range(1, 24)]
    assert max(after) > final + .5, "no small overshoot"
    assert abs(mid(1.25) - final) < 0.5 and abs(mid(1.3) - final) < 0.5, "does not stand within a quarter second"
    assert abs(mid(1.25) - mid(1.9)) < 1e-6
    assert 1 <= sum(1 for n in range(120) if A.now(n / FPS).smear > 0) <= 2


def test_a_standing_figure_turns_at_most_three_times_a_second(tmp_path):
    _pics(tmp_path)
    P = PS.film([PS.place("back.png"),
                 PS.living("man.png", green=1, breath=[.5, .56],
                           hair={"still": [[.3, .2], [.7, .2], [.7, .5], [.3, .5]]})],
                secs=1, fps=FPS, camera={"push": [1, 1]})
    f = _draw(P, tmp_path)
    xy = []
    for n in range(FPS):
        im = f(n).astype(int)
        m = (np.abs(im[..., 0] - 70) + np.abs(im[..., 1] - 80) + np.abs(im[..., 2] - 100)) > 30
        y, x = np.where(m)
        xy.append((float(x.mean()), float(y.mean())))
    xy = np.array(xy)
    def turns(v):
        d = np.diff(v); nz = d[np.abs(d) > .05]
        return int(np.sum(np.sign(nz[1:]) != np.sign(nz[:-1]))) if len(nz) > 1 else 0
    assert max(turns(xy[:, 0]), turns(xy[:, 1])) <= 3, (turns(xy[:, 0]), turns(xy[:, 1]))


def test_a_held_shot_takes_no_cut_pose_change_or_hit_in_its_first_two_breaths():
    early = {"n": 2, "held": .5, "secs": 3, "layers": [{"poses": ["a", "b"], "when": [0, .7]}], "hits": [{"t": 10.4, "what": "x"}]}
    assert len(PP._held_faults(early, 2, 10.0)) == 1
    for bad in ({"hits": [{"t": 10.4, "what": "x"}], "layers": []}, {"hits": [], "layers": [{"poses": ["a", "b"], "when": [0, .7]}]},
                {"hits": [], "layers": [], "cuts": [{"secs": .8, "layers": []}, {"secs": 2.2, "layers": []}]}):
        assert PP._held_faults(dict(early, **bad), 2, 10.0), bad
    late = {"n": 2, "held": .5, "secs": 3, "layers": [{"poses": ["a", "b"]}], "hits": [{"t": 11.0, "what": "x"}]}
    assert PP._held_faults(late, 2, 10.0) == [] and PP._held_faults(dict(early, held=0), 2, 10.0) == []


def test_a_speaking_mouth_moves_and_the_shoulders_do_not(tmp_path):
    from whatifs import core; core.set_setting("PAINT_CONTACT_ON", "FALSE")      # the light and the shadow of a place are proved in test_paintseat_29dec; this one reads which pixels of the figure itself move
    _pics(tmp_path)
    im = cv2.imread(str(tmp_path / "man.png")); cv2.rectangle(im, (70, 38), (90, 43), (20, 20, 60), -1)
    cv2.imwrite(str(tmp_path / "talk.png"), im)
    files = {"back": {"pic": str(tmp_path / "back.png")}, "man": {"pic": str(tmp_path / "talk.png"), "ground": "green", "mouth": [.5, .25]}}
    shot = {"n": 1, "secs": 2, "camera": "still", "layers": [{"place": "back"}, {"face": "man", "speaks": True, "size": "whole", "at": "centre"}]}
    f = _draw(PP.plan(shot, files), tmp_path)
    a, b = f(int(.1 * FPS)).astype(int), f(int(.35 * FPS)).astype(int)
    changed = (np.abs(a - b).max(axis=2) > 40)
    body = (np.abs(a - np.array([40, 70, 220])).max(axis=2) < 30)
    assert changed.any(), "the speaking mouth stands still"
    rows = np.where(body.any(axis=1))[0]
    assert len(rows) and not changed[rows[0] + (rows[-1] - rows[0]) // 8:].any(), "the shoulders move with the mouth"
