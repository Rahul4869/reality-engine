"""SMOOTH CLIPS: the free machine's clips go home at 60 pictures a second; when that fails the clip goes home as it was, and it is said. See docs/CURRENT/SYSTEM.md."""
import json, os
import cv2, numpy as np
from whatifs import cloud_motion as CM, cloud_smooth as CS, core, decided as DEC, freemotion as FM, paintalive as PA, paintlive as PL


def _write(path, n, fps, deed=8, step=1.0):
    """n grey pictures: still up to picture `deed`, then a square that goes `step` points a picture."""
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (192, 108))
    for k in range(n):
        f = np.full((108, 192, 3), 90, np.uint8); x = 10 + int(max(0, k - deed) * step); f[30:80, x:x + 40] = 240; w.write(f)
    w.release(); return str(path)


def test_sixty_from_twenty_four_is_as_long_and_shows_each_made_picture_once():
    at = CS.places(120, 60)
    assert len(at) == 300 and all(0 <= t < 1 for _i, t in at) and [at[k] for k in (0, 5, 10)] == [(0, 0.0), (2, 0.0), (4, 0.0)]      # every fifth picture is one of the clip's own, as it was
    moments = [i + t for i, t in at[:-3]]
    assert all(abs(b - a - 0.4) < 1e-6 for a, b in zip(moments, moments[1:])) and at[-1] == (119, 0.0)      # even steps to the last one, which then stands
    assert len({i + round(t, 3) for i, t in at[::2][:-2]}) == len(at[::2][:-2])      # a Short of 30 takes every second one: none twice


def test_a_sharpened_clip_is_counted_with_its_pictures_between():
    j = {"w": 832, "h": 480, "n": 121, "sharp": True}
    assert round(CM.take_s(j) - CM.take_s(dict(j, smooth=False)), 4) == round(CM.SMOOTH_S * 121 / CM.FPS, 4) and CM.take_s(dict(j, smooth=True)) == CM.take_s(j)
    assert CM.SMOOTH_S * 5 * CM.RATE < 0.003      # a 5 s clip costs so much more, at most


def test_what_fails_leaves_the_clip_as_it_was_and_says_so_once(monkeypatch):
    monkeypatch.setattr(CM, "HELD", {}); tried = []
    def broken(*a): tried.append(1); raise OSError("no file")
    monkeypatch.setattr(CS, "load", broken)
    v = [np.zeros((8, 8, 3), np.uint8)] * 5
    assert CM.smooth(v, v, 1.0) == (None, "not smoothed (OSError)") and CM.smooth(v, v, 1.0) == (None, "not smoothed (OSError)") and tried == [1]


def test_clips_that_cost_more_than_counted_end_the_in_betweens_of_the_start(monkeypatch):
    monkeypatch.setattr(CM, "HELD", {"between": object()}); clock = [0.0]
    def run(*a): clock[0] += took.pop(0); return ["x"], 0
    took = [1.1, 0.9, 1.3, 9.0]; monkeypatch.setattr(CS, "smooth", run); monkeypatch.setattr(CM.time, "time", lambda: clock[0])
    assert [CM.smooth([1], [1], 1.0) for _ in range(5)] == [(["x"], "")] * 4 + [(None, "not smoothed (slow)")]      # judged over three clips and more: one slow one alone ends nothing early


def test_the_take_that_goes_home_is_the_smooth_one_and_it_is_judged_as_it_was_made(monkeypatch, tmp_path):
    made = []
    monkeypatch.setattr(CM, "_mp4", lambda v, crf="12", fps=CM.FPS: made.append((len(v), fps)) or b"%d" % fps)
    monkeypatch.setattr(CM, "fault", lambda *a: "")
    got = CM._sift([1] * 9, None, {"n": 9, "kind": {}}, 0, str(tmp_path / "t.mp4"), None, [1] * 22)
    assert got["mp4"] == b"60" and open(tmp_path / "t.mp4", "rb").read() == b"24" and made == [(9, 24), (22, 60)]
    monkeypatch.setattr(CM, "fault", lambda *a: "flat")
    assert CM._sift([1] * 9, None, {"n": 9, "kind": {}}, 0, str(tmp_path / "t.mp4"), None, [1] * 22)["mp4"] == b"24"


def test_the_order_says_it_by_the_switch_and_the_net_goes_with_the_client(tmp_path, setting):
    assert core.DEFAULTS["SMOOTH_CLIPS_ON"][0] == "TRUE" and "SMOOTH_CLIPS_ON" in {e["id"] for e in DEC.load()}
    FM._lay(str(tmp_path)); assert os.path.isfile(tmp_path / "cloud_smooth.py")
    src = open(FM.__file__, encoding="utf-8").read(); assert '"smooth": S("SMOOTH_CLIPS_ON", bool)' in src
    alone = open(CS.__file__, encoding="utf-8").read(); assert "import whatifs" not in alone and "from whatifs" not in alone and "print(" not in alone


def test_the_film_reads_its_clip_as_it_goes_and_gets_the_same_pictures(tmp_path):
    p = _write(tmp_path / "c.mp4", 30, 60, deed=0, step=3)
    cap = cv2.VideoCapture(p); whole = []
    while True:
        ok, f = cap.read()
        if not ok: break
        whole.append(f)
    cap.release(); c = PL.Clip(p)
    assert len(c) == 30 and c.rate == 60
    for i in (0, 1, 1, 4, 12, 29, 3, 0, 29): assert np.array_equal(c[i], whole[i]), i


def test_a_smooth_clip_is_judged_like_the_clip_it_came_from(tmp_path):
    a = PA.read(_write(tmp_path / "a.mp4", 72, 24, deed=12, step=2)); b = PA.read(_write(tmp_path / "b.mp4", 180, 60, deed=30, step=0.8))
    assert a[0] == b[0] == "" and abs(a[1] - b[1]) < 0.05 and abs(a[2] - b[2]) < 0.1 and len(a[3]) == len(b[3])
    assert PA._smooth(str(tmp_path / "b.mp4")) and not PA._smooth(str(tmp_path / "a.mp4")) and not PA._smooth(str(tmp_path / "none.mp4"))


def test_the_films_record_says_how_many_moved_smoothly(monkeypatch):
    marks = []; monkeypatch.setattr(DEC, "mark", lambda *a, **k: marks.append(a))
    out = {"pics": {"a": {"pic": "fields/alive_p1.mp4", "smooth": True}}, "views": {"b": {"pic": "fields/alive_v2.mp4"}, "c": {"pic": "fields/alive_v3.mp4"}}}
    PA._said_smooth({"id": "F"}, out, {"p1", "v2"})
    assert out["smooth"] == {"made": 1, "rough": 1} and marks == [("SMOOTH_CLIPS_ON", "F", 1)]


def test_where_the_two_neighbours_do_not_agree_the_nearer_one_is_held(monkeypatch):
    class Jumps:
        def __init__(self, net, small, show): pass
        def between(self, items): return ["made"] * len(items), [0.9 if i == 1 else 0.02 for i, _t in items]      # a jump between the second and the third picture
    monkeypatch.setattr(CS, "Pairs", Jumps); monkeypatch.setattr(CS, "_u8", lambda x: x)
    out, held = CS.smooth(None, ["a", "b", "c", "d"], lot=3)
    assert out == ["a", "made", "made", "b", "c", "c", "made", "made", "d", "d"] and held == 2      # at the jump the one before, then the one after; never a blend of the two
