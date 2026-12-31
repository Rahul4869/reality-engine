"""K37 (2): while films are painted no paper is written or begun by the old spine method, and a paper of the old method gives its idea back when its turn comes. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import json

import pytest

from whatifs import core, comicfilm as CF, comicwrite as CW, setfilm as SF, setplan as SPL, storyshort as ST, telling as TL
from tests.test_comicfilm import NOW, paper, road      # noqa: F401 (road is a fixture)
from tests.test_comicwrite import IDEA, Writer


@pytest.fixture
def painted(setting):
    for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "COMIC_PAPERS_ON"): setting(k, "TRUE")


def _said(monkeypatch):
    said = []; monkeypatch.setattr(CF, "log", lambda m, *a, **k: said.append(m)); return said


def _ideas(): return {r["id"]: json.loads(r["json"]) for r in ST.rows("comicidea")}


def _put(fid, idea="idea-kettle", days=3, **more):
    """A paper written ahead, ready and the oldest in line; its idea is taken."""
    p = {"id": fid, "idea": idea, "title": "The Kettle That Flew", "next": "", "step": "ready", "jobs": 0, "rounds": 0, "ahead": True, "written": core.iso(NOW - dt.timedelta(days=days)),
         "plan": {"title": "The Kettle That Flew", "wish": "a kettle that flies"}, **more}
    SPL._row(CF.PAPER, fid, NOW - dt.timedelta(days=days), short_id="", json=SPL._js(p))
    SPL._row(CF.IDEA, idea, NOW, json=SPL._js(dict(_ideas()[idea], state="taken")))
    return p


@pytest.mark.parametrize("off", ["TELL_KINDS_ON", "TELLING_ON"])
def test_write_ahead_waits_and_says_why_in_one_line(road, painted, setting, monkeypatch, off):
    setting(off, "FALSE"); said = _said(monkeypatch)
    got = CF.write_ahead(NOW)
    assert got["written"] == 0 and off in got["why"] and "PAINTED_ON" in got["why"]
    assert road.calls == [] and paper() == [] and len([m for m in said if off in m]) == 1, said
    assert not CF.ahead_due(NOW)


def test_the_films_start_waits_and_says_why_in_one_line(road, painted, setting, monkeypatch):
    setting("TELL_KINDS_ON", "FALSE"); said = _said(monkeypatch)
    assert CF.begin(NOW) is None and paper() == [] and _ideas()["idea-kettle"]["state"] == "waiting"
    assert len([m for m in said if "TELL_KINDS_ON" in m]) == 1, said
    said.clear(); got = CF.run(NOW)
    assert not got["ok"] and road.calls == [] and len([m for m in said if "TELL_KINDS_ON" in m]) == 1, (got, said)


def test_the_film_that_is_being_made_goes_on(road, painted, setting):
    p = {"id": "SCK37NOW", "idea": "idea-kettle", "title": "The Kettle That Flew", "next": "", "step": "voice", "jobs": 1, "rounds": 0, "plan": {"title": "The Kettle That Flew", "wish": "x"}, "begun": core.iso(NOW)}
    SPL._row(CF.PAPER, p["id"], NOW, short_id="", json=SPL._js(p)); setting("TELL_KINDS_ON", "FALSE")
    assert CF.current()["id"] == "SCK37NOW" and CF.old_paper(CF.current()) == "" and CF.due(NOW) == "film"


@pytest.mark.parametrize("mark", [None, "older-law"])
def test_a_ready_paper_of_the_old_method_gives_its_idea_back_at_its_turn(road, painted, monkeypatch, mark):
    said = _said(monkeypatch); _put("SCK37OLD", **({"told_by": mark} if mark else {}))
    got = CF.begin(NOW)
    old = next((r, d) for r, d in paper() if d["id"] == "SCK37OLD")
    assert old[0]["short_id"].startswith("anew:"), old[0]["short_id"]
    assert got and got["id"] != "SCK37OLD" and got["idea"] == "idea-kettle" and "kept" not in _ideas()["idea-kettle"]      # written anew, from nothing of the old
    assert len([m for m in said if "written anew" in m]) == 1, said


def test_a_ready_paper_of_the_present_law_is_filmed(road, painted):
    _put("SCK37NEW", told_by=TL.mark())
    got = CF.begin(NOW); assert got["id"] == "SCK37NEW" and got["step"] == "voice"


def test_the_stage_film_keeps_its_ready_paper(road, setting):
    setting("PAINTED_ON", "FALSE"); _put("SCK37STAGE")
    assert CF.begin(NOW)["id"] == "SCK37STAGE"


def test_an_ordered_paper_with_old_words_gives_its_idea_back(road, painted, monkeypatch):
    p = _put("SCK37ORD"); p["step"] = "ordered"; SPL._row(CF.PAPER, p["id"], NOW, short_id="", json=SPL._js(p))
    monkeypatch.setattr(CF, "_old_words", lambda q: q["id"] == "SCK37ORD")
    got = CF.begin(NOW)
    assert got["id"] != "SCK37ORD" and next(r for r, d in paper() if d["id"] == "SCK37ORD")["short_id"].startswith("anew:")


def test_a_story_nobody_could_tell_is_not_written_line_by_line(painted, setting):
    class NoTelling(Writer):
        def __call__(self, role, prompt, **k):
            if k.get("step") in ("telling",): self.log.append((role, k.get("step"))); return "not json at all"
            return super().__call__(role, prompt, **k)
    w = NoTelling()
    with pytest.raises(CW.NotTold) as x: CW.write(dict(IDEA), "EPK37T", ask=w, spent=lambda ep: 0.0)
    assert "could not be read twice" in str(x.value) and not [1 for _r, s in w.log if s == "words"], w.log
