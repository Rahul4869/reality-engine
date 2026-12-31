"""27 Dec: a wish worded as a question is answered AND gets its Build it card, as the plain wish does; a real question is only answered.
The weigher is planted to label every message "question" (the fault); the chat is a stand-in counting its answers. Code decides."""
import datetime as dt, json
import pytest
from whatifs import core, wa as WA
from whatifs.org import desk as DESK

T0 = dt.datetime(2026, 12, 27, 6, 0, tzinfo=dt.timezone.utc)
WISHES = ["Can the films have a cat in them?", "Why not show the price at the end?", "Could you make the voice slower?",
          "Why don't we use warmer colours in the Shorts?", "How about adding a countdown at the start?",
          "What if we made the films longer?"]
QUESTIONS = ["How many films went out this week?", "Why was yesterday's film held?", "What does this cost?",
             "When will the next Short go out?", "Which Short got the most views?", "How much money have we spent this month?"]


@pytest.fixture()
def desk_on(setting):
    setting("STRATEGY_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE"); setting("OWNER_READBACK_ON", "TRUE")


def _plant_weigher(monkeypatch, **over):
    """The weigher labels the message "question" whatever it says (unless `over` says otherwise); code must still spot the wish."""
    w = {"kind": "question", "restated": "the owner's message", "department": "none", "raises_breakout": False,
         "why": "asked as a question", "needs_code": False, "new_arm": False, "clashes": "none", "order": False}
    monkeypatch.setattr(DESK, "weigh", lambda text: {**w, **over, "restated": text})
    return w


def _plant_chat(monkeypatch):
    calls = []
    monkeypatch.setattr(WA, "chat", lambda text, deep=False: (calls.append(text), (f"Chat answer to: {text}", "", "feature"))[1])
    return calls


def _ideas():
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "idea" and r.get("status") in ("OPEN", "QUEUED")]


def _row(n):
    return next(r for r in core.store().rows("Owner_Desk") if int(r["n"]) == n)


def test_six_wishes_worded_as_questions_each_get_one_card_and_one_answer(monkeypatch, desk_on):
    _plant_weigher(monkeypatch); chat = _plant_chat(monkeypatch)
    for i, text in enumerate(WISHES):
        before, said = len(_ideas()), len(chat)
        n, _line = DESK.take(text, "dashboard", ref=f"wishq-{i}", now=T0)
        cards = _ideas()[before:]
        assert len(cards) == 1 and ["Build it", "BUILD"] in json.loads(cards[0]["buttons"]) and text in cards[0]["text"], (text, cards)
        assert chat[said:] == [text], text                                      # one chat answer, and it goes along on the row
        assert f"Chat answer to: {text}" in _row(n)["how"] and _row(n)["verdict"] == "PARKED", (text, _row(n))


def test_six_real_questions_get_an_answer_and_no_card(monkeypatch, desk_on):
    _plant_weigher(monkeypatch); chat = _plant_chat(monkeypatch)
    for i, text in enumerate(QUESTIONS):
        before, said = len(_ideas()), len(chat)
        n, _line = DESK.take(text, "dashboard", ref=f"realq-{i}", now=T0)
        assert len(_ideas()) == before, text                                    # no card for a question asking for information
        assert chat[said:] == [text] and _row(n)["verdict"] == "ANSWERED" and f"Chat answer to: {text}" in _row(n)["how"], text


def test_the_plain_wish_is_as_before(monkeypatch, desk_on):
    _plant_weigher(monkeypatch, kind="change_request", needs_code=True, order=True); chat = _plant_chat(monkeypatch)
    n, _line = DESK.take("Put a cat in the films", "dashboard", ref="wish-plain", now=T0)
    card, = _ideas()
    assert ["Build it", "BUILD"] in json.loads(card["buttons"]) and "Put a cat in the films" in card["text"], card
    assert chat == [] and _row(n)["verdict"] == "PARKED"                        # a plain wish needed no chat answer first, as today


def test_the_same_message_read_twice_gives_one_card(monkeypatch, desk_on):
    _plant_weigher(monkeypatch); chat = _plant_chat(monkeypatch)
    text = "Could you make the voice slower?"
    n1, _l = DESK.take(text, "dashboard", ref="wishq-twice", now=T0)
    n2, line2 = DESK.take(text, "dashboard", ref="wishq-twice", now=T0)         # the same arrival again: stored nothing, weighed nothing
    DESK._tick_two(T0 + dt.timedelta(hours=1))                                  # and a tick reading the desk again
    assert (n2, line2) == (n1, "") and len(_ideas()) == 1 and chat == [text], (_ideas(), chat)


def test_a_wish_as_a_question_with_the_read_back_off_also_gets_its_card(monkeypatch, desk_on, setting):
    setting("OWNER_READBACK_ON", "FALSE")                                       # the older desk door (desk.decide, the card near "Build it")
    _plant_weigher(monkeypatch); chat = _plant_chat(monkeypatch)
    n, _line = DESK.take("Can we add a countdown at the start?", "dashboard", ref="wishq-old", now=T0)
    card, = _ideas()
    assert ["Build it", "BUILD"] in json.loads(card["buttons"]) and chat == ["Can we add a countdown at the start?"], card
    assert "Chat answer to:" in _row(n)["how"], _row(n)


def test_a_whatsapp_wish_as_a_question_leaves_one_answer_to_the_inbound_chat(monkeypatch, desk_on):
    _plant_weigher(monkeypatch); chat = _plant_chat(monkeypatch)
    n, _line = DESK.take("Should we use warmer colours in the Shorts?", "whatsapp", ref="wamid.wishq", now=T0)
    assert len(_ideas()) == 1 and chat == [], _ideas()                          # wa.handle_inbound chats once after `take`, reusing this card
    assert _row(n)["verdict"] == "PARKED", _row(n)                              # never marked answered before that chat went out


def test_wish_as_question_recognises_the_request_forms_and_no_other_questions():
    for text in ("Would you change the titles to be shorter?", "Can we add a countdown at the start?",
                 "Should we put a cat in the films?", "Is it possible to use warmer colours in the Shorts?",
                 "Why don't we remove the intro?", "How about making the voice slower?", "What if we made the Shorts longer?"):
        assert DESK.wish_as_question(text), text
    for text in ("What if the Moon stopped turning?", "What if we stopped the Sun for a day?", "Can you show me this week's numbers?", "Could you tell me how much more we can spend?", "How many films went out this week?",
                 "Why was yesterday's film held?", "What does this cost?", "Has the Short been posted yet?"):
        assert not DESK.wish_as_question(text), text                            # "What if" alone is the films' subject, no wish
