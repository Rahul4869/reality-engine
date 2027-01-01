"""K44: five craft thoughts from the film makers' skills, each where its maker reads it. See docs/CURRENT/SYSTEM.md."""
import json
from whatifs import comicwrite as CW, flowplan as FP, paintfilm as PF, telling as TL
from tests.test_flowplan_30dec import Purse, answer, clock_of, film, paper, times_of


def told(n):
    """The director's asks for a film of n lines, one scene a line: [(system, prompt)]."""
    lines = [f"Somebody carries lamp {k} across the yard and sets it down." for k in range(n)]; clock = clock_of(lines); got = []
    def ask(role, prompt, system="", **k):
        got.append((system, prompt)); d = answer(prompt)
        for s in d["scenes"]: s["place"] = f"yard {s['n']}"; s["first"] = f"Picture number {s['n']} of the yard."
        return d
    FP.direct(paper(lines), times_of(clock), clock, Purse(), ask)
    return got


def test_the_director_names_only_what_is_seen():
    system = told(3)[0][0]
    assert "Name only what is seen" in system and "what you name is painted, even after \"no\"" in system      # the same rule in the shorter words of the last update


def test_a_scene_is_nearer_or_farther_than_the_one_before():
    system = told(3)[0][0]
    assert "nearer or farther than the last scene" in system and "nearer or farther than the scene before" in FP.asked() and len(FP.FAVOURED) < len(FP.VIEW)


def test_the_last_part_repaints_the_first_picture():
    got = told(FP.PART + 5)
    assert len(got) == 2 and "repaints the first picture" in got[0][0]
    head = "THE FILM'S FIRST PICTURE\n"
    assert head not in got[0][1] and head in got[1][1]
    shown = json.loads(got[1][1].split(head, 1)[1].split("\n", 1)[0])
    assert shown["first"] == "Picture number 1 of the yard." and shown["place"] == "yard 1" and shown["view"]
    short = told(3)      # a film asked in one part has every scene before the director at once
    assert len(short) == 1 and "THE FILM'S FIRST PICTURE" not in short[0][1]


def test_a_scene_told_again_gets_another_deed_from_its_painting(tmp_path, monkeypatch, setting):
    again = []
    def ask(role, prompt, step="", system="", **k):
        d = answer(prompt)
        if "A viewer has seen" in prompt: again.append((system, prompt))
        return d
    p, script, v, wd, _bought = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd)
    PF.replan(p, script, [script["painted"]["shots"][1]["lines"][0] - 1], ["cannot tell what happens"], v, wd, ask)
    system, prompt = again[0]
    assert "not the old deed reworded but a bigger, simpler one from the painted pose" in prompt and "Name only what is seen" in system


def test_the_next_danger_is_in_sight_before_this_one_ends(setting):
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE")
    law = CW.plot_law()
    assert "in sight before this one ends" in law and "in sight before this one ends" in CW.plot_law(True)
    assert "FORWARD, BECAUSE" in law and "(BUT, SO)" in law and "His last win" in law
    assert TL.on() and law.strip() in CW._plot_system(CW.SPINE, power=False)      # the plot's writer reads it
