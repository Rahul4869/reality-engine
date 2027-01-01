"""One flowing film, its picture step started again and again: who was paid is not paid twice (1 Jan 2027: a film was directed and painted twice because its paper was changed by hand; the step itself never does it)."""
import collections, json, os
import pytest
from tests.test_flowplan_30dec import LINES, answer, film
from whatifs import comicfilm as CF, flowplan as FP, paintfilm as PF, sellers as SL


class Killed(BaseException): pass


@pytest.mark.parametrize("dies_at", [2, 3])
def test_the_picture_step_started_twice_pays_once(tmp_path, monkeypatch, setting, dies_at):
    asked = []
    def ask(role, prompt, step="", **k): asked.append(step); return answer(prompt)
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask, lines=(LINES * 4)[:40]); real = SL.buy; n = [0]
    def buy(*a, **k):
        n[0] += 1
        if n[0] == dies_at: raise Killed()      # the job dies in the middle of the paintings
        return real(*a, **k)
    monkeypatch.setattr(SL, "buy", buy)
    with pytest.raises(Killed): PF.prepare(p, script, v, wd)
    parts = asked.count("paint_shots"); assert parts >= 2, asked      # directed in several parts
    flow = json.load(open(os.path.join(wd, "script.json")))["painted"]["flow"]
    for _ in range(3):
        try: got = PF.prepare(p, json.load(open(os.path.join(wd, "script.json"))), v, wd); break
        except CF.Waits: continue
    assert asked.count("paint_shots") == parts and got["painted"]["flow"] == flow      # nobody directs it again
    count = collections.Counter(b["file"] for b in bought); assert count and max(count.values()) == 1, count      # and no page that came home is bought again
