"""Job 89: tools/alone60.py, the sixty-day play of the painted long films and its troubles; its wire's own troubles answer as the real services do, its quicker measure says what the real one says; and (strict run, or LIVESIM_SHORT=1) fourteen days alone. Offline, no keys."""
import json
import os
import pathlib
import pickle
import shutil
import subprocess
import sys
import tempfile
import types

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOB89 = ("a maker", "a model is gone", "a price doubles", "a balance is empty", "the machine for moving scenes is at its limit", "a film fails its check twice", "a film is seen by nobody",
         "a film gets 100,000 views", "an upload is refused", "the Instagram key has run out", "a job is killed in the middle", "two jobs overlap", "the ledger row is written twice",
         "GitHub skips the schedule for a day", "the repository is private")      # job 89 part 3, in its order


def _tool():
    from tools import alone60 as A
    return A


def test_every_trouble_of_job_89_has_a_play_of_its_own():
    A = _tool(); names = [t["name"] for t in A.TROUBLES]
    for want in JOB89: assert any(n.startswith(want) for n in names), want
    assert len({t["key"] for t in A.TROUBLES}) == len(A.TROUBLES)
    for t in A.TROUBLES:
        sp = A.life_of(t["key"], 10); assert sp["story"] and sp["cells"]["COMIC_ON"] == "TRUE" and sp["taps"] == 0
        assert sp.get("troubles") or t.get("views") or t.get("private"), t["key"]      # each play has its trouble


def test_the_play_lives_on_the_desks_january_cells_and_ships_the_rest():
    A = _tool(); from tools import gen_docs as GD
    assert A.CELLS == GD.MONTH_START_CELLS, "the play's first day is the Resume day's own Sheet"
    from whatifs import core
    assert core.DEFAULTS["PAINTED_ON"][0] == "TRUE" and core.DEFAULTS["PAINT_FLOW_ON"][0] == "TRUE"


class _World:
    def __init__(self): self.faults, self.calls = {}, []
    def f(self, k, d=None): return self.faults.get(k, d)
    def handle(self, t, job, method, url, headers, body, hint): self.calls.append((method, url)); return 200, {}, b"{}", 0.1


def _life():
    w = _World(); life = types.SimpleNamespace(world=w, seen={}, queued=[]); life.queue = lambda job: life.queued.append(job.group); _tool().wire(life); return life


def test_the_wire_refuses_as_the_services_do_and_writes_a_lost_row_twice():
    life = _life(); w = life.world; h = lambda m, u: w.handle(0, None, m, u, {}, b"", None)
    assert h("POST", "https://graph.facebook.com/v21.0/2/media")[0] == 200
    w.faults["ig_dead"] = 1; st, _hd, data, _w = h("POST", "https://graph.facebook.com/v21.0/2/media"); assert st == 400 and json.loads(data)["error"]["code"] == 190
    assert h("POST", "https://graph.facebook.com/v21.0/1/feed")[0] == 200, "only Instagram's key ran out"
    w.faults["upload_refused"] = 1; st, _hd, data, _w = h("POST", "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable"); assert st == 400 and b"uploadLimitExceeded" in data
    w.faults["fal500"] = 1; assert h("POST", "https://queue.fal.run/some/model")[0] == 500 and h("GET", "https://queue.fal.run/some/model/requests/1")[0] == 200
    n = len(w.calls); w.faults["ledger_twice"] = 1; h("POST", "https://sheets.googleapis.com/v4/spreadsheets/x/values/Cost_Log!A1:append"); assert len(w.calls) == n + 2
    n = len(w.calls); h("POST", "https://sheets.googleapis.com/v4/spreadsheets/x/values/Specials!A1:append"); assert len(w.calls) == n + 1
    job = types.SimpleNamespace(group="produce"); life.queue(job); assert life.queued == ["produce"]
    w.faults["overlap"] = 1; life.queue(job); assert life.queued[-1] == "" and life.seen["overlapped"] == 1


def test_the_quicker_move_measure_says_what_the_real_one_says_of_a_grey_stand_in(tmp_path, monkeypatch):
    from whatifs import moves as MV
    p = tmp_path / "g.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=640x360:r=1", "-t", "190", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(p)], check=True)
    spans = [(0.0, 90.0), (90.0, 190.0)]; real = MV.measure(str(p), spans)
    monkeypatch.setattr(MV, "measure", MV.measure); from whatifs import setjudge as SJ; monkeypatch.setattr(SJ, "copy_of", SJ.copy_of)
    _tool().quicker(); assert MV.measure(str(p), spans) == real


def _lived(play, days):
    if "1" not in (os.environ.get("LIVESIM_SHORT"), os.environ.get("WI_NO_SKIPS")): pytest.skip("the seven days alone take about forty minutes: LIVESIM_SHORT=1 runs them; the strict run always does")
    if not hasattr(os, "fork"): pytest.skip("each job of the play is a process of its own (os.fork): Linux only")
    if not shutil.which("ffmpeg"): pytest.skip("the play's films and voices need ffmpeg")
    d = pathlib.Path(tempfile.mkdtemp(prefix="alone60_test_")); env = {k: v for k, v in os.environ.items() if not k.startswith(("WI_", "GH_", "GITHUB_"))}; env.setdefault("ALONE_CELLS", "PROGRAM_UPLOADS_ON=TRUE")      # 2 Jan 2027: as it ships a person puts every film up (tests/test_minimum_2jan.py); this play asks what the program does alone once it may upload
    r = subprocess.run([sys.executable, os.path.join("tools", "alone60.py"), play, str(d), str(days)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=5400)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    out = json.loads((d / "alone.json").read_text(encoding="ascii"))
    with open(d / "world.pkl", "rb") as f: w = pickle.load(f)
    shutil.rmtree(d, ignore_errors=True); return out, w


@pytest.fixture(scope="module")
def week(): return _lived("short", 7)      # 1 Jan 2027: a film a day is begun now, and fourteen days of it took over an hour; its films go public from the fourth day on


def test_seven_days_alone_make_painted_films_public_by_themselves(week):
    out, w = week
    assert out["long_public"] >= 2, out["long_public"]      # begun, finished, checked and public with nobody there
    assert not [b for b in w["breaks"].values() if b["kind"] in ("double", "judge")], "never two uploads of one film, never public without its check"
    assert out["cost_rows_same_id"] == 0
