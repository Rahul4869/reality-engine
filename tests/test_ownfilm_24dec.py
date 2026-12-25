"""24 Dec 2026 (help desk 4): THE SECOND REAL FILM IS ONE THE PIPELINE INVENTS ITSELF, nothing by hand in it. It is started by hand, once, while he is paused, with the figure he said for it: input rehearse = "own 500".
Its money is counted apart from the shoe film's; never over Rs 600; never posted by the pipeline."""
import copy, os, sys
import pytest, yaml
from whatifs import cli, core, governor as G, shorts2 as SH, storyshort as ST
from whatifs.storyshort import first_list
from tests.test_rehearse_22dec import _shorts, _spend, ready, topic      # noqa: F401 - fixtures
from tests.test_stage1_trial import row

@pytest.fixture(autouse=True)
def as_shipped(monkeypatch): monkeypatch.setattr(ST, "first_list", first_list)      # tests/conftest.py gives older tests the older list

def test_its_story_is_the_writer_s_own_though_others_lie_ready(monkeypatch):
    asked = []; mine = dict(copy.deepcopy(first_list()[1]), id="mine", title="What If Your Shadow Went First?", set="")
    monkeypatch.setattr(ST, "write", lambda ep, order, now, *a, **k: asked.append(order) or (copy.deepcopy(mine), [])); assert ST.first() is not None and ST.open_idea()
    assert ST.story("SHOWN1", own=True)["story"]["id"] == "mine" and asked == [None]      # no order, no idea of his, nothing of the list
    monkeypatch.setattr(ST, "write", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("all models failed")))
    with pytest.raises(ST.Held): ST.story("SHOWN2", own=True)      # a writer who is silent is no reason to film a story of the desk

def test_it_goes_after_the_shoe_film_and_only_once(topic, monkeypatch, setting):
    from whatifs import storyrun as STR
    setting("STORY_ON", "TRUE"); ran = []; monkeypatch.setattr(STR, "run", lambda *a, **k: ran.append(k.get("own")) or {"ok": True}); t = core.iso(); row("SHSHOES", ST.MARK + "shoes", SH.TRIAL_KEPT, made=t)
    assert SH.run(force=True, rehearse=True)["skipped"] == "trial_made" and SH.run(force=True, rehearse=True, own=500.0)["ok"] and ran == [500.0]
    row("SHMINE", ST.MARK + "shadow-first", SH.TRIAL_KEPT, made=t); r = SH.run(force=True, rehearse=True, own=500.0); assert r["skipped"] == "trial_made" and "SHMINE" in r["why"] and ran == [500.0]

def test_its_money_is_its_own_figure_and_its_own_tries(setting):
    setting("STORY_ON", "TRUE"); row("SHSHOES", ST.MARK + "shoes"); row("SHMINE", ST.MARK + "new"); _spend("SHSHOES", "fal", 380); _spend("SHMINE", "fal", 40); core.flush_costs()
    G.trial_starts(500.0); assert G.trial_most() == 500.0 and G.trial_left_inr() == 500 - 5 - 40
    G.trial_starts(); assert G.trial_most() == 600.0 and G.trial_left_inr() == 600 - 5 - 420      # the first trial counts as before

@pytest.mark.parametrize("figure,goes", [("500", True), ("600", True), ("601", False), ("0", False), ("", False), ("nan", False), ("much", False)])
def test_the_figure_is_his_and_never_over_600(monkeypatch, capsys, setting, figure, goes):
    ran = []; monkeypatch.setattr(SH, "run", lambda **k: ran.append(k) or {"ok": True}); setting("PAUSED", "TRUE"); setting("STORY_ON", "TRUE"); monkeypatch.setattr(sys, "argv", ["cli", "special", "--kind", "short", "--rehearse", "--own", figure]); cli.main()
    assert bool(ran) is goes and (not goes or (ran[0]["own"] == float(figure) and ran[0]["rehearse"])) and (goes or "nothing was paid" in capsys.readouterr().out)

