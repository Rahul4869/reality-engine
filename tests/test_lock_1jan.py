"""EVERY MACHINE INSTALLS THE VERSIONS THAT WERE PROVEN (constraints.txt, tools/lock.py). 1 January 2027: a library nobody had named came out anew in the night and silenced the speech reader; no machine stopped, the films were only
no longer listened to. No key; the reading at the end is real where the reader is installed (Checks, job reader)."""
import builtins, importlib.metadata, json, os, re, sys

import pytest, yaml
from packaging.specifiers import SpecifierSet

from tools import lock as L

ROOT = L.ROOT; SPOKEN = os.path.join(ROOT, "tests", "data", "spoken_2s.flac")
FLAG = "--constraint=" + L.FILE


def wrong(pairs):
    """The installs without the exact list. One without it is right only as the way out behind the same words with it."""
    out = []
    for k, (f, l) in enumerate(pairs):
        if "--dry-run" in l: continue      # a look whether the list can still be had installs nothing
        if FLAG not in l and not (k and pairs[k - 1] == (f, f"{l} {FLAG}")): out.append(f"{f}: {l[:90]}")
    return out


def test_every_install_of_every_workflow_takes_the_exact_list():
    pairs = L.lines(); assert len(pairs) > 100 and wrong(pairs) == []


def test_an_install_without_it_is_named():
    assert wrong([("a.yml", "-q requests")]) and not wrong([("a.yml", "-q --dry-run --no-deps -r list.txt")]) and wrong([("a.yml", "-q x " + FLAG), ("a.yml", "-q y")]) and not wrong([("a.yml", "-q x " + FLAG), ("a.yml", "-q x")])


def test_the_program_lies_beside_every_install():
    """The list is a file of the repository: a job that installs before it has it would always take the way out."""
    bad = []
    for f in sorted(os.listdir(os.path.join(ROOT, ".github", "workflows"))):
        for name, j in yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", f), encoding="utf-8"))["jobs"].items():
            here = False
            for s in j.get("steps") or []:
                here = here or "checkout" in str(s.get("uses")) and not (s.get("with") or {}).get("path")
                if FLAG in str(s.get("run")) and not here: bad.append(f"{f}: {name}")
    assert bad == []


def test_the_list_holds_all_we_name_inside_our_bounds():
    kept, named = L.kept(), L.named(); assert len(kept) > 60 and not [n for n in named if n not in kept]
    assert not [f"{n}=={kept[n]} against {sorted(b)}" for n, b in named.items() if not SpecifierSet(",".join(b)).contains(kept[n], prereleases=True)]
    assert {"av", "ctranslate2", "spacy", "misaki", "tokenizers", "huggingface-hub"} <= set(kept)      # what the reader and the voice are pulled in with


def test_a_version_that_was_taken_back_is_told_once_a_month():
    """Every install has a way out to the newest version; that it was taken is told by the monthly look, whose red one reaches him (tools/repair.py _ahead)."""
    steps = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "lookahead.yml"), encoding="utf-8"))["jobs"]["ahead"]["steps"]; at = {s.get("name") or s.get("id"): k for k, s in enumerate(steps)}
    k = at["The exact versions can still be had"]; run = steps[k]["run"]; assert k < at["clock"] and "--dry-run" in run and "constraints.txt" in run and "LOOK AHEAD $(date +%F)" in run and "FAILED a library" in run and "exit 1" in run
    assert ">> last_error.txt" in steps[at["The tests on that day"]]["run"]      # what was found first is not written over


def test_a_version_that_was_taken_back_is_said_in_its_own_words(monkeypatch):
    from tools import repair as REP
    said = []; monkeypatch.setenv("WF_NAME", "Look Ahead"); monkeypatch.setattr(REP, "main_failed", lambda what, key="": said.append(what))
    REP._ahead("LOOK AHEAD 2027-02-03\nFAILED a library of constraints.txt can no longer be had: No matching distribution found for abc==1.0\n"); assert len(said) == 1 and "abc==1.0" in said[0] and "repairs would stop" not in said[0]
    REP._ahead("LOOK AHEAD 2027-02-03\nFAILED a library of constraints.txt can no longer be had: abc\nFAILED tests/test_a.py::test_b\n"); assert len(said) == 3 and "repairs would stop" in said[2] and "test_b" in said[2]


