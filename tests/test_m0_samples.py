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
