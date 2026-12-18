"""M0 (NOTES/PLAN_SAMPLE_MAKER_18DEC.md S0): the special command refuses a kind it does not make, before the pause, an import or a key is read."""
import ast, glob, json, os, re, subprocess, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ------------------------------------------------------------------ S0.1 the refusal of an unknown kind
KIND_DRIVER = r'''
import atexit, json, os, runpy, sys
sys.path.insert(0, os.getcwd())
atexit.register(lambda: print("MODULES " + json.dumps([m for m in ("whatifs.specials", "whatifs.org.runner") if m in sys.modules]), flush=True))
sys.argv = ["whatifs.cli"] + json.loads(sys.argv[1])
runpy.run_module("whatifs.cli", run_name="__main__")
'''


def _seed_sheet(work, paused):
    """A fake store file with every tab and the one cell PAUSED, as the job would find it."""
    from whatifs import core
    os.makedirs(work, exist_ok=True); path = os.path.join(work, "local_sheet.json")
    st = core.LocalStore(path); st.ensure_tabs(); st.append("Settings", [{"key": "PAUSED", "value": paused, "note": ""}])
    return path


@pytest.mark.parametrize("args, paused", [(["special", "--kind", "sample"], "FALSE"), (["special", "--kind", "SHORT"], "FALSE"),
                                          (["special", "--kind"], "FALSE"), (["special", "--kind", "sample"], "TRUE")],
                         ids=["sample", "SHORT", "kind_last", "sample_paused"])
def test_an_unknown_special_kind_is_refused_before_any_import(tmp_path, args, paused):
    work = str(tmp_path / "work"); sheet = _seed_sheet(work, paused); before = open(sheet, "rb").read()
    env = {k: v for k, v in os.environ.items() if k not in ("SHEET_ID", "G_REFRESH", "ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "WI_CRASH_FILE", "GITHUB_OUTPUT")}
    env.update(WI_FAKE="1", WI_SMALL="1", WI_WORK=work, PYTHONUTF8="1")
    p = subprocess.run([sys.executable, "-c", KIND_DRIVER, json.dumps(args)], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=300)
    tail = (p.stdout + p.stderr)[-1500:]
    assert p.returncode == 2, f"exit {p.returncode}: {tail}"
    assert "refused: unknown kind" in p.stdout, tail
    mods = [json.loads(l.split(" ", 1)[1]) for l in p.stdout.splitlines() if l.startswith("MODULES ")]
    assert mods == [[]], f"imported before the refusal: {mods}"
    assert open(sheet, "rb").read() == before, "the store file was written"


def test_every_kind_the_code_dispatches_is_known():
    """Every kind a caller hands special.yml, a workflow line names, or the Remake button (specials._await_review) can carry is one cli makes."""
    from whatifs import cli
    assert cli.SPECIAL_KINDS == ("cast_intro", "special", "casefiles", "compilation", "short")
    assert cli._special_kind(["whatifs.cli", "special"]) == "special" and cli._special_kind(["whatifs.cli", "special", "--kind"]) == ""
    assert cli._special_kind(["whatifs.cli", "special", "--kind", "short", "--force"]) == "short"
    code = {os.path.relpath(f, ROOT).replace(os.sep, "/"): open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True)}
    sent = [(rel, k) for rel, src in code.items() for line in src.splitlines() if "dispatch(" in line and '"special.yml"' in line
            for k in re.findall(r'"kind": "(\w+)"', line)]
    assert {rel for rel, _ in sent} >= {"whatifs/manage.py", "whatifs/owner_brief.py"}, sent          # the callers manage.py:523, 532, 538, owner_brief.py:89
    named = [(os.path.basename(f), k) for f in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))
             for k in re.findall(r'--kind "?(\w+)', open(f, encoding="utf-8").read())]          # "$SPECIAL_KIND" is not a word: it is skipped
    assert ("special.yml", "special") in named and ("special.yml", "short") in named, named
    remake = []
    for rel, src in code.items():
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == "_await_review":
                assert len(n.args) > 2 and isinstance(n.args[2], ast.Constant), f"{rel}:{n.lineno} hands the Remake button a kind the test cannot read"
                remake.append((rel, n.args[2].value))
    assert remake, "no caller of specials._await_review found"
    assert '("Remake", f"SPECIAL REMAKE {kind}")' in code["whatifs/specials.py"] and 'BL.dispatch("special.yml", {"kind": p[2]})' in code["whatifs/specials.py"]
    unknown = [x for x in sent + named + remake if x[1] not in cli.SPECIAL_KINDS]
    assert not unknown, unknown


