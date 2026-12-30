"""27 Dec 2026: THE PROMISE, THEN WIDE - before any plot, every long film and story Short gets its own promise, its too-small things and moments others would want to live; a power film's strangers answer want/nonsense, never him."""
import json
import os
import re

import pytest

from whatifs import direction as DIR
from whatifs import comicwrite as CW
from whatifs import comicidea as CI
from tests.test_powerlaw_27dec import PowerWriter

POWER_TEXT = """# THE LAW OF A POWER FILM (27 Dec 2026, second version). Where it differs from the long films' law, this one holds. Craft only.
MEASURED on five winning films (265,000 to 1.5 million views): the seconds viewers play again are those in which something STRONG comes at the hero, sure to win, and one calm act breaks it while others watch.
1. POWER IS FELT ONLY AGAINST SOMETHING. Every show of power names: WHO or WHAT comes at him and should win; the ONE calm act; what breaks; WHO SEES IT and how their face changes. A wonder in which nobody is beaten is not power: out.
2. THE TEST OF EVERY DEED: would the viewer want to do exactly this himself? "Nonsense" or "so what": out. Wild, and it makes sense by the film's one rule.
3. SECOND 0 TO 15: the greatest scale of the first half, with the mightiest foe so far, and the deed that breaks him. Then the title's question. The film later passes this moment.
4. NEVER the smallest use (queues, cars, shops, offices, police). An ordinary touch of heart: at most 15 seconds near the beginning; it carries the end.
5. THE POWER IS IN HIM. Never a paper, a ring, a device, an app. It is discovered in deadly danger, not in a test.
6. HE IS CALM; THE OTHERS SWEAT. One quiet word. He loses his calm ONCE, for somebody he loves: that is the hardest moment of the middle.
7. EACH FOE IS MIGHTIER THAN THE LAST AND COMES BECAUSE OF THE LAST DEED. A new deed every 8 to 15 seconds; no two alike in kind, size, colour or feeling.
8. ONE FOE IS CLEVER and finds a way round the power; the hero finds a better one. So the rule is learned by watching.
9. THE RULE HAS A FUNNY FLAW, laughed at early. The flaw becomes his greatest strength in the middle and the last foe's end. The viewer could have known.
10. THE LAST FOE IS TRULY STRONGER. It takes the power. The lowest point: everything he won bows to the other. No rescue from outside, no new power.
11. THE WAY OUT stood before our eyes from the first minute and comes out of the title.
12. LAST PICTURE: small, warm, a grin; it turns the title round.
13. NO SCENE UNDER PULSE 7 for a viewer who has seen every great fight. A quiet scene lasts at most 8 seconds and stands right after the highest point.
14. OUR OWN: no figure, name, blow or picture of a known film, anime or comic."""

TEST_VIEWER = ("You are twenty-four. You have seen the greatest fights ever drawn, twice, and dream of being the strongest there is. "
               "You clicked this film because of its title, and a hundred others wait one tap away. "      # RULES 16 and 40: the reader is the audience that clicks such films
               "Two kinds of film lose you at once: small everyday tricks with a superpower, and pretty nonsense in which nobody is beaten.")

KINDS = ("awe", "joy", "dread", "love", "pride", "wonder", "fury", "warmth")
SIZES = ("person", "town", "world", "beyond")


@pytest.fixture(autouse=True)
def _promise_on(setting):
    setting("COMIC_DRAWER", "cutout"); setting("POWER_LAW_ON", "TRUE"); setting("PROMISE_ON", "TRUE"); setting("ENDING_GUESS_ON", "FALSE")


def moment(i, **kw):
    m = {"foe": f"the rival crew {i} that should win the square",
         "act": f"he crosses the flooded square{i} and lifts the gate",
         "breaks": f"the gate{i} breaks open before the crowd",
         "seen_by": f"the whole village{i} watches",
         "kind": KINDS[(i - 1) % len(KINDS)], "size": SIZES[(i - 1) % len(SIZES)]}
    m.update(kw); return m


def promise_reply(moments=None, promise="to be loved truly at its wildest", too_small=None):
    return {"promise": promise,
            "too_small": too_small or ["skipping the queue at the shop", "cutting through traffic on the road", "a favour from a clerk"],
            "nonsense": ["floating stars over a quiet field"],
            "moments": moments if moments is not None else [moment(i) for i in range(1, 25)]}


def pick_from(prompt):
    out = []
    for n, text in re.findall(r"^(\d+)\.\s+(\{.*\})$", prompt, re.M):
        if "zurpnonsense" in text: out.append({"n": int(n), "want": "nonsense", "pulse": 9})
        elif "zurpkeep" in text: out.append({"n": int(n), "want": "yes", "pulse": 10})
        elif "lowpulse" in text: out.append({"n": int(n), "want": "yes", "pulse": 5})
        else: out.append({"n": int(n), "want": "yes", "pulse": 9})
    return {"picks": out}


