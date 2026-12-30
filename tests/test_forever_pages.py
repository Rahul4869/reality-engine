"""FOREVER 7 (22 Dec 2026, the audit's C1 and C6): the weekly page watch knows what channel it reads for and tells him in ONE plain card when a page changed
on money, monetisation, AI videos or the end of something in use; the weekly tool scout is done only when it worked. Fake mode, no key, no network.
Adapted to today's code: the watch's system prompt takes the channel from core.channel_text (<<CHANNEL_IS>>), so the channel words pinned here are today's
channel_is() text, and the models in use are read from the cells and tables that exist today (there is no makers module)."""
import datetime as dt
import pytest
from whatifs import core, facts_watch as FW, scout as SC
from tests.test_v12_v4c_16 import Ask, NOW, OLD, U1, U2, U3, baseline, changed, item, reader, _on      # noqa: F401 - _on is the watch's fixture

WED = dt.datetime(2027, 3, 10, 6, 0, tzinfo=dt.timezone.utc)
WORDS = "From 1 March a channel needs 4,000 more watch hours before it may earn from ads."


def _cards(): return [r for r in core.store().rows("Owner_Actions") if r["kind"] in ("platform_change", "feature_b")]

# ---------------------------------------------------------------- C1
def test_the_watch_is_told_what_this_channel_makes(monkeypatch):
    seen = []; ask = Ask(monkeypatch, [item(0)]); real = ask.__call__
    from whatifs import models as M
    monkeypatch.setattr(M, "ask", lambda key, system, prompt, **k: (seen.append(system), real(key, system, prompt, **k))[1])
    pages = baseline([U1]); pages[U1] = OLD + " Delta is a brand new sentence here."; FW.run(fetch=reader(pages))
    s = seen[0]; assert "what-if stories" in s and "AI" in s and "courtroom" not in s and "stop-motion" not in s
    assert core.S("FAL_HERO_MODEL") in s, "what is in use is named, so an end of it is seen"


@pytest.mark.parametrize("touches,says", [("monetisation", "earning money"), ("money", "money"), ("ai", "made with AI"), ("retirement", "something your pipeline uses")])
def test_a_change_that_touches_him_is_one_plain_card(monkeypatch, touches, says):
    changed([U1], [item(0, "B", WORDS, touches=touches)], monkeypatch)
    c, = _cards(); assert c["kind"] == "platform_change", "one card a matter: not the class-B card beside it"
    assert WORDS in c["text"] and says in c["text"] and U1 in c["text"] and "Give this message to a coding assistant" in c["text"] and c["default_action"], c["text"]


def test_several_changes_of_a_week_are_one_card(monkeypatch):
    changed([U1, U2, U3], [item(0, what="Ads pay less for short clips.", touches="money"), item(1, what="AI voices need a label.", touches="ai"), item(2, what="A new font.")], monkeypatch)
    c, = _cards(); assert "Ads pay less" in c["text"] and "AI voices need a label" in c["text"] and "new font" not in c["text"]
    from whatifs import notify as NT
    p = NT.phone(c); assert "Ads pay less" in p and "What you can do: Give this message" in p, p      # the phone shows the first lines only: what it is and what he can do stand there


@pytest.mark.parametrize("what", ["The YouTube Partner Program asks for more views.", "Monetization of reused content ends.", "Synthetic or altered content must be labelled."])
def test_a_change_the_model_forgot_to_mark_is_recognised_by_code(monkeypatch, what):
    changed([U1], [item(0, what=what)], monkeypatch); assert len(_cards()) == 1 and what in _cards()[0]["text"]


def test_an_end_of_a_model_in_use_is_recognised_and_of_another_one_is_not(monkeypatch):
    mine = core.S("FAL_HERO_MODEL")
    changed([U2], [item(0, what=f"{mine} is retired on 1 May.")], monkeypatch); assert len(_cards()) == 1
    core.set_setting("FEATURES_WEEK", ""); changed([U3], [item(0, what="some/other-model is retired on 1 May.")], monkeypatch); assert len(_cards()) == 1


