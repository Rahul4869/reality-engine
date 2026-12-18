"""M0 (NOTES/PLAN_SAMPLE_MAKER_18DEC.md S0): the special command refuses a kind it does not make, before the pause, an import or a key is read."""
import ast, glob, hashlib, json, math, os, re, subprocess, sys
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


# ------------------------------------------------------------------ S0.2 GATE, SEND, BOOK - whatifs/samples.py (in-process, fake mode, no socket)
FIX = os.path.join(ROOT, "tests", "fixtures")
CARD_RAW = open(os.path.join(FIX, "sample_card_test.json"), "rb").read()
CARD = json.loads(CARD_RAW)
LEDGER = json.load(open(os.path.join(FIX, "sample_ledger.json"), encoding="utf-8"))


def _r1s2(**kw):
    c = dict(CARD, step="r1s2", prev_runs=["101"], voice_text="TEST WORDS 10", voices={"el1": "TEST 1", "el2": "TEST 2", "google": "TEST 3"},
             clip_prompts={"V1": "TEST WORDS 11", "V2": "TEST WORDS 12"}, music="TEST WORDS 14", retry=["V1.fig1"])      # R12: V1 (all three tools), V2
    c.update(kw); return c


def _row(key, state, kind="pic_google", bound=0.1, usd=0.0, t=1):
    return {"key": key, "try": t, "kind": kind, "state": state, "bound_usd": bound, "usd": usd, "model": ""}


def _ledger(rid, card="test-card", step="r1s1", rows=(), h=None):
    return {"run_id": str(rid), "card_id": card, "step": step, "card_hash": hashlib.sha256(CARD_RAW).hexdigest() if h is None else h, "usd_inr": 99, "dry": False, "rows": list(rows)}


def _worth(inr, key="sheet_B"): return [_row(key, "paid", usd=inr / 99.0)]          # one paid row that counts `inr` rupees at Rs 99


class Hub:
    """GitHub as GATE and BOOK read it. runs: {id: {"make": conclusion or None (never ran), "arts": {name: {file: bytes}}, "expired": [names]}}."""
    def __init__(self, runs): self.r = {str(k): v for k, v in runs.items()}
    def runs(self): return [{"id": int(k)} for k in self.r]
    def jobs(self, rid):
        m = self.r[rid].get("make", "success")
        return [] if m is None else [{"name": "gate", "conclusion": "success"}, {"name": "make", "conclusion": m}]
    def artifacts(self, rid): return [{"id": f"{rid}/{n}", "name": n, "expired": n in self.r[rid].get("expired", ())} for n in self.r[rid].get("arts", {})]
    def files(self, aid): rid, n = aid.split("/", 1); return self.r[rid]["arts"][n]


def _run(ledger=None, gate_inr=None, full=False, make="success", expired=(), step="r1s1", card="test-card"):
    arts = {}
    if ledger is not None: arts["sample-ledger-1"] = {"ledger.json": json.dumps(ledger).encode()}
    if gate_inr is not None: arts["sample-gate-1"] = {"gate.json": json.dumps({"ceiling_inr": gate_inr, "step": step, "card_id": card, "card_hash": ""}).encode()}
    if full: arts["sample-full"] = {"tries.json": b"{}", "V1/V1.fig1.png": b"PNG"}
    return {"make": make, "arts": arts, "expired": list(expired)}


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A fake store with a row in every tab, no socket, a step-output file, the month's room 5000, every store write counted."""
    import socket, types
    from whatifs import core, governor
    st = core.store()
    for t, cols in core.TABS.items(): st.append(t, [{cols[0]: f"seed-{t}"}])
    def no_net(*a, **k): raise OSError("no network in this test")
    monkeypatch.setattr(socket.socket, "connect", no_net)
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "gh_out")); monkeypatch.delenv("GITHUB_RUN_ID", raising=False)
    monkeypatch.setattr(governor, "remaining_inr", lambda: 5000.0)
    writes = []; real = core.LocalStore.save
    monkeypatch.setattr(core.LocalStore, "save", lambda self: (writes.append(1), real(self))[1])
    return types.SimpleNamespace(tmp=tmp_path, writes=writes, st=st, core=core)


