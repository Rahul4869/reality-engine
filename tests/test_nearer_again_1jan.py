"""THE ONE MORE TRY NEVER CUTS A CROWN, A HAT OR THE SCENE'S THING (paintalive._nearer over facewhole.crop), and where nothing can be cut the same picture never goes to the machine with the same words again. Drawn here, no key, no network, no machine."""
import hashlib

import cv2, numpy as np, pytest

from tests.test_lookfirst_31dec import Desk, flowing, shot      # noqa: F401 - flowing is a fixture
from whatifs import lookfirst as LF, paintalive as PA

W, H = 640, 360
RED = (40, 40, 220)      # the colour of what stands on the head


def head(path, x=.5, y=.45, r=.085, on=True):
    """A round head with eyes and brows, and something tall and red on it."""
    im = np.full((H, W, 3), (120, 90, 60), np.uint8); c, R = (round(x * W), round(y * H)), round(r * W)
    if on: cv2.rectangle(im, (c[0] - R, c[1] - round(2.1 * R)), (c[0] + R, c[1] - round(.8 * R)), RED, -1)
    cv2.circle(im, c, R, (150, 190, 235), -1)
    for s in (-1, 1): cv2.circle(im, (c[0] + s * R // 3, c[1]), max(2, R // 8), (20, 20, 20), -1); cv2.line(im, (c[0] + s * R // 2, c[1] - R // 3), (c[0] + s * R // 6, c[1] - R // 3), (20, 20, 20), 3)
    cv2.imwrite(str(path), im); return im


def red_rows(im): m = (im[..., 2] > 170) & (im[..., 1] < 90) & (im[..., 0] < 90); return m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()


FACE = lambda x, y, r=.085: [[x, y, r * W / H]]      # as the look names it: r in parts of the picture's height
VIEW = {"layers": [{"pic": "fields/a.png", "near": 0}]}


@pytest.mark.parametrize("y, said", [(.45, "a king in a tall red crown"), (.32, "a king in a tall red crown"), (.30, "a tall man in a red hat"), (.8, "a tall man in a red hat")])
def test_a_crown_and_a_hat_are_whole_in_the_nearer_picture(tmp_path, y, said):
    p = tmp_path / "a.png"; was = head(p, y=y); assert not red_rows(was); whole = PA._nearer(str(p), VIEW, said, FACE(.5, y), 1); now = cv2.imread(str(p))
    assert now.shape == was.shape and not red_rows(now), "the picture's edge goes through what is worn on the head"
    assert whole == bool((now == was).all())


def test_a_thing_no_colour_tells_keeps_the_picture_whole(tmp_path):
    p = tmp_path / "a.png"; was = head(p, on=False); assert PA._nearer(str(p), VIEW, "a man holds up a burning map", FACE(.5, .45), 1) is True and (cv2.imread(str(p)) == was).all()


def test_somebody_alone_in_the_middle_is_still_seen_nearer(tmp_path):
    p = tmp_path / "a.png"; was = head(p, r=.05, on=False); assert PA._nearer(str(p), VIEW, "a man in a blue coat leaps", FACE(.5, .45, .05), 1) is False and not (cv2.imread(str(p)) == was).all()


def test_somebody_the_look_did_not_name_keeps_the_picture_whole(tmp_path):
    p = tmp_path / "a.png"; was = head(p, r=.05, on=False); assert PA._nearer(str(p), VIEW, "two men leap", FACE(.5, .45, .05), 2) is True and PA._nearer(str(p), VIEW, "a man leaps") is True and (cv2.imread(str(p)) == was).all()


@pytest.mark.parametrize("xs, whole", [((.14, .78), False), ((.06, .95), True)])
def test_nobody_of_the_scene_is_left_out_of_the_nearer_picture(tmp_path, xs, whole):
    """Two people far from each other: the nearer picture holds both heads whole, or it is not made."""
    p = tmp_path / "a.png"; im = np.full((H, W, 3), (120, 90, 60), np.uint8); r = round(.05 * W)
    for x in xs: cv2.circle(im, (round(x * W), round(.45 * H)), r, RED, -1)
    cv2.imwrite(str(p), im); assert PA._nearer(str(p), VIEW, "two men run at each other", [[x, .45, .05 * W / H] for x in xs], 2) is whole
    now = cv2.imread(str(p)); n, _lab, st, _c = cv2.connectedComponentsWithStats(((now[..., 2] > 170) & (now[..., 1] < 90)).astype(np.uint8)); assert n == 3 and not red_rows(now) and (whole or st[1:, 2].min() > 2 * r)


def test_the_faces_come_from_the_look_at_this_painting():
    s = shot(1); painted = {"shots": [s], "fields": {"a": {"pic": "fields/a.png", "eyes": [[.3, .4, .1], [.6, .4, .1]]}, "b": {"pic": "fields/b.png", "eyes": [[.9, .9, .1]]}}}
    assert PA._faces_of(painted, (0, 0, VIEW)) == ([[.3, .4, .1], [.6, .4, .1]], 2) and PA._faces_of({"shots": [{}], "fields": {}}, (0, 0, VIEW)) == ([], 0)


def test_an_error_of_the_crop_leaves_the_picture_whole(tmp_path, monkeypatch):
    from whatifs import facewhole as FW
    p = tmp_path / "a.png"; was = head(p); monkeypatch.setattr(FW, "crop", lambda *a, **k: 1 / 0); assert PA._nearer(str(p), VIEW, "", FACE(.5, .45), 1) is True and (cv2.imread(str(p)) == was).all()


def test_the_crop_is_told_looks_clothes_what_is_worn_and_the_deed():
    s = shot(1); s["flow"].update(who=[{"name": "A", "called": "the old king", "look": "a white beard", "clothes": "a long robe"}], worn={"A": "a tin crown"}, goes=[{"at": 0, "does": "A lifts the lantern."}])
    said = PA._said_of({"shots": [s]}, (0, 0, VIEW), {"fields/a.png": ("", "a hall")})
    assert all(w in said for w in ("the old king", "a white beard", "a long robe", "a tin crown", "lifts the lantern")) and "a hall" not in said
    assert PA._said_of({"shots": [{}]}, (0, 0, VIEW), {"fields/a.png": ("", "a hall")}) == "a hall"


# ------------------------------------------------------------------ the whole picture once more
def asked_again(flowing, monkeypatch, whole, refused):      # noqa: F811
    """One scene's one more try after so many refused ways of telling it: (the jobs that went to the machine, the words of its first order)."""
    told = []; monkeypatch.setattr(PA, "_nearer", lambda path, x, said="", faces=(), people=0: told.append(said) or whole); p, s, wd = flowing(); first = Desk(wd); PA.order(p, s, wd, first.take, first.ask, room=9.0)
    name = PA.name_of(s["painted"]["plans"][1]); v = "v" + hashlib.sha256(name.encode()).hexdigest()[:10]; words = next(j["words"] for j in first.jobs if j["key"] == v); desk = Desk(wd)
    had = {"pics": {}, "views": {}, **({"refused": {v: "somebody vanishes"}, "ways": {"by": LF.sign(), v: refused}} if refused else {})}
    PA.order(p, s, wd, desk.take, desk.ask, had=had, instead={name}, room=9.0); assert told and "throws her whole weight" in told[0]
    assert all(j["key"] == "o" + v[1:] for j in desk.jobs); return desk.jobs, words


def test_the_same_picture_goes_with_other_words(flowing, monkeypatch):      # noqa: F811
    jobs, words = asked_again(flowing, monkeypatch, True, 1); assert jobs and jobs[0]["words"] != words


def test_the_same_picture_is_not_asked_for_when_every_way_was_refused(flowing, monkeypatch):      # noqa: F811
    jobs, _words = asked_again(flowing, monkeypatch, True, PA.WAYS); assert not jobs


def test_a_nearer_picture_starts_with_its_deed_again(flowing, monkeypatch):      # noqa: F811
    jobs, words = asked_again(flowing, monkeypatch, False, PA.WAYS); assert len(jobs) == 1 and jobs[0]["words"] == words


def test_the_same_picture_nobody_refused_keeps_its_words(flowing, monkeypatch):      # noqa: F811
    jobs, words = asked_again(flowing, monkeypatch, True, 0); assert len(jobs) == 1 and jobs[0]["words"] == words
