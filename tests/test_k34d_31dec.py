"""JOB K34d: a nature wish keeps its wild thing; a task kind gets no gift; a counting rule never throws good ideas away. See docs/CURRENT/SYSTEM.md."""
import uuid

import pytest

from whatifs import comicidea as CI, comicwrite as CW, direction as DIR, tellkind as TK, telling as TL, worlds as W
from tests.test_worlds_27dec import ESC, FIGHT, LOVE, SCHOOL, SURV, THRONE, asker, idea

PAINTED = (("COMIC_ON", "TRUE"), ("PAINTED_ON", "TRUE"), ("WORLDS_ON", "TRUE"), ("TELLING_ON", "TRUE"), ("TELL_KINDS_ON", "TRUE"))
GIFT = "You suddenly have, or you alone know, something impossible."


@pytest.fixture(autouse=True)
def painted(setting, monkeypatch):
    for k, v in PAINTED: setting(k, v)
    from whatifs import governor as G
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "room"))


def four_worlds():
    """Six good ideas in four worlds."""
    return [SURV, ESC, THRONE, SCHOOL, idea("What If You Were Left Alone In The Snow", "to last one winter", "survival", "known"),
            idea("What If You Broke Out Of A Tower At Night", "to get past every door", "escape", "rise")]


# ------------------------------------------------------------------ 1: a counting rule never throws good ideas away
def test_an_answer_with_four_worlds_keeps_its_ideas_and_asks_once_for_the_missing_ones():
    ask = asker({"ideas": four_worlds()}, {"ideas": [FIGHT, idea("What If You Slept In The Same Desert Twice", "to see it again", "survival", "free")]})
    stand, out = CI.make(["to make it out alive"], ask)
    titles = [i["title"] for i in stand]
    assert all(i["title"] in titles for i in four_worlds()) and FIGHT["title"] in titles and len(ask.calls) == 2, (titles, out)
    assert "What If You Slept In The Same Desert Twice" not in titles      # only ideas of a missing world are taken from the second ask
    more = ask.calls[1]["prompt"]
    assert all(w in more for w in ("survival", "escape", "throne", "school")) and "THE WISHES:" in more
    assert not any("five worlds" in why for _t, why in out)


@pytest.mark.parametrize("second", [{}, ValueError("unreadable"), CW.Held("money: no room")])
def test_when_the_second_ask_brings_nothing_what_is_there_goes_on(second):
    ask = asker({"ideas": four_worlds()}, second)
    stand, out = CI.make(["to make it out alive"], ask)
    assert len(stand) == 6 and len(ask.calls) == 2 and not any("five worlds" in why for _t, why in out), out


def test_five_worlds_and_three_forms_are_asked_once():
    ask = asker({"ideas": [SURV, ESC, THRONE, SCHOOL, FIGHT, LOVE]})
    assert len(CI.make(["to make it out alive"], ask)[0]) == 6 and len(ask.calls) == 1


# ------------------------------------------------------------------ 2: a nature wish keeps its wild thing
def test_the_line_stands_at_the_nature_wish_and_at_no_other():
    ask = asker({"ideas": []}); CI.make(["What if the wolves chose me?", "to make it out alive"], ask)
    lines = ask.calls[0]["prompt"].split("THE WISHES:\n")[1].split("\n")
    for need in ("ONE wild thing", "will", "second 20", "stronger than any human", "chose him or he owes", "own body", "disaster", "clock"):
        assert need in lines[0], need
    assert "wild thing" not in lines[1]