# ------------------------------------------------------------------ S0.3 the workflow sample.yml (read as text; never started)
SAMPLE_YML = os.path.join(ROOT, ".github", "workflows", "sample.yml")
GATE_KEYS = {"SHEET_ID", "G_CLIENT_ID", "G_CLIENT_KEY", "G_REFRESH"}
MAKE_KEYS = {"FAL_KEY", "GEMINI_KEY"}
SEND_KEYS = {"G_CLIENT_ID", "G_CLIENT_KEY", "G_REFRESH_DRIVE"}
PIP = 'pip install -q "requests>=2.31,<3" "numpy>=1.26,<2.1" "pillow>=10,<13"'


def _sample():
    import yaml
    return yaml.safe_load(open(SAMPLE_YML, encoding="utf-8"))


def _keys(env):
    """The secret names an env block holds."""
    return {k for k, v in (env or {}).items() if str(v).startswith("${{ secrets.")}


def _uses(job, action):
    return [s for s in job["steps"] if str(s.get("uses", "")).startswith(action)]


def test_the_sample_workflow_has_no_inputs_and_four_jobs():
    from whatifs import machine_time as MT
    y = _sample(); on = y.get("on", y.get(True)); j = y["jobs"]
    assert y["name"] == "Sample" and on == {"workflow_dispatch": None}, on                     # started by hand only; the card names the step
    assert y["permissions"] == {} and y["concurrency"] == {"group": "sample", "cancel-in-progress": False}
    assert list(j) == ["gate", "make", "send", "book"] and "needs" not in j["gate"] and "if" not in j["gate"]
    assert j["make"]["needs"] == "gate" and j["make"]["if"] == "needs.gate.outputs.ok == 'true'"
    for n in ("send", "book"): assert j[n]["needs"] == ["gate", "make"] and j[n]["if"] == "always() && needs.gate.outputs.ok == 'true'", n
    assert {n: (j[n]["runs-on"], j[n]["timeout-minutes"]) for n in j} == {"gate": ("ubuntu-slim", 10), "make": ("ubuntu-latest", 60),
                                                                         "send": ("ubuntu-slim", 10), "book": ("ubuntu-slim", 10)}
    assert {MT.klass("Sample", n) for n in j} == {"base"}                                      # machine_time.py:47-51: base time, never a video's
    assert j["gate"]["outputs"] == {"ok": "${{ steps.ok.outputs.ok }}", "step": "${{ steps.gate.outputs.step }}", "prev": "${{ steps.gate.outputs.prev }}"}
    runs = {n: " ".join(str(s.get("run", "")) for s in j[n]["steps"]) for n in j}
    assert "python -m whatifs.samples gate branch" in runs["gate"] and "python -m whatifs.samples send full" in runs["send"]
    assert "python -m whatifs.samples book ledger/ledger.json" in runs["book"] and "whatifs.samples" not in runs["make"]


def test_each_job_names_only_its_keys():
    j = _sample()["jobs"]; txt = open(SAMPLE_YML, encoding="utf-8").read()
    for n, want in (("gate", GATE_KEYS), ("book", GATE_KEYS), ("send", SEND_KEYS)):
        assert _keys(j[n]["env"]) == want, n
        assert not [s for s in j[n]["steps"] if _keys(s.get("env"))], n                          # no step adds a key of its own
    assert j["gate"]["env"]["GH_TOKEN"] == j["book"]["env"]["GH_TOKEN"] == "${{ github.token }}" and "GH_TOKEN" not in j["send"]["env"]
    assert "env" not in j["make"]
    paid = [s for s in j["make"]["steps"] if s.get("id") == "paid"]; assert len(paid) == 1
    assert paid[0]["env"] == {k: "${{ secrets.%s }}" % k for k in MAKE_KEYS}
    assert not [s for s in j["make"]["steps"] if s.get("id") != "paid" and s.get("env")], "a make step other than the paid one holds an env"
    assert set(re.findall(r"secrets\.([A-Z_]+)", txt)) == GATE_KEYS | MAKE_KEYS | SEND_KEYS and txt.count("github.token") == 2
    for bad in ("WA_", "META_", "CF_", "OWNER_", "GH_MERGE_TOKEN", "ANTHROPIC_KEY", "AA_API_KEY", "GH_ACTIONS_TOKEN", "github.repository"):
        assert bad not in txt, bad                                                                # tests/test_v11_audit.py:12-21 keys off GH_REPO


