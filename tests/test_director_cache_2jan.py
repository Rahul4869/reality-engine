"""THE SCENE DIRECTOR'S PARTS SHARE ONE OPENING (2 Jan 2027): what all parts of a film say alike (the rules, the paper's people, the story) stands first, to the byte the same, and Claude reads it again at the repeated-text price. No key, no network."""
import pytest

from tests.test_flowplan_30dec import LINES, Purse, answer, clock_of, paper, times_of
from whatifs import comicfilm as CF, comicwrite as CW, core, flowplan as FP, models as M, paintplan as PP, scenedirector as SD

FILM = [f"{line[:-1]}, and then the night of day {k} comes." for k in range(3) for line in LINES]
CAST = [{"name": "Nora", "sex": "she", "child": False, "i": False}]


def asks(monkeypatch, lines=FILM, order=None, least=None, keep=None):
    """[(role, system, prompt)] of a film's parts, as they come to the door."""
    monkeypatch.setattr(SD, "MORE_MOST_INR", 1e6)
    if least is not None: monkeypatch.setattr(CW, "SHARED_LEAST", least)
    got = []; clock = clock_of(lines)
    def ask(role, prompt, system="", step="", max_tokens=0, **k): got.append((role, system, prompt, step, max_tokens)); return answer("\n" + prompt)
    made = FP.direct(paper(lines), times_of(clock), clock, Purse(), ask, cast=CAST); return got, made


def test_the_parts_of_a_film_have_one_opening_and_all_their_words(monkeypatch):
    now, made = asks(monkeypatch); was, as_before = asks(monkeypatch, least=99)
    assert len(now) == len(was) >= 3 and made == as_before and len({x[1] for x in now}) == 1 and len({x[1] for x in was}) == 1
    for (_r, s, p, *_x), (_r2, s0, p0, *_y) in zip(now, was):
        assert sorted((s + "\n" + p).split()) == sorted((s0 + "\n" + p0).split()) and s.startswith(s0) and CW.STORY_HEAD in s and CW.STORY_HEAD not in p and p0.startswith("THE PAPER'S PEOPLE")
        assert (s + p).replace("\n", "") == (s0 + p0).replace("\n", "")      # not one word stands elsewhere: only where the question is cut


def test_the_opening_is_marked_for_an_hour_and_what_differs_is_not(monkeypatch, setting):
    setting("PROMPT_CACHE_ON", "TRUE"); now, _made = asks(monkeypatch); sent = []
    for role, system, prompt, step, room in now:
        packed = CW.cached_law(system, step); assert str(packed) == system and packed.role == "" and M.est_tokens(packed.episode) >= core.S("CACHE_MIN_TOKENS", int)
        blocks, info = M.CacheManager().blocks(packed, "m", "sig", room); sent.append(blocks); assert info["ttl"] == ["1h"] and [b["cache_control"]["ttl"] for b in blocks] == ["1h"]
    assert all(b == sent[0] for b in sent)


@pytest.mark.parametrize("n", (1, 2))
def test_too_few_parts_pay_no_mark(monkeypatch, n):
    got, _made = asks(monkeypatch, [x for k in range(n) for x in LINES][:12 * n])
    assert len(got) < CW.SHARED_LEAST and all(CW.STORY_HEAD in p and CW.cached_law(s, step) is s for _r, s, p, step, _m in got)


def test_an_order_at_half_price_is_never_marked(monkeypatch):
    clock = clock_of(FILM); seen = []; monkeypatch.setattr(SD, "MORE_MOST_INR", 1e6)
    monkeypatch.setattr(M, "ask_batch", lambda role, system, prompt, **k: seen.append((system, prompt)) or answer(prompt))
    FP.direct(paper(FILM), times_of(clock), clock, Purse(), lambda *a, **k: pytest.fail("asked at once"), cast=CAST, order={"slot": "SCX|flow", "may": True, "wait": lambda: 0.0})
    assert len(seen) >= 3 and all(CW.STORY_HEAD in p and CW.STORY_HEAD not in s for s, p in seen)


def test_the_marked_opening_is_cheaper_by_our_own_prices_and_the_stop_knows_its_first_writing(monkeypatch):
    now, _made = asks(monkeypatch); role, system = now[0][:2]; n = len(now); part = M.est_tokens(system); p = M.prices(CW.answers(role)[1]); plain = CW.price(role, (part * n, 0)); marked = CW.price(role, (part, 0)) * (p["w1h"] + (n - 1) * p["read"])
    assert marked < plain and CW.shared_most_inr(role, system, PP.SHOTS_STEP) == pytest.approx(CW.price(role, (part, 0)) * (p["w1h"] - 1)) and CW.shared_most_inr(role, "plain words", PP.SHOTS_STEP) == 0
    assert 2 * 1.0 < p["w1h"] + p["read"]      # two asks would pay more than plain words: three is the least
