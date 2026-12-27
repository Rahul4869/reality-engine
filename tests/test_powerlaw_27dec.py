"""27 Dec 2026: a film whose wish is a power gets POWER_LAW and the test viewer; a plain film's orders do not change by one letter."""
import json
import os

import pytest

from whatifs import comicwrite as CW
from whatifs import comicidea as CI
from tests.test_comicwrite import LOSS, RULE, Writer, spine as cw_spine

POWER_TEXT = """# THE LAW OF A POWER FILM (27 Dec 2026). Where it differs from the long films' law, this one holds. Craft only.
1. SECOND 0 TO 12: the power near its height, against somebody who has real power over him. He says or does almost nothing; the whole picture obeys. Then the title's question. The film later passes this moment and goes far beyond it.
2. THEN THE VIEWER'S OWN DAY in one breath, at most 12 seconds: four to six hurts everybody knows (a card that is declined with people behind him, a message seen and not answered, a door that stays shut), one picture and one sound each. One of them he did to somebody who loves him. That one decides the end.
3. THE POWER IS IN HIM: his voice, his eyes, his hand. Never a paper, a device, an app, a ring.
4. HE IS CALM; THE OTHERS SWEAT. He never runs, begs, pushes or explains while he has the power. The less he does, the more happens. Best is one quiet word. When he strains, the power is failing, and the viewer is afraid.
5. EVERY WISH PAYS BACK ONE OF THE HURTS, larger than it was: first for himself, then for others who had the same hurt.
6. IT CLIMBS: people near him, the city, machines, nations, nature, the sky. Each demonstration is bigger than the last or turns it round, follows from it, and fits into one strong picture a viewer would stop and send to a friend. A new one every 8 to 15 seconds. The same trick never twice.
7. NO SCENE UNDER PULSE 7. A quiet scene lasts at most 8 seconds and cuts deepest just after the highest point.
8. ONE RULE, SEEN and never explained, before the second minute. It closes every way round; the enemy uses it; the last word is made of it.
9. IT COSTS from the first minute, and the cost is counted down before our eyes.
10. HIS OWN SHOWING OFF makes the great danger. His own careless word of the morning comes back as the enemy, and everything he did comes at him.
11. THE END: one use left, the highest stake, everybody the viewer has met. He could save himself; he does something nobody could do all day. It turns the title round.
12. LAST PICTURE: small, warm, a grin; then the power is held out to the viewer.
13. Cheap, never: animals as bodyguards, dancing policemen, machines that talk or bow, a tied-up loved one, slogans about peace, a joke that makes him small."""

TEST_VIEWER = ("You are twenty-two. It is half past midnight. You had a rotten day, someone treated you like nothing, and you lie in bed with the phone. "
               "You want to feel supremacy over the world and the universe, and not one dull second. Your thumb is on the next film.")
REPLACED = ("He fails before he can", "0 to 15 s: one small unfair", "every step a NEW USE", "12 s without joke",
            "At least four joke kinds", "The first 30 seconds: sentence one")


@pytest.fixture(autouse=True)
def _drawer(setting):
    setting("COMIC_DRAWER", "cutout"); setting("POWER_LAW_ON", "TRUE")


