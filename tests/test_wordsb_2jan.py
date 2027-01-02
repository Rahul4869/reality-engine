"""The words of the second round (2 Jan 2027): the scene order, the rule on a thing, second poses of a long film, a quiet blink, the quiet round the greatest line. No network, no key."""
import os

import cv2, numpy as np

from whatifs import breath as BR, core, facewhole as FW, flowplan as FP, paintbuy as PB, paintletters as LT, recipes as R, wholedraw as WD


def test_the_scene_order_says_the_six_rules_and_stays_in_its_length():
    for said in ("A wonder: it happens, the empty place, the impossible.", "Told distances never change.", "painted stopped in mid-air, thrown or hanging", "the named seen on their word, that very thing painted", "A posture holds till words move it.",
                 'has its own picture, as "seen" plans it: a new angle, a deed; never one face.', "No lettering but one rule of the story", "three words at most, 'IN CAPITALS'"):
        assert said in FP.ORDER, said
    assert len(FP.ORDER) <= 4900 and "full to its own edges" in FP.order({"flow": True, "layout": "grid", "fields": [{"name": "flow_s001", "text": "A gate."}]})      # the opening pictures are painted whole


def test_the_painter_lets_the_rules_words_through_and_no_others():
    def sheet(text): return {"flow": True, "layout": "grid", "people": [], "fields": [{"name": "flow_s001", "text": text}]}
    plain = FP.order(sheet("A gate at night. Seen close.")); ruled = FP.order(sheet("A gate with a sign, 'NO SINGING'. Seen close. the tall woman's hand"))
    assert plain.endswith(FP.NONE) and ruled.endswith(FP.SIGNED) and "No text" not in ruled
    assert FP.order(sheet("A board, 'THIS ONE IS FAR TOO LONG'.")).endswith(FP.NONE)
    assert "three at most, on a sign, note or clock" in LT.ASK


def _scenes(n):
    return [{"n": k, "t0": 5.0 * (k - 1), "secs": 5.0, "who": ["N"], "goes": [{"at": 0.0, "does": "The tall woman pulls the rope hard."}]} for k in range(1, n + 1)]


def test_a_film_over_nine_minutes_has_12_second_poses_and_four_in_its_first_minute(setting):
    setting("MOVERS", "own")
    assert FP.second_poses() == 8 and FP.second_poses(540) == 8 and FP.second_poses(541) == 12
    assert FP.second_fields(FP.scenes_n(500)) == 8 and FP.second_fields(FP.scenes_n(600)) == 12
    S = _scenes(120)
    for s in S[60:90]: s["power"] = "great"      # the strongest deeds stand late
    got = FP.reserved(S, 12)
    assert len(got) == 12 and sum(S[n - 1]["t0"] < 30 for n in got) >= 2 and sum(S[n - 1]["t0"] < 60 for n in got) >= 4
    setting("SECOND_POSES_FILM", "0"); assert FP.second_poses(600) == 0


def _style():
    return cv2.imread(os.path.join(PB.STYLE_DIR, "flow.jpg"))


def test_natural_eyes_are_shut_only_where_both_are_surely_found():
    im = _style(); E = FW.natural(im); assert len(E) == 2
    got = WD.shut(im, []); assert got is not None
    changed = np.abs(got.astype(int) - im).max(2) > 12; ys, xs = np.nonzero(changed)
    assert len(ys) and all(min(abs(x - e[0]) / (2 * e[2] + 6) + abs(y - e[1]) / (2 * e[3] + 6) for e in E) < 2 for x, y in zip(xs, ys))      # nothing but the eyes
    assert FW.natural(np.full((360, 640, 3), 120, np.uint8)) == [] and WD.shut(np.full((360, 640, 3), 120, np.uint8), []) is None


def test_a_close_face_that_stands_over_two_seconds_blinks_once_in_its_view():
    head = [{"who": "a", "at": [.5, .45], "r": .18}]
    for seed in range(6):
        shots = [{"cam": [[0, .5, .5, 1.0, 0, "io"]], "blink": [], "hits": []} for _ in range(3)]
        R._schedule_blinks(shots, [0.0, 2.6, 5.2], [2.6, 2.6, 1.4], head, 16 / 9, seed)
        assert shots[0]["blink"] and shots[1]["blink"], shots


def test_the_quiet_round_the_greatest_line_is_half_a_second_and_the_clock_moves_with_it():
    sr = 8000; wave = np.ones(sr * 4, np.float32)
    def unit(i, a): return {"line": i, "start": a, "end": a + 1.0, "words": [{"w": "word.", "s": a, "e": a + 1.0}]}
    units = [unit(0, 0.0), unit(1, 1.25), unit(2, 2.5)]
    y, u, alone, still = BR.greatest_quiet(wave, units, [{}, {"climax": True}, {}], sr, [[2, 2.4, 2.5]])
    assert u[1]["words"][0]["s"] == 1.5 and u[2]["words"][0]["s"] == 3.0 and len(y) == len(wave) + sr // 2
    assert still == [[1.0, 1.5], [2.5, 3.0]] and alone == [[2, 2.9, 3.0]] and not y[int(1.2 * sr):int(1.3 * sr)].any()
    assert BR.greatest_quiet(wave, units, [{}, {}, {}], sr)[3] == []


def test_the_mouth_is_shut_between_the_words_and_the_music_dips_round_the_greatest_line():
    from whatifs import comicfilm as CF, ownfilm as OF
    v = {"units": [{"who": "", "words": [{"w": "No.", "s": 0.0, "e": 0.5}, {"w": "Go.", "s": 1.0, "e": 1.5}]}]}
    got = OF.scene_of({"painted": {"shots": [{"t0": 0.0}]}}, v, 0, {"secs": 2.0}, (np.full(16000, .5, np.float32), 8000))["voice"]
    assert got[:12].strip("0") and set(got[15:22]) == {"0"} and got[26:34].strip("0")
    g = CF._gap_gain({"words": [{"w": "a", "t0": 0.0, "t1": 1.0}, {"w": "b", "t0": 2.0, "t1": 3.0}], "still": [[1.0, 2.0]]}, (), 3000, 1000)
    assert g[1500] == 1.0


def test_the_drawing_blinks_once_and_only_in_a_view_over_two_seconds(tmp_path, monkeypatch):
    cv2.imwrite(str(tmp_path / "p.jpg"), _style()); D = WD.Drawing(str(tmp_path), "p.jpg", [], 320, 180, 12, None); asked = []
    monkeypatch.setattr(WD, "depth_of", lambda im, w: np.zeros((540, 960), np.float32)); monkeypatch.setattr(D, "sharp", lambda im: im); real = D.pic
    monkeypatch.setattr(D, "pic", lambda k, shut_=False: asked.append(shut_) or real(k, shut_))
    shot = {"at": 0, "cam": [[0, .5, .5, 1.1, 0, "io"]], "blink": [.5, 1.5]}
    for n, N, shut in ((6, 36, True), (18, 36, False), (6, 20, False)): asked.clear(); D.frame(shot, n, N); assert asked[0] == shut, (n, N)
