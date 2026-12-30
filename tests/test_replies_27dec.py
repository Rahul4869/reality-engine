"""VIEWERS ARE ANSWERED (27 Dec 2026): the reply road under a film's first 48 hours, for Shorts and for long films alike.
Ships OFF (SHORT_ANSWERS_ON FALSE, COMMENT_REPLY_ASK_ON FALSE): nothing here turns a cell on. Fake writers and sellers only, no net."""
import datetime as dt
import pytest
from whatifs import community as COM, core, costguard as CG, drift as DR, governor as GOV, lifetime as LIFE, models as M, notify as NT, publish as PUB

NOW = dt.datetime(2027, 1, 20, 12, 0, tzinfo=dt.timezone.utc)
SAID = ["I would lie to her about the soup every single day", "The green tea spit take got me so hard",
        "Honestly my own granny would know without any tea", "The second cup at the end broke me a little",
        "He should have told her on day one", "That little cloud over the sugar was perfect",
        "I want this power for my job interviews"]


def _c(i, text, likes=3):
    return {"id": f"c{i}", "author": f"@viewer{i}", "text": text, "published": core.iso(NOW - dt.timedelta(hours=2)), "likes": likes}


@pytest.fixture
def w(setting, monkeypatch):
    setting("SHORT_ANSWERS_ON", "TRUE")
    x = type("W", (), {})(); x.age = {}; x.kind = {}; x.sent = []; x.asked = []; x.ok = True; x.say = None; x.room = True
    x.cs = [_c(i, t) for i, t in enumerate(SAID, 1)]
    x.by = {}
    core.store().append("Specials", [{"id": "SH1", "kind": "short", "title": "What If Your Grandmother Could Taste Every Lie?", "status": "POSTED", "yt_id": "ytSH1"},
                                     {"id": "SF1", "kind": "setfilm", "title": "What If You Waved At Every Bus For Ten Years", "status": "POSTED", "yt_id": "ytSF1"}])
    core.store().append("Episodes", [{"episode_id": "EP1", "title": "What If Every Door Opened Onto The Same Street?", "yt_id": "ytEP1",
                                      "status": "LIVE", "slot_et": core.iso(NOW - dt.timedelta(hours=20))}])
    x.age = {"SH1": 10, "SF1": 500, "EP1": 20}; x.kind = {"SH1": "short", "SF1": "long", "EP1": "long"}
    monkeypatch.setattr(LIFE, "_public", lambda: [(k, "yt" + k, core.iso(NOW - dt.timedelta(hours=h)), x.kind[k]) for k, h in x.age.items()])
    monkeypatch.setattr(COM, "fetch_comments", lambda vid, n=100: [dict(c) for c in x.by.get(vid, x.cs)])
    monkeypatch.setattr(DR, "yt_allowed", lambda *a, **k: True)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)

    def ask(role, system, prompt, **k):
        x.asked.append((role, system, prompt)); ids = [int(l.split(".")[0]) for l in prompt.splitlines() if l[:1].isdigit()]
        words = ["Soup", "Mustard", "Thunder", "Sugar", "Monday", "Kettle", "Office", "Pillow", "Blanket", "Spoon", "Harbour", "Ticket", "Garden", "Mirror", "Clock"]
        return x.say if x.say is not None else {"answers": [{"n": n, "text": f"{words[(n - 1) % len(words)]} number {n} is safe with us today."} for n in ids]}
    monkeypatch.setattr(M, "ask", ask)
    monkeypatch.setattr(PUB, "yt_reply", lambda cid, t: x.sent.append((cid, t)) or x.ok)
    monkeypatch.setattr(GOV, "extras_allowed", lambda est, *a, **k: (x.room, "no room"))
    return x


def _answers():
    return [r for r in core.store().rows("Comment_Queue") if r.get("kind") == "answer"]


def test_both_cells_ship_off(w, setting):
    assert core.DEFAULTS["SHORT_ANSWERS_ON"][0] == "FALSE" and core.DEFAULTS["COMMENT_REPLY_ASK_ON"][0] == "FALSE"
    setting("SHORT_ANSWERS_ON", "FALSE"); assert COM.answer_viewers(NOW) == 0 and w.asked == [] and w.sent == []      # off: no call, no post, no card


def test_the_prompt_speaks_as_the_maker_in_the_new_shape(w):
    COM.answer_viewers(NOW); system = w.asked[0][1]
    for must in ("4 to 18 words", "very words", "new turn", "one thing back", "same form in a row",
                 "thanks for watching", "our other film", "maker"):
        assert must in system, must
    assert system.count("DULL") >= 4 and system.count("ALIVE") >= 4        # four dull/alive pairs stand in the prompt the writer is sent


def test_the_next_film_is_named_in_the_ask_only_where_the_code_owns_it(w):
    w.age["SH2"] = 100; w.kind["SH2"] = "short"; w.age["EP1"] = 500
    core.store().append("Specials", [{"id": "SH2", "kind": "short", "title": "What If The Moon Hummed Back?", "status": "POSTED", "yt_id": "ytSH2"}])
    COM.answer_viewers(NOW); prompt = w.asked[0][2]
    assert "ANOTHER FILM OF OURS, ALREADY OUT" in prompt and "What If The Moon Hummed Back?" in prompt


