"""K46 (4, 5, 6): one refused idea is never a day without a film, the long films are never taken from, and the story writer puts a choice in the middle. See docs/CURRENT/SYSTEM.md."""
import json

import pytest
import time_machine

from whatifs import core, comicidea as CI, comicwrite as CW, demand as DM, governor as G, notify as NT, telling as TL
from tests.test_comicidea import LONGS, NOW, idea
from tests.test_facts import FEB, JUN, MAY, month, run, world      # noqa: F401 (world is a fixture)

TITLES = ["What If You Hummed To Every Plant For Years", "What If You Waved At Every Bus For Years", "What If You Fed Every Pigeon For Years"]


def _writer(verdicts, ideas=1):
    """A writer that brings `ideas` ideas a call and a judge that answers the calls in turn: True = all yes, False = a no on see."""
    calls = {"ideas": [], "judge": 0}
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step=""):
        if step == "wish": return {"wish": "to be noticed by someone"}
        if step == "ideas":
            at = len(calls["ideas"]); calls["ideas"].append(prompt)
            return {"ideas": [idea(title=TITLES[at + k], wish=f"to be loved by thing {at + k}") for k in range(ideas)]}
        yes = verdicts[calls["judge"]]; calls["judge"] += 1
        return {"ideas": [{"n": n, "friend": "yes", "loses": "yes", "see": "yes" if yes else "no", "stakes": "yes" if yes else "no", "rule": "yes", "catch": "yes", "best": n} for n in range(1, 4)]}
    ask.calls = calls
    return ask


def _round(monkeypatch, setting, ask, allowed=True):
    setting("COMIC_ON", "TRUE"); monkeypatch.setattr(G, "extras_allowed", lambda inr, kind="extra", ref=None: (allowed, "room")); monkeypatch.setattr(CW, "_door", ask); monkeypatch.setattr(DM, "_views_for", lambda q: [])
    CI.weekly(LONGS, NOW)
    return [d["title"] for d in CI.ideas("waiting")]


@time_machine.travel(NOW, tick=True)      # its searches are planted on that day and grow old: red from about 21 days on (1 Jan 2027)
def test_one_refused_idea_asks_once_more_with_the_reason_and_the_other_goes(monkeypatch, setting):
    ask = _writer([False, True])
    assert _round(monkeypatch, setting, ask) == [TITLES[1]]
    assert len(ask.calls["ideas"]) == 2 and ask.calls["judge"] == 2
    again = ask.calls["ideas"][1]
    assert "was refused" in again and TITLES[0] in again and "see" in again.split("was refused")[1], again[-400:]
    assert len(again) <= 1.12 * len(ask.calls["ideas"][0])


def test_when_the_others_are_refused_too_the_best_of_all_goes(monkeypatch, setting):
    ask = _writer([False, False])
    got = _round(monkeypatch, setting, ask)
    assert len(got) == 1 and got[0] in TITLES[:2] and len(ask.calls["ideas"]) == 2      # never a third ask, never nothing


def test_the_first_refused_idea_still_goes_when_all_the_others_are_worse(monkeypatch, setting):
    calls = []
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step=""):
        if step == "wish": return {"wish": "to be noticed by someone"}
        if step == "ideas":
            calls.append(prompt); return {"ideas": [idea(title=TITLES[k], wish=("to be noticed by someone", "to be fed when hungry", "to be forgiven at last")[k]) for k in ([0] if len(calls) == 1 else [1, 2])]}
        no = {"see": "no", "stakes": "no"} if len(calls) == 1 else {"see": "no", "stakes": "no", "loses": "no"}
        return {"ideas": [{"n": n, "friend": "yes", "loses": "yes", "see": "yes", "stakes": "yes", "rule": "yes", "catch": "yes", "best": n, **no} for n in range(1, 3)]}
    assert _round(monkeypatch, setting, ask) == [TITLES[0]] and len(calls) == 2


