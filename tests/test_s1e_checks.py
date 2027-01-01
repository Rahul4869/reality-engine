"""JOB 30 E1: GitHub's Checks install what the tests import.
18 Dec: a test file of the mends imports time_machine and no line of any workflow installed it, so on GitHub that file could only fail at
collection (ModuleNotFoundError) - and with it the package's own stand-alone test, which collects every file. Here: every third-party module a
file under tests/ imports is brought by a package on the pip line(s) of the job of checks.yml that runs the unit tests - the lines that must
succeed there, not the measurement step that may fail. The import names of a package are read from the one table tests/test_job_imports.py keeps."""
import ast, glob, os, re, shlex, sys
import yaml
from tests.test_job_imports import PIP_IMPORTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ours(name):
    """A module of this repository: a folder or a file at its top, or a helper file beside the tests."""
    return any(os.path.exists(os.path.join(ROOT, *p)) for p in ((name,), (name + ".py",), ("tests", name + ".py")))


def _third_party(sources):
    """{module: [file:line, ...]} of every import statement in the given {file: text} that is neither the standard library's nor ours."""
    seen = {}
    for f, text in sorted(sources.items()):
        for n in ast.walk(ast.parse(text)):
            names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.level == 0 and n.module else []
            for m in {x.split(".")[0] for x in names}:
                if m not in sys.stdlib_module_names and not _ours(m): seen.setdefault(m, []).append(f"{f}:{n.lineno}")
    return seen


def _tests():
    return {os.path.relpath(f, ROOT).replace(os.sep, "/"): open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(ROOT, "tests", "**", "*.py"), recursive=True)}


def _unit_job(text):
    jobs = [j for j in (yaml.safe_load(text).get("jobs") or {}).values() if any("python -m pytest tests" in str(s.get("run", "")) for s in j.get("steps", []))]
    assert len(jobs) == 1, "one job of checks.yml runs the unit tests"
    return jobs[0]


def _installed(text):
    """The packages of every pip line the unit-test job must get through (a step that may fail - continue-on-error - promises nothing)."""
    packs = []
    for s in _unit_job(text).get("steps", []):
        if s.get("continue-on-error"): continue
        for seg in re.findall(r"pip install([^&;|\n#]*)", str(s.get("run", ""))):
            packs += [re.match(r"[A-Za-z0-9_.\-]+", t).group(0).lower() for t in shlex.split(seg) if not t.startswith("-") and t != ":all:"]
    return packs


def _missing(imports, packages):
    unnamed = [p for p in packages if p not in PIP_IMPORTS]
    assert not unnamed, f"name the import names of {unnamed} in tests/test_job_imports.py's PIP_IMPORTS"
    brought = {m for p in packages for m in PIP_IMPORTS[p]}
    return {m: where[:3] for m, where in imports.items() if m not in brought}


def _checks():
    return open(os.path.join(ROOT, ".github", "workflows", "checks.yml"), encoding="utf-8").read()


def test_every_third_party_module_the_tests_import_is_installed_by_the_checks():
    imports = _third_party(_tests())
    assert {"pytest", "numpy", "yaml"} <= set(imports), "the reader found the imports everyone knows"          # an empty reading proves nothing
    gone = _missing(imports, _installed(_checks())); heard = gone.pop("faster_whisper", [])
    assert gone == {}
    assert all(x.startswith("tests/test_lock_1jan.py:") for x in heard) and "faster-whisper" in str(yaml.safe_load(_checks())["jobs"]["reader"]["steps"])      # 1 Jan 2027: the speech reader is listened to in a job of its own, which installs it


def test_a_module_no_line_installs_is_named_with_the_file_that_asks():
    """The guard's own broken forms: a test importing something no line brings, and the line without a package a test needs."""
    extra = {k: v for k, v in _tests().items() if k != "tests/test_lock_1jan.py"}; extra["tests/test_made_up.py"] = "def test_x():\n    import freezegun.api\n    from hypothesis import given\n"
    bad = _missing(_third_party(extra), _installed(_checks()))
    assert set(bad) == {"freezegun", "hypothesis"} and bad["freezegun"] == ["tests/test_made_up.py:2"], bad
    run = next(str(s["run"]) for s in _unit_job(_checks())["steps"] if "python-docx" in str(s.get("run", "")))
    line = next(l for l in _checks().splitlines() if run.split("\n")[0].split("#")[0].strip() in l)      # RULES 21 (M11): the job of the walks installs first; the line meant is the unit tests' own
    assert " pyyaml " in line
    assert "yaml" in _missing(_third_party(_tests()), _installed(_checks().replace(line, line.replace(" pyyaml ", " "))))
    # the step that may fail does not count: a module only it brings is still missing
    only_trial = "import skia\n"
    assert _missing(_third_party({"tests/test_made_up.py": only_trial}), _installed(_checks())) == {"skia": ["tests/test_made_up.py:1"]}


def test_ours_and_the_standard_library_are_not_asked_of_pip():
    src = {"tests/test_made_up.py": "import os, json\nfrom whatifs import core\nimport tools.gen_docs\nfrom tests import conftest\nimport golden_frames\nfrom . import x\n"}
    assert _third_party(src) == {}