def test_the_judge_asks_to_see_the_wild_thing_only_where_an_idea_is_of_nature():
    wild = dict(idea("What If You Owed The Oldest Wolf A Winter", "to run with them", "nature", "survive"), tell_kind="NATURE", pitch="p")
    ask = asker({"ideas": []}); CI.judge([wild, dict(ESC, pitch="p")], ask)
    system, prompt = ask.calls[0]["system"], ask.calls[0]["prompt"]
    assert "see = can I SEE it, in pictures? Of an idea marked [nature]" in system and "catastrophe" in system
    assert prompt.count("[nature]") == 1 and "A Winter (the wish: to run with them) p [nature]" in prompt
    ask = asker({"ideas": []}); CI.judge([dict(ESC, pitch="p")], ask)
    assert "[nature]" not in ask.calls[0]["system"] + ask.calls[0]["prompt"]


def test_kinds_and_hooks_name_both_halves_in_no_more_words():
    kind, hook = TK.blocks()["NATURE"], TK.hook({"tell_kind": "NATURE"}).split("\nNATURE: ")[1]
    assert "wild thing" in kind and "own body" in kind and "wonder" in kind
    assert "something wild" in hook and "his own body" in hook and "wonder" in hook
    assert len(kind.split()) <= 63 and len(hook.split()) <= 85


def told_system(d):
    seen = []
    def ask(role, a, b="", **kw):
        seen.append(kw.get("system", b)); raise CW.Held("stop")
    ep = f"k34d-{uuid.uuid4().hex[:8]}"      # a book of its own: a stop is kept in it
    try: TL.tell(d, {}, CW.Purse(ep, spent=lambda ep: 0.0, keep=0.0, stop=1e9), ask, CW.Book(ep))
    except CW.Held: pass
    return seen[0]


def made_up(kind): return {"title": "What If You Kept A Lamp", "wish": "to keep it", "tell_kind": kind, "rule": "one rule", "catch": "one catch", "stakes": "a friend", "form": "survive"}


def test_the_nature_demand_is_the_last_line_of_its_tellers_order():
    last = told_system(made_up("NATURE")).rstrip().split("\n")[-1]
    assert last == TK.FIRST["NATURE"] and "second 20" in last and "near enough to touch" in last and "own body" in last
    assert TK.FIRST["NATURE"] not in told_system(made_up("DANGER"))


# ------------------------------------------------------------------ 3: a task kind gets no gift
@pytest.mark.parametrize("kind", ["MIND", "DETECTIVE", "ESCAPE", "THRONE", "RISE"])
def test_a_task_kind_does_not_receive_the_gift_line(kind):
    s = told_system(made_up(kind))
    assert GIFT not in s and s.count("THE DIRECTION") == 1 and "The deed is seen by second 5" in s
    s = TK.for_step(DIR.head("SYS"), "shots", {"tell_kind": kind})
    assert GIFT not in s and "THE DIRECTION" in s and "SYS" in s


@pytest.mark.parametrize("kind", ["POWER", "WISH", "NATURE", "LOVE"])
def test_the_other_kinds_keep_it(kind):
    assert told_system(made_up(kind)).count(GIFT) == 1 and TK.for_step(DIR.head("SYS"), "shots", {"tell_kind": kind}).count(GIFT) == 1


def test_a_tasked_order_keeps_the_direction_at_its_head_when_the_door_does_not_know_the_film():
    out = TK.for_step(DIR.for_kind(DIR.head("STEP: X"), "MIND"), "telling", None)      # the teller's first call: the kind is in the order, not yet on the purse
    assert out.startswith(DIR.text().split("\n")[0]) and GIFT not in out and out.endswith("STEP: X")


def test_the_cover_of_a_task_kind_loses_it_and_the_idea_order_says_so(monkeypatch):
    from whatifs import loudcover as LC, models as M
    said = []
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: said.append(system) or {"ideas": []})
    for kind in ("MIND", "WISH"):
        LC.ideas({"id": "x"}, {"title": "T", "lines": [{"say": "a b", "seen": "c"}], "paper": {"tell_kind": kind, "people": [{"name": "Ann"}]}})
    assert GIFT not in said[0] and GIFT in said[-1]
    assert "MIND, DETECTIVE, ESCAPE, THRONE, RISE: no gift; the impossible is a task done by wit." in CI._idea_system()
