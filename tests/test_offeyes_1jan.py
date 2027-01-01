"""1 January 2027: a Short's last words stood right over a god's eyes, where the joke was. No letter of ours is laid on a face's brows and eyes: it goes to the nearest free row, and only where there is none it is smaller. Nothing is held, nothing is bought."""
import json
import numpy as np, pytest
from PIL import Image
from whatifs import facewhole as FW, hourfilm as HF, scenecut as SC, shortread as RD, wordplace as WP

W, H = SC.SIZE
def eye(t, x, y, r): return (t, [x * W - RD.EYE_X * r * W, y * H - RD.EYE_UP * r * W, x * W + RD.EYE_X * r * W, y * H + RD.EYE_DOWN * r * W])
def said(*lines):
    out, t = [], 0.0
    for n, text in enumerate(lines):
        ws = [{"w": w, "s": round(t + .3 * k, 2), "e": round(t + .3 * k + .28, 2)} for k, w in enumerate(text.split())]; t = ws[-1]["e"] + .6; out.append({"line": n, "who": "", "text": text, "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws})
    return out
def feet(path): return [int(l.split(",")[7]) for l in open(path, encoding="utf-8") if l.startswith("Dialogue: 1")]
SAID = said("Nobody had ever said no to the sea.", "So it sat down and waited."); FOOT = H - SC.LOW - 40


def test_without_eyes_every_caption_stays_as_it_was_to_the_letter(tmp_path):
    a, b, c = (SC.captions(SAID, str(tmp_path / n), **kw) for n, kw in (("a.ass", {}), ("b.ass", {"eyes": []}), ("c.ass", {"eyes": [eye(t / 2, .5, .3, .2) for t in range(12)]}))); a, b, c = (open(q, "rb").read() for q in (a, b, c)); assert a == b == c      # a face that is not in their row moves nothing

def test_a_caption_over_eyes_goes_to_the_nearest_free_row_and_one_line_of_speech_stays_in_one_row(tmp_path):
    E = [eye(t / 4, .5, FOOT / H - .02, .17) for t in range(0, 9)]; path = SC.captions(SAID, str(tmp_path / "a.ass"), eyes=E); low = feet(path); first = [v for v in low if v]; assert first and low[-1] == 0 and len(set(first)) == 1      # the second line has nobody under it: its own row
    foot = H - first[0]; assert foot < FOOT and RD.TOP_ROW < foot <= E[0][1][1] and "\\fs" not in open(path, encoding="utf-8").read()      # over the brows, as large as ever

def test_only_where_no_row_is_free_the_line_is_smaller_and_it_is_never_left_out():
    rows = [(0.0, 1.0, "NOT TODAY", 100)]; wide = lambda t, s: 5.0 * s; every = [(0.5, [0, y, W, y + 60]) for y in range(150, 1500, 150)]      # free rows of 90: no room for 100
    (foot, size), = RD.off_eyes(rows, every, wide, FOOT); assert size == 80 and not any(RD._meets([(W - 400) / 2, foot - 80, (W + 400) / 2, foot], q) for _t, q in every)
    assert RD.off_eyes(rows, [(0.5, [0, 0, W, H])], wide, FOOT) == [(FOOT, 62)]

def test_a_caption_keeps_off_the_hook_while_it_stands_there():
    face, hook = [(0.5, [100, 700, 980, 1490])], [164, 288, 916, 690]; (foot, _s), = RD.off_eyes([(0.0, 1.0, "NO", 100)], face, lambda t, s: 2.0 * s, FOOT, hook, 2.0); assert foot - 100 < 288 <= 700 and foot <= 288
    (foot, _s), = RD.off_eyes([(3.0, 4.0, "NO", 100)], [(3.5, face[0][1])], lambda t, s: 2.0 * s, FOOT, hook, 2.0); assert 680 <= foot <= 700

@pytest.mark.parametrize("y,low", [(.22, False), (.6, False), (.9, True)])
def test_the_hook_is_never_on_eyes_and_the_apps_rows_stay_free(tmp_path, monkeypatch, y, low):
    monkeypatch.setattr(RD, "face_up_there", lambda *a: y < .3); E = [eye(0.5, .5, y, .3), eye(0.5, .5, .58, .2)]; _w, box = SC.hook_on("HE TOLD THE SEA NO", "", str(tmp_path / "h.png"), E); assert not any(RD._meets(box, b) for _t, b in E) and box[1] >= RD.TOP_ROW - 1 and box[3] <= RD.LOW_ROW


def test_what_the_drawing_wrote_down_is_read_and_a_film_without_it_is_looked_at(tmp_path, monkeypatch):
    f = str(tmp_path / "silent.mp4"); assert RD.eyes(f, 3.0) == [] == RD.eyes(None, 3.0); open(f, "wb").write(b"no film"); monkeypatch.setattr(RD, "_frames", lambda *a: np.zeros((2, 640, 360, 3), np.uint8)); monkeypatch.setattr(FW, "rounds", lambda im, most=140: [(.5, .25, .1)] if most == 175 else []); assert [t for t, _b in RD.eyes(f, 1.0)] == [0.0, 0.5]      # a film begun by the older code
    json.dump([[1.5, .5, .5, .2]], open(f + FW.SEEN, "w")); (t, b), = RD.eyes(f, 3.0); assert t == 1.5 and b == pytest.approx([W * .31, H * .5 - .14 * W, W * .69, H * .5 + .08 * W])
    open(f + FW.SEEN, "w").write("{"); assert RD.eyes(f, 3.0) == []


@pytest.mark.parametrize("size,top,foot", [((540, 960), .09, .78), ((960, 540), .045, .93)])
def test_a_loud_word_keeps_to_the_rows_the_apps_leave(size, top, foot):
    w, h = size; im = np.full((h, w, 3), 70, np.uint8)
    for low in (False, True): q, _e = WP.find([im], "NO", [[.5, .5, .2]], low=low); assert q[0][1] >= top - 1e-6 and q[2][1] <= foot + 1e-6 and (not low or q[0][1] >= .55)


def _pic(tmp_path, faces):
    p = str(tmp_path / "wide.png"); Image.new("RGB", (1376, 768), (30, 60, 110)).save(p); json.dump(faces, open(p + FW.SEEN, "w")); return p
def test_a_long_films_card_leaves_the_middle_for_the_sky_when_a_face_looks_out_of_it(tmp_path):
    size, words = (1920, 1080), "What if the sea obeyed you?"; plain = HF.lettered(size, words).getbbox(); assert HF.off_the_eyes(_pic(tmp_path, []), words, size).getbbox() == plain == HF.off_the_eyes(str(tmp_path / "none.png"), words, size).getbbox()
    x, y, r = .5, .55, .2; got = HF.off_the_eyes(_pic(tmp_path, [[x, y, r]]), words, size).getbbox(); rw = r * 1080 / 1920; assert got[3] <= (y - .0) * 1080 - RD.EYE_UP * rw * 1920 + 1 and got[3] - got[1] > 150 and got[3] < plain[3]
    assert HF.off_the_eyes(_pic(tmp_path, [[.5, .2, .2], [.5, .5, .2], [.5, .8, .2]]), words, size).getbbox()      # no free place: the smallest harm, never no words


# ------------------------------------------------------------------ the question that stands to the last picture (Job 96)
def test_the_standing_question_leaves_its_row_only_for_one_with_far_fewer_eyes(tmp_path):
    got, box = SC.stand_overlay("Who owns the sea?", str(tmp_path / "s.png")); mid = (box[1] + box[3]) / 2 / H; assert got and SC.stand_top(box, []) == SC.STAND_TOP == SC.stand_top(box, [eye(9.0, .5, .7, .2)]) == SC.stand_top(box, [eye(.5, .5, mid, .1)])      # an eye under the big hook's seconds is the hook's
    E = [eye(SC.HOOK_S + k / 2, .5, mid, .1) for k in range(8)]; top = SC.stand_top(box, E); _got, now = SC.stand_overlay("Who owns the sea?", str(tmp_path / "s.png"), top); assert top != SC.STAND_TOP and not any(RD._meets(now, b) for _t, b in E) and RD.TOP_ROW <= now[1] and now[1] < .3 * H

def test_a_caption_that_leaves_its_row_does_not_land_on_the_standing_question():
    row = [(3.0, 4.0, "NO", 100)]; face = (3.5, [100, 560, 980, 1490]); stood = (3.5, [200, 318, 880, 420]); (foot, _s), = RD.off_eyes(row, [face, stood], lambda t, s: 2.0 * s, FOOT); assert not any(RD._meets([(W - 200) / 2, foot - 100, (W + 200) / 2, foot], b) for _t, b in (face, stood))