def test_on_a_machine_of_ours_nothing_else_is_installed():
    """Read from the machine itself: a library that came in past the list is seen here, whatever a workflow says. A laptop, and a try run with its own line, have versions of their own."""
    if os.environ.get("GITHUB_WORKFLOW") != "Checks": return
    kept = L.kept(); got = {L.plain(d.metadata["Name"]): d.version.split("+")[0] for d in importlib.metadata.distributions()}
    assert not {n: (v, kept.get(n)) for n, v in got.items() if n not in ("pip", "setuptools", "wheel") and kept.get(n) != v}


def test_a_reader_that_cannot_start_is_told_and_a_machine_without_one_is_quiet(monkeypatch, capsys):
    from whatifs import voiceheard as VH
    real = builtins.__import__
    def broken(err):
        def go(name, *a, **k):
            if name == "faster_whisper": raise err
            return real(name, *a, **k)
        monkeypatch.setattr(builtins, "__import__", go); got = VH._whisper_words("x.wav"); monkeypatch.setattr(builtins, "__import__", real); return got, capsys.readouterr().out
    got, out = broken(AttributeError("module 'av' has no attribute 'error'")); assert got is None and "does not start" in out
    got, out = broken(ModuleNotFoundError("No module named 'faster_whisper'", name="faster_whisper")); assert got is None and "does not start" not in out


def test_the_speech_reader_hears_two_seconds_of_speech():
    """A real reading with the pipeline's own call. Where no reader is installed, the job that has one must be there and must run this."""
    import importlib.util
    if importlib.util.find_spec("faster_whisper") is None:      # the reader imports it itself (whatifs/voiceheard.py)
        assert not os.environ.get("READER_MUST"), "this machine was to have the speech reader"
        job = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "checks.yml"), encoding="utf-8"))["jobs"]["reader"]; assert any((s.get("env") or {}).get("READER_MUST") == "1" and "tests/test_lock_1jan.py" in s["run"] for s in job["steps"]); return
    from whatifs import voiceheard as VH
    words = [VH._norm(w) for _a, _b, w in VH._whisper_words(SPOKEN) or []]; want = [VH._norm(w) for w in L.SAID.split()]
    assert sum(w in words for w in want) >= len(want) - 2, f"heard {words}"


# JOB 114 item 1: every job of every workflow installs what its own Python imports, at the version of the list
def test_every_job_installs_what_its_python_imports():
    """Read from the workflows and the code: the files a job runs (imports inside functions too), the top imports of every module of ours they load (the late ones too where
    the job installs the whole film's list). 1 Jan 2027: the reader job had faster-whisper and no pillow or cv2, and tests/conftest.py loads every module of ours."""
    assert len(L.jobs()) > 45 and L.unmet() == []


def test_what_a_job_needs_is_read_from_the_code(tmp_path):
    """The reading itself, on invented files: an import inside a function of the file a job runs counts, one inside a function of a module it loads does not (unless the
    job installs the whole list), one inside a try does not (a machine without it is quiet), the rented machines' side of a file does not."""
    job = {"steps": [{"run": 'pip install -q "numpy>=1.26,<2.1" pytest --constraint=constraints.txt\npython -m whatifs.cli tick\npython tools/lock.py hear x.wav\npython -m pytest -q tests/test_lock_1jan.py'}]}
    assert L.gives(job) >= {"numpy", "pytest", "packaging"} and "cv2" not in L.gives(job)
    e = L.entries(job); assert ("cli", "tick") in e and "tools/lock.py" in e and "tests/conftest.py" in e and "tests/test_lock_1jan.py" in e
    src = "import os\nimport cv2\ndef f():\n    import torch\ntry:\n    import kokoro\nexcept ImportError: pass\nif __package__: modal = None\nelse: import modal\n"
    got = {n: (late, g) for n, late, g, _l in L._imports(src, "whatifs/x.py")}; assert got["cv2"] == (False, False) and got["torch"] == (True, False) and got["kokoro"][1] and "modal" not in got
    assert "faster_whisper" not in L.needs(["whatifs/voiceheard.py"], deep=True)      # its one import stands in a try: no reader is no fault
    assert {"PIL", "cv2"} <= set(L.needs(["tests/conftest.py"]))      # conftest loads every module of ours, one by one


