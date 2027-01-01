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
    try: import faster_whisper      # noqa: F401
    except ModuleNotFoundError:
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


def test_every_install_asks_the_cell_first():
    """The step that reads LOCK_ON stands after the checkout and before the first install of the list, in every job that installs it."""
    bad = []
    for wf, name, job in L.jobs():
        steps = job.get("steps") or []; first = next((k for k, s in enumerate(steps) if FLAG in str(s.get("run"))), None)
        if first is None: continue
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