class PowerWriter(Writer):
    """The comicwrite test writer, with the power strangers/readers and every call kept whole."""
    def __init__(self, mode="good", markers=(), **say):
        super().__init__(**say)
        self.calls, self.mode, self.markers = [], mode, list(markers)
        self.n_strangers = self.n_readers = 0

    def __call__(self, role, prompt, **kw):
        step = kw.get("step", "")
        self.calls.append({"role": role, "step": step, "system": kw.get("system", ""), "prompt": prompt})
        if step == "spine":
            d = cw_spine(); marker = self.markers.pop(0) if self.markers else ""
            if marker:
                for s in d["scenes"]: s["what"] = s["what"].replace("kettle", marker)
            if self.mode == "older-power": d["power"] = True
            return d
        if step == "mend":
            return json.loads(prompt.split("THE SPINE\n", 1)[1].split("\n\nWHAT", 1)[0])
        if step == "strangers":
            self.n_strangers += 1; return self._stranger(prompt)
        if step == "choose":
            parts = prompt.split("VERSION "); letter = {p[0]: p for p in parts[1:] if p[:1].isalpha()}
            one = next(a for a, t in letter.items() if "plotone" in t); other = next(a for a in letter if a != one)
            return {"order": [one, other], "why": {a: "x" for a in letter}}
        if step == "readers":
            self.n_readers += 1; return self._readers()
        return super().__call__(role, prompt, **kw)

    def _stranger(self, prompt):
        base = {"retell": "a man, a kettle and a lie", "rule": RULE, "loss": LOSS, "leave": 0, "next": "", "back": False}
        good = dict(base, pulse=[9] * 12, him=[1, 2, 3], aura=[])
        if "plottwo" in prompt: return good
        if "plotone" in prompt: return dict(base, pulse=[5] * 12, him=[1, 2, 3], aura=[])
        if self.mode == "lowfirst" and self.n_strangers == 1:
            p = [9] * 12; p[2] = 4; return dict(base, pulse=p, him=[1, 2, 3], aura=[])
        if self.mode == "himfirst" and self.n_strangers <= 2: return dict(base, pulse=[9] * 12, him=[1], aura=[])
        return good

    def _readers(self):
        pulse = [9] * 40
        if self.mode == "readerlow" and self.n_readers == 1: pulse[1] = 3
        return {"windows": [{"i": k, "laughed": True, "felt": True, "bored": False} for k in range(40)], "facts": [],
                "pulse": pulse, "him": [0, 1, 2], "aura": []}

    def by_step(self, step): return [c for c in self.calls if c["step"] == step]


def run_with(tmp_path, w, idea, ep="PW1", tries=(1, 1)):
    return CW.run(idea, ep, ask=w, spent=lambda e: 0.0, work=str(tmp_path), tries=tries)


POWER_IDEA = {"title": "What if your kettle sang when you lied", "wish": "a man wants a quiet cup of tea", "power": True}
PLAIN_IDEA = {"title": "What if your kettle sang when you lied", "wish": "a man wants a quiet cup of tea", "power": False}


def test_power_law_file_is_exact_and_the_cell_ships_true():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "whatifs", "data", "story", "POWER_LAW.md")
    assert open(path, encoding="utf-8").read().strip() == POWER_TEXT
    from whatifs import core
    assert core.DEFAULTS["POWER_LAW_ON"][0] == "TRUE" and CW.power_on()


def test_the_replaced_long_law_points_are_gone_by_code_for_a_power_film():
    got = CW.law_for(True)
    assert "THE LAW OF A POWER FILM" in got and "Where POWER_LAW and LONG_LAW differ, POWER_LAW holds" in got
    for gone in REPLACED: assert gone not in got, gone
    assert "nothing a phone call could settle" in got          # the second half of point 3 stands
    assert "At most 9 s between two new things (aim 4 to 8 s)." in got
    assert CW.law_for(False) == CW.law() and CW.law_for() == CW.law()


def test_a_power_idea_gets_the_law_in_spine_words_and_shots_and_the_test_viewer(tmp_path):
    w = PowerWriter(); got = run_with(tmp_path, w, POWER_IDEA)
    assert got["paper"]["power"] is True
    spine_sys = w.by_step("spine")[0]["system"]
    assert "THE LAW OF A POWER FILM" in spine_sys and "Where POWER_LAW and LONG_LAW differ, POWER_LAW holds" in spine_sys
    for gone in REPLACED: assert gone not in spine_sys, gone
    assert all("THE LAW OF A POWER FILM" in c["system"] for c in w.by_step("words")) and len(w.by_step("words")) == 3
    assert w.by_step("shots") and all("THE LAW OF A POWER FILM" in c["system"] for c in w.by_step("shots"))
    for c in w.by_step("strangers") + w.by_step("readers"):
        assert TEST_VIEWER in c["system"] and '"pulse"' in c["system"] and '"him"' in c["system"] and '"aura"' in c["system"], c["step"]
    assert [c["step"] for c in w.calls] == ["spine", "strangers", "strangers", "words", "words", "words", "weak", "readers", "readers",
                                            "shots", "shots", "shots"]          # no new paid step: the same calls, longer answers


