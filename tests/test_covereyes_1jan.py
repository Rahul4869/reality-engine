"""1 January 2027: a cover decides the click. The words we letter ourselves on a cover (the stand-in covers of a painted and of a drawn film, the covers of joined films) never stand on anybody's brows and eyes: another corner first, smaller only at the end, and a cover without a known face stays as it was."""
import json
import pytest
from PIL import Image, ImageDraw
from whatifs import drawn as DR, facewhole as FW, hourfilm as HF, paintfilm as PF, shortread as RD, wordplace as WP

def box(im, got, words, edge=12): x, y, f = got; return ImageDraw.Draw(im).textbbox((x, y), words, font=f, stroke_width=edge)
def eyes(x, y, r, w, h): return [(x - RD.EYE_X * r) * w, y * h - RD.EYE_UP * r * w, (x + RD.EYE_X * r) * w, y * h + RD.EYE_DOWN * r * w]
def hits(a, b): return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])
def blank(w=1920, h=1080): return Image.new("RGB", (w, h), (30, 60, 110))


@pytest.mark.parametrize("right", [False, True])
def test_a_cover_with_nobody_known_keeps_its_corner_and_its_size(right):
    im = blank(); x, y, f = WP.on_cover(im, "NO", 190, 1780, right); assert y == 30 and f.size == 190 and x == (1870 - ImageDraw.Draw(im).textlength("NO", font=DR.font(190)) if right else 50)

@pytest.mark.parametrize("right", [False, True])
def test_the_words_leave_the_corner_a_face_looks_out_of(right):
    im = blank(); face = [.84 if right else .16, .22, .2]; got = WP.on_cover(im, "NO", 190, 1780, right, [face]); assert not hits(box(im, got, "NO"), eyes(face[0], .22, .2 * 1080 / 1920, 1920, 1080)) and got[2].size == 190

def test_with_faces_above_the_words_go_low_on_the_left_where_no_time_stands():
    im = blank(); F = [[.14, .2, .2], [.5, .2, .2], [.86, .2, .2]]; got = WP.on_cover(im, "NO", 190, 1780, False, F); b = box(im, got, "NO")
    assert b[1] > 540 and b[3] <= 1080 and not hits(b, [.86 * 1920, .86 * 1080, 1920, 1080]) and not any(hits(b, eyes(x, y, r * 1080 / 1920, 1920, 1080)) for x, y, r in F)

def test_only_where_no_corner_is_free_the_words_are_smaller_and_never_gone():
    im = blank(); F = [[x, y, .3] for x in (.1, .3, .5, .7, .9) for y in (.2, .85)]; x, y, f = WP.on_cover(im, "HE TOLD THE SEA NO", 190, 1780, False, F); assert 40 <= f.size <= 190 and 0 <= x and y >= 0


def test_a_painted_films_cover_knows_the_faces_the_first_look_named():
    s = {"painted": {"shots": [{"layers": [{"place": "m1"}]}, {"layers": [{"place": "gone"}]}], "fields": {"m1": {"eyes": [[.4, .3, .1], "x", [.6, .3, .1]], "face": [.4, .3, .2]}}}}
    assert PF._faces_of(s, 0) == [[.4, .3, .1], [.6, .3, .1]] and PF._faces_of(s, 1) == [] == PF._faces_of(s, 9) == PF._faces_of({}, 0)


def _pic(tmp_path, faces): p = str(tmp_path / "wide.png"); blank(1376, 768).save(p); json.dump(faces, open(p + FW.SEEN, "w")); return p
def test_a_joined_films_cover_without_a_face_is_the_one_it_always_was(tmp_path):
    size = (1280, 720); one, two = HF._cover_letters(_pic(tmp_path, []), size, "3 HOURS", "WHAT IF STORIES")
    assert one.tobytes() == HF.lettered(size, "3 HOURS", tall=.42, wide=.9, at=(.5, .34), ink=(255, 210, 63), most=.32).tobytes() and two.tobytes() == HF.lettered(size, "WHAT IF STORIES", tall=.25, wide=.8, at=(.5, .71), most=.2).tobytes()

@pytest.mark.parametrize("y", [.3, .5, .7])
def test_a_joined_films_cover_keeps_both_lines_off_a_face_in_its_middle(tmp_path, y):
    size = (1280, 720); e = eyes(.5, y, .2 * 720 / 1280, *size)
    for im in HF._cover_letters(_pic(tmp_path, [[.5, y, .2]]), size, "3 HOURS", "WHAT IF STORIES"): b = im.getbbox(); assert b and not hits(b, e) and not hits(b, [.86 * 1280, .9 * 720, 1280, 720])
