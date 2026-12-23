"""The flat probe (LONG_RULING 1.1, 1.2): can GitHub's machine draw the long video's flat 2D look in time. A measurement on a pull request of its own:
no key, no model call, nothing of whatifs runs. The bar is typed here before any number was read."""
import importlib.util, os, re
import pytest, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.join(ROOT, "tools", "flat_probe")
WF = os.path.join(ROOT, ".github", "workflows", "flat_probe.yml")


def _probe():
    spec = importlib.util.spec_from_file_location("flat_probe_probe", os.path.join(HOME, "probe.py")); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def test_the_workflow_holds_no_key_and_runs_on_its_own_paths_only():
    text = open(WF, encoding="utf-8").read(); y = yaml.safe_load(text); on = y[True]          # yaml reads the key `on` as True
    assert "secrets." not in text and "github.token" not in text and "whatifs" not in text
    assert y["permissions"] == {"contents": "read"}
    assert set(on) == {"pull_request", "workflow_dispatch"} and on["pull_request"] == {"paths": ["tools/flat_probe/**", ".github/workflows/flat_probe.yml"]}
    (job,) = y["jobs"].values(); assert job["runs-on"] == "ubuntu-latest" and job["timeout-minutes"] <= 60
    kept = [s for s in job["steps"] if "upload-artifact" in str(s.get("uses"))]
    assert len(kept) == 1 and kept[0]["with"]["retention-days"] == 3


def test_the_import_is_tried_before_anything_is_installed_for_it():
    steps = yaml.safe_load(open(WF, encoding="utf-8"))["jobs"]["probe"]["steps"]
    look = [i for i, s in enumerate(steps) if "probe.py look" in str(s.get("run"))]; libs = [i for i, s in enumerate(steps) if "libegl1" in str(s.get("with"))]
    assert len(look) == 2 and len(libs) == 1 and look[0] < libs[0] < look[1]


@pytest.mark.parametrize("all_s, two_s, word", [(80, 119, "go"), (120, 120, "go"), (121, 119, "slim"), (90, 150, "go"), (199, 200, "slim"), (201, 100, "stop"), (90, 201, "stop")])
def test_the_bar(all_s, two_s, word):
    assert _probe().verdict(all_s, two_s)[0] == word


def test_the_report_names_every_number_the_ruling_asks():
    line = _probe().report({"cores": 4, "skia": "144.1", "s_frame": 0.61, "wall_all": 97.0, "wall_two": 188.0, "mb": 41.8, "frames": 600})
    for want in ("cores 4", "skia 144.1", "0.610 s", "97.0 s", "188.0 s", "41.8 MB", "go"): assert want in line, (want, line)


def test_the_sample_draws_with_the_houses_own_fonts():
    for f in ("flatkit.py", "sun_at_noon.py"):
        t = open(os.path.join(HOME, f), encoding="utf-8").read(); assert t.isascii() and not re.search(r"[A-Za-z]:/|impact|seguibl", t), f
    assert "Anton-Regular.ttf" in open(os.path.join(HOME, "flatkit.py"), encoding="utf-8").read() and "Inter-Bold.ttf" in open(os.path.join(HOME, "flatkit.py"), encoding="utf-8").read()