def test_the_stage_shot_writer_gets_the_power_law_only_for_a_power_spine():
    from whatifs import stagewrite as ST
    assert "THE LAW OF A POWER FILM" in ST.shots_system({"hero"}, {"power": True})
    assert "THE LAW OF A POWER FILM" not in ST.shots_system({"hero"})
    assert "THE LAW OF A POWER FILM" not in ST.shots_system({"hero"}, {"power": False})


def test_a_plain_films_orders_do_not_change_by_one_letter(tmp_path):
    w = PowerWriter(); got = run_with(tmp_path, w, PLAIN_IDEA, ep="PW2")
    assert got["paper"]["power"] is False
    assert all("THE LAW OF A POWER FILM" not in c["system"] and TEST_VIEWER not in c["system"] for c in w.calls)
    assert w.by_step("spine")[0]["system"] == CW._system(CW.SPINE)
    assert all(c["system"] == CW.STRANGER for c in w.by_step("strangers"))
    assert all(c["system"] == CW.READER for c in w.by_step("readers"))


def test_an_older_idea_without_power_is_decided_by_the_spine_writer(tmp_path):
    idea = {"title": "What if your kettle sang when you lied", "wish": "a man wants a quiet cup of tea"}
    w = PowerWriter(mode="older-power"); got = run_with(tmp_path, w, idea, ep="PW3")
    assert got["paper"]["power"] is True
    assert '"power": true' in w.by_step("spine")[0]["system"] and "power over people" in w.by_step("spine")[0]["system"]
    assert all("THE LAW OF A POWER FILM" in c["system"] for c in w.by_step("words"))


def test_a_low_pulse_goes_to_the_mend_with_the_scene_number_and_its_reason(tmp_path):
    w = PowerWriter(mode="lowfirst"); run_with(tmp_path, w, POWER_IDEA, ep="PW4")
    mend = w.by_step("mend"); assert len(mend) == 1
    assert "scene 3" in mend[0]["prompt"] and "pulse 4" in mend[0]["prompt"] and "under 7" in mend[0]["prompt"], mend[0]["prompt"][-800:]


def test_him_too_thin_is_mended(tmp_path):
    w = PowerWriter(mode="himfirst"); run_with(tmp_path, w, POWER_IDEA, ep="PW5")
    mend = w.by_step("mend"); assert len(mend) == 1
    assert "'him'" in mend[0]["prompt"] and "fewer than 3" in mend[0]["prompt"], mend[0]["prompt"][-800:]


def test_a_readers_low_pulse_goes_to_the_bored_mend(tmp_path):
    w = PowerWriter(mode="readerlow"); run_with(tmp_path, w, POWER_IDEA, ep="PW6")
    bored = w.by_step("bored"); assert bored and "pulse 3" in bored[0]["prompt"] and "window 1" in bored[0]["prompt"], bored


def test_power_notes_cap_the_low_scenes_lowest_first_and_name_aura_both_named():
    d = cw_spine(); d["power"] = True
    two = [{"pulse": [9, 4, 3, 2, 9, 1, 9, 9, 9, 9, 9, 9], "him": [1], "aura": [2, 5]},
           {"pulse": [9, 5, 9, 9, 5, 9, 9, 9, 9, 9, 9, 9], "him": [1, 2], "aura": [2]}]
    notes = CW.power_notes(d, two); low = [n for n in notes if "under 7" in n]
    assert len(low) == 4 and low[0].startswith("scene 6") and {n.split(":")[0] for n in low} == {"scene 6", "scene 3", "scene 4", "scene 2"}, low
    assert any("'him'" in n and "fewer than 3" in n for n in notes)
    assert any(n.startswith("scene 2") and "aura" in n for n in notes) and not any(n.startswith("scene 5") and "aura" in n for n in notes)


