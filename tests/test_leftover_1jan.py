"""1 Jan 2027: a thing that was badly painted out never stands in a film: its piece comes from a clean painting of the same place, else the camera keeps off it. Paintings drawn here; nothing is asked or bought."""
import os
import cv2, numpy as np, pytest
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing, shot      # noqa: F401 - a fixture
from tests.test_ownfilm_2jan import film      # noqa: F401 - a fixture
from whatifs import leftover as LO, ownfilm as OF, ownmove as OM, recipes as R

SPOT = [.5, .3, .08]


def sky(bird=False, ghost=False, other=False, man=.2):
    """A sunset with clouds, a man at the left; with a bird before it, or with the bird badly painted out."""
    h, w = 540, 960; y = np.mgrid[0:h, 0:w][0].astype(np.float32)[..., None]; im = np.uint8(np.float32([150, 90, 130]) * (1 - y / h) + np.float32([90, 140, 240]) * (y / h)); im = im[::-1].copy() if other else im; rs = np.random.RandomState(5 if other else 2)
    for _ in range(60): cv2.ellipse(im, (int(rs.randint(0, w)), int(rs.randint(0, h))), (int(rs.randint(20, 90)), 3), 0, 0, 360, tuple(int(v) for v in rs.randint(120, 230, 3)), -1, cv2.LINE_AA)
    clean = cv2.GaussianBlur(im, (0, 0), .8); im = clean.copy(); c = (480, 162)
    if bird or ghost:
        cv2.ellipse(im, c, (42, 22), 20, 0, 360, (40, 70, 110), -1, cv2.LINE_AA); cv2.ellipse(im, c, (42, 22), 20, 0, 360, (15, 15, 20), 4, cv2.LINE_AA)
    if ghost: m = np.zeros((h, w), np.uint8); cv2.ellipse(m, c, (43, 23), 20, 0, 360, 255, -1); im = cv2.inpaint(im, m, 5, cv2.INPAINT_TELEA)
    if man: cv2.circle(im, (int(man * w), 260), 60, (170, 195, 240), -1, cv2.LINE_AA); cv2.circle(im, (int(man * w), 260), 60, (10, 10, 10), 4, cv2.LINE_AA)
    return im


def put(d, **k): f = os.path.join(str(d), "_".join(k) + "x.png"); cv2.imwrite(f, sky(**k)); return f


def test_the_clean_painting_of_the_same_place_is_found_and_no_other(tmp_path):
    bad, good, bird, far = put(tmp_path, ghost=True), put(tmp_path, man=.22), put(tmp_path, bird=True), put(tmp_path, other=True)
    assert LO.clean(bad, [bad, bird, far, good], SPOT) == good and LO.clean(bad, [bad, bird, far], SPOT) is None      # the bird itself, or another sky, is no clean piece
    got = cv2.imread(LO.laid(bad, good, SPOT, str(tmp_path / "out.png"), [{"at": [.2, .48], "r": .0625}])).astype(int); here = LO._round(got.shape, SPOT); pure = sky(man=0).astype(int)
    assert np.abs(cv2.imread(bad).astype(int) - pure).mean(2)[here].mean() > 4 and np.abs(got - pure).mean(2)[here].mean() < 1 and np.abs(got - cv2.imread(bad))[:, :320].max() == 0


def test_a_fill_into_which_the_figure_ran_is_told_from_a_clean_one():
    m = np.zeros((540, 960), np.uint8); cv2.ellipse(m, (480, 162), (43, 23), 20, 0, 360, 255, -1); wide = cv2.dilate(m, np.ones((15, 15), np.uint8)); fine = cv2.inpaint(sky(bird=True), wide, 5, cv2.INPAINT_TELEA)
    assert LO.stands_out(sky(ghost=True), m > 0) > LO.STRANGE_MOST > LO.stands_out(fine, wide > 0) and LO.stands_out(sky(), m > 0) < LO.STRANGE_MOST


def test_the_reader_is_asked_for_one_place_and_a_bad_answer_is_none():
    item = lambda left: R._clean_item({"id": "a", "ok": True, "heads": [], "recipe": "stare", "leftover": left}, {"scene": "a"})
    assert '"leftover"' in str(R.SCHEMA).replace("'", '"') and "- leftover:" in R.ORDER and item([.5, .3, .08])["leftover"] == SPOT and item([[.5, .3, .08]])["leftover"] == SPOT
    assert all("leftover" not in item(x) for x in (None, [], "sky", [.5, .3], [.5, .3, .9], [5, .3, .1], [.5, None, .1]))


def test_the_camera_keeps_off_a_place_nobody_could_mend():
    heads = [{"who": "a", "at": [.2, .48], "r": .06}]; p = {"heads": heads, "shots": [{"at": 0, "cam": [[0, .4, .45, 1.5, 0, "io"], [1, .38, .45, 1.6, 0, "io"]]}, {"at": 1, "cam": [[0, .5, .5, 1.0, 0, "io"], [1, .5, .5, 1.1, 0, "io"]]}]}; OM.kept_off(p, SPOT)
    for s in p["shots"]:
        for k in s["cam"]:
            assert not (abs(.5 - k[1]) < .5 / k[3] + .079 and abs(.3 - k[2]) < .5 / k[3] + .079 * 16 / 9) and R._head_state(*k[1:4], heads[0], 16 / 9)[0] == "whole" and .5 / k[3] - 1e-3 <= k[1] <= 1 - .5 / k[3] + 1e-3
    assert p["leftover"] == 0; q = {"heads": [{"who": "a", "at": [.5, .3], "r": .1}], "shots": [{"at": 0, "cam": [[0, .5, .4, 1.5, 0, "io"]] * 2}]}; OM.kept_off(q, SPOT); assert q["leftover"] == 1 and q["shots"][0]["cam"][0][1] == .5      # on his own face: it stays, no scene is lost for it


@pytest.mark.parametrize("has", [True, False])
def test_in_a_film_the_piece_is_laid_in_or_the_camera_keeps_off_and_nothing_is_painted_or_held(film, monkeypatch, has):      # noqa: F811
    p, s, wd, desk = film(6); L = s["painted"]["plans"][2]["layers"][0]; cv2.imwrite(os.path.join(wd, L["pic"]), sky(ghost=True)); has and cv2.imwrite(os.path.join(wd, "fields", "earlier.png"), sky(man=.24)); seen = []; real = OM.planned
    monkeypatch.setattr(OM, "planned", lambda jobs, d, *a: seen.extend(jobs) or real(jobs, d, *a)); H_ = [{"who": "Nora", "at": [.2, .48], "r": .062, "mouth": None}]
    desk.reader = lambda prompt, pics: {"items": [{"ok": True, "heads": H_, "recipe": "stare", "second": "quiet_talk", **({"leftover": SPOT} if k == 2 and len(pics) == 5 else {})} for k in range(len(pics))]}
    assert OF.step(p, s, None, wd, **desk.how) and len(s["painted"]["alive"]["views"]) == 6 and not p.get("still"); j = seen[2]
    if has: assert "clean_" in j["first"] and "leftover" not in j["eye"] and np.abs(cv2.imread(j["first"]).astype(int) - sky(man=.24))[:, 420:540].max() <= 3
    else: assert "clean_" not in j["first"] and j["eye"]["leftover"] == SPOT
