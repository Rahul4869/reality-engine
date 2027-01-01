"""1 January 2027: the law of a nearer view alone, without a film: who and what it is about stays whole, or the whole painting stays (facewhole.allowed, facewhole.crop)."""
import cv2, numpy as np, pytest
from whatifs import facewhole as FW

ASP = 16 / 9; ALL = [0.0, 0.0, 1.0, 1.0]
def frame(x, y, near): return [x - .5 / near, y - .5 / near, x + .5 / near, y + .5 / near]
def holds(f, q): return f[0] <= q[0] + 1e-4 and f[1] <= q[1] + 1e-4 and f[2] >= q[2] - 1e-4 and f[3] >= q[3] - 1e-4
def near(f): return 1 / max(f[2] - f[0], f[3] - f[1])


def test_a_crown_is_never_outside():
    king = FW.head_box((.5, .42, .06), ASP, high=True); bare = FW.head_box((.5, .42, .06), ASP); assert king[1] < bare[1] - .05
    want = frame(.5, .55, 1.6); assert not holds(want, king); got = FW.allowed([king], None, want, 4.0); assert holds(got, king) and near(got) == pytest.approx(1.6, abs=.01)      # the frame moves up, it need not go back

def test_a_flame_is_never_cut_and_a_thing_nobody_can_place_keeps_the_whole_painting():
    flame, want = [.80, .30, .90, .55], frame(.35, .45, 1.6); face = FW.head_box((.3, .4, .05), ASP); got = FW.allowed([face], flame, want, 4.0); assert holds(got, flame) and holds(got, face) and near(got) < 1.6
    assert FW.allowed([face], "?", want, 4.0) == ALL and FW.allowed([], None, want, 4.0) == ALL

def test_never_2_3_times_nearer_and_2_0_only_for_a_face_alone_and_short():
    face = FW.head_box((.5, .5, .03), ASP); want = frame(.5, .5, 2.3)
    assert near(FW.allowed([face], None, want, 2.0)) == pytest.approx(1.6, abs=.01) and near(FW.allowed([face], None, want, 2.5, lone=True)) == pytest.approx(2.0, abs=.01) and near(FW.allowed([face], None, want, 2.6, lone=True)) == pytest.approx(1.6, abs=.01)

def test_another_head_is_wholly_in_or_wholly_out_and_no_body_stands_there_without_its_head():
    me, other = FW.head_box((.35, .5, .05), ASP), FW.head_box((.66, .5, .05), ASP); got = FW.allowed([me], None, frame(.35, .5, 1.6), 3.0, [other]); assert holds(got, me) and (holds(got, other) or got[2] <= other[0] + 1e-4)
    me, tall = [.30, .55, .42, .75], [.50, .05, .60, .20]; got = FW.allowed([me], None, frame(.45, .68, 1.6), 3.0, [tall]); assert holds(got, me) and (holds(got, tall) or got[1] - tall[3] >= 3 * .15 or min(got[2], .60) - max(got[0], .50) <= .031)

def test_two_who_do_not_fit_together_send_the_view_back_to_the_whole():
    two = [FW.head_box((.07, .3, .05), ASP), FW.head_box((.93, .7, .05), ASP)]; got = FW.allowed(two, None, frame(.5, .5, 1.6), 3.0); assert near(got) < 1.1 and all(holds(got, q) for q in two)

def test_a_crop_for_another_try_keeps_the_head_or_stays_whole():
    im = np.full((540, 960, 3), 60, np.uint8); cv2.circle(im, (480, 108), 67, (150, 190, 235), -1); [cv2.ellipse(im, (480 + d, 100), (8, 14), 0, 0, 360, (10, 10, 10), -1) for d in (-22, 22)]; face = [[.5, .2, .12]]; got = FW.crop(im, 1.35, (.5, .5), faces=face, people=1); assert got.shape == im.shape and len(FW.rounds(got)) == 1 and FW.rounds(got)[0][2] > .075
    assert FW.crop(im, 1.35, (.5, .5), "the letter burns", faces=face) is im and FW.crop(im, 1.35, (.5, .6), faces=face, people=1) is im      # a thing nobody places; a body without its head

def test_only_the_look_can_say_that_nobody_was_missed_so_fewer_faces_than_people_is_the_whole_picture():
    im = np.full((270, 480, 3), 90, np.uint8); a, b = [.3, .5, .1], [.62, .12, .1]      # no head has our old skin colour here, as in the 13 paintings of 1 January
    assert FW.rounds(im) == [] and FW.crop(im, 1.35, (.4, .6)) is im and FW.crop(im, 1.35, (.4, .6), faces=[a], people=2) is im
    im[:] = np.linspace(0, 250, 480, dtype=np.uint8)[None, :, None]; im[int(.02 * 270):int(.22 * 270), int(.56 * 480):int(.68 * 480)] = (0, 0, 255); got = FW.crop(im, 1.35, (.4, .7), faces=[a, b], people=2); red = ((got[..., 2] > 200) & (got[..., 0] < 60)).sum()
    assert red == 0 or red >= .95 * .2 * 270 * .12 * 480      # the second one's head: wholly in or wholly out, never cut by the edge