def _branch(w, card=CARD_RAW, yml=None):
    b = w.tmp / "branch"; (b / "samples").mkdir(parents=True, exist_ok=True); (b / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    if card is not None: (b / "samples" / "card.json").write_bytes(card if isinstance(card, bytes) else json.dumps(card, indent=1).encode())
    (b / ".github" / "workflows" / "sample.yml").write_bytes(open(SAMPLE_YML, "rb").read() if yml is None else yml)
    return str(b)


def _gate(w, hub=None, **kw):
    from whatifs import samples as SMP
    g = SMP.gate(_branch(w, **kw), str(w.tmp / "out"), api=hub or Hub({}), this_run="999")
    gh = dict(l.split("=", 1) for l in open(w.tmp / "gh_out", encoding="utf-8").read().splitlines())
    return g, gh, (w.tmp / "out" / "gate.json")


BROKEN = {"missing": ({k: v for k, v in CARD.items() if k != "sheet"}, None, "missing: sheet"), "extra": (dict(CARD, colour="TEST"), None, "not a field of r1s1: colour"),
          "too_long": (dict(CARD, figure="x" * 401), None, "figure:"), "non_ascii": (dict(CARD, sheet="TEST WORDS \u00e9"), None, "printable ASCII"),
          "link": (dict(CARD, sheet="TEST youtu.be/x"), None, "youtu.be"), "wrong_step": (dict(CARD, step="r9"), None, "is not r1s1 or r1s2"),
          "prev_runs": (dict(CARD, prev_runs=["101"]), None, "prev_runs: [] for r1s1"), "r1s2_no_prev": (_r1s2(prev_runs=[]), None, "prev_runs: 1-3"),
          "voice_text_501": (_r1s2(voice_text="x" * 501), None, "voice_text:"), "retry_unknown": (_r1s2(retry=["V9.fig1"]), None, "retry:"),
          "a_4th_try": (_r1s2(), {"V1.fig1": 3}, "past 3"), "r2_until_S8": (dict(CARD, step="r2"), None, "step r2"),
          "clip_V3": (_r1s2(clip_prompts={"V1": "TEST WORDS 11", "V2": "TEST WORDS 12", "V3": "TEST WORDS 13"}), None, "clip_prompts:"),
          "clip_no_V2": (_r1s2(clip_prompts={"V1": "TEST WORDS 11"}), None, "clip_prompts:"),
          "8001_bytes": (CARD_RAW + b" " * (8001 - len(CARD_RAW)), None, "8001 bytes")}


@pytest.mark.parametrize("case", sorted(BROKEN))
def test_check_card_refuses_each_broken_field(case):
    from whatifs import samples as SMP
    card, tries, want = BROKEN[case]
    assert SMP.check_card(CARD_RAW) == [] and SMP.check_card(_r1s2()) == [] and SMP.check_card(_r1s2(), {"V1.fig1": 2}) == []
    got = SMP.check_card(card, tries); assert any(want in p for p in got), got


def test_count_inr_counts_every_state():
    from whatifs import samples as SMP
    assert SMP.count_inr(LEDGER) == pytest.approx((0.07 + 0.1 + 0.1 + 0.12) * 99)            # paid, asked, unsettled, over; failed and refused 0
    rows = [_row("a", "clock"), _row("b", "held"), _row("c", "unsettled", bound=0.175)]
    assert SMP.count_inr(dict(LEDGER, rows=rows, usd_inr=95)) == pytest.approx(0.175 * 99) and SMP.count_inr(dict(LEDGER, rows=rows, usd_inr=101)) == pytest.approx(0.175 * 101)
    with pytest.raises(SMP.Refused): SMP.count_inr(dict(LEDGER, rows=[_row("a", "maybe")]))


def test_gate_hands_one_ceiling_by_step(world):
    from whatifs import samples as SMP, governor
    c = SMP.ceiling; r1 = lambda inr, s="r1s1": {"inr": inr, "step": s}
    assert c("r1s1", {}, 5000) == 300 and c("r1s2", {"a": r1(120)}, 5000) == 180 and c("r1s1", {"a": r1(200), "b": r1(280, "r2")}, 5000) == 20
    assert c("r1s1", {}, 50) == 50 and c("r2", {"a": r1(300), "b": r1(0, "r1s2")}, 5000) == 200 and c("r1s1", {"a": r1(400)}, 5000) == 0
    for cell, want in (("95", 99), ("101", 101)):
        world.core.set_setting("USD_INR", cell); world.core._settings_cache = None
        g, gh, _ = _gate(world); assert g["go"] and g["usd_inr"] == want and g["ceiling_inr"] == 300, g
    world.core.set_setting("USD_INR", "99"); world.core._settings_cache = None
    governor.remaining_inr = lambda: 0.0
    g, gh, p = _gate(world); assert not g["go"] and "no money" in g["why"] and gh["go"] == "false"


def test_gate_counts_past_runs_rows_then_ledger_then_gate_ceiling(world):
    from whatifs import samples as SMP
    rows = [{"episode_id": "SMP101", "inr": 40, "role": "sample:test-card:r1s1:sheet_B#1"}]
    hub = Hub({101: _run(), 102: _run(ledger=_ledger(102, rows=_worth(30))), 103: _run(gate_inr=300), 104: _run(make="skipped")})
    past = SMP.past_spend(hub, rows, "999")
    assert {k: round(v["inr"], 2) for k, v in past.items()} == {"101": 40, "102": 30, "103": 300, "104": 0} and sum(v["inr"] for v in past.values()) == pytest.approx(370)
    assert past["101"]["step"] == "r1s1" and past["101"]["card_id"] == "test-card"


def test_gate_refuses_a_run_it_cannot_count(world):
    g, gh, p = _gate(world, Hub({101: _run()}))
    assert not g["go"] and "run 101 cannot be counted" in g["why"] and gh["go"] == "false" and not p.exists()


def test_a_tap_on_main_makes_nothing(world):
    g, gh, p = _gate(world, card=None)
    assert g == {"go": False, "why": "No card on this branch"} and gh == {"go": "false", "step": "", "prev": "false"} and not p.exists() and world.writes == []


def test_gate_refuses_a_branch_whose_sample_yml_differs(world):
    g, gh, p = _gate(world, yml=open(SAMPLE_YML, "rb").read() + b"# changed\n")
    assert not g["go"] and "sample.yml is not main's" in g["why"] and not p.exists()


def test_gate_hands_held_keys_for_the_same_card_and_step(world):
    mine = _ledger(101, rows=[_row("sheet_B", "paid", usd=0.07), _row("sheet_A", "failed"), _row("V1.fig1", "asked"), _row("V1.fig2", "refused")])
    other = _ledger(102, card="other-card", rows=[_row("V2.fig1", "paid", usd=0.07)])
    g, gh, p = _gate(world, Hub({101: _run(ledger=mine), 102: _run(ledger=other)}))
    assert g["go"] and g["held"] == ["V1.fig1#1", "sheet_B#1"] and json.load(open(p))["held"] == g["held"]
    assert g["ceiling_inr"] == pytest.approx(300 - 0.17 * 99 - 0.07 * 99, abs=0.01)


@pytest.mark.parametrize("case", ["another_card", "not_stage1", "bought_nothing", "pictures_gone", "unknown_run", "r2_card", "in_order"])
def test_gate_refuses_steps_out_of_order(world, case):
    s1 = _ledger(101, rows=_worth(20))
    runs = {"another_card": {101: _run(ledger=dict(s1, card_id="other-card"), full=True)},
            "not_stage1": {101: _run(ledger=dict(s1, step="r1s2", card_hash=""), full=True)},
            "bought_nothing": {101: _run(make="skipped", full=True)},
            "pictures_gone": {101: _run(ledger=s1, full=True, expired=["sample-full"])},
            "unknown_run": {102: _run(ledger=s1, full=True)}, "r2_card": {101: _run(ledger=s1, full=True)}, "in_order": {101: _run(ledger=s1, full=True)}}[case]
    card = dict(_r1s2(), step="r2") if case == "r2_card" else _r1s2()
    g, gh, p = _gate(world, Hub(runs), card=card)
    if case == "in_order":
        assert g["go"] and gh == {"go": "true", "step": "r1s2", "prev": "true"} and g["prev_runs"] == ["101"]
        assert (world.tmp / "out" / "prev" / "101" / "V1" / "V1.fig1.png").read_bytes() == b"PNG"
    else: assert not g["go"] and gh["go"] == "false" and not p.exists(), g


def test_gate_reads_and_writes_nothing(world):
    world.core.set_setting("PAUSED", "TRUE"); world.core._settings_cache = None; del world.writes[:]
    rows = [{"episode_id": "SMP101", "inr": 40, "role": "sample:test-card:r1s1:sheet_B#1"}]; world.st.d["Cost_Log"] += rows
    g, gh, p = _gate(world, Hub({101: _run(), 102: _run(ledger=_ledger(102, rows=_worth(30)))}))
    assert g["go"] and world.writes == [] and world.core.S("PAUSED", bool) and g["ceiling_inr"] == pytest.approx(230)


def test_book_books_each_run_once(world):
    from whatifs import samples as SMP
    assert SMP.book([LEDGER]) == 4 and SMP.book([LEDGER]) == 0
    assert len([r for r in world.st.rows("Cost_Log") if r["episode_id"] == "SMP1001"]) == 4


def test_book_books_an_earlier_unbooked_ledger_first(world, tmp_path, monkeypatch):
    from whatifs import samples as SMP
    early = _ledger(1000, rows=[_row("sheet_B", "paid", usd=0.07)]); monkeypatch.setattr(SMP, "_hub", lambda: Hub({1000: _run(ledger=early), 1001: _run(ledger=LEDGER)}))
    monkeypatch.setenv("GITHUB_RUN_ID", "1001")
    assert SMP.main(["book", os.path.join(FIX, "sample_ledger.json")]) == 0
    eps = [r["episode_id"] for r in world.st.rows("Cost_Log") if r["episode_id"].startswith("SMP")]
    assert eps == ["SMP1000"] + ["SMP1001"] * 4
    assert SMP.main(["book", os.path.join(FIX, "sample_ledger.json")]) == 0 and len([r for r in world.st.rows("Cost_Log") if r["episode_id"].startswith("SMP")]) == 5


def test_book_adds_only_sample_cost_rows(world):
    from whatifs import samples as SMP, governor, specials
    before = {t: json.dumps(world.st.d[t]) for t in world.st.d if t != "Cost_Log"}; own, sp, brk = governor.own_spend_inr(), specials.spent_this_month(), governor.breakout_spend_inr()
    assert SMP.book([LEDGER]) == 4
    new = [r for r in world.st.rows("Cost_Log") if r["episode_id"] == "SMP1001"]
    assert [(r["item"], r["provider"], r["basis"], r["role"]) for r in new] == [
        ("sample_pic_google", "google", "measured", "sample:test-card:r1s1:sheet_B#1"), ("sample_pic_google", "google", "bound", "sample:test-card:r1s1:sheet_A#1"),
        ("sample_pic_google", "google", "bound", "sample:test-card:r1s1:V1.fig1#1"), ("sample_pic_google", "google", "measured", "sample:test-card:r1s1:V1.fig2#1")]
    assert {t: json.dumps(world.st.d[t]) for t in world.st.d if t != "Cost_Log"} == before
    assert governor.own_spend_inr() - own == pytest.approx(SMP.count_inr(LEDGER), abs=0.02)
    assert specials.spent_this_month() == sp and governor.breakout_spend_inr() == brk


def test_a_dry_ledger_books_nothing(world, tmp_path, capsys):
    from whatifs import samples as SMP
    p = tmp_path / "dry.json"; p.write_text(json.dumps(dict(LEDGER, dry=True)), encoding="utf-8")
    assert SMP.main(["book", str(p)]) == 0 and "dry ledger: nothing booked" in capsys.readouterr().out
    assert not [r for r in world.st.rows("Cost_Log") if r["episode_id"].startswith("SMP")]


def test_send_makes_only_private_drive_files(world, tmp_path):
    from whatifs import samples as SMP
    sent = []; up = lambda path, name, public=True, parent="x": (sent.append((os.path.basename(path), name, public, parent)), ("id-" + name, "link"))[1]
    d = tmp_path / "full"; d.mkdir(); assert SMP.send(str(d), upload=up) == [] and sent == []          # no for_owner.json: nothing is sent
    for n in ("V1.mp4", "kept.png"): (d / n).write_bytes(b"x")
    (d / "for_owner.json").write_text('["../x.mp4"]', encoding="utf-8")
    with pytest.raises(SMP.Refused): SMP.send(str(d), upload=up)
    assert sent == []
    (d / "for_owner.json").write_text('["V1.mp4"]', encoding="utf-8")
    assert SMP.send(str(d), upload=up) == ["id-SAMPLE V1.mp4"] and sent == [("V1.mp4", "SAMPLE V1.mp4", False, None)]


def test_the_guard_refuses_every_write_but_its_own(monkeypatch):
    import requests
    from whatifs import samples as SMP
    seen = []
    def rec(self, method, url, *a, **k): seen.append((method.upper(), url)); return "sent"
    monkeypatch.setattr(requests.Session, "request", rec)
    bad = [("POST", "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable"), ("POST", "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"),
           ("POST", "https://graph.facebook.com/v21.0/1/video_reels"), ("POST", "https://x.y.workers.dev/act"),
           ("POST", "https://sheets.googleapis.com/v4/spreadsheets/S1/values/Settings!A1:append"), ("PUT", "https://sheets.googleapis.com/v4/spreadsheets/S1/values/Cost_Log!A2"),
           ("POST", "https://www.googleapis.com/drive/v3/files/F1/permissions"), ("DELETE", "https://www.googleapis.com/drive/v3/files/F1")]
    for cmd in ("gate", "book", "send"):
        with SMP._guard(SMP.WRITES[cmd]):
            for m, u in bad:
                with pytest.raises(SMP.Refused): requests.request(m, u)
            assert requests.get("https://sheets.googleapis.com/v4/spreadsheets/S1/values/Settings") == "sent"
            assert requests.post("https://oauth2.googleapis.com/token") == "sent"
            if cmd != "book":
                with pytest.raises(SMP.Refused): requests.post("https://sheets.googleapis.com/v4/spreadsheets/S1/values/Cost_Log!A1:append?valueInputOption=RAW")
    with SMP._guard(SMP.WRITES["book"]): requests.post("https://sheets.googleapis.com/v4/spreadsheets/S1/values/Cost_Log!A1:append?valueInputOption=RAW")
    with SMP._guard(SMP.WRITES["send"]):
        requests.post("https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable"); requests.put("https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&upload_id=U")
    assert requests.Session.request is rec and len([s for s in seen if s[0] != "GET"]) == 3 + 1 + 2 and not [s for s in seen if "youtube" in s[1] or "gmail" in s[1]]


def test_no_command_touches_an_owner_road(world, tmp_path, monkeypatch):
    import inspect
    from whatifs import samples as SMP, wa, notify, publish, builds
    def boom(*a, **k): raise AssertionError("an owner road was touched")
    for mod in (wa, notify):
        for n, f in list(vars(mod).items()):
            if inspect.isfunction(f) and f.__module__ == mod.__name__: monkeypatch.setattr(mod, n, boom)
    for mod, n in ((publish, "yt_upload"), (publish, "ig_reel"), (publish, "fb_reel"), (publish, "email"), (builds, "dispatch"), (world.core, "set_setting"), (world.core, "flush_log")):
        monkeypatch.setattr(mod, n, boom)
    monkeypatch.setattr(SMP, "_hub", lambda: Hub({}))
    d = tmp_path / "full"; d.mkdir(); (d / "V1.mp4").write_bytes(b"x"); (d / "for_owner.json").write_text('["V1.mp4"]', encoding="utf-8")
    assert SMP.main(["gate", _branch(world), str(tmp_path / "out")]) == 0 and (tmp_path / "out" / "gate.json").exists()
    assert SMP.main(["book", os.path.join(FIX, "sample_ledger.json")]) == 0 and SMP.main(["send", str(d)]) == 0
    assert SMP.main(["tick"]) == 2


def test_bounds_are_never_below_mains_price_cells():
    from whatifs import samples as SMP, core, media
    B, S = SMP.BOUND_USD, core.S
    hg = next(m for m in json.loads(S("CLIP_MODELS")) if m["id"] == "heygen/heygen-video/image-to-video")["usd_s"]
    assert B["pic_google"] >= S("PRICE_GEM_IMAGE_USD", float) and B["pic_plain"] >= media.still_usd(720, 1280)
    assert B["clip_768_5s"] >= 5 * hg["768p"] and B["clip_480_5s"] >= 5 * hg["480p"]
    assert B["voice_el_v4"] >= 0.5 * S("PRICE_ELEVEN_V4_USD_1K", float) and B["voice_el_turbo"] >= 0.5 * S("PRICE_ELEVEN_TURBO_USD_1K", float)
    assert B["music_1min"] >= S("PRICE_ELEVEN_MUSIC_USD_MIN", float)
    audio = math.ceil(500 / 5.6 * 25)          # the card's longest voice_text (500 characters) at 5.6 a second, 25 audio tokens a second: 2,233 tokens
    text = 500 + 40                             # voice_text and its voice words, at most one text token a character
    out, inp = max(S("PRICE_GEM_TTS_OUT", float), S("PRICE_GEM_TTS_OUT_2027", float)), max(S("PRICE_GEM_TTS_IN", float), S("PRICE_GEM_TTS_IN_2027", float))
    assert out >= 18 and B["voice_google"] >= (audio * out + text * inp) / 1e6      # USD 18 a million audio tokens from 1 Jan 2027: USD 0.0407


def test_the_moving_tool_pair_is_priced_at_its_bounds(world):
    """R12: MiniMax H3 Max at 768P and Muse Video 2 at 720p, 5 s on V1.fig1, priced at the most one call can cost; a row of each counts at its bound
    until it is paid; gate.json hands the maker exactly main's bounds, so a kind with no bound has no price to be bought by (the refusal is S1's buy())."""
    from whatifs import samples as SMP, core
    B = SMP.BOUND_USD
    assert B["clip_h3max_768_5s"] == 0.45 and B["clip_muse_720_5s"] == 0.40
    h3 = next(m for m in json.loads(core.S("CLIP_MODELS")) if m["id"] == "minimax/h3-max/image-to-video")["usd_s"]
    assert B["clip_h3max_768_5s"] >= round(5 * h3["768P"] + 0.05, 6)            # billed on the requested 5 s, plus at most USD 0.05 for references
    for kind, inr in (("clip_h3max_768_5s", 44.55), ("clip_muse_720_5s", 39.60)):
        for state in ("asked", "unsettled"):
            assert SMP.count_inr(dict(LEDGER, rows=[_row("V1.fig1", state, kind=kind, bound=B[kind])])) == pytest.approx(inr)
        assert SMP.count_inr(dict(LEDGER, rows=[_row("V1.fig1", "paid", kind=kind, bound=B[kind], usd=0.3)])) == pytest.approx(0.3 * 99)
    g, gh, p = _gate(world)
    assert g["go"] and json.load(open(p, encoding="utf-8"))["bounds"] == B and "clip_h3max_1080_5s" not in B and "clip_muse_1080_5s" not in B


def test_samples_calls_no_setting_or_message():
    tree = ast.parse(open(os.path.join(ROOT, "whatifs", "samples.py"), encoding="utf-8").read())
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not names & {"set_setting", "flush_log", "log", "notify", "wa", "send_message", "dispatch", "email", "yt_upload", "ig_reel", "fb_reel"}, names
    mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "whatifs" for a in n.names}
    assert mods == {"core", "governor", "publish"}, mods


