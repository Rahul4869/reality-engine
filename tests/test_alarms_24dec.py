"""HE HEARS THE TRUTH, ONCE (24 Dec 2026, the first watched lives): a lost story film is never a green job, one matter is one card, what heals by itself is no push, and a Sheet put back from its backup pays and posts nothing twice. Offline stand-ins only."""
import datetime as dt, json, os, re, subprocess, sys
import pytest, requests
from whatifs import cli, core, governor as G, notify as NT, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST, storyvoice as SV
from tests.test_story_run import NOW, go, quick, road      # noqa: F401 - fixtures

H = lambda n: dt.timedelta(hours=n)
CARDS = lambda kind=None: [r for r in core.store().rows("Owner_Actions") if kind is None or r.get("kind") == kind]

def _ours(*a, **k): return {}["a word nobody wrote"]                     # a mistake of our own code: KeyError


# ------------------------------------------------------------------ 1: green does not mean made
@pytest.fixture
def job(quick, monkeypatch, tmp_path):
    """The job that makes the Shorts, as special.yml runs it: it asks for the record of a crash."""
    p = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(p)); monkeypatch.setitem(core.JOB, "name", "special"); core.FAULTS.clear(); yield p; core.FAULTS.clear()

def test_a_film_our_own_code_lost_leaves_the_record_that_turns_the_job_red_and_he_gets_no_card(job, monkeypatch):
    monkeypatch.setattr(STR, "film", _ours); r = go(); said = job.read_text(encoding="utf-8")
    assert not r["ok"] and "KeyError" in said and re.findall(r'File "[^"]*?/?whatifs[/\\]storyrun\.py"', said) and not CARDS("slot_skipped"), (r, CARDS())
    assert [x for x in core.store().rows("Specials") if x["id"] == r["id"]][0]["status"].startswith("FAILED")

def test_the_whole_command_ends_as_before_and_the_workflow_looks_for_that_very_file(job, monkeypatch, capsys):
    monkeypatch.setattr(STR, "film", _ours); monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "short", "--force"]); cli.main(); assert job.exists()
    yml = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", "special.yml"), encoding="utf-8").read()
    assert "WI_CRASH_FILE: last_error.txt" in yml and "if: hashFiles('last_error.txt') != ''" in yml and "exit 1" in yml

def test_two_films_lost_by_one_fault_are_one_fault_for_the_repair_bot(job, monkeypatch):
    import hashlib
    sig = lambda: hashlib.md5(re.sub(r"\d+", "", job.read_text(encoding="utf-8")[-600:]).encode()).hexdigest()      # tools/repair.py's own rule
    monkeypatch.setattr(STR, "film", _ours); go(); a = sig(); go(now=NOW + H(48)); assert sig() == a

CPE = subprocess.CalledProcessError
OUT = {      # what stops the film -> (where it stops, what is raised, in whose code, the line he gets about it)
    "a seller says no": (STR, "film", RuntimeError("clip: 404 - nothing billed"), "whatifs", "outside"), "the network": (STR, "film", requests.ConnectionError("gone"), "requests", "outside"),
    "ffmpeg was killed": (STR, "film", CPE(-9, ["ffmpeg", "-y"]), "lib", "outside"), "its words are too long": (SV, "speak", ST.Held("its words need 80.0 s"), "whatifs", "story"),
    "no room for an order": (STR, "film", G.NoRoom("no room"), "whatifs", "money")}

def _stops(e, tmp_path, house):
    """A step that raises `e` from a file of that house: where a fault began is read from its own line."""
    d = tmp_path / house; d.mkdir(exist_ok=True); f = d / "made_up.py"; f.write_text("def stop(*a, **k):\n    raise E\n", encoding="utf-8"); ns = {"E": e}; exec(compile(f.read_text(encoding="utf-8"), str(f), "exec"), ns); return ns["stop"]

@pytest.mark.parametrize("what", OUT)
def test_what_something_outside_stopped_stays_green_and_is_one_card_for_all_the_films_it_stops(job, monkeypatch, tmp_path, what):
    mod, where, e, house, says = OUT[what]; was = getattr(mod, where); monkeypatch.setattr(mod, where, _stops(e, tmp_path, house)); go(); go(now=NOW + H(48)); c = CARDS("slot_skipped")
    assert not job.exists() and len(c) == 1 and STR.LOST[says] in c[0]["text"] and c[0]["dedupe_key"] == f"special|lost|{says}" and "Nothing for you to do" in c[0]["text"], (c, job.exists() and job.read_text(encoding="utf-8"))
    monkeypatch.setattr(mod, where, was); assert go(now=NOW + H(96))["ok"] and CARDS("slot_skipped")[0]["status"] == "ANSWERED"      # a Short is made again: the line leaves by itself

def test_a_mistake_of_ours_that_reads_like_a_seller_who_brought_nothing_is_no_sellers_fault(job, monkeypatch, tmp_path):
    """The makers keep every error to themselves (storypics._buy): a broken order of ours was told to him as "the seller did not deliver", for ever."""
    held = _stops(SP.Held(f"{SH.WAITS}: its clips did not all come"), tmp_path, "whatifs")
    def make(*a):
        try: _ours()
        except Exception as e: core.log(f"the stand-in maker gave no mp4 for 3 ({e})", "WARN")
        held()
    monkeypatch.setattr(SP, "make", make); r = go(); assert r["held"] and "KeyError" in job.read_text(encoding="utf-8") and not CARDS("slot_skipped"), CARDS()
    core.FAULTS.clear(); job.unlink(); monkeypatch.setattr(SP, "make", held); r = go(now=NOW + H(48)); assert r["held"] and not job.exists() and "The seller of our moving pictures did not deliver" in CARDS("slot_skipped")[0]["text"]

def test_a_finished_film_our_own_check_could_not_measure_is_a_fault_of_the_code_too(job, monkeypatch):
    from whatifs import filmjudge as FJ
    monkeypatch.setattr(FJ, "measures", _ours); bad, _found = STR.seen({"path": "x.mp4"}, "s", "SH1"); assert "could not be measured" in bad and STR._broke("SH1") and "KeyError" in job.read_text(encoding="utf-8")

@pytest.mark.parametrize("stop, card", [("the judge is away", None), ("the engine is paused", None), ("the story is refused", "story"), ("no time is left", "time")])
def test_every_other_end_is_green_and_he_hears_of_it_only_when_a_film_is_lost(job, monkeypatch, tmp_path, stop, card):
    from whatifs import manage
    if stop == "the judge is away": monkeypatch.setattr(ST, "story", _stops(ST.Unjudged({"title": "x"}), tmp_path, "whatifs"))
    if stop == "the story is refused": monkeypatch.setattr(ST, "story", _stops(ST.Held("the writer's answer could not be read twice"), tmp_path, "whatifs"))
    if stop == "the engine is paused": monkeypatch.setattr(manage, "paused", lambda *a, **k: True)
    if stop == "no time is left": monkeypatch.setattr(SH, "time_left_min", lambda *a: 3.0)
    r = go(); assert not r["ok"] and not job.exists() and [c["dedupe_key"] for c in CARDS("slot_skipped")] == ([f"special|lost|{card}"] if card else []), (r, CARDS())
