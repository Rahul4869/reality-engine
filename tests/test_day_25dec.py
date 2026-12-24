"""25 Dec 2026, the desk after the shoe film: a finished film waits at most POST_BY_HAND_H = 24 hours for a person, from the first film on (a practice life had 7.2 days without a film); an address typed for the film a person
posted by hand sends it on to Instagram and Facebook; a fault that had its repair and came back is never said to be in repair; a long film in our drawn look answers no to YouTube's question. Offline."""
import os, re
import pytest
from whatifs import badrule as BR, builds as BLD, core, publicdoor as PD, publish as PUB, release as REL, shorts2 as SH, shown as SHOWN, silence, storyshort as ST
from tests import test_story_run as TR
from tests.test_ownhand_24dec import VID, UP, LATER, cards, film, judge, more, private, ready, row, title      # noqa: F401 - fixtures
from tests.test_story_run import quick, road      # noqa: F401 - fixtures
from tests.test_job62_badrule import SILENT, _cards, _film, road as bot      # noqa: F401 - fixture

def walk(ids, hours):
    """The tick through `hours`; {film: the hour at which it was public first}."""
    seen = {}
    for h in hours:
        now = TR.NOW + TR.H(h); SH.hand_cards(now); SH.posted_by_hand(now); REL.settle(now)
        for x in ids:
            v = row(x).get("yt_id")
            if x not in seen and v and PUB.yt_read(v)["privacy"] == "public": seen[x] = h
    return seen

def test_a_passed_film_nobody_comes_for_is_public_after_a_day_and_once(ready):
    sid, _c, sent = ready; assert core.DEFAULTS["POST_BY_HAND_H"][0] == "24"
    assert walk([sid], range(1, 24)) == {} and "yt_upload" not in sent and row(sid)["status"] == SH.HAND_WAITS
    assert walk([sid], range(24, 60)).get(sid, 99) <= 26 and sent.count("yt_upload") == 1 and row(sid)["status"] == "POSTED" and cards(sid)[0]["status"] != "OPEN"

def test_three_that_wait_go_up_one_after_the_other_and_keep_their_distance(ready):
    sid, _c, sent = ready; ids = [sid] + more(sid, 2, h=0.5); seen = walk(ids, range(1, 24 * 6)); at = [seen.get(x) for x in ids]
    assert None not in at and at[0] <= 26 and all(b - a >= 20 for a, b in zip(at, at[1:])) and sent.count("yt_upload") == 3, at

def test_the_card_says_so_in_plain_words_and_no_second_message_asks_for_what_the_pipeline_does_itself(ready, setting):
    sid, *_ = ready; c, = cards(sid); assert c["default_action"] == "24 hours after this card the pipeline puts it up itself"
    SH._hand_again(TR.NOW + TR.H(30)); assert int(float(cards(sid)[0].get("count") or 1)) == 1
    setting("POST_BY_HAND_H", "0"); SH._hand_again(TR.NOW + TR.H(30)); assert int(float(cards(sid)[0]["count"])) == 2      # where it waits for ever, the reminders stay

def test_the_silence_card_names_the_same_hours(ready, setting):
    assert "After 24 hours the pipeline does it itself" in silence.reason(LATER)[1]; setting("POST_BY_HAND_H", "0"); assert "does it itself" not in silence.reason(LATER)[1]

@pytest.mark.parametrize("typed", [True, False])
def test_the_film_posted_by_hand_goes_on_to_the_other_two_once_its_address_is_typed(film, monkeypatch, typed):      # noqa: F811
    monkeypatch.setattr(REL, "probe", lambda p: {"w": 360, "h": 640, "sec": 40.0, "fps": 30.0}); sid, channel, sent = film; core.store().update("Specials", "id", sid, {"status": SH.TRIAL_KEPT, **({"yt_id": f"https://youtu.be/{VID}"} if typed else {})}); PD.sweep(TR.NOW, only=sid); channel.append((VID, title(sid), core.iso(UP)))
    n = SH.posted_by_hand(LATER); REL.settle(LATER); REL.settle(LATER + TR.H(1)); assert (n, sorted(sent), row(sid)["status"]) == ((1, ["fb_reel", "ig_reel"], "POSTED") if typed else (0, [], SH.TRIAL_KEPT))

def test_a_fault_that_had_its_repair_and_came_back_is_not_said_to_be_in_repair(bot, monkeypatch):      # noqa: F811
    for n in (1, 2, 3): _film(f"SH{n}", SILENT)
    case = bot(); assert "The pipeline is repairing it." in _cards()[0]["text"]; os.remove(os.environ["WI_CRASH_FILE"])
    core.store().append("Run_Log", [{"ts": "2026-10-01T00:00:00Z", "message": f"repair attempt {BLD.fault_sig(case)} whatifs/storysound.py"}]); assert _film("SH4") and not _cards()
    for n in (5, 6, 7): _film(f"SH{n}", SILENT)
    c, = _cards(); assert "It had its one repair and came back; a repair by itself does not start again. Give this card to a coding assistant." in c["text"] and "is repairing it" not in c["text"] and not bot()

def test_the_bot_and_the_card_know_a_fault_by_the_same_sign():
    src = open(os.path.join(os.path.dirname(BR.__file__), "..", "tools", "repair.py"), encoding="utf-8").read(); line = re.search(r'^    sig = (.+)$', src, re.M).group(1)
    import hashlib; err = "2026-12-25 a fault 17\n" * 60; assert eval(line, {"hashlib": hashlib, "re": re, "err": err}) == BLD.fault_sig(err)

def test_a_long_film_in_our_drawn_look_answers_no(setting):
    assert core.DEFAULTS["ART_STYLE"][0] == "toybox_noir" and REL.ai_answer({"kind": "long"}) is False; setting("ART_STYLE", "photoreal"); assert REL.ai_answer({"kind": "long"}) is True

def test_the_voice_ships_as_it_speaks_today(): assert core.DEFAULTS["ELEVEN_STABILITY"][0] == "0.3"

def test_the_look_holds_whoever_is_seen_in_part_against_the_sheet():
    """The shoe film's first shot showed a stranger from the waist down where Maya stands."""
    from whatifs import storypics as SP
    assert "skin, clothes and shoes of every person seen, also in part, as on the sheet" in SP.LOOK and "not_the_same" in SP.HARD