# JOB 114 item 3: the cell LOCK_ON ships TRUE; FALSE = exactly the install of before (the newest version inside our bounds)
def test_the_cell_lock_on_ships_true_and_is_known():
    from whatifs import cellmoves as CM, core, decided as DC
    assert core.DEFAULTS["LOCK_ON"][0] == "TRUE" and "LOCK_ON" not in DC.NO_TRACE_NEEDED
    book = json.load(open(os.path.join(ROOT, "tests", "data", "standards.json"), encoding="ascii"))["cells"]; assert book["LOCK_ON"][-1] == CM.sign("TRUE")
    e = next(x for x in DC.load() if x["id"] == "LOCK_ON"); assert e["kind"] == "switch" and e["cell"] == "LOCK_ON" and callable(getattr(L, e["function"]))


FENCED = {("claude-build.yml", "report"): "its steps are fenced before main's code runs (tests/test_repair_hears_shorts.py): it always installs the list; no film is made there"}


def test_every_install_asks_the_cell_first():
    """The step that reads LOCK_ON stands after the checkout and before the first install of the list, in every job that installs it."""
    bad = []
    for wf, name, job in L.jobs():
        steps = job.get("steps") or []; first = next((k for k, s in enumerate(steps) if FLAG in str(s.get("run"))), None)
        if first is None or (wf, name) in FENCED: continue
        gate = [k for k, s in enumerate(steps) if s.get("uses") == "./.github/actions/lock"]
        ready = [k for k, s in enumerate(steps) if str(s.get("uses", "")).startswith(("actions/setup-python", "actions/checkout"))]
        if not gate or gate[0] > first or len([k for k in ready if k < gate[0]]) < 2: bad.append(f"{wf} {name}")      # after the checkout and the Python it runs on
    assert bad == []


def test_false_is_the_install_of_before_and_true_or_no_answer_keeps_the_list(tmp_path, monkeypatch):
    lst = tmp_path / "constraints.txt"; body = "# head\nabc==1.0\n"; ran = []
    monkeypatch.setattr(L, "_pip", lambda *a: ran.append(a))
    for cell, sheet, kept in (("FALSE", "x", False), ("TRUE", "x", True), (None, "x", True), ("FALSE", "", True)):
        lst.write_text(body); ran.clear(); monkeypatch.setenv("SHEET_ID", sheet)
        def read(c=cell):
            if c is None: raise OSError("the Sheet did not answer")
            return c
        monkeypatch.setattr(L, "_cell", read); L.gate(str(lst))
        assert (lst.read_text() == body) is kept and (ran == []) is kept, (cell, sheet)


def test_the_reader_job_fetches_its_model_before_it_listens():
    """ADDED 06:50 UTC (a): small.en is fetched the way the pipeline fetches it (faster_whisper.WhisperModel, whatifs/voiceheard.py MODEL), with retries, before the test that
    must hear with it; a fetch that fails is said as such, not as a deaf reader."""
    steps = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "checks.yml"), encoding="utf-8"))["jobs"]["reader"]["steps"]
    test = next(k for k, s in enumerate(steps) if "tests/test_lock_1jan.py" in str(s.get("run")))
    fetch = [k for k, s in enumerate(steps) if "WhisperModel" in str(s.get("run")) and "MODEL" in str(s.get("run"))]
    assert fetch and fetch[0] < test and "for k in 1 2 3" in steps[fetch[0]]["run"]


# JOB 114 item 2: the list renews itself, once a week, in rooms of its own; all green or nothing changes
class _Week:
    """Stand-ins for the rooms, the proof, the road and the Sheet of one renewal."""
    def __init__(s, monkeypatch, tmp_path, old, newest, red=(), road_on=True, gone=(), versions=(), passes=lambda pin: True):
        s.road, s.said, s.marks, s.pins = [], [], [], []
        monkeypatch.setattr(L, "kept", lambda text=None: dict(old) if text is None else {m[1]: m[2] for l in text.splitlines() if (m := re.match(r"([\w.\-]+)==(\S+)", l))})
        def make(out, pin=None):
            os.makedirs(out, exist_ok=True)
            if pin: s.pins.append(open(pin).read()); return "pin:" + pin
            open(os.path.join(out, L.FILE), "w").write(L._text_of(newest)); return "newest"
        monkeypatch.setattr(L, "make", make)
        monkeypatch.setattr(L, "proof", lambda py, work: (list(red) if py == "newest" else ([] if passes(open(py[4:]).read()) else ["sound (heard NOTHING)"])))
        monkeypatch.setattr(L, "road", lambda text, changes: (s.road.append(text), road_on)[1]); monkeypatch.setattr(L, "_say", s.said.append)
        monkeypatch.setattr(L, "_mark", s.marks.append); monkeypatch.setattr(L, "_on", lambda key, default="TRUE": True)
        monkeypatch.setattr(L, "had", lambda o: list(gone)); monkeypatch.setattr(L, "_versions", lambda n: list(versions)); monkeypatch.setattr(L, "named", lambda: {"abc": {">=1.0", "<2"}})