def test_the_second_plot_is_taken_when_the_first_stays_under_after_one_mend(tmp_path):
    w = PowerWriter(markers=("plotone", "plottwo"))
    got = run_with(tmp_path, w, POWER_IDEA, ep="PW7", tries=(2, 1))
    assert any("plottwo" in s["what"] for s in got["paper"]["scenes"])
    assert len(w.by_step("spine")) == 2 and len(w.by_step("mend")) == 1          # the second plot was already made: no third spine is bought


def test_the_money_stop_holds_and_no_call_is_made_over_it():
    asked = []
    purse = CW.Purse("POWM", spent=lambda e: 10 ** 6)
    with pytest.raises(CW.Held):
        purse.call(lambda *a, **k: asked.append(a), "spine", CW._system(CW.SPINE, power=True), "THE IDEA")
    assert asked == []


def test_the_idea_step_is_asked_for_power_and_screen_keeps_it():
    from tests.test_comicidea import NOW, idea as ci_idea
    assert '"power"' in CI.IDEA_SYSTEM and "power over people, things, time, nature or luck" in CI.IDEA_SYSTEM
    stand, out = CI.screen([dict(ci_idea(title="What If You Stopped Every Clock Today", wish="to stop every clock today"), power=True),
                            dict(ci_idea(title="What If You Counted Every Cloud Tonight", wish="to count every cloud tonight"), power=False)])
    assert [i.get("power") for i in stand] == [True, False], (stand, out)
    CI.file_ideas(stand, NOW)
    assert {d.get("power") for d in CI.ideas("waiting")} == {True, False}


def test_a_short_writer_gets_the_power_law_when_its_topic_says_power(monkeypatch):
    from whatifs import models as M
    from whatifs import shorts2 as SH
    seen, real = [], M.ask_many
    def cap(jobs):
        seen.extend(j["system"] for j in jobs); return real(jobs)
    monkeypatch.setattr(M, "ask_many", cap)
    SH.write({"premise": "What if you could stop time?", "power": True}, "S1", "you_pov", "PWSHORT1", [])
    assert seen and all("THE LAW OF A POWER FILM" in s for s in seen)
    seen.clear(); SH.write({"premise": "What if you could stop time?"}, "S1", "you_pov", "PWSHORT2", [])
    assert seen and all("THE LAW OF A POWER FILM" not in s for s in seen)


def test_the_story_short_writer_is_told_the_power_law_when_its_order_says_power():
    from whatifs import storyshort as SS
    assert "THE LAW OF A POWER FILM" in SS.ask_words({"power": True})
    assert "THE LAW OF A POWER FILM" not in SS.ask_words({"power": False})
    assert "THE LAW OF A POWER FILM" not in SS.ask_words({})


def test_the_judge_is_told_what_the_field_shows_for_the_same_promise():
    from tests.test_comicidea import idea as ci_idea
    got = [ci_idea(title="What If You Could Stop Time Forever", wish="to stop time"),
           ci_idea(title="What If You Could Fly Over The City", wish="to fly over the city")]
    seen = []
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step=""):
        seen.append(prompt)
        return {"ideas": [{"n": n, "friend": "yes", "loses": "yes", "see": "yes", "stakes": "yes", "rule": "yes", "catch": "yes", "best": b}
                          for n, b in ((1, 9), (2, 5))]}
    def views(q): return [100, 200, 300, 400] if "Stop Time" in q else [20_000, 30_000, 5]
    CI.judge(got, ask, views=views)
    p = seen[0]
    assert "none over 10,000 views" in p and "2 hits over 10,000 views" in p, p
    assert "loses against a wording with two hits" in p and "at least three found films" in p

    seen.clear()
    market = [{"title": "Stop Time Forever", "views": 100}, {"title": "Stop Time Forever Now", "views": 200},
              {"title": "Stop Time Forever Away", "views": 300}]
    CI.judge(got[:1], lambda *a, **k: (seen.append(a[1] if len(a) > 1 else k.get("prompt", "")), ask(*a, **k))[1], market=market)
    assert "3 film(s) found" in seen[0] and "none over 10,000 views" in seen[0], seen[0]
