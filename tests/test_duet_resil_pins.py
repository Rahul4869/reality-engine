"""JOB 19 (11, job 14 F5): torch, kokoro and transformers - the heavy packages every paid job installs fresh and no test job installs - are capped
at a version that was already out on 11 Dec 2026, so a new release is never met first by a job that has already paid for the writing. A cap is
an upper bound that names a release (`<=X` or `==X`), never a whole series (`<3`, `<1.0`, `<5` took any new release inside it)."""
import glob, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAVY = {"torch": "2.15.0", "kokoro": "0.9.4", "transformers": "4.57.6"}        # the newest release inside the old ranges on 11 Dec 2026 (PyPI)


def _specs():
    """[(where, package, spec)] of every install of a heavy package: requirements.txt and every quoted spec on a workflow's pip line."""
    out = []
    for l in open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8").read().splitlines():
        m = re.match(r"([A-Za-z0-9_.\-]+)(.*)", l.split("#", 1)[0].strip())
        if m and m.group(1).lower() in HEAVY: out.append(("requirements.txt", m.group(1).lower(), m.group(2).replace(" ", "")))
    for f in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))):
        for l in open(f, encoding="utf-8").read().splitlines():
            if "pip install" not in l: continue
            for name, spec in re.findall(r'"([A-Za-z0-9_.\-]+)([<>=!~][^"]*)?"', l.split("#", 1)[0]):
                if name.lower() in HEAVY: out.append((os.path.basename(f), name.lower(), spec))
    return out


def _cap(spec):
    """The release a spec caps at (`<=X` or `==X`), or None when its upper bound is a whole series or missing."""
    m = re.search(r"(?:<=|==)\s*([0-9][0-9A-Za-z.]*)", spec or "")
    return m.group(1) if m else None


def test_every_heavy_package_a_paid_job_installs_is_capped_at_a_release_already_out():
    specs = _specs()
    assert {p for _w, p, _s in specs} == set(HEAVY), specs                                   # all three are installed somewhere
    assert sum(1 for w, p, _s in specs if p == "torch") >= 10, specs                         # the torch line of every production workflow is read
    loose = [f"{w}: {p}{s}" for w, p, s in specs if _cap(s) != HEAVY[p]]
    assert not loose, f"installed with no cap at the release of 11 Dec, a new release reaches a paid job first: {loose}"


def test_the_caps_keep_the_old_lower_bounds_and_the_rule_that_every_requirement_is_bounded():
    req = {p: s for w, p, s in _specs() if w == "requirements.txt"}
    assert req == {"kokoro": ">=0.9.4,<=0.9.4", "transformers": ">=4.44,<=4.57.6"}, req
    assert {s for w, p, s in _specs() if p == "torch"} == {">=2.2,<=2.15.0"}
    for l in open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8").read().split(): assert "<" in l, l      # tests/test_v83.py's rule stands


def test_a_series_bound_is_not_a_cap():
    assert _cap(">=2.2,<3") is None and _cap(">=0.9.4,<1.0") is None and _cap(">=4.44,<5") is None and _cap("") is None
    assert _cap(">=2.2,<=2.15.0") == "2.15.0" and _cap("==0.9.4") == "0.9.4"