def test_the_newer_list_goes_only_when_its_whole_proof_is_green(monkeypatch, tmp_path):
    old = {"abc": "1.2", "xyz": "3.0"}; new = {"abc": "1.4", "xyz": "3.0"}
    w = _Week(monkeypatch, tmp_path, old, new); assert L.renew(str(tmp_path / "a")) == "renewed" and "abc==1.4" in w.road[0] and w.said == [""] and w.marks == ["renewed"]
    w = _Week(monkeypatch, tmp_path, old, new, red=["sound (heard NOTHING)"]); assert L.renew(str(tmp_path / "b")) == "kept" and w.road == []
    assert len(w.said) == 1 and w.said[0].startswith("newer versions wait: abc 1.2 -> 1.4") and "sound" in w.said[0]      # ONE line, with what failed
    w = _Week(monkeypatch, tmp_path, old, new, road_on=None); assert L.renew(str(tmp_path / "c")) == "kept" and "switched off" in w.said[0] and w.marks == ["kept"]
    w = _Week(monkeypatch, tmp_path, old, new, road_on=False); assert L.renew(str(tmp_path / "c2")) == "kept" and "did not take it" in w.said[0]
    w = _Week(monkeypatch, tmp_path, old, dict(old)); assert L.renew(str(tmp_path / "d")) == "kept" and w.road == [] and w.said == [""]      # nothing newer: nothing waits


def test_a_version_taken_back_alone_goes_to_its_nearest_that_passes(monkeypatch, tmp_path):
    old = {"abc": "1.2", "xyz": "3.0"}
    w = _Week(monkeypatch, tmp_path, old, {"abc": "1.9", "xyz": "4.0"}, red=["rehearsal (red)"], gone=["abc"], versions=["1.0", "1.1", "1.3", "2.0"], passes=lambda pin: "abc==1.1" in pin)
    assert L.renew(str(tmp_path / "a")) == "renewed" and [re.search(r"abc==\S+", p)[0] for p in w.pins] == ["abc==1.3", "abc==1.1"]      # the nearest first, the newer one on a tie
    assert "abc==1.1" in w.road[0] and "xyz==3.0" in w.road[0] and all("xyz==3.0" in p for p in w.pins)      # the others stay as they were proven
    w = _Week(monkeypatch, tmp_path, old, dict(old), gone=["abc"], versions=["1.0", "1.3"], passes=lambda pin: False)
    assert L.renew(str(tmp_path / "b")) == "kept" and w.road == [] and "abc 1.2 is gone" in w.said[0]
    assert L.nearest("1.2", ["1.0", "1.1", "1.3", "2.0", "1.2"], [">=1.0", "<2"]) == ["1.3", "1.1", "1.0"]


def test_the_small_proof_is_the_five_steps_and_two_of_them_really_run(monkeypatch, tmp_path):
    ran = []; monkeypatch.setattr(L, "_freeze", lambda py: {"numpy": "2.0.2", "pillow": "12.3.0", "modal": "1"}); monkeypatch.setattr(L, "_sh", lambda a, **k: (ran.append(a), (True, ""))[1])
    assert L.PROOF == ("imports", "picture", "sound", "film", "rehearsal") and L.proof("py", str(tmp_path)) == [] and len(ran) == 5
    assert {"numpy", "PIL", "modal"} <= set(ran[0]) and "cv2" not in ran[0] and ran[2][-2:] == ["hear", L.SPOKEN] and ran[4][-2:] == ["whatifs.cli", "rehearsal"]
    import subprocess as sp
    assert sp.run([sys.executable, "-c", L.PICTURE, str(tmp_path / "one.png")]).returncode == 0      # one picture written and read back, for real
    assert sp.run([sys.executable, "-c", L.FILM, str(tmp_path)]).returncode == 0 and os.path.getsize(tmp_path / "joined.mp4") > 0      # two seconds joined, for real


