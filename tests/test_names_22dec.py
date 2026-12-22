"""Desk, 22 Dec 2026 (TOPS_BRIEF point 3; STALE_AFTER_JANUARY C3): A FAMILY NAME NOBODY KNOWS. Google's newest families carry the names of elements; a picture or voice model of one
was dropped unseen, or - priced a million tokens like the text models beside it - offered to a TEXT role and tested there for money. Now what a model is for is read where its maker
says it: beside its output price. A picture or voice model gets ONE card and is never switched untested. The cells below have the words of Google's price page as read on 22 Dec 2026."""
import json
import pytest
from whatifs import core, drift as DR, models as M
from tests.test_models_22dec import CLAUDE, DEC, D, FLASH, G, HELIUM, PRO, _google, world      # noqa: F401 (world: the fixture)
from tests.test_short_fixes import _cards, _drift_on, _models_tab      # noqa: F401 (_drift_on: the drift switched on)

IMG, NANO, TTS = G + "3.1-flash-image", G + "nano-banana-3", G + "3.8-flash-tts"      # in use, and of the families the code knows
PAPAYA, ARGON, ARGON_IMG, ARGON_TTS, XENON = G + "papaya", G + "5-argon", G + "5-argon-image", G + "5-argon-tts", G + "xenon"
PIC = "$7.50 (text and thinking)\n$30.00 (images)\nEquivalent to $0.0336 per 1K image,\n$0.0504 per 2K image,\nand $0.113 per 4K image*."
VOICE = "$9.00 (audio) through December 31, 2026.\n$18.00 (audio) starting January 1, 2027.\nEquivalent to $0.00225 per 10s audio through December 31, 2026."


def _s(mid, pin, pout, label="Output price"):
    return (f"## A Model {{#{mid}}}\n*[`{mid}`](/docs/models/{mid})*\nOur model with images, audio and video in its words.\nStandard\nFeature\nFree Tier\nPaid Tier, per 1M tokens in USD\n"
            f"Input price\nNot available\n{pin}\n{label}\nNot available\n{pout}\nUsed to improve our products\n[Yes](/docs/terms)\n[No](/docs/terms)\nBatch\nOutput price\n$1.00 (images)\n")


OTHERS = {"live": ("$0.75 (text)\n$3.00 or $0.005/min (audio)", "$4.50 (text)\n$12.00 or $0.018/min (audio)"), "translate": ("$3.50 or $0.0053/min* (audio)", "$21.00 or $0.0315/min* (audio)"),
          "transcribe": ("$1.25 or $0.0019/min* (audio)", "$7.50 or $0.0013/min* (text)"), "film": ("$1.50 (text / image / video)", "$9.00 (text)\n$12.00 (video)*")}
PAGE = (_google() + _s(IMG, "$0.50 (text/image)", "$3 (text and thinking)\n$60.00 (images)\nEquivalent to $0.045 per 0.5K image\n$0.067 per 1K image") + _s(NANO, "$1.50 (text/image/video)", PIC)
        + _s(TTS, "$0.50 (text)", VOICE) + _s(PAPAYA, "$1.50 (text/image/video)", PIC) + _s(ARGON, "$1.00 (text)", VOICE) + _s(ARGON_IMG, "$1.50 (text/image)", "$0.039 per image*")
        + _s(ARGON_TTS, "$1.00 (text)", VOICE) + "".join(_s(G + "odd-" + k, *v) for k, v in OTHERS.items()))


@pytest.fixture
def desk3(world, monkeypatch):
    from whatifs import cast as CAST
    world.google = PAGE; st = core.store(); world.said, world.drawn = [], []
    st.append("Models", [{"role": "gem_image", "provider": "google", "model": IMG, "chosen_at": "t"}, {"role": "gem_tts", "provider": "google", "model": TTS, "chosen_at": "t"}])
    monkeypatch.setattr(DR, "_draw", lambda mid: (world.drawn.append(mid), (1280, 720))[1]); monkeypatch.setattr(DR, "_say", lambda mid, v: (world.said.append(mid), 3.0)[1])
    monkeypatch.setattr(CAST, "rows", lambda active_only=True: [{"voice": "Kore"}]); world.all = [PRO, FLASH, IMG, TTS]; return world


