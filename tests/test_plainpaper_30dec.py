"""RULES 48 (30 Dec 2026, the film the pipeline made alone): its whole finished paper was thrown away at the last step, because the shot table of our small stage, which a painted film never uses, was not good enough."""
import json
import pytest
from whatifs import comicwrite as CW, paintfilm as PF, stagewrite as ST

SPINE = {"telling": "told", "title": "T", "cast": [], "moments": []}
LINES = [{"say": "The river comes over the wall.", "who": "", "place": "street", "seen": "a wave as high as a house rises"},
         {"say": "Stop.", "who": "hero", "place": "street", "seen": "he raises one finger"},
         {"say": "And it stops.", "who": "", "place": "roof", "seen": "the wave stands still"}]
ROOMS = {"rooms": [{"place": "street", "set": "square", "far": True}, {"place": "roof", "set": "rooftop"}]}


def cells(setting, painted):
    setting("COMIC_DRAWER", "stage"); setting("TELLING_ON", "TRUE"); setting("PAINTED_ON", "TRUE" if painted else "FALSE")


def made(tmp_path, setting, cell=True, answer=ROOMS, **kw):
    cells(setting, cell); steps = []
    def ask(role, prompt, system="", max_tokens=0, episode=None, step="", **k):
        steps.append(step)
        if step == "rooms": return json.dumps(answer) if isinstance(answer, dict) else answer
        raise AssertionError("asked: " + step)
    book = CW.Book("T48", work=str(tmp_path)); purse = CW.Purse("T48", spent=lambda ep: 0.0, keep=0.0, stop=9999.0)
    return ST.run(dict(SPINE), [dict(l) for l in LINES], [], book, purse, ask, **kw), steps


def test_a_painted_told_paper_is_closed_without_one_ask_or_law_of_the_small_stage(tmp_path, setting, monkeypatch):
    monkeypatch.setattr(ST, "hard_faults", lambda *a, **k: ["a fault of the stage"]); monkeypatch.setattr(ST, "STANDINS_MOST", -1.0)
    got, steps = made(tmp_path, setting)
    assert steps == ["rooms"] and got["rows_by_code"] is True and got["drawer"] == "stage"
    assert [r["line"] for r in got["rows"]] == [0, 1, 2] and [r["wants"] for r in got["rows"]] == [l["seen"] for l in LINES]
    assert [r["set"] for r in got["rows"]] == ["square", "square", "rooftop"] and got["rows"][1]["camera"]["size"] == "face"


def test_places_that_cannot_be_read_stop_no_painted_film(tmp_path, setting):
    got, steps = made(tmp_path, setting, answer="no json at all")
    assert set(steps) == {"rooms"} and [r["place"] for r in got["rooms"]] == ["street", "roof"] and len(got["rows"]) == 3


def test_the_painter_gets_what_is_seen_and_no_size_that_code_made_up(tmp_path, setting):
    got, _s = made(tmp_path, setting); shots = PF.paper_shots(got)
    assert [s["seen"] for s in shots] == [l["seen"] for l in LINES] and [s.get("size") for s in shots] == [None, "face", None]
    shots = PF.paper_shots({k: v for k, v in got.items() if k != "rows_by_code"}); assert all(s["size"] for s in shots)      # a written table keeps its sizes


@pytest.mark.parametrize("cell, kw", [(False, {}), (True, {"painted": False})])
def test_a_film_of_the_stage_and_a_desk_paper_for_the_stage_keep_their_written_shots(tmp_path, setting, cell, kw):
    with pytest.raises(AssertionError, match="asked: shots"): made(tmp_path, setting, cell=cell, **kw)


def test_the_bill_of_a_painted_told_film_counts_no_rows(setting):
    from whatifs import costguard as CG
    keys = lambda: {x["key"] for x in CG.paid_steps("long", seconds=600)}
    cells(setting, False); was = keys(); cells(setting, True); now = keys()
    assert {"writing_shots", "writing_reshoot"} <= was and not {"writing_shots", "writing_reshoot"} & now and "writing_rooms" in now