class PromiseWriter(PowerWriter):
    """The powerlaw test writer, plus the two promise calls kept whole."""
    def __init__(self, replies=(), **kw):
        super().__init__(**kw); self.promise_replies = list(replies)

    def __call__(self, role, prompt, **kw):
        step = kw.get("step", "")
        if step == "promise":
            self.calls.append({"role": role, "step": step, "system": kw.get("system", ""), "prompt": prompt})
            r = self.promise_replies.pop(0) if self.promise_replies else {}
            return r(prompt) if callable(r) else r
        if step == "promise_pick":
            self.calls.append({"role": role, "step": step, "system": kw.get("system", ""), "prompt": prompt})
            return pick_from(prompt)
        return super().__call__(role, prompt, **kw)


def run_with(tmp_path, w, idea, ep="PM1"):
    return CW.run(idea, ep, ask=w, spent=lambda e: 0.0, work=str(tmp_path / ep), tries=(1, 1))


LOVE_IDEA = {"title": "What if someone loved you back from the first sight", "wish": "to be loved truly and wildly", "power": False}


def test_the_law_text_is_exact_and_both_cells_ship_true():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "whatifs", "data", "story", "POWER_LAW.md")
    assert open(path, encoding="utf-8").read().strip() == POWER_TEXT
    from whatifs import core
    assert core.DEFAULTS["POWER_LAW_ON"][0] == "TRUE" and core.DEFAULTS["PROMISE_ON"][0] == "TRUE" and CW.promise_on()


def test_a_love_topics_order_carries_its_own_promise_and_no_cosmic_words_of_the_law(tmp_path):
    w = PromiseWriter(replies=[promise_reply()])
    run_with(tmp_path, w, dict(LOVE_IDEA))
    spine = w.by_step("spine")[0]
    order = spine["system"] + "\n" + spine["prompt"]
    assert "THE PROMISE: to be loved truly at its wildest" in order
    assert "TOO SMALL:" in order and "skipping the queue at the shop" in order
    assert "MOMENTS OTHERS WOULD WANT TO LIVE (take the best, chain them by cause, change them freely)" in order
    assert "he crosses the flooded square1 and lifts the gate" in order
    for cosmic in ("supremacy over the world and the universe", "THE LAW OF A POWER FILM", "someone treated you like nothing"):
        assert cosmic not in order, cosmic
    assert [c["role"] for c in w.by_step("promise")] == ["story_writer"]
    pick = w.by_step("promise_pick")[0]
    assert pick["role"] == "gem_pro" and pick["system"].startswith(DIR.head(CW.PICK_VIEWER + "\nThe title: " + LOVE_IDEA["title"])) and "strongest" not in pick["system"] + pick["prompt"]      # a love topic is not judged by the fighter


def test_a_moment_without_a_foe_is_thrown_out():
    ms = [moment(1, foe="", act="deedwithoutfoe zurpnofoe")] + [moment(i) for i in range(2, 25)]
    got = CW.read_promise(promise_reply(ms))
    assert len(got["moments"]) == 23 and all("zurpnofoe" not in m["act"] for m in got["moments"])


def test_queue_in_too_small_throws_out_a_queue_moment():
    ms = [moment(1, act="he skips the queue at the shop zurpqueue")] + [moment(i) for i in range(2, 25)]
    got = CW.promise_filter(ms, ["skipping the queue at the shop"])
    assert all("zurpqueue" not in m["act"] for m in got) and len(got) == 23


def test_too_few_kinds_asks_once_more_and_only_once(tmp_path):
    awe1 = promise_reply([moment(i, kind="awe", act=f"awe deed one {i}") for i in range(1, 25)])
    awe2 = promise_reply([moment(i, kind="awe", act=f"awe deed two {i}") for i in range(1, 25)])
    w = PromiseWriter(replies=[awe1, awe2]); run_with(tmp_path, w, dict(LOVE_IDEA), ep="PM2")
    calls = w.by_step("promise"); assert len(calls) == 2
    assert "6 different kinds" in calls[1]["prompt"]
    assert w.by_step("spine"), "the film goes on with what there is"


def test_a_nonsense_moment_never_reaches_the_spine(tmp_path):
    ms = [moment(1, act="he floats zurpnonsense over the roofs"), moment(2, act="a quiet lowpulse moment"),
          moment(3, act="he lifts the fallen bridge zurpkeep")] + [moment(i) for i in range(4, 25)]
    w = PromiseWriter(replies=[promise_reply(ms)]); run_with(tmp_path, w, dict(LOVE_IDEA), ep="PM3")
    order = w.by_step("spine")[0]["prompt"] + w.by_step("spine")[0]["system"]
    assert "zurpnonsense" not in order and "lowpulse" not in order
    assert "zurpkeep" in order
    for c in w.by_step("spine"): assert "zurpnonsense" not in c["prompt"]