def _new(role): return [r for r in core.store().rows("Model_Changes") if r.get("role") == role]


# ------------------------------------------------------------------ what a model is for, read beside its price
def test_the_makers_own_page_says_what_a_model_answers_with():
    assert {m: DR.kind_of(m, PAGE) for m in (HELIUM, PRO, FLASH, IMG, NANO, TTS, PAPAYA, ARGON, ARGON_IMG, ARGON_TTS)} == {
        HELIUM: "text", PRO: "text", FLASH: "text", IMG: "picture", NANO: "picture", TTS: "voice", PAPAYA: "picture", ARGON: "voice", ARGON_IMG: "picture", ARGON_TTS: "voice"}
    assert {DR.kind_of(G + "odd-" + k, PAGE) for k in OTHERS} == {"other"}                           # live talk, a translator, a transcript, a film: none of ours
    assert DR.kind_of(XENON, PAGE) is None and DR.kind_of(PAPAYA, "") is None                        # not on the page: nothing is guessed
    assert DR.page_price(PAPAYA, PAGE) == {"usd": 0.0336} and DR.page_price(ARGON_IMG, PAGE) == {"usd": 0.039}      # RED: {"in": 1.5, "out": 7.5} - a text model's price
    assert DR.page_price(IMG, PAGE) == {"usd": 0.067} and DR.page_price(ARGON, PAGE) == {"out": 9.0, "then": {"from": "2027-01-01", "out": 18.0}}


# ------------------------------------------------------------------ a picture or voice model of an unknown family is never a text model, and gets one card
def test_a_picture_model_of_an_unknown_family_gets_one_card_and_no_text_test(desk3):
    for _ in range(4): desk3.see(desk3.all + [PAPAYA], day=desk3.day + 7 * D)
    c = _cards("model_new"); assert len(c) == 1 and PAPAYA in c[0]["text"] and "$0.0336" in c[0]["text"] and "USENEW gem_image" in c[0]["buttons"], c      # RED: no card
    assert desk3.drawn == [PAPAYA] and _models_tab()["gem_image"] == IMG                              # tested once, taken by nobody but him
    assert not [r for r in _new("gem_flash") + _new("gem_pro") if r.get("to") == PAPAYA] and _models_tab()["gem_flash"] == FLASH      # RED: it was a candidate of both text roles
    assert DR.answer_new(c[0], "USENEW gem_image") == "switched" and _models_tab()["gem_image"] == PAPAYA      # its price stands: his tap does what it says


def test_a_voice_model_of_an_unknown_family_gets_one_card_and_george_stays(desk3):
    george = {k: core.S(k) for k in ("ELEVEN_VOICE_DIRECTOR", "SHORT_VOICE_D")}; assert all(v.strip() for v in george.values()) and "Darian" in george["SHORT_VOICE_D"]      # G3 (22 Dec 2026): George left both cells on main (Darian, Eldrin); what holds is that no card changes the voices in use
    for _ in range(3): desk3.see(desk3.all + [ARGON], day=desk3.day + 7 * D)
    c = _cards("model_new"); assert len(c) == 1 and ARGON in c[0]["text"] and "voice" in c[0]["text"] and desk3.said.count(ARGON) == 1 and _models_tab()["gem_tts"] == TTS, c
    assert not [r for r in _new("gem_flash") + _new("gem_pro") if r.get("to") == ARGON]
    DR.answer_new(c[0], "USENEW gem_tts"); assert {k: core.S(k) for k in george} == george


