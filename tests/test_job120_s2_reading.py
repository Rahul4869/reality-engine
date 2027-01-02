"""Job 120 seam 5: a film directed and read by the script supervisor on the version before, held before its sheets were ordered (its money, a killed job), goes on under the new code: the reading it paid for mends its scenes, it is not thrown away by the new check of who wears what (K83)."""
import copy, json

import pytest

from whatifs import comicfilm as CF, flowplan as FP, paintfilm as PF, paintplan as PP, scenedirector as SD, supervisor as SUP


class Read(BaseException): pass      # past every handler of begin


def made():
    """An invented film of two scenes: in the second the man has changed into a sweater, as the director told it on the version before (no renaming by code then)."""
    people = [{"name": "Tom", "called": "the man in the red coat", "clothes": "a red coat, blue trousers", "look": "a tall man"}]
    scenes = [{"n": 1, "who": ["Tom"], "place": "a street", "first": "The man in the red coat waves.", "goes": [{"on": "", "does": "The man in the red coat walks to the door."}]},
              {"n": 2, "who": ["Tom"], "place": "a room", "wears": {"Tom": "a green sweater, blue trousers"}, "first": "The man in the red coat sits down.", "goes": [{"on": "", "does": "The man in the red coat reads a letter."}]}]
    return {"people": people, "scenes": FP.dress(scenes, people)}


@pytest.fixture
def film(monkeypatch, tmp_path):
    old = made(); assert FP.clothed(old)[0] != old      # the new check changes this telling
    reading = {"asked": True, "told": SUP._sign(old), "seen": 2, "unread": [], "answer": {"book": {"1": "He waves from the street.", "2": "He reads the letter."}, "mends": []}}      # paid on the version before
    script = {"painted": {"flow_cut": {"long": 0, "scenes": [{"n": 1}, {"n": 2}]}, "supervisor": reading}, "lines": []}
    for mod, name, val in ((FP, "on", lambda: True), (SUP, "on", lambda: True), (PF, "_clock_of", lambda v: 1.0), (PF, "line_times", lambda s, v: []), (CF, "flow_order", lambda p: None), (PF, "shots_ordered_inr", lambda fid: 0.0),
                           (SD, "usual_more_inr", lambda p: 0.0), (FP, "sheets_room", lambda p, want, first=0.0: 99), (PF, "ask_usual", lambda step: 0.0), (SD, "back_inr", lambda p: 0.0), (SUP, "usual_inr", lambda: 0.0),
                           (CF, "_sent", lambda p, what: None), (CF, "paper_people", lambda *a, **k: {}), (CF, "narrator", lambda *a, **k: ""), (FP, "part1_pages", lambda p, s, wd: None), (PF, "_sheet_purse", lambda p: object()), (PF, "sheets_carried", lambda p: 9),
                           (PF, "_answers", lambda *a: None), (FP, "told", lambda *a, **k: ""), (FP, "direct", lambda *a, **k: copy.deepcopy(old)), (CF, "_back_in", lambda p: None), (PF, "_dump", lambda *a: None)):
        monkeypatch.setattr(mod, name, val)
    real = SUP.supervise
    def supervise(*a, **k): raise Read(real(*a, **k))
    monkeypatch.setattr(SUP, "supervise", supervise)
    return script, str(tmp_path)


def test_a_reading_paid_on_the_version_before_mends_its_scenes(film):
    script, wd = film
    with pytest.raises(Read) as got: FP.begin({"id": "SCTESTFILM", "title": "A test"}, script, {}, wd, [])
    read = got.value.args[0]
    assert [s.get("book") for s in read["scenes"]] == ["He waves from the street.", "He reads the letter."]      # what was paid for is used