@pytest.mark.parametrize("question", ["friend", "loses", "see", "stakes"])
def test_one_no_to_one_question_never_throws_an_idea_away_it_is_mended_with_the_reason(monkeypatch, setting, question):
    ideas = [idea(), idea(title="What If Your Shadow Stayed Behind", wish="to be missed")]
    said = lambda *a, **k: {"ideas": [{"n": n, "friend": "yes", "loses": "yes", "see": "yes", "stakes": "yes", "rule": "yes", "catch": "yes", "best": n, **({question: "no, nobody could film it"} if n == 2 else {})} for n in (1, 2)]}
    got = CI.judge(ideas, said)
    assert [i["title"] for i in got] == [ideas[0]["title"], ideas[1]["title"]] and got[1]["deepen"] == [[question, "nobody could film it"]] and "deepen" not in got[0]


def test_with_no_money_to_ask_again_the_refused_idea_goes(monkeypatch, setting):
    ask = _writer([False])
    monkeypatch.setattr(G, "extras_allowed", lambda inr, kind="extra", ref=None: (True, "room"))
    setting("COMIC_ON", "TRUE"); monkeypatch.setattr(CW, "_door", ask); monkeypatch.setattr(DM, "_views_for", lambda q: [])
    said = []
    def door(inr, kind="extra", ref=None):
        said.append(inr); return (len(said) == 1, "no room")
    monkeypatch.setattr(G, "extras_allowed", door)
    CI.weekly(LONGS, NOW)
    assert [d["title"] for d in CI.ideas("waiting")] == [TITLES[0]] and len(ask.calls["ideas"]) == 1


def test_another_films_copy_never_goes_as_the_best_of_all(monkeypatch, setting):
    no = []
    ask = lambda *a, **k: {"ideas": [{"n": 1, "friend": "yes", "own": "no: it is a copy of a film", "see": "no"}]}
    monkeypatch.setattr(CI.KIND, "one", lambda *a, **k: "x"); monkeypatch.setattr(CI.KIND, "hook", lambda *a: ""); monkeypatch.setattr(CI.KIND, "at_head", lambda s, **k: s)
    assert CI.judge([idea()], ask, refused=no) == [] and no == []


# ------------------------------------------------------------------ 5: the long films stay
def _lines(monkeypatch):
    sent = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: str(k.get("dedupe_key")).startswith("strategy|mix") and sent.append(text))
    return sent


def test_shorts_win_by_far_and_the_long_films_stay(world, setting, monkeypatch):
    sent = _lines(monkeypatch); setting("FACTS_STATE", json.dumps({"mix": {"looks": 9}}))
    month(MAY, long_full=10, short_full=150)
    got = run(world, MAY)
    assert not core.S("MIX_LONG") and not core.S("MIX_SHORT") and G.max_long_videos() == 20 and G.shorts_plan(MAY) == 20
    assert "long films stay" in got[15]["done"] and not sent, (got[15], sent)


def test_a_move_from_the_shorts_is_told_to_him_in_one_line(world, setting, monkeypatch):
    sent = _lines(monkeypatch); setting("FACTS_STATE", json.dumps({"mix": {"looks": 9}}))
    month(MAY); run(world, MAY)
    assert core.S("MIX_SHORT") == "18" and len(sent) == 1 and "Shorts" in sent[0] and "long films" in sent[0] and "\n" not in sent[0], sent


def test_what_an_earlier_month_took_from_the_long_films_is_given_back(world, setting, monkeypatch):
    sent = _lines(monkeypatch); setting("MIX_LONG", "10"); setting("MIX_SHORT", "20")
    setting("FACTS_STATE", json.dumps({"MIX_LONG": "10", "MIX_SHORT": "20", "mix": {"looks": 9, "last": {"to": "short", "was": {"MIX_LONG": "", "MIX_SHORT": ""}}}}))      # the cells hold what this step wrote
    month(MAY, long_full=10, short_full=150)
    got = run(world, MAY)
    assert not core.S("MIX_LONG") and not core.S("MIX_SHORT") and "given back" in got[15]["done"] and len(sent) == 1 and "long films" in sent[0], (got[15], sent)


# ------------------------------------------------------------------ 6: the choice in the middle
def test_every_story_writer_is_told_of_the_choice_in_the_middle():
    for text in (TL.law(), CW.law()):
        line = next(l for l in text.splitlines() if "choice people would argue about" in l)
        assert "both sides costly" in line and "before" in line and "never asked" in line, line
    assert len(TL.law()) <= 1.12 * 1752 and len(CW.law()) <= 1.12 * 12128
