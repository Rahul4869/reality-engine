"""1 January 2027, order 10: what a viewer meets in the first seconds and in the telling: light enough for a phone in daylight, room where a love or a dread needs it, a giant who sounds like one. Nothing here holds a film."""
import copy, os
import cv2
import numpy as np
import pytest

from whatifs import finish as FIN, paintfilm as PF


def _night(mean=.10, seed=0):
    """A dark scene with true black ink in it, blue green red, 0 to 255."""
    rng = np.random.default_rng(seed); a = np.clip(cv2.GaussianBlur(rng.normal(0, 1, (90, 160)), (0, 0), 6), -.2, .2); a = (a - a.min()) / (a.max() - a.min()); a = a / a.mean() * mean; a[:, :10] = .008
    return (np.clip(np.stack([a * 1.25, a, a * .85], -1), 0, 1) * 255).astype(np.uint8)


def _through(pic, least):
    """(mean, the darkest hundredth) of a picture as it leaves its cube, of 255."""
    text, _g = FIN.cube([pic] * 8, least); C = np.array([list(map(float, l.split())) for l in text.splitlines()[1:]]).reshape(33, 33, 33, 3); i = np.rint(pic[..., ::-1] / 255 * 32).astype(int)
    y = C[i[..., 2], i[..., 1], i[..., 0]] @ FIN._luma() * 255; return float(y.mean()), float(np.percentile(y, 1))


# ------------------------------------------------------------------ (3) the first seconds are light enough
@pytest.mark.parametrize("mean", [.08, .12, .2])
@pytest.mark.parametrize("least", [FIN.LEAST, FIN.LEAST_DARK])
def test_the_first_seconds_are_readable_and_black_stays_black(mean, least):
    got, black = _through(_night(mean), least); assert got >= least - 5 and black < FIN.BLACK      # the cube's 33 steps a side: 5 of 255
    assert FIN.LEAST == 85 and FIN.LEAST_DARK == 65 and FIN.BLACK == 12


def test_a_scene_that_is_light_enough_and_every_later_one_keep_their_cube():
    bright = _night(.45); assert FIN.cube([bright] * 8, 85) == FIN.cube([bright] * 8) and FIN.cube([_night()] * 8, 0) == FIN.cube([_night()] * 8)


def test_the_light_belongs_to_the_first_fifteen_seconds_and_to_the_films_kind(setting):
    setting("PAINT_FINISH_ON", "TRUE"); P = {"layers": [{"pic": "a.png"}]}; plans = [dict(P), dict(P), dict(P), {}]; starts = [0, 14.9, 15.0, 3]
    assert [q.get("light") for q in FIN.first_light(plans, starts, {})] == [85, 85, None, None] and "light" not in plans[0]
    for kind, want in (("UNCANNY", 65), ("MYSTERY", 65), ("LOVE", 85)): assert FIN.first_light(plans, starts, {"paper": {"tell_kind": kind}})[0]["light"] == want
    setting("PAINT_FINISH_ON", "FALSE"); assert FIN.first_light(plans, starts, {}) == plans


def test_a_film_begun_before_goes_on_and_the_light_stands_in_the_pieces_name(setting, tmp_path):
    from tests.test_powerword_1jan import _flow_film
    setting("PAINT_FINISH_ON", "TRUE"); s, v = _flow_film(); segs = PF.segments(s, v)      # a paper and paintings of before: nothing of today is written in it
    assert segs and all((g["plan"].get("light") == 85) == (g["start_s"] < 15) for g in segs if g["plan"].get("layers"))
    old = copy.deepcopy(segs[0]); old["plan"].pop("light", None); assert PF.segment_name(old, 0) != PF.segment_name(segs[0], 0)      # drawn anew, never a dark piece under the light one's name


def test_a_dark_first_scene_is_really_drawn_lighter(setting, tmp_path):
    from whatifs import paintshot as PS
    setting("PAINT_FINISH_ON", "TRUE"); cv2.imwrite(str(tmp_path / "a.png"), cv2.resize(_night(.08), (640, 360))); plan = PS.film([PS.place("a.png")], secs=.4, camera={"push": [1, 1]}, w=640, h=360, fps=30); got = []
    for light in ({}, {"light": 85}):
        d = str(tmp_path / f"{len(light)}.mp4"); PF._draw_segment({"plan": {**plan, **light}, "from": 0, "shot_from": 0, "frames": 6, "fps": 30, "shot": 0}, d, str(tmp_path)); cap = cv2.VideoCapture(d); ok, f = cap.read(); cap.release(); assert ok; got.append(f.mean())
    assert got[1] >= 80 and got[1] > got[0] + 10
