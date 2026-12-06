"""The jobs on GitHub's 1-core machine (ubuntu-slim) install only their own pip line, never requirements.txt, so each must import nothing outside
it. For every such job of .github/workflows/pipeline.yml the test reads the job's pip line from the workflow file, blocks every other third-party
import in ONE sub-process a job (the attempt raises ModuleNotFoundError there, as it does on GitHub, and is recorded with the line that asked), and
runs the job's own command in fake mode: the tick paused, un-paused with nothing to start, un-paused with a long video that may start, and with a
Short due; the inbox drain with each kind of input he gives (Resume, Pause, an Approve tap, a Hold tap, a Fix tap, typed words, a WhatsApp word);
and the dashboard snapshot each job publishes. Any blocked import - raised, or caught and only logged - is red.
6 Dec: the first un-paused tick on GitHub crashed on "No module named 'cv2'" (manage._produce_slot -> governor -> costguard.lines -> scenes ->
drawn), a path the paused tick never reached."""
import json, os, re, shlex, subprocess, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# the names a pip package is imported by (its own and those of the packages it brings); a package missing here makes the test red, never silent
PIP_IMPORTS = {"requests": ["requests", "urllib3", "certifi", "charset_normalizer", "idna"], "numpy": ["numpy"], "pillow": ["PIL"],
               "cryptography": ["cryptography", "cffi", "pycparser"], "opencv-python-headless": ["cv2"]}
SYSTEM = ["tzdata"]          # the system's time zones: Ubuntu has them; on Windows the tzdata package stands in for them
SCENARIOS = {"tick": ["paused", "nothing_to_start", "video_may_start", "short_due", "snapshot"],
             "owner_inbox": ["resume", "pause", "approve", "hold", "fix", "typed", "whatsapp", "snapshot"]}

DRIVER = r'''
import base64, importlib.abc, json, os, runpy, sys, traceback
ALLOWED, JOB, OUT = set(json.loads(sys.argv[1])), sys.argv[2], sys.argv[3]
BLOCKED = []
class _Block(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        top = name.split(".")[0]
        if top in sys.stdlib_module_names or top in ALLOWED or top in ("whatifs", "tools") or top.startswith("_"): return None
        asker = [f for f in traceback.extract_stack()[:-1] if not f.filename.startswith("<frozen")][-1]      # the line whose import statement asked
        where = asker.filename.replace(os.sep, "/")
        if "/whatifs/" in where:                         # our code asked; a library's own optional import (PIL asks for defusedxml) is its business
            BLOCKED.append(f"{name} (whatifs/{where.split('/whatifs/')[-1]}:{asker.lineno})")
        raise ModuleNotFoundError(f"No module named '{name}'", name=name)
sys.meta_path.insert(0, _Block())
sys.path.insert(0, os.getcwd())
from whatifs import core
GH = OUT + ".gh"; os.environ["GITHUB_OUTPUT"] = GH
results = []

def run(scenario, *args):
    open(GH, "w").close(); n = len(BLOCKED); sys.argv = ["whatifs.cli", *args]; err = ""
    try: runpy.run_module("whatifs.cli", run_name="__main__")
    except BaseException as e: err = f"{type(e).__name__}: {e}"
    out = dict(l.split("=", 1) for l in open(GH).read().splitlines() if "=" in l)
    results.append({"scenario": scenario, "error": err, "blocked": BLOCKED[n:], "action": out.get("action", "")})

def snapshot():
    n = len(BLOCKED); err = ""
    try:
        from whatifs import dash as DS; DS.build_snapshot()
    except BaseException as e: err = f"{type(e).__name__}: {e}"
    results.append({"scenario": "snapshot", "error": err, "blocked": BLOCKED[n:], "action": ""})

st = core.store(); now = core.now_utc()
core.set_setting("VOICE", "A")
if JOB == "tick":
    core.set_setting("PAUSED", "TRUE"); run("paused", "tick")
    core.set_setting("PAUSED", "FALSE")
    st.append("Episodes", [{"episode_id": "EPBUSY", "status": "VISUALS", "updated": core.iso(now), "slot_et": core.iso(now)}])
    run("nothing_to_start", "tick")
    st.update("Episodes", "episode_id", "EPBUSY", {"status": "FAILED"})
    core.set_setting("PRODUCE_AHEAD_HOURS", "10000"); core.set_setting("OWNER_NEXT_PREMISE", "What if the Moon were twice as close?")      # the next slot is in reach; his own topic passes the ladder
    run("video_may_start", "tick")
    for k, v in (("SHORTS_TRACK_ON", "TRUE"), ("SHORTS_NEED_MASTERS", "FALSE"), ("SHORTS_START_HOUR_IST", "0"), ("SHORTS_LAST_DISPATCH", "")): core.set_setting(k, v)
    from whatifs import shorts2 as SH2
    SH2.due = lambda now=None: True                     # a Short is due (its own rules have their tests); the tick starts it
    run("short_due", "tick"); results[-1]["action"] = "short started" if core.S("SHORTS_LAST_DISPATCH") else "no Short started"
    snapshot()
else:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = os.urandom(32); os.environ["WA_RELAY_KEY"] = base64.b64encode(key).decode()      # a key made for this run only
    def sealed(item):
        nonce = os.urandom(12)
        return json.dumps({"n": base64.b64encode(nonce).decode(), "c": base64.b64encode(AESGCM(key).encrypt(nonce, json.dumps(item).encode(), None)).decode()})
    class KV:
        def __init__(s, items): s.d = dict(items)
        def keys(s, prefix): return [k for k in s.d if k.startswith(prefix)]
        def get(s, k): return s.d.get(k)
        def delete(s, k): s.d.pop(k, None)
    from whatifs import dash as DS, notify as NT
    st.append("Episodes", [{"episode_id": "EP1", "status": "AWAITING_APPROVAL", "yt_id": "FAKE_EP1", "title": "A test film", "slot_et": core.iso(now)}])
    review = NT.send("creative_review", "A test film is ready for your review.", [("Approve", "APPROVE EP1"), ("Hold", "HOLDREVIEW EP1")], tier="now")
    hold = NT.send("contract_hold", "A test film is held by its checks.", [("Fix", "CONTRACT FIX EP1")], tier="now")
    ms = now.timestamp() * 1000
    for i, (scenario, verb) in enumerate((("resume", "RESUME"), ("pause", "PAUSE"), ("approve", f"ACT|{review}|0"), ("hold", f"ACT|{review}|1"), ("fix", f"ACT|{hold}|0"))):
        DS._kv = lambda v=verb, i=i: KV({f"inbox:t{i}": sealed({"id": f"t{i}", "verb": v, "ts": ms})}); run(scenario, "dash_drain")
    DS._kv = lambda: KV({"inbox:t9": sealed({"id": "t9", "verb": "INPUT", "text": "More wonder in the first minute, please.", "ts": ms})}); run("typed", "dash_drain")
    DS._kv = lambda: KV({"inbox:wa:w1": sealed({"messages": [{"id": "wamid.w1", "text": "resume", "ts": int(now.timestamp())}]})}); run("whatsapp", "dash_drain")
    snapshot()
json.dump(results, open(OUT, "w"))
'''