def test_a_second_run_makes_no_promise_call_and_the_row_keeps_the_promise(tmp_path):
    idea = dict(LOVE_IDEA); CI.file_ideas([dict(idea)], None)
    w = PromiseWriter(replies=[promise_reply()]); run_with(tmp_path, w, idea, ep="PM4")
    assert idea["promise"]["promise"] == "to be loved truly at its wildest"
    assert CI.ideas()[0]["promise"]["promise"] == "to be loved truly at its wildest"
    w2 = PromiseWriter(); run_with(tmp_path, w2, idea, ep="PM5")
    assert w2.by_step("promise") == [] and w2.by_step("promise_pick") == []
    assert "THE PROMISE:" in w2.by_step("spine")[0]["prompt"]


def test_no_money_writes_the_film_as_before_and_the_promise_never_stops_it(tmp_path):
    idea = dict(LOVE_IDEA); w = PromiseWriter(replies=[promise_reply()])
    purse = CW.Purse("PM6", spent=lambda e: 10 ** 6)
    assert CW.promise_step(idea, purse, w, CW.Book("PM6", str(tmp_path / "b"))) is None
    assert w.calls == []
    with pytest.raises(CW.Held):
        CW.run(dict(LOVE_IDEA), "PM7", ask=w, spent=lambda e: 10 ** 6, work=str(tmp_path / "c"))
    assert w.by_step("promise") == [] and w.by_step("promise_pick") == []


def test_the_cell_false_leaves_every_order_as_before(tmp_path, setting):
    setting("PROMISE_ON", "FALSE")
    w = PromiseWriter(replies=[promise_reply()]); run_with(tmp_path, w, dict(LOVE_IDEA), ep="PM8")
    assert w.by_step("promise") == [] and w.by_step("promise_pick") == []
    assert all("THE PROMISE:" not in c["prompt"] and "THE PROMISE:" not in c["system"] for c in w.calls)
    assert all(c["system"] == CW.STRANGER for c in w.by_step("strangers"))
    from whatifs import storyshort as SS
    assert "THE PROMISE:" not in SS.ask_words({"title": "t", "wish": "w", "promise": promise_reply()})


def test_the_test_viewer_and_the_want_nonsense_mends_for_a_power_film():
    assert CW.TEST_VIEWER == TEST_VIEWER
    assert '"want"' in CW.STRANGER_POWER and '"nonsense"' in CW.STRANGER_POWER and '"aura"' in CW.STRANGER_POWER
    assert '"him"' not in CW.STRANGER_POWER and '"him"' not in CW.READER_POWER
    assert '"want":' not in CW.STRANGER and '"nonsense":' not in CW.STRANGER
    from tests.test_comicwrite import spine as cw_spine
    d = cw_spine(); d["power"] = True
    two = [{"pulse": [9] * 12, "want": [1, 2], "nonsense": [2, 5, 9], "aura": [2, 5]},
           {"pulse": [9] * 12, "want": [1], "nonsense": [5, 7], "aura": [2]}]
    notes = CW.power_notes(d, two)
    assert not any("'him'" in n for n in notes)
    assert any('"want"' in n and "fewer than half" in n for n in notes), notes
    ns = [n for n in notes if "nonsense" in n]
    assert len(ns) == 3 and {n.split(":")[0] for n in ns} == {"scene 2", "scene 5", "scene 7"}, notes
    assert any(n.startswith("scene 2") and "aura" in n for n in notes)


def test_promise_for_a_story_short_uses_the_same_two_calls():
    def ask(role, prompt, **kw):
        if kw.get("step") == "promise": return promise_reply()
        if kw.get("step") == "promise_pick": return pick_from(prompt)
        raise AssertionError(kw.get("step"))
    got = CW.promise_for("What if someone loved you back", "to be loved truly", "PM9", ask=ask)
    assert got["promise"] == "to be loved truly at its wildest" and len(got["moments"]) >= 1
    from whatifs import storyshort as SS
    order = SS.ask_words({"title": "t", "wish": "w", "promise": got})
    assert "THE PROMISE: to be loved truly at its wildest" in order


def test_a_short_topic_with_a_promise_carries_it_in_its_writers_system(monkeypatch):
    from whatifs import models as M
    from whatifs import shorts2 as SH
    seen, real = [], M.ask_many
    def cap(jobs):
        seen.extend(str(j["system"]) for j in jobs); return real(jobs)
    monkeypatch.setattr(M, "ask_many", cap)
    SH.write({"premise": "What if you could stop time?", "promise": promise_reply()}, "S1", "you_pov", "PMSHORT1", [])
    assert seen and all("THE PROMISE: to be loved truly at its wildest" in s for s in seen)


def test_a_power_films_moments_are_judged_by_the_test_viewer(tmp_path):
    w = PromiseWriter(replies=[promise_reply()])
    run_with(tmp_path, w, dict(LOVE_IDEA, power=True))
    assert w.by_step("promise_pick")[0]["system"].startswith(DIR.head(TEST_VIEWER))