def test_every_job_token_is_cut():
    j = _sample()["jobs"]
    assert j["gate"]["permissions"] == j["book"]["permissions"] == {"contents": "read", "actions": "read"}
    assert j["make"]["permissions"] == j["send"]["permissions"] == {"contents": "read"}
    co = [(n, s) for n in j for s in _uses(j[n], "actions/checkout")]
    assert len(co) == 5 and all((s.get("with") or {}).get("persist-credentials") is False for _n, s in co), co
    assert [(s.get("with") or {}).get("ref") for n, s in co] == ["main", "${{ github.sha }}", "${{ github.sha }}", "main", "main"]
    br = _uses(j["gate"], "actions/checkout")[1]["with"]
    assert br["path"] == "branch" and br["sparse-checkout"].split() == ["samples/card.json", ".github/workflows/sample.yml"] and br["sparse-checkout-cone-mode"] is False


def test_make_buys_only_after_a_whole_dry_pass_on_attempt_1():
    st = _sample()["jobs"]["make"]["steps"]; ids = [s.get("id") for s in st]
    assert st[0]["run"] == 'echo "SAMPLE_T0=$(date +%s)" >> "$GITHUB_ENV"'
    dry, paid = st[ids.index("dry")], st[ids.index("paid")]
    assert ids.index("dry") < ids.index("paid") and "continue-on-error" not in dry and "if" not in dry and "env" not in dry
    assert dry["run"].startswith("python tools/sample_maker.py --dry ") and "--out dry" in dry["run"]
    assert paid["if"] == "steps.dry.outcome == 'success' && github.run_attempt == '1'"
    assert paid["run"].startswith("python tools/sample_maker.py ") and "--dry" not in paid["run"] and "--out out" in paid["run"]
    assert [s["run"] for s in st if "pip install" in str(s.get("run", ""))] == [PIP]               # tests/test_v12_b0b.py:193-215
    heavy = [s for s in st if s.get("uses") == "./.github/actions/ffmpeg" or str(s.get("uses", "")).startswith("actions/cache") or "fonts" in str(s.get("run", ""))]
    assert len(heavy) == 3 and all(s["if"] == "needs.gate.outputs.step != 'r1s1'" for s in heavy), heavy
    assert all(PIP in str(s.get("run", "")) for n in ("gate", "send", "book") for s in _sample()["jobs"][n]["steps"] if "pip install" in str(s.get("run", "")))


def test_artifacts_and_retention():
    j = _sample()["jobs"]
    ups = {(n, s["with"]["name"]): s for n in j for s in _uses(j[n], "actions/upload-artifact")}
    assert {k: v["with"]["retention-days"] for k, v in ups.items()} == {("gate", "sample-prev"): 1, ("gate", "sample-gate-${{ github.run_attempt }}"): 90,
                                                                       ("make", "sample-ledger-${{ github.run_attempt }}"): 90, ("make", "sample-small"): 3, ("make", "sample-full"): 3}
    assert all(s["uses"] == "actions/upload-artifact@v6" for s in ups.values())
    assert {k: v["with"]["path"] for k, v in ups.items() if k[0] == "make"} == {("make", "sample-ledger-${{ github.run_attempt }}"): "out/ledger/",
                                                                               ("make", "sample-small"): "out/small/", ("make", "sample-full"): "out/full/"}
    assert ups[("make", "sample-ledger-${{ github.run_attempt }}")]["if"] == "always()"
    g = j["gate"]["steps"]; gate_up = g.index(ups[("gate", "sample-gate-${{ github.run_attempt }}")])
    assert ups[("gate", "sample-gate-${{ github.run_attempt }}")]["if"] == "steps.gate.outputs.go == 'true'"          # a go=false run keeps no gate figure (R4)
    assert g[-1]["id"] == "ok" and g[-1]["if"] == "steps.gate.outputs.go == 'true'" and gate_up == len(g) - 2 and g[-1]["run"] == 'echo "ok=true" >> "$GITHUB_OUTPUT"'
    downs = {(n, s["with"]["name"]): s for n in j for s in _uses(j[n], "actions/download-artifact")}
    assert set(downs) == {("make", "sample-gate-${{ github.run_attempt }}"), ("make", "sample-prev"), ("send", "sample-full"), ("book", "sample-ledger-${{ github.run_attempt }}")}
    assert all(s["uses"] == "actions/download-artifact@v7" for s in downs.values()) and downs[("make", "sample-prev")]["if"] == "needs.gate.outputs.prev == 'true'"
