"""Mend 5 of 5 before the Resume (desk, 22 Dec 2026; point 9 of the read of pull request 56): a failure of ffmpeg (a time-out, a kill for memory, a broken
file) bought a paid repair of code that had no fault. A wrong argument of ours is still repaired. No keys, no network; ffmpeg itself is run on small files."""
import json, subprocess
import pytest
from whatifs import core
from tests.test_repair_hears_shorts import _attempts, _bench, _crashing_short, _his_screens, _told      # noqa: F401 (an autouse fixture of that file)

CMD = "Command '['ffmpeg', '-y', '-loglevel', 'error', '-i', '/w/c1.mp4', '-vf', 'scale=10:10', '/w/o.mp4']'"
HEAD = 'Traceback (most recent call last):\n  File "/x/whatifs/plainmod.py", line 2, in answer\n    subprocess.run(cmd, check=True, timeout=600)\n'
LATER = "\nDuring handling of the above exception, another exception occurred:\n\n"
CAUSE = "\nThe above exception was the direct cause of the following exception:\n\n"
DEAD = HEAD + f"subprocess.CalledProcessError: {CMD} returned non-zero exit status 183.\n"
KEYERR = HEAD.replace("subprocess.run(cmd, check=True, timeout=600)", 'x["y"]') + "KeyError: 'y'\n"

MACHINE = {
    "a time-out": HEAD + f"subprocess.TimeoutExpired: {CMD} timed out after 600 seconds\n",
    "killed for memory": HEAD + f"subprocess.CalledProcessError: {CMD} died with <Signals.SIGKILL: 9>.\n",
    "a broken file": DEAD,
    "a broken file, ffprobe": DEAD.replace("'ffmpeg'", "'ffprobe'"),
    "no memory left": DEAD.replace("status 183", "status 244"),
    "no room on the disk": DEAD.replace("status 183", "status 228"),
    "nothing said": DEAD.replace("status 183", "status 1"),
    "an own stop over it": DEAD + CAUSE + HEAD + "RuntimeError: the clip could not be cut\n",
    "a fault met first, then ffmpeg": KEYERR + LATER + DEAD,
    "the words of the judge's reader": HEAD + "RuntimeError: the cuts could not be read (ffmpeg 183): [in#0] Error opening input: Invalid data found when processing input\nError opening input files.\n",
    "the pipe we feed": HEAD.replace("in answer", "in _pipe") + "BrokenPipeError: [Errno 32] Broken pipe\n",
    "the pipe's own words": HEAD + "RuntimeError: ffmpeg pipe failed for /w/s1.mp4\n",
    "a job's log": "".join(f"make\tMake it\t2026-12-22T10:00:00.1234567Z {l}\n" for l in DEAD.splitlines()) + "make\tMake it\t2026-12-22T10:00:01.1Z ##[error]Process completed with exit code 1.\n",
}
CODE = {
    "a wrong option": DEAD.replace("status 183", "status 8"),
    "a wrong value in a filter of ours": DEAD.replace("status 183", "status 234"),
    "the same, as Windows counts it": DEAD.replace("status 183", "status 4294967274"),
    "a file our code named that is not there": DEAD.replace("status 183", "status 254"),
    "an option, in words": HEAD + "RuntimeError: the cuts could not be read (ffmpeg 1): Unrecognized option 'vsyncx'.\nError splitting the argument list: Option not found\n",
    "a filter, in words": HEAD + "RuntimeError: the cuts could not be read (ffmpeg 1): Error opening output files: Invalid argument\n",
    "a fault of the code": KEYERR,
    "a fault in our own answer to it": DEAD + LATER + KEYERR,
    "a broken pipe that is not ffmpeg's": HEAD + "BrokenPipeError: [Errno 32] Broken pipe\n",
    "another program": DEAD.replace("'ffmpeg'", "'git'"),
    "ffmpeg only named": HEAD + "ValueError: no plan for the ffmpeg road\n",
    "nothing": "",
}


@pytest.mark.parametrize("what", list(MACHINE))
def test_a_failure_of_ffmpeg_is_no_fault_of_the_code(what): assert core.machine_fault(MACHINE[what]), MACHINE[what]

@pytest.mark.parametrize("what", list(CODE))
def test_a_wrong_argument_of_ours_and_every_other_fault_stay_the_codes(what): assert core.machine_fault(CODE[what]) == "", CODE[what]


def _ran(*args):
    """What the machine's own ffmpeg does with these words, as a traceback of ours would say it."""
    try: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True, timeout=60)
    except subprocess.CalledProcessError as e: return HEAD + f"subprocess.CalledProcessError: {e}\n"
    raise AssertionError("ffmpeg took it")

def test_the_exit_codes_are_the_real_ffmpegs(tmp_path):
    bad, good, out = tmp_path / "bad.mp4", tmp_path / "good.mp4", str(tmp_path / "o.mp4"); bad.write_bytes(b"this is not a film " * 40)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=red:s=64x64:r=10:d=1", str(good)], check=True, timeout=60)
    assert "broken file" in core.machine_fault(_ran("-i", str(bad), out))
    for ours in (("-nosuchoption", "1", "-i", str(good), out), ("-i", str(good), "-vf", "nosuchfilter", out), ("-i", str(good), "-vf", "scale=abc:0", out), ("-i", str(tmp_path / "none.mp4"), out)):
        assert core.machine_fault(_ran(*ours)) == "", ours


# ------------------------------------------------------------------ the bot: nothing bought, the job red, told when it stays
@pytest.mark.parametrize("before, said", [("success", 0), ("failure", 1)])
def test_no_repair_is_bought_for_it_and_he_is_told_when_the_job_stops_twice(monkeypatch, tmp_path, before, said):
    RP, _calls, sent = _bench(monkeypatch, tmp_path, runs=json.dumps([{"conclusion": "failure"}, {"conclusion": before}]))
    open("last_error.txt", "w", encoding="utf-8").write(DEAD)
    assert RP.main() == 0 and sent == [] and _attempts() == [], sent                                   # RED: one paid build
    assert len(_told()) == said and all("could not read a broken file" in str(r["text"]) for r in _told()), _told()
    monkeypatch.setenv("RUN_ID", "778"); assert RP.main() == 0 and sent == [] and len(_told()) == said


def test_a_wrong_argument_of_ours_is_repaired_as_before(monkeypatch, tmp_path):
    RP, _calls, sent = _bench(monkeypatch, tmp_path); open("last_error.txt", "w", encoding="utf-8").write(CODE["a wrong option"])
    assert RP.main() == 0 and len(sent) == 1 and "plainmod.py" in sent[0] and len(_attempts()) == 1


def test_a_short_that_met_a_broken_clip_ends_its_job_red_and_buys_nothing(monkeypatch, setting, tmp_path):
    """From end to end: shorts2.run keeps the crash to itself, its record is written (the job ends red, as today), and the bot reads that very record."""
    rec = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(rec)); bad = tmp_path / "bad.mp4"; bad.write_bytes(b"not a film " * 40)
    r = _crashing_short(monkeypatch, setting, lambda *a, **k: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(bad), str(tmp_path / "o.mp4")], check=True, timeout=60))
    assert r["ok"] is False and rec.exists(), r
    text = rec.read_text(encoding="utf-8").replace("\\", "/"); RP, _calls, sent = _bench(monkeypatch, tmp_path); open("last_error.txt", "w", encoding="utf-8").write(text)
    open("whatifs/shorts2.py", "w", encoding="utf-8").write("x = 1\n")                                # the file this traceback names is there, as in his repository
    assert RP.main() == 0 and sent == [] and _attempts() == [], text[-500:]