def _slim_jobs():
    jobs = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "pipeline.yml"), encoding="utf-8"))["jobs"]
    return {n: j for n, j in jobs.items() if j.get("runs-on") == "ubuntu-slim"}


def _pip_line(job):
    lines = [s["run"] for s in job["steps"] if str(s.get("run", "")).startswith("pip install")]
    assert len(lines) == 1, lines
    return [re.match(r"[A-Za-z0-9_.\-]+", t).group(0).lower() for t in shlex.split(lines[0].split("#")[0])[2:] if not t.startswith("-")]


def _allowed(packages):
    missing = [p for p in packages if p not in PIP_IMPORTS]
    assert not missing, f"name the import names of {missing} in PIP_IMPORTS"
    return sorted({m for p in packages for m in PIP_IMPORTS[p]} | set(SYSTEM))


def _run(job, packages, tmp_path):
    env = {k: v for k, v in os.environ.items() if k not in ("SHEET_ID", "G_REFRESH", "ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "WI_CRASH_FILE", "GITHUB_OUTPUT")}
    env.update(WI_FAKE="1", WI_SMALL="1", WI_WORK=str(tmp_path / "work"), PYTHONUTF8="1")
    out = tmp_path / "out.json"
    p = subprocess.run([sys.executable, "-c", DRIVER, json.dumps(_allowed(packages)), job, str(out)], cwd=ROOT, env=env, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=600)
    assert out.exists(), p.stdout[-3000:] + p.stderr[-3000:]
    return json.loads(out.read_text(encoding="utf-8")), p.stdout + p.stderr


def _red(results, log):
    bad = [f"{r['scenario']}: {r['blocked'] or r['error']}" for r in results if r["blocked"] or "No module named" in r["error"]]
    bad += [line.strip()[:200] for line in log.splitlines() if "No module named" in line]
    return bad


def test_every_job_on_the_one_core_machine_imports_only_its_own_pip_line(tmp_path):
    jobs = _slim_jobs()
    assert set(jobs) == set(SCENARIOS), f"a job on ubuntu-slim needs its scenarios here: {sorted(set(jobs) ^ set(SCENARIOS))}"
    for name, job in sorted(jobs.items()):
        results, log = _run(name, _pip_line(job), tmp_path / name)
        assert [r["scenario"] for r in results] == SCENARIOS[name], results
        assert not _red(results, log), (name, _red(results, log))
        assert not [r for r in results if r["error"]], (name, [r for r in results if r["error"]])
        if name == "tick":
            acts = {r["scenario"]: r["action"] for r in results}
            assert acts["paused"] == "paused" and acts["nothing_to_start"] == "busy" and acts["video_may_start"] == "produce", acts      # each path was really run
            assert acts["short_due"] == "short started", acts


def test_a_package_taken_out_of_the_tick_line_is_caught(tmp_path):
    """The guard's own broken form: the tick's line without the package its un-paused path needs is red, naming the module and the line."""
    line = [p for p in _pip_line(_slim_jobs()["tick"]) if p != "opencv-python-headless"]
    results, log = _run("tick", line, tmp_path)
    bad = _red(results, log)
    assert bad and any("cv2" in b for b in bad), bad
