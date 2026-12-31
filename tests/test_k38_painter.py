"""JOB K38 (1): pages and thumbnails at the finer painter's best, their way back at its maker's own thinking, and every price following. See docs/CURRENT/SYSTEM.md."""
import pytest
from whatifs import comicfilm as CF, costguard as CG, paintbuy as PB, samplekinds as SK, storyrun as STR

REF = (b"\x89PNG\r\n\x1a\nref", "image/png")
FX = 118.9


def body(kind): return SK.BODY[kind]("words", None, (REF,), None, SK.SEED, "model")


def test_a_page_and_a_thumbnail_are_painted_at_high():
    b = body("pic_gpt_wide")
    assert (b["quality"], b["reasoning_effort"]) == ("high", "high")
    assert b["image_size"] == {"width": 1920, "height": 1072} and PB.LAYOUTS["grid"] == (2, 2)      # four scenes a page, as before


@pytest.mark.parametrize("kind", ["pic_google_wide", "pic_google_wide2k"])
def test_the_way_back_thinks_as_its_maker_does_by_default(kind):
    assert body(kind)["generation_config"] == {"thinking_level": "medium"}


def test_the_bounds_and_the_estimates_follow_the_dearer_picture(setting):
    """fal's page, 31 Dec 2026: USD 0.03945 a picture at high against 0.03138 at medium. Google's: a picture's price is unchanged, thinking is billed at USD 7.50 a million."""
    setting("USD_INR", str(FX)); setting("PAINTED_ON", "TRUE")
    assert SK.KINDS["pic_gpt_wide"]["bound"] >= 0.10 + (0.03945 - 0.03138)
    for kind, image in (("pic_google_wide", 0.0336), ("pic_google_wide2k", 0.0504)):      # Google's bounds already hold 2,000 tokens of thought beside the picture, three references and the words
        assert SK.KINDS[kind]["bound"] >= image + 3 * 1120 * 1.5e-6 + 2000 * 1.5e-6 + 2000 * 7.5e-6
    assert PB.fine_inr() == pytest.approx(SK.KINDS["pic_gpt_wide"]["bound"] * FX) and CF.picture_inr() == pytest.approx(0.06 * FX)
    page = next(x for x in CG.paid_steps("long") if x["key"] == "painted_sheets")
    assert page["unit_inr"] == pytest.approx(0.09 * FX + STR.look_inr(), abs=1e-3)
    setting("PAINT_SHEET_KIND", "pic_gpt_wide")
    page = next(x for x in CG.paid_steps("long") if x["key"] == "painted_sheets")
    assert page["unit_inr"] == pytest.approx(0.11 * FX + STR.look_inr(), abs=1e-3)
