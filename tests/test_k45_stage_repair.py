"""K45 item 2: the Repair Bot hears the Stage job (the drawing machines), and buys a repair for it only when a fault came twice or the last start left the film without its scenes. No keys, no network."""
import os

import pytest
from whatifs import core
from tests.test_repair_hears_shorts import _bench, _his_screens, _wf      # noqa: F401 (an autouse fixture of that file)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _names(): return {_wf(f)["name"] for f in os.listdir(os.path.join(ROOT, ".github", "workflows")) if f.endswith(".yml")}


def test_stage_is_heard_and_counts_as_a_job_that_stops_the_films():
    import tools.repair as RP
    assert "Stage" in _wf("repair.yml")[True]["workflow_run"]["workflows"] and "Stage" in RP.FILM_JOBS


def test_every_workflow_is_heard_or_stands_with_the_reason_it_is_left_out():
    import tools.repair as RP
    heard = set(_wf("repair.yml")[True]["workflow_run"]["workflows"])
    assert set(RP.NOT_HEARD) == _names() - heard, (sorted(_names() - heard - set(RP.NOT_HEARD)), sorted(set(RP.NOT_HEARD) - _names()))
    assert all(len(why) > 15 for why in RP.NOT_HEARD.values())


def test_every_stage_job_leaves_its_error_file_where_the_bot_fetches_it():
    y = _wf("stage.yml"); assert y["env"]["WI_CRASH_FILE"] == "last_error.txt"
    names = []
    for job, d in y["jobs"].items():
        up, = [s for s in d["steps"] if "upload-artifact" in str(s.get("uses", ""))]
        assert up["if"] == "failure()" and up["with"]["path"] == "last_error.txt" and up["with"]["name"].startswith("error-${{ github.run_id }}-"), (job, up)
        names.append(up["with"]["name"])
    assert len(set(names)) == len(names) and "${{ matrix.part }}" in str(y["jobs"]["draw"])      # four machines, four names: one upload never refuses another


TRACE = 'Traceback (most recent call last):\n  File "/x/whatifs/plainmod.py", line 3, in answer\nValueError: %s\n'
def _fail(words): open("last_error.txt", "w", encoding="utf-8").write(TRACE % words)


def _stage(monkeypatch, tmp_path, job="Stage"):
    RP, _calls, sent = _bench(monkeypatch, tmp_path); monkeypatch.setenv("WF_NAME", job)
    return RP, sent


@pytest.mark.parametrize("job", ["Stage", "Own movement"])      # 1 Jan 2027: our own movement draws every film now, and nobody heard it when it broke
def test_one_red_share_buys_nothing_and_the_same_fault_again_buys_one_repair(monkeypatch, tmp_path, job):
    RP, sent = _stage(monkeypatch, tmp_path, job)
    _fail("the drawer broke"); assert RP.main() == 0 and sent == []      # the film starts its drawing again by itself
    _fail("something else"); assert RP.main() == 0 and sent == []
    monkeypatch.setenv("RUN_ID", "778"); _fail("the drawer broke"); assert RP.main() == 0 and len(sent) == 1 and "the drawer broke" in sent[0] and "films" in sent[0].lower()
    monkeypatch.setenv("RUN_ID", "779"); assert RP.main() == 0 and len(sent) == 1      # and the same fault is not bought twice


def test_a_fault_that_holds_the_film_is_repaired_at_once(monkeypatch, tmp_path):
    from whatifs import stagejob as SJ
    RP, sent = _stage(monkeypatch, tmp_path)
    core.log(f"{SJ.LAST_START} SC1: 3 scenes are missing", "WARN"); core.flush_log()
    _fail("the drawer broke"); assert RP.main() == 0 and len(sent) == 1


def test_the_last_start_that_leaves_scenes_missing_says_so(monkeypatch):
    from whatifs import stagejob as SJ, paintfilm as PF
    p = {"id": "SC1", "draws": SJ.STARTS}; monkeypatch.setattr(SJ, "_film", lambda film, now: (p, ""))
    monkeypatch.setattr(SJ, "_load", lambda p, wd: ([], {}, {})); monkeypatch.setattr(SJ, "_missing", lambda *a, **k: [1, 2]); monkeypatch.setattr(PF, "is_painted", lambda s: True)
    said = lambda: [r for r in core.store().rows("Run_Log") if str(r.get("message", "")).startswith(SJ.LAST_START)]
    p["draws"] = 1; monkeypatch.setattr(SJ, "_ask", lambda *a, **k: None)
    SJ.done("SC1"); core.flush_log(); assert said() == []
    p["draws"] = SJ.STARTS; SJ.done("SC1"); core.flush_log(); assert len(said()) == 1 and "SC1" in said()[0]["message"]
