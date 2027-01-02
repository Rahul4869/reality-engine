"""THE WIN IS PAID FOR (2 Jan 2027): two sentences every teller hears, the stand-in too; the one listener may name a win that cost nothing and a danger stopped by something silly. Offline, made-up stories only."""
import pytest
from whatifs import comicwrite as CW, telling as TL
from tests import test_listener_1jan as L
from tests.test_claude_end_24dec import credit, live  # noqa: F401 (fixtures)
from tests.test_k90 import poor, road, tell, writes  # noqa: F401 (two are fixtures)
from tests.test_mix_2jan import Ask

BILL = "The win is paid for: something he had at the start is gone at the end and stays gone, each story in its own coin; no luck, no stranger and no new rule takes the bill away in the last minute."
SILLY = "At the height of a danger nothing silly saves him: the joke is in how somebody says it, never in what stops the danger."
CLEAN = "A pure joke story may end clean."
AT = "He walks on and she sees the kettle at 150."


@pytest.fixture
def on(setting):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON", "JUDGED_ON"): setting(k, "TRUE")
    setting("OPENINGS_ON", "FALSE")


def once(system): return all(system.count(x) == 1 for x in (BILL, SILLY, CLEAN)) and system.index("at most twice") < system.index(BILL) < system.index(SILLY) < system.index(CLEAN)


def test_its_own_length_the_old_bar_and_the_law_unchanged():
    assert TL.PAID == f"{BILL} {SILLY} {CLEAN}" and len(TL.PAID) <= 350 and len(TL.law()) + len(TL.TELL) <= 2630 and TL.mark() == "ab6f1772"


def test_every_teller_hears_it_once_also_told_anew(on, tmp_path):
    ask = Ask({}); L.told(tmp_path, ask); assert once(ask.of("telling")["system"]) and '"teller": "' in ask.of("telling")["system"] and ask.steps() == ["telling", "telling_reader"]
    seen = []; TL.anew(L.IDEA, L.STORY, "line", CW.Purse("E", lambda ep: 0.0, 0, 1e9), lambda role, prompt, system="", **k: seen.append(system) or {"telling": L.STORY}); assert once(seen[0])


def test_the_stand_in_is_sent_the_same_once(road):
    assert tell(road); sent = [y for s, w, y, _p in writes(road) if w == "google" and s == "telling"]; assert sent and all(once(y) for y in sent) and BILL not in TL.STAND_IN


@pytest.mark.parametrize("fault", ["the win cost him nothing", "something silly stopped the danger"])
def test_the_listener_may_name_it_and_it_goes_into_the_one_mend(on, tmp_path, fault):
    ask = Ask({"cheap": {"place": AT, "fault": fault, "costs": "I no longer feared for him at all"}}, place={"old": AT, "new": "The kettle is gone for good."}); got, _b = L.told(tmp_path, ask)
    assert fault in ask.of("telling_reader")["system"] and f"A listener says {fault} here" in ask.of("telling_mend")["prompt"] and "gone for good" in got and ask.steps() == ["telling", "telling_reader", "telling_mend"]


def test_without_a_cost_or_with_another_word_it_is_no_fault(on, tmp_path):
    for n, c in enumerate((None, "x", {"place": AT, "fault": "the win cost him nothing", "costs": ""}, {"place": AT, "fault": "too short", "costs": "I no longer feared for him"})):
        ask = Ask({"cheap": c}); assert L.told(tmp_path, ask, f"N{n}")[0] == L.STORY and ask.steps() == ["telling", "telling_reader"]


def test_of_a_ready_story_it_is_one_passage_like_the_others(on):
    parts = L.parts(); cheap = {"place": AT, "fault": "the win cost him nothing"}; read = {"stop": "", "why": "", "know": "", "clear": True, "stay": True, "cheap": cheap}
    assert TL._one_passage(read, parts)["cheap"] == cheap and "cheap" not in TL._one_passage(dict(read, kids=AT), parts)