@pytest.mark.parametrize("text, sent", [
    ("Soup tastes good.", 0),                                                    # 3 words: under the floor
    ("Soup tastes every lie and the spoon knew first today at breakfast table before the kettle sang loudly.", 1),   # 18 words
    ("Soup tastes every lie and the spoon knew first today at breakfast table before the kettle sang loudly again.", 0),  # 19 words
    ("Thanks for watching the soup lie today friend.", 0),                      # the stock phrase, never
])
def test_word_bounds_and_the_stock_phrase(w, text, sent):
    w.cs = [w.cs[0]]; w.say = {"answers": [{"n": 1, "text": text}]}
    assert COM.answer_viewers(NOW) == sent and len(w.sent) == sent


def test_a_question_that_asks_one_thing_back_goes_out_once(w):
    w.cs = [w.cs[0]]; w.say = {"answers": [{"n": 1, "text": "Would you lie about the soup every day?"}]}
    assert COM.answer_viewers(NOW) == 1 and w.sent[0][1].endswith("?")


def test_never_two_questions_in_a_row(w):
    w.cs = w.cs[:3]
    w.say = {"answers": [{"n": 1, "text": "That soup never stood a chance today."},
                         {"n": 2, "text": "Would you spill the green tea daily?"},
                         {"n": 3, "text": "Would you hide the soup daily?"}]}
    assert COM.answer_viewers(NOW) == 2 and [t for _c, t in w.sent][-1].endswith("?")


def test_a_question_that_takes_no_word_from_the_comment_is_refused(w):
    w.cs = [w.cs[0]]; w.say = {"answers": [{"n": 1, "text": "What would you tell her?"}]}
    assert COM.answer_viewers(NOW) == 0 and w.sent == []


def test_a_long_film_from_the_episodes_road_is_answered_in_its_first_48_hours(w):
    w.age["SH1"] = 500; w.by = {"ytEP1": [_c(1, "that same street again at the end broke me")]}
    assert COM.answer_viewers(NOW) == 1 and w.sent[0][0] == "c1"
    assert "a long animated film" in w.asked[0][1] and "Every Door Opened" in w.asked[0][2]


def test_a_long_setfilm_is_answered_by_the_same_rules(w):
    w.age["SF1"] = 20; w.age["SH1"] = 500; w.age["EP1"] = 500; w.by = {"ytSF1": [_c(1, "that bus driver surely knew what he was doing")]}
    w.say = {"answers": [{"n": 1, "text": "He had clearly been practising that stare for years."}]}
    assert COM.answer_viewers(NOW) == 1 and "a long animated film" in w.asked[0][1]


@pytest.mark.parametrize("text", [
    "is this AI or a real person drawing it?",                                 # asks about AI: never argued with in a reply
    "esto es muy bonito porque la abuela huele las mentiras",                  # not English
    "yeh video bahut accha hai aur dadi jhooth pakad leti hai",                # not English
    "you talentless clowns, utterly useless at drawing people",                 # an insult
    "i am 11 and i love the soup lie so much",                                 # a child may have written it
    "watch my soup film at www.soupfilm.com today please",                     # a link
])
def test_never_chosen(w, text):
    w.cs = [_c(1, text)]; assert COM.answer_viewers(NOW) == 0 and w.asked == [] and w.sent == []


def test_a_plea_for_help_is_skipped_never_joked_with_and_cards_him_once(w):
    w.cs = [_c(1, "please help me, i want to kill myself some days"), w.cs[1]]
    assert COM.answer_viewers(NOW) == 1 and [c for c, _t in w.sent] == ["c2"]           # the valid one still answered
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "viewer_distress"]
    assert len(cards) == 1 and "No reply" in cards[0]["text"] and cards[0].get("dedupe_key") == "viewer_distress|c1"
    assert all("kill myself" not in t.lower() or t == cards[0]["text"] for _c, t in w.sent)
    COM.answer_viewers(NOW + dt.timedelta(hours=13))
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "viewer_distress"]
    assert len(cards) == 1                                                             # once, never twice


def test_at_most_five_a_film_one_call_a_pass_and_the_money_line_for_a_long_film(w, setting):
    assert COM.answer_viewers(NOW) == 5 and len(w.asked) == 1 and len({c for c, _t in w.sent}) == 5
    line = next((x for x in CG.lines("long") if x["key"] == "answers"), None)
    assert line is not None and line["n"] == COM.ANSWER_H // COM.ANSWER_GAP_H and line["calls"] == {"text:viewer_answer": 1}
    assert line["inr"] == pytest.approx(line["n"] * COM.answer_inr())
    setting("SHORT_ANSWERS_ON", "FALSE"); assert not [x for x in CG.lines("long") if x["key"] == "answers"]


def test_a_reply_is_posted_once_and_never_twice(w, monkeypatch):
    class Cut(BaseException):
        pass

    def dies(cid, t):
        w.sent.append((cid, t)); raise Cut()
    monkeypatch.setattr(PUB, "yt_reply", dies)
    with pytest.raises(Cut):
        COM.answer_viewers(NOW)
    first = w.sent[0][0]
    monkeypatch.setattr(PUB, "yt_reply", lambda cid, t: w.sent.append((cid, t)) or True)
    COM.answer_viewers(NOW + dt.timedelta(hours=13))
    assert [c for c, _t in w.sent].count(first) == 1


@pytest.mark.parametrize("text", ["please help me I cannot stop laughing", "help me please, that goose again", "I need help, I watched it five times", "I hurt myself laughing at the goose"])
def test_a_laughing_plea_brings_no_card(w, text):
    assert not COM._distress(text)


def test_hurt_myself_without_a_laugh_is_still_trouble(w):
    assert COM._distress("some nights I hurt myself")
