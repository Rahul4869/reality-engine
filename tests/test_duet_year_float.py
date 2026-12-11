"""JOB 14 (c), A YEAR IN PRACTICE - WHAT FLOATS. The versions nothing holds still: the packages every production job installs fresh from a range,
the runner images, the actions' moving tags, ffmpeg and fonts from apt, the models fetched by name. What a year of new releases can change, and
whether a test meets the change before a paid run. The record of a green run's exact versions is DUET/year_constraints.txt (applied nowhere).
The test that FAILS names a product fault (file:line in DUET/REPORT_JOB_14.md)."""
import glob, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PINS = os.path.join(ROOT, "DUET", "year_constraints.txt")
SPEC = re.compile(r'"([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?([<>=!~][^"]*)?"|(?<![\w\-"])(pytest|pyyaml|python-docx)(?![\w\-"])')


def _read(p): return open(p, encoding="utf-8").read()


def _norm(n): return n.lower().replace("_", "-")


def _workflows(): return sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")) + glob.glob(os.path.join(ROOT, ".github", "actions", "*", "action.yml")))


def _installs(text):
    """{package: spec} of every `pip install` line of a workflow text (quoted specs and the bare names the test job uses); `-r requirements.txt` expands."""
    out = {}
    for line in text.splitlines():
        if "pip install" not in line: continue
        cmd = line.split("pip install", 1)[1].split("#", 1)[0]
        for m in SPEC.finditer(cmd):
            name = m.group(1) or m.group(3)
            if name: out[_norm(name)] = (m.group(2) or "")
        if "-r requirements.txt" in cmd: out.update(_requirements())
    return out


def _requirements():
    out = {}
    for l in _read(os.path.join(ROOT, "requirements.txt")).splitlines():
        l = l.split("#", 1)[0].strip()
        if l: n = re.match(r"[A-Za-z0-9_.\-]+", l).group(0); out[_norm(n)] = l[len(n):]
    return out


def _test_job():
    """The packages the Checks workflow's `guard_and_rehearsal` job installs (the job that runs pytest on every pull request)."""
    text = _read(os.path.join(ROOT, ".github", "workflows", "checks.yml"))
    start = text.index("\n  guard_and_rehearsal:")
    nxt = re.search(r"\n  [a-z_\-]+:\n", text[start + 8:]); body = text[start: start + 8 + nxt.start()] if nxt else text[start:]
    return _installs(body)


def _production():
    """The packages a job that spends money installs: every workflow except the Checks workflow itself."""
    out = {}
    for p in _workflows():
        if p.endswith("checks.yml"): continue
        out.update(_installs(_read(p)))
    return out


def test_the_record_of_exact_versions_is_kept_and_is_applied_nowhere():
    """DUET/year_constraints.txt: one exact `name==version` a line for every package the Checks test job installs, plain ASCII, LF - and no
    workflow, action or requirements file reads it (a record for the desk, never a change to what the pipeline installs)."""
    raw = open(PINS, "rb").read()
    assert raw.isascii() and b"\r" not in raw
    pins = {}
    for l in raw.decode().splitlines():
        if not l.strip() or l.startswith("#"): continue
        assert re.fullmatch(r"[A-Za-z0-9_.\-]+==[0-9][0-9A-Za-z.]*", l), l
        n, v = l.split("=="); pins[_norm(n)] = v
    missing = sorted(set(_test_job()) - set(pins))
    assert not missing, f"the test job installs {missing} - not in the record"
    readers = [p for p in _workflows() + [os.path.join(ROOT, "requirements.txt")] if "year_constraints" in _read(p) or re.search(r"(^|\s)(-c|--constraint)\s", _read(p))]
    assert not readers, f"the record is applied in {readers}"


def test_every_range_a_paid_job_installs_has_an_upper_bound():
    """A year of releases: a range without an upper bound takes the next major the day it is out. Every package a production job installs
    has one; the bounds already keep out majors released by Dec 2026 (opencv 5, pillow 13, soundfile 0.14, cryptography 51, transformers 5)."""
    open_ended = {n: s for n, s in _production().items() if "<" not in s and "==" not in s and n not in ("pytest", "pyyaml", "python-docx")}
    assert not open_ended, f"paid jobs install these with no upper bound: {open_ended}"


def test_the_tests_install_what_the_paid_jobs_run():
    """Every package a paid job installs is installed by the Checks test job too, so a new release inside its range meets a test before it
    meets a paid run. The test job (checks.yml:62) installs numpy, opencv, pillow, soundfile, requests, cryptography - never torch, kokoro or
    transformers, which every production job installs fresh (requirements.txt:1,7; the torch line of pipeline.yml:167 and ten more workflows).
    The voice (Kokoro on torch) and the depth and speech models (transformers) are met first by a job that has already paid for the writing.
    And the Checks workflow runs only on a pull request or by hand: a release between two pull requests is met by nothing at all."""
    missing = sorted(set(_production()) - set(_test_job()))
    assert not missing, f"paid jobs install {missing}; the Checks test job (checks.yml:62) installs none of them"


def test_what_else_floats_is_named():
    """The record of the other moving parts (no fault by itself - each is a desk call): the runner images by label, the actions by major tag,
    Python by minor, node by major, ffmpeg and the fallback fonts from the image's apt, the house fonts from google/fonts main, the three
    Hugging Face models at their main revision."""
    text = "\n".join(_read(p) for p in _workflows())
    images = set(re.findall(r"runs-on:\s*([\w.\-]+)", text))
    assert images <= {"ubuntu-latest", "ubuntu-slim"}, images            # labels that move with GitHub's images
    tags = set(re.findall(r"uses:\s*([\w\-]+/[\w\-]+)@(\S+)", text))
    assert tags and all(not re.fullmatch(r"[0-9a-f]{40}", t) for _, t in tags), tags      # no action is pinned to a commit
    assert re.findall(r'python-version:\s*"3\.11"', text)                 # a minor, never a patch
    assert "apt-get" in _read(os.path.join(ROOT, ".github", "actions", "ffmpeg", "action.yml"))
    hf = _read(os.path.join(ROOT, ".github", "hf-models.txt"))
    assert "Kokoro-82M" in hf and "@" not in hf                           # no revision is named: main is fetched
    print("\nimages", sorted(images)); print("actions", sorted(tags))
