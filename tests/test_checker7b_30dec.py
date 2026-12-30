"""What the independent checker found on 30 Dec 2026 (K12, K35), and a story told again half way: offline, made-up words only."""
import json, os
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, paintplan as PP, scenecut as SC, telling as TL, viewer as VW


def test_strips_nobody_looked_at_are_not_strips_that_tell_nothing():
    import numpy as np
    def down(*a, **k): raise RuntimeError("the seller is down")
    three = [np.zeros((36, 64, 3), np.uint8)] * 3; assert VW.ask_strips([(0, three), (1, three)], "E1", ask=down)["told"] is None
    assert VW.strips_of(None, [0, 1])["told"] is None and VW.strips_of({"strips": []}, [0, 1])["told"] == {}


def test_a_short_is_cut_when_the_strips_were_not_looked_at_and_past_a_row_too_short_to_ask(setting):
    setting("MOVE_LAW_ON", "TRUE")
    rows = [{"who": [{"person": "a", "action": "run"}]} for _ in range(4)]
    assert SC._all_tell(rows, [0, 1], {"rows_by_code": True})                                           # nobody looked: nothing speaks against it
    assert not SC._all_tell(rows, [0, 1], {"rows_by_code": True, "told": [0]})                          # looked at, and row 1 told nothing
    assert SC._all_tell(rows, [0, 1], {"rows_by_code": True, "told": [0], "told_unasked": [1]})         # row 1 is too short to be asked about
    assert not SC._all_tell(rows, [1], {"rows_by_code": True, "told": [0], "told_unasked": [1]})        # and alone it carries no Short


def test_the_next_job_takes_the_telling_the_first_act_was_divided_from(tmp_path):
    short, long = "A lamp stood alone. " * 50, ("Then the old bridge turned around at dawn, and the town clock rang. " * 115).strip()
    def ask(role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        if step == "telling": return json.dumps({"telling": long if "YOUR TELLING WAS" in prompt else short})
        if step == "telling_reader": return json.dumps({"stop": "", "why": "", "know": "x", "clear": True, "stay": True})
        return json.dumps({"old": "x", "new": "y"})
    idea, spine = {"title": "t", "wish": "w"}, {"rule": "r", "people": [{"name": "man"}], "scenes": [{"what": "a"}]}
    purse = lambda: CW.Purse("E1", spent=lambda ep: 0.0, keep=0.0, stop=1e9); work = str(tmp_path)
    first = TL.tell(idea, spine, purse(), ask, CW.Book("E1", work))
    CW.Book("E1", work).get("told_act1", purse(), lambda: {"lines": [], "chapters": []})                 # act 1 is divided, act 2's order is still out: the job ends here
    assert len(first.split()) > 1000 and TL.tell(idea, spine, purse(), ask, CW.Book("E1", work)) == first


def test_a_paper_of_the_desk_may_ask_the_narrator_for_a_feeling():
    CF.own_paper({"title": "t", "lines": [{"say": "The bridge turned round.", "tone": "stunned"}, {"say": "Nobody moved."}]})
    with pytest.raises(ValueError): CF.own_paper({"title": "t", "lines": [{"say": "The bridge turned round.", "tone": "zzz"}]})


def test_a_safe_shot_with_nobody_in_it_keeps_something_that_moves(setting, tmp_path):
    from PIL import Image
    setting("PAINTED_ON", "TRUE")
    for word, piece in (("square", "embers"), ("harbour", "drops")):
        sheets = [{"id": "p", "kind": "place", "of": word, "layout": "grid", "ground": "none", "look": f"a {word}", "fields": [{"name": word, "text": f"a {word} with a clock"}]}]
        rows = [{"n": 0, "who": "", "place": word, "say": "Nothing is there any more.", "seen": f"the empty {word}"}]
        shot = PP._safe_clock_shot({"lines": [0], "t0": 0.0, "t1": 1.6}, rows, [(0.0, 1.6)], sheets)
        assert piece in [l.get("piece") for v in PP.views_of(shot) for l in v["layers"]]
        Image.new("RGB", (1600, 900), (40, 60, 90)).save(tmp_path / f"{word}.png")
        P = PP.plan(dict(shot, n=1), {word: {"pic": str(tmp_path / f"{word}.png")}}, sheets)
        assert P["layers"] and any(P.get(k) for k in ("pieces", "embers", "drops", "fx")) or any(l.get("piece") for l in P["layers"]), sorted(P)