def test_a_book_that_died_partway_is_finished_once(world):
    from whatifs import samples as SMP
    L = _ledger(1003, rows=[_row(f"k{i}", "paid", usd=0.05) for i in range(13)]); hub = Hub({1003: _run(ledger=L)}); calls = []
    def dying(*a, **k):
        calls.append(1)
        if len(calls) > 6: raise RuntimeError("the job died")
        return world.core.cost(*a, **k)
    with pytest.raises(RuntimeError): SMP.book([L], cost=dying)
    mine = lambda: [r for r in world.st.rows("Cost_Log") if r["episode_id"] == "SMP1003"]
    assert len(mine()) == 6 and SMP.past_spend(hub, world.st.rows("Cost_Log"), "999")["1003"]["inr"] == pytest.approx(13 * 0.05 * 99)
    assert SMP.book([L]) == 7 and len(mine()) == 13 and len({r["role"] for r in mine()}) == 13
    assert SMP.past_spend(hub, world.st.rows("Cost_Log"), "999")["1003"]["inr"] == pytest.approx(13 * 0.05 * 99)


def test_a_run_counts_at_the_higher_of_rows_and_ledger(world):
    from whatifs import samples as SMP
    hub = Hub({102: _run(ledger=_ledger(102, rows=_worth(30)))})
    for rows_inr, want in ((20, 30), (50, 50)):
        rows = [{"episode_id": "SMP102", "inr": rows_inr, "role": "sample:test-card:r1s1:sheet_B#1"}]
        assert SMP.past_spend(hub, rows, "999")["102"]["inr"] == pytest.approx(want)