def test_the_renewal_is_a_job_of_learn_and_no_new_schedule(monkeypatch):
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "learn.yml"), encoding="utf-8")); on = wf.get("on") or wf.get(True)
    assert on["schedule"] == [{"cron": "41 9 * * *"}]      # the learning loop's own clock; the renewal asks for Monday itself (tools/lock.py due)
    due, try_, settle = (wf["jobs"][k] for k in ("renew_due", "renew_try", "renew_settle"))
    assert any(s.get("id") == "due" and "tools/lock.py due" in s["run"] for s in due["steps"]) and try_["if"] == "needs.renew_due.outputs.due == 'yes'" and "!cancelled() && needs.renew_due.outputs.due == 'yes'" in settle["if"]
    assert any("tools/lock.py attempt" in str(s.get("run")) for s in try_["steps"]) and any("tools/lock.py settle" in str(s.get("run")) for s in settle["steps"])
    assert "secrets." not in json.dumps(try_) and try_["permissions"] == {"contents": "read"} and try_["steps"][0]["with"]["persist-credentials"] is False      # the unproven code meets no key
    assert settle["permissions"]["contents"] == "write" and try_["timeout-minutes"] >= 150
    monkeypatch.setenv("GH_TOKEN", "made-up"); monkeypatch.setenv("G_REFRESH", "made-up"); assert "GH_TOKEN" not in L._clean() and "G_REFRESH" not in L._clean() and "PATH" in L._clean()
    import datetime as dt
    assert L.due(dt.datetime(2027, 1, 4, tzinfo=dt.timezone.utc))      # a Monday
    from whatifs import core
    monkeypatch.setattr(core, "store", lambda: type("S", (), {"rows": lambda self, tab: [{"id": "LOCK_ON", "ts": "2027-01-04T10:00:00Z"}]})())
    assert not L.due(dt.datetime(2027, 1, 6, tzinfo=dt.timezone.utc)) and L.due(dt.datetime(2027, 1, 13, tzinfo=dt.timezone.utc))      # marked two days ago / nine days ago


def test_the_renewal_never_mails_never_cards_never_holds_a_film():
    import ast, inspect
    def code(f):      # the code alone, without its words
        t = ast.parse(inspect.getsource(f)); [n.body.pop(0) for n in ast.walk(t) if isinstance(n, ast.FunctionDef) and isinstance(n.body[0], ast.Expr)]; return ast.unparse(t)
    src = "".join(code(f) for f in (L.renew, L.attempt, L.settle, L.road, L._say, L._mark, L.proof, L.had))
    assert not re.search(r"notify|\bNT\.|\.send\(|send_mail|email_mime|gmail|_tell_owner|main_failed|\bhold", src) and "set_setting(WAITS" in src


def test_the_dashboard_shows_the_one_line():
    from whatifs import core, dash as DS
    core.set_setting(L.WAITS, "newer versions wait: abc 1.2 -> 1.4 (their proof failed: sound)"); assert DS._health()["lock_waits"].startswith("newer versions wait: abc")
    core.set_setting(L.WAITS, ""); assert DS._health()["lock_waits"] == ""
    page = open(os.path.join(ROOT, "mission_control", "mission_control.html"), encoding="utf-8").read(); assert "h.lock_waits" in page
    assert core.DEFAULTS[L.WAITS][0] == ""


def test_the_road_is_the_small_repairs_own_and_a_gone_version_is_read_from_pips_words(monkeypatch):
    from tools import repair as REP
    git = []; monkeypatch.setattr(REP, "_setting", lambda k, d: "FALSE" if k == "AUTO_MERGE_REPAIRS" else d); monkeypatch.setattr(L.subprocess, "run", lambda *a, **k: git.append(a))
    assert L.road("abc==1.0\n", ["abc 0.9 -> 1.0"]) is None and git == []      # switched off: not a branch, not a push
    said = iter([(False, "ERROR: No matching distribution found for Abc_Lib==1.2"), (True, ""), (False, "ERROR: No matching distribution found for torch==9.9")])
    monkeypatch.setattr(L, "_sh", lambda a, **k: next(said)); assert L.had({"abc-lib": "1.2", "xyz": "3.0", "torch": "9.9"}) == ["abc-lib", "torch"]
