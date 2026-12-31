"""K44d: a film opens inside its first deed, a face's feeling is named, and in a bought scene the others answer a moment later. See docs/CURRENT/SYSTEM.md."""
import json, re
from whatifs import flowplan as FP
from tests.test_flowplan_30dec import Purse, answer, clock_of, paper, times_of

WHO = [{"name": "Otto", "called": "the round-headed broad man in the grey apron", "look": "about 40, broad", "clothes": "a grey apron, brown trousers, black boots"},
       {"name": "Lene", "called": "the round-headed thin woman in the red scarf", "look": "about 30, thin", "clothes": "a red scarf, a blue dress, black shoes"}]


def shot(who=WHO): return {"secs": 6.9, "flow": {"who": who, "goes": [{"at": 0.0, "does": "The round-headed broad man in the grey apron throws the lid into the yard."}]}}


def test_the_first_picture_of_a_film_stands_in_its_deed():
    seen = []
    def ask(role, prompt, **k): seen.append(prompt); return answer(prompt)
    clock = clock_of(); FP.direct(paper(), times_of(clock), clock, Purse(), ask)
    told = [json.loads(x) for p in seen for x in p[p.rindex("\nSCENES\n") + 8:].splitlines() if x.startswith("{")]
    assert told[0]["n"] == 1 and "first" in told[0]["height"]      # the order's own mark: its picture stands in the split second of the deed
    assert not any("height" in r for r in told[1:])      # this paper marks no other moment


def test_the_director_names_the_feeling_beside_the_face():
    for order in (FP.asked(), FP.asked(True)):
        assert re.search(r"how a face changes when the feeling does, and that feeling by its name", order)


def test_in_a_bought_scene_the_others_answer_a_moment_later():
    for secs, long in ((5.0, 4.5), (8.0, 6.9)):
        assert re.search(r"others answer with their bodies, smaller, each a moment later", FP.words(shot(), 0.0, long, secs))      # never all at once
    assert "a moment later" not in FP.words(shot(WHO[:1]), 0.0, 6.9, 8.0)      # one alone has nobody to answer him
