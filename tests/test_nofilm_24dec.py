"""Row 4 (24 Dec 2026): a run that made no film ends red and says why in one plain line; he hears of it once, and no repair is bought for a money stop or a seller's outage. Offline stand-ins only."""
import datetime as dt, os, re, subprocess, sys
import pytest, yaml
from whatifs import cli, core, governor as G, judgejob as JJ, publicdoor as DOOR, shorts2 as SH, silence as SIL, storyrun as STR, storyshort as ST
from tests.test_alarms_24dec import CARDS, _ours, _stops, job      # noqa: F401 - a fixture
from tests.test_story_run import quick, road      # noqa: F401 - fixtures

SHEETS = RuntimeError('Sheets 400: {"error": {"message": "Unable to parse range: Stories"}}')      # run 51545784320, 24 Dec 2026: green
def command(monkeypatch, *more): monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "short", *more]); cli.main()
def line(p): return p.read_text(encoding="utf-8") if p.exists() else ""

@pytest.mark.parametrize("where, e, says", [((ST, "story"), SHEETS, "Unable to parse range: Stories"), ((STR, "film"), G.NoRoom("no room for its clips"), "no room for its clips"), ((STR, "film"), RuntimeError("clip: 404 - nothing billed"), "clip: 404"),
                                           ((ST, "story"), ST.Held("the plant does not come back"), "the plant does not come back")])
def test_a_film_that_failed_makes_the_job_red_with_its_reason_and_he_gets_one_line(job, monkeypatch, tmp_path, where, e, says):
    monkeypatch.setattr(*where, _stops(e, tmp_path, "whatifs")); command(monkeypatch, "--force"); said = line(job)
    assert said.startswith(SIL.NO_FILM) and says in said and said.count("\n") <= 1 and len(CARDS("slot_skipped")) == 1 and not CARDS("repair_waiting"), (said, CARDS())

def test_a_mistake_of_our_own_keeps_its_traceback_for_the_repair_bot(job, monkeypatch):
    monkeypatch.setattr(STR, "film", _ours); command(monkeypatch, "--force"); assert "KeyError" in line(job) and SIL.NO_FILM not in line(job)

def test_a_film_that_was_made_is_green_also_when_its_checks_say_no(job, monkeypatch):
    command(monkeypatch, "--force"); assert not job.exists() and [r for r in core.store().rows("Specials") if r.get("made")]
    assert SIL.no_film({"ok": True, "status": "FILE_HELD (short_look)", "made": "2026-12-24T01:00:00Z"}) == ""

GREEN = [{"ok": False, "skipped": "not due", "why": "the last Short is 3 hours old"}, {"ok": False, "skipped": "paused", "why": "the engine was paused while it was written"}, {"ok": False, "held": True, "why": f"{ST.UNJUDGED}: the story is kept"},
         {"ok": False, "skipped": "budget", "why": "another job holds the last of this month's money"}, {"ok": False, "skipped": "trial_made", "why": "a Short is made already"}, None, {}]
RED = [{"ok": False, "skipped": "budget", "why": "the month's money is used"}, {"ok": False, "skipped": "record"}, {"ok": False, "skipped": "drive", "why": "his Google Drive is full"}, {"ok": False, "skipped": "trial_money"}, {"ok": False, "skipped": "voice", "id": "SH1", "why": "its voices could not be had"},
       {"ok": False, "skipped": "uploads", "why": "YouTube refuses our channel"}, {"ok": False, "skipped": "time", "id": "SH1", "why": "the job's time ran out"}, {"ok": False, "id": "SH1", "held": True, "why": f"held: {SH.WAITS}: its clips did not all come"}]

@pytest.mark.parametrize("out", GREEN)
def test_what_is_not_due_paused_busy_or_waits_its_turn_stays_green(tmp_path, monkeypatch, out):
    p = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(p)); monkeypatch.setattr(SH, "run", lambda **k: out or {}); monkeypatch.setattr(JJ, "here", lambda *a, **k: {}); command(monkeypatch); assert not p.exists() and SIL.no_film(out) == ""

@pytest.mark.parametrize("out", RED)
def test_a_film_that_was_due_and_never_begun_makes_the_job_red(tmp_path, monkeypatch, out):
    p = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(p)); monkeypatch.setattr(SH, "run", lambda **k: out); monkeypatch.setattr(JJ, "here", lambda *a, **k: {}); command(monkeypatch)
    said = line(p); assert said.startswith(SIL.NO_FILM) and len(said) > len(SIL.NO_FILM) + 15 and "_" not in said, said

def test_the_same_shut_door_is_red_once_a_day_and_another_one_at_once(monkeypatch, tmp_path):
    """The tick starts the job again every hour while a door is shut: one red job a day says it, not twenty-four."""
    now = dt.datetime(2027, 1, 20, 9, 0, tzinfo=dt.timezone.utc); a, b = RED[0], RED[2]; H = lambda n: now + dt.timedelta(hours=n)
    def run(out, t): why = SIL.no_film(out, t); SIL.note_stop(out, t); return bool(why)
    assert [run(a, H(0)), run(a, H(1)), run(a, H(14)), run(a, H(15)), run(a, H(16)), run(b, H(17)), run(a, H(18))] == [True, False, False, True, False, True, True]
    assert SIL.no_film(a, H(18), asked=True) and run(RED[4], H(19)) and run(RED[4], H(20))      # asked for by hand, or a film that was begun: always

def test_a_trial_that_is_refused_before_it_begins_is_red_too(job, monkeypatch, setting, capsys):
    setting("PAUSED", "FALSE"); command(monkeypatch, "--rehearse"); assert "only while the pipeline is paused" in line(job)
    job.unlink(); setting("PAUSED", "TRUE"); setting("SCENE_FELT_OK", "TRUE"); command(monkeypatch, "--rehearse", "--own", "999999"); assert "--own goes with --rehearse" in line(job)
    job.unlink(); monkeypatch.setattr(DOOR, "felt_lock", lambda: "he has not felt the ten-second scene"); command(monkeypatch, "--rehearse"); assert "ten-second scene" in line(job)
    job.unlink(); command(monkeypatch); assert not job.exists()      # paused and nobody asked: green

def test_no_repair_is_bought_and_no_second_message_is_sent_for_it(monkeypatch, tmp_path):
    from tools import repair as RP
    from whatifs import builds as BLD
    monkeypatch.chdir(tmp_path); (tmp_path / "last_error.txt").write_text(SIL.NO_FILM + "the month's money is used\n", encoding="utf-8")
    for f in ("_red_before", "_same_error_recently"): monkeypatch.setattr(RP, f, lambda *a: True)
    monkeypatch.setattr(BLD, "request_build", lambda *a, **k: 1 / 0); assert RP.main() == 0 and not CARDS("repair_waiting")

def test_the_workflow_says_the_line_and_ends_red(tmp_path):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); step = yaml.safe_load(open(os.path.join(root, ".github", "workflows", "special.yml"), encoding="utf-8"))["jobs"]["special"]["steps"][-2]["run"]
    assert SIL.NO_FILM in step and "exit 1" in step
    if os.name == "nt": return      # the job's own shell is Linux's
    for text, want in ((SIL.NO_FILM + "the month's money is used\n", "::the month's money is used"), ("Traceback (most recent call last):\nKeyError: 'x'\n", "its code crashed")):
        (tmp_path / "last_error.txt").write_text(text, encoding="utf-8"); r = subprocess.run(["bash", "-e", "-c", step], cwd=tmp_path, capture_output=True, text=True); assert r.returncode == 1 and want in r.stdout and re.match(r"::error title=", r.stdout), r
