"""26 Dec 2026, the seams between two jobs of one long film: what an earlier job kept never overwrites what a later one mended, and a painted cover is paid once, also when it failed its look. Offline."""
import json, os, shutil
import pytest
from whatifs import comicfilm as CF, setfilm as SF, stagejob as SJ
from tests.test_comicfilm import NOW, road, row, paper      # noqa: F401  (road is a fixture)
from tests.test_stagefilm import stage, stage_script      # noqa: F401  (stage is a fixture)
from tests import test_paintedcover_27dec as PC
import datetime as dt


def _kept(fid, what, name, wd):
    shutil.rmtree(wd, ignore_errors=True); os.makedirs(wd); SF._back({"id": fid}, wd, what)
    with open(os.path.join(wd, name), encoding="utf-8") as f: return json.load(f)

def test_after_the_doors_no_the_next_job_goes_on_from_the_mended_paper_and_the_record_names_it(stage, monkeypatch, tmp_path):
    from whatifs import stagewrite as W
    monkeypatch.setattr(W, "measure", lambda rows, *a: rows); monkeypatch.setattr(SJ, "again", lambda p, k: None); drawn, draws = [], SJ.scenes
    monkeypatch.setattr(W, "plainer", lambda rows, i, *a: [dict(r, wants="a plainer shot") if k == i else r for k, r in enumerate(rows)])
    def scenes(p, sc, v, wd, now=None):
        drawn.append([r["wants"] for r in sc["rows"]])
        if len(drawn) == 2: raise SF.Waits("its pictures are being drawn")      # a film of the stage always waits for its machines here
        return draws(p, sc, v, wd)
    monkeypatch.setattr(SJ, "scenes", scenes); stage.door.append(("fail", {"why": "a face is cut", "mend": [{"scene": 8, "row": 9}]}))
    assert CF.run(NOW)["waits"]; shutil.rmtree(CF.WORK); r = CF.run(NOW + dt.timedelta(hours=1)); assert r["ok"], r      # another machine: nothing of the first lies here
    assert drawn[1][9] == "a plainer shot" and drawn[2] == drawn[1]
    wd = str(tmp_path / "look"); assert [x["wants"] for x in _kept(r["id"], "rec", "comic.json", wd)["rows"]] == drawn[2] and [x["wants"] for x in _kept(r["id"], "rec", "script.json", wd)["rows"]] == drawn[2]


def test_a_job_killed_before_the_mended_film_is_kept_does_not_send_the_old_one(stage, monkeypatch, tmp_path):
    from whatifs import stagewrite as W
    monkeypatch.setattr(W, "measure", lambda rows, *a: rows); monkeypatch.setattr(SJ, "again", lambda p, k: None); keep, n = SF._store, []
    monkeypatch.setattr(W, "plainer", lambda rows, i, *a: [dict(r, wants="a plainer shot") if k == i else r for k, r in enumerate(rows)])
    def store(p, what, *a, **k):
        if what == "film":
            n.append(1)
            if len(n) == 2: raise PC.Killed()
        return keep(p, what, *a, **k)
    monkeypatch.setattr(SF, "_store", store); stage.verdicts.append(("fail", {"why": "a face is cut", "mend": [{"scene": 8, "row": 9}]}))
    with pytest.raises(PC.Killed): CF.run(NOW)
    shutil.rmtree(CF.WORK); r = CF.run(NOW + dt.timedelta(hours=1)); assert r["ok"], r
    wd = str(tmp_path / "look"); assert _kept(r["id"], "film", "comic.json", wd)["rows"][9]["wants"] == _kept(r["id"], "rec", "script.json", wd)["rows"][9]["wants"] == "a plainer shot"


# ------------------------------------------------------------------ the painted cover
@pytest.fixture
def cover(tmp_path, monkeypatch):
    from whatifs import models as M, sellers as SL
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f: json.dump({"clock": PC.clock(PC.lines())}, f)
    PC.fake_stage(monkeypatch); monkeypatch.setattr(CF, "_pays", lambda *a: None); kept = {}; monkeypatch.setattr(CF, "_keep", lambda p, now=None: kept.update(json.loads(json.dumps(p))))
    def job(p, said, *plan):
        """One job: the pictures come as `plan` says, each look answers `said`. -> (the film's paper as the Sheet has it, how many pictures were bought)"""
        got = []; monkeypatch.setattr(SL, "buy", PC.buy_stub(got, plan) if plan else PC.buy_stub(got)); monkeypatch.setattr(M, "ask_vision", said)
        try: CF.covers(p, dict(PC.script(), drawer="stage"), str(tmp_path))
        except PC.Killed: pass
        return json.loads(json.dumps(kept)), len(got)
    return job

def _no(*a, **k): return {"people": "no"}

def test_a_painted_cover_that_failed_its_look_is_not_bought_again_by_the_next_job(cover):
    p, n = cover({"id": "SCA", "title": PC.TITLE, "plan": {}, "flags": {}}, _no, "good", "good", "kill"); assert n == 3 and p["out"] == "paintedcover2"      # both tries of the first failed, the job died in the second cover
    _p, n = cover(p, _no); assert n == 0

def test_a_painted_cover_drive_did_not_keep_is_not_bought_again(cover, monkeypatch):
    def away(*a, **k): raise RuntimeError("Drive is away")
    monkeypatch.setattr(CF.SF, "_store", away); p, n = cover({"id": "SCB", "title": PC.TITLE, "plan": {}, "flags": {}}, PC.look_stub([])); assert n == 2
    _p, n = cover(p, PC.look_stub([])); assert n == 0

def test_a_cover_nobody_paid_for_may_still_be_painted_by_the_next_job(cover, monkeypatch):
    def full(*a): raise CF.Waits("money: no room this month")
    was = CF._pays; monkeypatch.setattr(CF, "_pays", full); p = {"id": "SCC", "title": PC.TITLE, "plan": {}, "flags": {}}; _p, n = cover(p, PC.look_stub([])); assert n == 0
    monkeypatch.setattr(CF, "_pays", was); _p, n = cover(p, PC.look_stub([])); assert n == 2


# ------------------------------------------------------------------ films refused one after another
def _ended(setting, *ends):
    from whatifs import core, storyshort as ST
    setting("COMIC_WEEK_FIRST", "3"); setting("COMIC_FILMS_MONTH", "20")
    for k, how in enumerate(ends):
        t = core.iso(NOW - dt.timedelta(hours=20 * (len(ends) - k))); core.store().append(ST.TAB, [{"ts": t, "kind": CF.PAPER, "id": f"SCR{k}", "short_id": how, "json": json.dumps({"id": f"SCR{k}", "begun": t, "closed": t, "step": "check"})}])

NO = "none: its check said no: at 137 s: frozen"

def test_one_refused_film_still_frees_its_place(setting):
    _ended(setting, "made: SCR0", "made: SCR1", NO); assert CF.room(NOW)

def test_films_refused_one_after_another_keep_to_the_weeks_pace(setting):
    """Six practice days (26 Dec 2026) began sixteen long films and lost every one to the same fault: a given-up film freed its place at once, so nothing stopped the next one from being paid."""
    _ended(setting, NO, NO, NO); assert not CF.room(NOW) and CF.room(NOW + dt.timedelta(days=5))      # it goes on by itself, at the pace of a week

def test_a_film_that_was_made_ends_the_row_of_refused_ones(setting):
    _ended(setting, NO, NO, "made: SCR2"); assert CF.room(NOW)