def test_the_job_hands_the_figure_over():
    steps = yaml.safe_load(open(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/.github/workflows/special.yml", encoding="utf-8"))["jobs"]["special"]["steps"]; run = next(s["run"] for s in steps if "--rehearse" in str(s.get("run")))
    assert '"${SPECIAL_REHEARSE#own }"' in run and "--rehearse --own" in run and "inputs." not in run

def test_a_story_that_was_read_on_paper_is_the_one_that_is_filmed(monkeypatch):
    """25 Dec 2026 (help desk 4, his item 1371: idea and script are closed on paper before anything is made): own 450 <id> films that story of the shelf, and no other when it is not there."""
    monkeypatch.setattr(ST, "write", lambda *a, **k: pytest.fail("a new story was written though one was chosen")); two = [dict(copy.deepcopy(first_list()[n]), id="", title=t, set="") for n, t in ((1, "What If Your Shadow Went First?"), (2, "What If Doors Told The Truth?"))]
    for st in two: ST.keep(st, "CRD-story-20261225-1", kind="ahead")
    ids = [st["id"] for st in ST.shelf()]; assert ids == ["what-if-your-shadow-went-first", "what-if-doors-told-the-truth"]
    monkeypatch.setattr(ST, "PICKED", [ids[1]]); got = ST.story("SHPICK", own=True)["story"]; assert (got["id"], got["title"]) == (ids[1], two[1]["title"])
    monkeypatch.setattr(ST, "PICKED", ["no-such-story"])
    with pytest.raises(ST.Unwritten, match="no-such-story"): ST.story("SHPICK2", own=True)

@pytest.mark.parametrize("said,goes,story", [("450 what-if-doors-told-the-truth", True, "what-if-doors-told-the-truth"), ("450", True, ""), ("601 what-if-doors-told-the-truth", False, ""), ("what-if-doors-told-the-truth", False, "")])
def test_the_figure_may_name_its_story(monkeypatch, capsys, setting, said, goes, story):
    ran = []; monkeypatch.setattr(ST, "PICKED", [""]); monkeypatch.setattr(SH, "run", lambda **k: ran.append((k["own"], ST.PICKED[0])) or {"ok": True}); setting("PAUSED", "TRUE"); setting("STORY_ON", "TRUE")
    monkeypatch.setattr(sys, "argv", ["cli", "special", "--kind", "short", "--rehearse", "--own", said]); cli.main(); assert ran == ([(450.0, story)] if goes else [])

def test_a_story_of_the_desk_s_list_may_be_filmed_again_by_name_inside_one_figure_for_all_its_tries(topic, monkeypatch, setting):
    """25 Dec 2026 (board L68): the shoe film is made and its second film could not start at all ("trial_made"). Named, it starts again; what its earlier films cost counts into the figure, another story's film does not."""
    from whatifs import storyrun as STR
    setting("STORY_ON", "TRUE"); ran = []; monkeypatch.setattr(STR, "run", lambda *a, **k: ran.append(k.get("own")) or {"ok": True}); t = core.iso(); row("SHSHOES", ST.MARK + "shoes", SH.TRIAL_KEPT, made=t); row("SHMINE", ST.MARK + "new", SH.TRIAL_KEPT, made=t)
    _spend("SHSHOES", "fal", 430); _spend("SHMINE", "fal", 40); core.flush_costs()
    monkeypatch.setattr(ST, "PICKED", ["shoes"]); assert SH.run(force=True, rehearse=True, own=600.0)["ok"] and ran == [600.0]
    G.trial_starts(600.0); assert G.trial_left_inr() == 600 - 5 - 430
    assert ST.story("SHAGAIN", own=True)["story"]["id"] == "shoes"
    monkeypatch.setattr(ST, "PICKED", ["what-if-doors-told-the-truth"]); assert SH.run(force=True, rehearse=True, own=450.0)["skipped"] == "trial_made" and ran == [600.0]      # the pipeline's own film stays one
