"""K90: six lines for the stand-in writer. Claude's order stays as it was; Google, writing in Claude's place, gets the lines with the telling and its mend. Offline, made-up story."""
import json

import pytest
from whatifs import comicwrite as CW, core, models as M, telling as TL
from tests.test_claude_end_24dec import credit, live      # noqa: F401 - fixtures
from tests.test_standin_writer_25dec import LOW, poor      # noqa: F401 - fixtures

BLOCK = ("FOR THIS WRITER: (1) Say the rule of the power in one short sentence the first time it is used; nothing later breaks it. (2) Name a thing in full once; after that one short word for it. "
         "No number, weight or height twice. (3) Every person with a name wants something of his own, small and human, and says it. (4) At least once a minute something makes the listener grin: "
         "what somebody does or says while the danger runs, never a comment on it. (5) At least three places that look nothing like each other. (6) The last line is a deed or something somebody says. "
         "Never a lesson, never a choice put to the listener, never a question.")
TELL = "A mother had one night left with her boy. The river lord wanted him by dawn. It stood. Make me, said the boy, and the river ran up the hill."
IDEA = {"title": "The Boy Who Told The River", "wish": "a boy the water obeys"}


@pytest.fixture
def road(poor, monkeypatch, setting, tmp_path):
    """The real road to the model (comicwrite._door, models.ask); only the two sellers are stood in. road.sent = [(step, seller, system, prompt)]."""
    setting("TELLING_ON", "TRUE"); monkeypatch.setattr(TL, "shortest_words", lambda: 0); monkeypatch.setattr(TL, "least_words", lambda: 0); monkeypatch.setattr(TL, "openings", lambda idea, spine, text, *a: text)
    sent, now = [], [""]

    def answer(step):
        if step == "telling": return {"telling": TELL}
        if step == "telling_mend": return {"old": "It stood.", "new": "It stood like a wall."}
        return {"stop": "It stood.", "why": "nothing happens", "know": "does he win"} if step == "telling_reader" else {}

    def seller(name):
        def call(r, system, prompt, *a, **k):
            sent.append((now[0], name, str(system), str(prompt))); return json.dumps(answer(now[0]))
        return call
    monkeypatch.setattr(M, "_claude", seller("claude")); monkeypatch.setattr(M, "_gemini", seller("google")); monkeypatch.setattr(M, "discover_models", lambda *a, **k: {})      # nothing is connected

    def ask(role, prompt, **kw):
        now[0] = kw["step"]; return CW._door(role, prompt, **kw)
    poor.sent, poor.ask, poor.seller, poor.dir = sent, ask, seller, tmp_path
    return poor


def purse(ep="SC1"): return CW.Purse(ep, spent=lambda ep: 0.0, keep=0, stop=1e9)
def tell(road, ep="SC1"): return TL.tell(IDEA, {}, purse(ep), road.ask, CW.Book(ep, str(road.dir / ep)))
def writes(road): return [(s, w, system, prompt) for s, w, system, prompt in road.sent if s in ("telling", "telling_mend")]


def test_claudes_order_is_unchanged_to_the_letter_and_the_stand_ins_is_it_plus_the_block_once(road):
    road("ANTHROPIC_FUNDED_USD", "60"); tell(road, "SC1"); claude = writes(road); road.sent.clear()
    road("ANTHROPIC_FUNDED_USD", "15"); tell(road, "SC2"); google = writes(road)
    assert [(s, w) for s, w, _y, _p in claude] == [("telling", "claude"), ("telling_mend", "claude")] and [(s, w) for s, w, _y, _p in google] == [("telling", "google"), ("telling_mend", "google")]
    assert not any("FOR THIS WRITER" in system + prompt for _s, _w, system, prompt in claude)
    for (_a, _b, system, prompt), (_c, _d, theirs, asked) in zip(claude, google):
        assert theirs == system + "\n\n" + BLOCK and asked == prompt and theirs.count("FOR THIS WRITER") == 1 and "FOR THIS WRITER" not in asked


def test_a_reader_is_never_told_how_to_write(road):
    tell(road)
    assert [s for s, *_ in road.sent if s == "telling_reader"] and not any("FOR THIS WRITER" in system + prompt for s, _w, system, prompt in road.sent if s not in ("telling", "telling_mend"))


def test_claude_says_in_the_middle_of_the_call_that_its_money_is_gone(road, monkeypatch):
    road("ANTHROPIC_FUNDED_USD", "60")

    def empty(r, system, *a, **k):
        road.sent.append(("telling", "claude", str(system), "")); raise RuntimeError(LOW)
    monkeypatch.setattr(M, "_claude", empty)
    assert tell(road)
    claude = [y for s, w, y, _p in road.sent if w == "claude"]; google = [y for s, w, y, _p in writes(road) if w == "google"]
    assert claude and not any(BLOCK in y for y in claude) and len(google) == 2 and all(y.count(BLOCK) == 1 for y in google)


def test_a_story_the_stand_in_began_keeps_the_block_in_a_later_job_after_a_recharge(road, monkeypatch):
    book = CW.Book("SC3", str(road.dir / "SC3")); p = purse("SC3"); read = lambda d: d
    book.get("telling", p, lambda: TL._ask(p, road.ask, "telling", "the order", "the idea", read))
    monkeypatch.setattr(M, "_ONE_WRITER", {}); road("ANTHROPIC_FUNDED_USD", "60"); road.ready[0] = 9      # the next job: Claude has money again
    book.get("telling_anew", p, lambda: TL._ask(p, road.ask, "telling_mend", "the mend", "the place", read))
    assert [(w, y.count(BLOCK)) for _s, w, y, _p in road.sent] == [("google", 1), ("google", 1)]


def test_a_story_the_stand_in_began_is_not_ordered_from_claude_at_half_price(road, monkeypatch):
    M._ONE_WRITER["SC4"] = "g"; road("ANTHROPIC_FUNDED_USD", "60")
    monkeypatch.setattr(CW, "LATER", {"paper": "SC4", "urgent": False, "group": None, "may": True, "wait": None, "held": 0.0, "files": []}); monkeypatch.setattr(CW, "half_on", lambda: True)
    monkeypatch.setattr(M, "ask_batch", lambda *a, **k: pytest.fail("an order to Claude for the stand-in's story"))
    book = CW.Book("SC4", str(road.dir / "SC4")); p = purse("SC4")
    book.get("telling", p, lambda: TL._ask(p, road.ask, "telling", "the order", "the idea", lambda d: d))
    assert [(w, y.count(BLOCK)) for _s, w, y, _p in road.sent] == [("google", 1)]


def test_the_mark_is_taken_back_after_the_call(road):
    tell(road); road.sent.clear()
    M.ask("story_writer", "another order", "p", episode="SC9")
    assert road.sent[0][2] == "another order"
