"""TOOLS JOIN PART B, LIST D (D9, the desk's ruling): A FINISHED, PAID FILM IS NEVER HELD FOR ITS RUNNER-UP THUMBNAIL ALONE.
(a) Before: with a good main thumbnail and no runner-up, check `thumbnails` FAILED ("no runner-up thumbnail for the packaging rescue") - the film
held and the Breakout Score's packaging halved (thumbnails + titles = 0.5 x 25). Now a note on a passing row; the main thumbnail failing still holds.
(b) Before: the main thumbnail's new key art (its paid third step) was never checked - okt stayed False and a good new picture held the film.
(c) Before: side="right" words (the runner-up's) were CENTRED, on the subject B's picture puts on the left two-thirds. Now mirrored from "left".
No keys, no network."""
import os
from PIL import Image, ImageDraw
from whatifs import episode as EP, contract as CON, art as ART, qc as QC, breakout as BRK


def _art(path, bright):
    os.makedirs(os.path.dirname(path), exist_ok=True); im = Image.new("RGB", (1920, 1080), (40, 40, 40) if not bright else (10, 10, 10))
    if bright: ImageDraw.Draw(im).rectangle((900, 200, 1800, 900), fill=(240, 230, 200))
    im.save(path); return path

def test_d9a_no_runner_up_is_a_note_never_a_hold_and_the_main_thumbnail_still_holds(setting, tmp_path):
    setting("PKG_RESCUE_ON", "TRUE"); t = _art(str(tmp_path / "thumb.jpg"), True)
    st, ev = CON.p_thumbs({"thumb": t, "thumb_b": "", "thumb_ok": True})
    assert st == CON.PASS and "no runner-up: the packaging rescue has nothing to swap in" in ev, (st, ev)      # FAILED before: the film was held
    rows = [{"feature": "thumbnails", "status": st}, {"feature": "titles", "status": CON.PASS}]
    assert BRK.components({}, rows)["packaging"] == 1.0                                       # the score's packaging: the main thumbnail and the titles (was 0.5)
    assert CON.p_thumbs({"thumb": t, "thumb_b": "", "thumb_ok": False})[0] == CON.FAIL          # the main thumbnail failing still holds the film
    assert CON.p_thumbs({"thumb": str(tmp_path / "none.jpg"), "thumb_b": t, "thumb_ok": True})[0] == CON.FAIL
    assert CON.p_thumbs({"thumb": t, "thumb_b": t, "thumb_ok": True}) == (CON.PASS, "thumbnail passed the phone check, runner-up ready")

def test_d9b_the_main_thumbnails_new_key_art_is_checked_and_a_good_one_lets_the_film_go(monkeypatch, tmp_path):
    out = str(tmp_path / "ep"); bought = []
    def thumb(prompt, text, out_dir, ep, side="left", seed=None):
        good = len(bought) == 1 and grade[0]; bought.append(seed or ep)                 # the first picture is weak; the new key art as `grade` says
        return ART.compose_thumbnail(_art(os.path.join(out_dir, "thumb_raw.jpg"), good), out_dir, text, side)
    monkeypatch.setattr(ART, "thumbnail", thumb)
    monkeypatch.setattr(ART, "recompose", lambda out_dir, text, boost, side="left": ART.compose_thumbnail(_art(os.path.join(out_dir, "thumb_raw.jpg"), False), out_dir, text, side, boost))
    pkg, room = {"thumb_prompt": "the Moon leaving", "thumb_text": ""}, {"spine": {"premise": "What if the Moon left?"}}
    grade = [True]; t, okt, have = EP._main_thumb(pkg, room, out, "EPD9B", False)
    assert okt and not have and bought == ["EPD9B", "EPD9Bb"] and QC.check_thumb(t, ART.phone_check(Image.open(t)))[0], (okt, bought)      # FAILED before: okt False
    grade[0] = False; bought.clear(); t, okt, have = EP._main_thumb(pkg, room, out, "EPD9B", False)
    assert not okt and bought == ["EPD9B", "EPD9Bb"], (okt, bought)                           # a weak new picture still holds the film, as before
    bought.clear(); t, okt, have = EP._main_thumb(pkg, room, out, "EPD9B", True)
    assert have and bought == [] and t == os.path.join(out, "thumb.jpg"), bought                 # a one-click fix reuses its picture, nothing bought

def _ink(path, side, vertical=False):
    """Where the words land: the columns a flat picture changed in, as fractions of its width."""
    im = Image.new("RGB", (1920, 1080) if not vertical else (1080, 1920), (60, 60, 60))
    a = ART._type(im.copy(), "WHAT IF THE MOON LEFT TONIGHT", side, vertical=vertical).convert("L"); w = a.size[0]; px = a.load()
    cols = [x for x in range(w) if any(abs(px[x, y] - 60) > 40 for y in range(0, a.size[1], 4))]
    return cols[0] / w, cols[-1] / w

def test_d9c_the_runner_ups_words_sit_right_off_its_subject_mirrored_from_left(tmp_path):
    l0, l1 = _ink(tmp_path, "left"); r0, r1 = _ink(tmp_path, "right")
    assert l0 < 0.06 and l1 < 0.62, (l0, l1)                                                    # the main thumbnail: as it always was
    assert r0 > 0.38 and r1 > 0.94, (r0, r1)                                                    # FAILED before: centred, on B's subject (left two-thirds)
    assert abs(l0 - (1 - r1)) < 0.03, (l0, r1)                                                   # mirrored
    v0, v1 = _ink(tmp_path, "right", vertical=True); assert abs(v0 - (1 - v1)) < 0.03, (v0, v1)  # a vertical cover stays centred