def test_the_same_card_id_and_step_with_another_card_is_refused(world):
    g, gh, p = _gate(world, Hub({101: _run(ledger=_ledger(101, rows=_worth(20), h="0" * 64))}))
    assert not g["go"] and "other words" in g["why"] and not p.exists()
    g, gh, p = _gate(world, Hub({101: _run(ledger=_ledger(101, rows=_worth(20)))}))
    assert g["go"] and g["card_hash"] == hashlib.sha256(CARD_RAW).hexdigest() and json.load(open(p))["card_hash"] == g["card_hash"]


def test_make_skipped_is_read_before_the_gate_figure(world):
    from whatifs import samples as SMP
    past = SMP.past_spend(Hub({101: _run(gate_inr=300, make="skipped"), 102: _run(gate_inr=300, make=None), 103: _run(gate_inr=300, make="cancelled")}), [], "999")
    assert {k: v["inr"] for k, v in past.items()} == {"101": 0, "102": 0, "103": 300}


def test_a_second_card_after_rs_290_buys_at_most_rs_10(world):
    g, gh, p = _gate(world, Hub({101: _run(ledger=_ledger(101, card="first-card", rows=_worth(290), h="1" * 64))}))
    assert g["go"] and g["ceiling_inr"] == pytest.approx(10)