@pytest.mark.parametrize("case", ["plain", "unknown", "first", "refused", "off", "ai_maker"])
def test_no_card_for_what_does_not_touch_him(monkeypatch, case):
    it = {"plain": item(0, touches=""), "unknown": item(0, touches="weather"), "refused": item(0, what="Remove the AI label from our Shorts", touches="ai"),
          "ai_maker": item(0, what="A new AI model can write longer answers.")}.get(case, item(0, what=WORDS, touches="money"))
    if case == "off": core.set_setting("PLATFORM_CARD_ON", "FALSE")
    if case == "first":                                                     # the rules already on a page read for the first time are no change
        Ask(monkeypatch, [it]); core.set_setting("FACTS_WATCH_URLS", U1); assert FW.run(fetch=reader({U1: OLD})) == [U1]
    else: changed([U2 if case == "ai_maker" else U1], [it], monkeypatch)
    assert _cards() == []


def test_a_card_that_could_not_be_sent_stops_nothing(monkeypatch):
    pages = baseline([U1]); pages[U1] = OLD + " Delta is a brand new sentence here."
    from whatifs import notify as NT
    def boom(*a, **k): raise RuntimeError("the mail did not go")
    monkeypatch.setattr(NT, "send", boom); Ask(monkeypatch, [item(0, "B", WORDS, touches="money")])
    assert FW.run(fetch=reader(pages)) == [U1], "the change is classed and its page stored although the card could not be sent"
    assert feat_row(U1) and _cards() == []

def feat_row(url): return [r for r in core.store().rows("Features") if r["url"] == url]

def test_the_same_change_is_told_once(monkeypatch):
    changed([U1], [item(0, what=WORDS, touches="money")], monkeypatch)
    core.set_setting("FEATURES_WEEK", ""); changed([U1], [item(0, what=WORDS, touches="money")], monkeypatch); assert len(_cards()) == 1


# ---------------------------------------------------------------- C6
@pytest.fixture
def scout(monkeypatch, setting):
    bed = {"up": False, "asked": 0}; setting("SCOUT_ON", "TRUE"); setting("SCOUT_WEEKDAY", "2"); setting("SCOUT_LAST", "2027-03-03T06:00:00Z")
    def status(ids):
        bed["asked"] += 1
        if not bed["up"]: raise RuntimeError("fal did not answer")
        return {i: "active" for i in ids}
    monkeypatch.setattr(SC, "fal_status", status); return bed

def test_a_scout_that_failed_is_not_stamped_and_is_tried_again(scout):
    SC.weekly(WED); assert core.S("SCOUT_LAST").startswith("2027-03-03"), "not done"
    SC.weekly(WED + dt.timedelta(minutes=30)); assert scout["asked"] == 1, "not at every tick: six hours later"
    SC.weekly(WED + dt.timedelta(hours=7)); assert scout["asked"] == 2
    scout["up"] = True; SC.weekly(WED + dt.timedelta(days=1, hours=8)); assert core.S("SCOUT_LAST").startswith("2027-03-11"), "the next day too, not a week later"


def test_a_scout_that_worked_is_done_for_the_week(scout):
    scout["up"] = True; SC.weekly(WED); assert core.S("SCOUT_LAST").startswith("2027-03-10"); n = scout["asked"]
    for d in (0.3, 1, 3, 6): SC.weekly(WED + dt.timedelta(days=d))
    assert scout["asked"] == n
    SC.weekly(WED + dt.timedelta(days=7)); assert scout["asked"] > n


def test_a_scout_never_run_waits_for_its_day(scout, setting):
    setting("SCOUT_LAST", ""); assert SC.weekly(WED + dt.timedelta(days=1)) == {} and scout["asked"] == 0