def test_a_newer_picture_or_voice_with_its_kind_in_the_name_and_no_known_tier_is_seen_too(desk3):
    """"-image" and "-tts" stand in GEM_BAD, and a picture needed "flash" beside it: a newer family's picture model was dropped unseen, its voice sorted under every flash one for ever."""
    desk3.see(desk3.all + [ARGON_IMG, ARGON_TTS])
    assert sorted(r["to"] for r in _new("gem_image") + _new("gem_tts")) == sorted([ARGON_IMG, ARGON_TTS]) and len(_cards("model_new")) == 2
    assert {r["to"] for r in _new(DR.NEW_LINE)} >= {"google:" + ARGON_IMG, "google:" + ARGON_TTS}


def test_what_the_code_leaves_out_by_design_stays_out(desk3):
    desk3.google = PAGE + "".join(_s(m, "$2.00 (text/image)", PIC) for m in (G + "3-pro-image", G + "3.1-flash-lite-image", G + "nano-banana-pro-3", G + "guava-preview", G + "5-argon-lite-image"))
    desk3.see(desk3.all + [G + "3-pro-image", G + "3.1-flash-lite-image", G + "nano-banana-pro-3", G + "guava-preview", G + "5-argon-lite-image"] + [G + "odd-" + k for k in OTHERS] + [XENON])
    assert not desk3.drawn and not desk3.said and not _cards("model_new")
    assert not [r for r in _new("gem_flash") + _new("gem_pro") if "odd-" in r.get("to", "")]          # RED for a kind that is none of ours: priced like a text model


def test_one_at_a_time_and_never_a_second_test(desk3):
    for _ in range(3): desk3.see(desk3.all + [NANO, PAPAYA], day=desk3.day + D)
    assert desk3.drawn == [NANO] and len(_cards("model_new")) == 1                                    # its own family first; while that card is open no other is sent (his tap names the role alone)
    core.store().update("Owner_Actions", "kind", "model_new", {"status": "EXPIRED"})
    for _ in range(4): desk3.see(desk3.all + [NANO, PAPAYA], day=desk3.day + 7 * D)
    assert desk3.drawn == [NANO, PAPAYA] and len(_cards("model_new")) == 2 and _models_tab()["gem_image"] == IMG


def test_two_unknown_ones_are_each_tested_once_the_cheaper_first(desk3):
    for _ in range(6):
        desk3.see(desk3.all + [PAPAYA, ARGON_IMG], day=desk3.day + 7 * D); core.store().update_where("Owner_Actions", {"kind": "model_new", "status": "OPEN"}, {"status": "EXPIRED"})
    assert desk3.drawn == [PAPAYA, ARGON_IMG] and len(_cards("model_new")) == 2                       # never in turns for ever, a paid picture each week


def test_when_the_one_in_use_is_gone_the_unknown_one_is_tested_and_then_taken(desk3, monkeypatch):
    desk3.see([PRO, FLASH, TTS, PAPAYA], dead=("gem_image",)); assert desk3.drawn == [PAPAYA] and _models_tab()["gem_image"] == PAPAYA      # RED: the role stayed on a dead model
    core.store().update("Models", "role", "gem_image", {"model": IMG}); core.set_setting("TEXT_MODEL_STATE", "{}")
    monkeypatch.setattr(DR, "_draw", lambda mid: (512, 512)); desk3.see([PRO, FLASH, TTS, PAPAYA], dead=("gem_image",)); assert _models_tab()["gem_image"] == IMG      # it failed its test: never switched untested
    desk3.see([PRO, FLASH, TTS, XENON], dead=("gem_image",)); assert _models_tab()["gem_image"] == IMG  # and one its maker's page does not name: nothing is guessed


def test_his_tap_on_the_card_of_a_known_family_finds_its_price_too(desk3):
    desk3.see(desk3.all + [NANO]); c = _cards("model_new"); assert len(c) == 1 and not _cards("text_model_price")      # RED: "The price of ... is not known"
    assert DR.answer_new(c[0], "USENEW gem_image") == "switched" and _models_tab()["gem_image"] == NANO


def test_the_text_road_is_as_it_was(desk3):
    desk3.see(desk3.all + [HELIUM]); assert [r["to"] for r in _new("gem_flash") if r["kind"] == "candidate"] == [HELIUM] and not _cards("model_new")
