"""M0 (NOTES/PLAN_SAMPLE_MAKER_18DEC.md S0): the special command refuses a kind it does not make, before the pause, an import or a key is read."""
import ast, glob, hashlib, io, json, os, re, subprocess, sys, zipfile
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
    assert cli.SPECIAL_KINDS == ("cast_intro", "special", "casefiles", "compilation", "short", "judge", "set", "ownshort")          # ownshort: a Short of our own movement (whatifs/cli.py); judge: PR 0 (whatifs/judgejob.py); set: the sets (whatifs/setfilm.py)
    assert cli._special_kind(["whatifs.cli", "special"]) == "special" and cli._special_kind(["whatifs.cli", "special", "--kind"]) == ""
    assert cli._special_kind(["whatifs.cli", "special", "--kind", "short", "--force"]) == "short"
    code = {os.path.relpath(f, ROOT).replace(os.sep, "/"): open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True)}
    sent = [(rel, k) for rel, src in code.items() for line in src.splitlines() if "dispatch(" in line and '"special.yml"' in line
            for k in re.findall(r'"kind": "(\w+)"', line)]
    assert {rel for rel, _ in sent} >= {"whatifs/manage.py", "whatifs/owner_brief.py"}, sent          # the callers manage.py:523, 532, 538, owner_brief.py:89
    named = [(os.path.basename(f), k) for f in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))
             for k in re.findall(r'--kind "?(\w+)', open(f, encoding="utf-8").read())]          # "$SPECIAL_KIND" is not a word: it is skipped
    assert ("special.yml", "set") in named and ("special.yml", "short") in named, named
    remake = []
    for rel, src in code.items():
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == "_await_review":
                assert len(n.args) > 2 and isinstance(n.args[2], ast.Constant), f"{rel}:{n.lineno} hands the Remake button a kind the test cannot read"
                remake.append((rel, n.args[2].value))
    assert remake, "no caller of specials._await_review found"
    assert '("Remake", f"SPECIAL REMAKE {kind}")' in code["whatifs/specials.py"] and 'BL.dispatch("special.yml", {"kind": p[2], "skip_wait": "true"})' in code["whatifs/specials.py"]      # the join with job 26: its T9 hands the same kind and one more input
    unknown = [x for x in sent + named + remake if x[1] not in cli.SPECIAL_KINDS]
    assert not unknown, unknown


# ------------------------------------------------------------------ the workflow sample.yml: its tests are tests/test_m0_workflow.py (M0 v3, T-D)
SAMPLE_YML = os.path.join(ROOT, ".github", "workflows", "sample.yml")


# ------------------------------------------------------------------ S0.2 GATE, SEND, BOOK - whatifs/samples.py (in-process, fake mode, no socket)
FIX = os.path.join(ROOT, "tests", "fixtures")
CARD_RAW = open(os.path.join(FIX, "sample_items_test.json"), "rb").read()
CARD = json.loads(CARD_RAW)
LEDGER = json.load(open(os.path.join(FIX, "sample_ledger.json"), encoding="utf-8"))


R1S2_RAW = open(os.path.join(FIX, "sample_items_r1s2_test.json"), "rb").read()
R1S2 = json.loads(R1S2_RAW)
KNOWN = {"sheet_B": "101/sheet_B.png", "V1.fig1": "101/V1.fig1.png"}          # what GATE hands check_card: the prev run's paid keys -> their files


def _card(base=None, items=None, **kw):
    """A card from the fixture `base` (r1s1 by default) with its items replaced or the fields changed."""
    c = json.loads(json.dumps(base or CARD)); c.update(kw)
    if items is not None: c["items"] = items
    return c


def _item(key, kind="pic_google", text="TEST WORDS", **kw): return dict({"key": key, "kind": kind, "text": text}, **kw)


def _row(key, state, kind="pic_google", bound=0.06, usd=0.0):
    return {"key": key, "kind": kind, "state": state, "bound_usd": bound, "usd": usd, "model": "", "file": ""}


def _ledger(rid, card="test-card", step="r1s1", rows=(), h=None):
    return {"run_id": str(rid), "card_id": card, "step": step, "card_hash": hashlib.sha256(CARD_RAW).hexdigest() if h is None else h, "usd_inr": 117, "rows": list(rows)}


def _worth(inr, key="sheet_B"): return [_row(key, "paid", usd=inr / 117.0)]         # one paid row that counts `inr` rupees at Rs 117 (JOB 30 E4: was 99)


class Hub:
    """GitHub as GATE and BOOK read it. runs: {id: {"buy": the buy STEP's conclusion ("pending": queued; "no_step": the job lists no buy step;
    None: no buy job), "arts": {name: {file: bytes}}, "expired": [names]}}."""
    def __init__(self, runs): self.r = {str(k): v for k, v in runs.items()}
    def runs(self): return [{"id": int(k)} for k in self.r]
    def jobs(self, rid):
        b = self.r[rid].get("buy", "success"); gate = {"name": "gate", "conclusion": "success", "steps": [{"name": "gate", "status": "completed", "conclusion": "success"}]}
        if b is None: return [gate]
        steps = [{"name": "Set up job", "status": "completed", "conclusion": "success"}]
        if b != "no_step": steps.append({"name": "buy", "status": "queued" if b == "pending" else "completed", "conclusion": None if b == "pending" else b})
        return [gate, {"name": "buy", "conclusion": "skipped" if b == "skipped" else "success", "steps": steps}]
    def artifacts(self, rid): return [{"id": f"{rid}/{n}", "name": n, "expired": n in self.r[rid].get("expired", ())} for n in self.r[rid].get("arts", {})]
    def files(self, aid): rid, n = aid.split("/", 1); return self.r[rid]["arts"][n]


def _run(ledger=None, gate_inr=None, full=False, buy="success", expired=(), step="r1s1", card="test-card"):
    arts = {}
    if ledger is not None: arts["sample-ledger-1"] = {"a.json": b"{}", "ledger.json": json.dumps(ledger).encode()}          # picked by its name
    if gate_inr is not None:
        arts["sample-gate-1"] = {"card.json": CARD_RAW, "gate.json": json.dumps({"ceiling_inr": gate_inr, "step": step, "card_id": card, "card_hash": ""}).encode()}
    if full: arts["sample-bought"] = {"V1.fig1.png": b"PNG", "sheet_B.png": b"PNG"}          # BUY's files of the run, flat: <key>.<ext>
    return {"buy": buy, "arts": arts, "expired": list(expired)}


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


_S1 = CARD["items"]; _CLIP = _item("clip.h3max.V1", "clip_h3max_768_3s", refs=["sheet_B"], start="V1.fig1")
BROKEN = {"missing": ({k: v for k, v in CARD.items() if k != "items"}, None, "missing: items"), "extra": (_card(colour="TEST"), None, "not a field of the card: colour"),
          "non_ascii": (_card(items=[_item("sheet_B", text="TEST WORDS \u00e9")]), None, "printable ASCII"),
          "link": (_card(items=[_item("sheet_B", text="TEST youtu.be/x")]), None, "youtu.be"), "wrong_step": (_card(step="r9"), None, "is not r1s1, r1s2 or r2"),
          "prev_runs": (_card(prev_runs=["101"]), None, "prev_runs: [] for r1s1"), "r1s2_no_prev": (_card(R1S2, prev_runs=[]), None, "prev_runs: 1-3"),
          "unknown_kind": (_card(items=[_item("sheet_B", "pic_magic")]), None, "kind 'pic_magic' is not one main buys"),
          "duplicate_key": (_card(items=_S1 + [_item("sheet_B")]), None, "key used twice"),
          "bad_key_chars": (_card(items=[_item("sheet B!")]), None, "key: 1-40 of"),
          "items_41": (_card(items=[_item(f"k{i}", "pic_plain") for i in range(41)]), None, "items: 1-40"),
          "items_none": (_card(items=[]), None, "items: 1-40"),
          "text_901": (_card(items=[_item("sheet_B", text="x" * 901)]), None, "text: 1-900"),
          "voice_text_501": (_card(R1S2, items=[_item("voice.el1", "voice_el_v4", text="x" * 501, voice="v1")]), None, "text: 1-500"),
          "refs_over_max": (_card(R1S2, items=[dict(_CLIP, refs=["sheet_B", "V1.fig1", "V2.fig1"])]), None, "refs: 3 past clip_h3max_768_3s's 2"),
          "start_on_a_picture": (_card(items=[_item("sheet_B", start="V1.fig1")]), None, "takes no first frame"),
          "ref_to_a_later_item": (_card(items=[_item("V1.fig1", refs=["sheet_B"]), _item("sheet_B")]), {}, "'sheet_B' is no earlier item"),
          "ref_unknown": (_card(items=[_item("V1.fig1", refs=["nowhere"])]), {}, "'nowhere' is no earlier item"),
          "ref_no_picture": (_card(R1S2, items=[_item("voice.el1", "voice_el_v4", voice="v1"), _item("V1.fig1#2", refs=["voice.el1"])]), KNOWN, "'voice.el1' is no picture"),
          "clip_start_made_this_run": (_card(R1S2, items=[_item("V1.fig1#2", refs=["sheet_B"]), dict(_CLIP, start="V1.fig1#2")]), KNOWN, "a clip moves only a picture"),
          "a_4th_try": (_card(items=[_item("V1.fig1#4")]), None, "try 4 is past 3"),
          "voice_on_a_picture": (_card(items=[_item("sheet_B", voice="v1")]), None, "speaks no voice"),
          # the fresh reader of M0 v3 (NOTES/SAMPLE_READER_M0V3.md S2, N1, N2; ruling R15)
          "key_bought_by_an_earlier_run": (_card(R1S2, items=[_item("V1.fig1", refs=["sheet_B"]), dict(_CLIP, start="V1.fig1")]), KNOWN, "'V1.fig1' was bought by an earlier run"),
          "clip_without_a_start": (_card(R1S2, items=[_item("clip.h3max.V1", "clip_h3max_768_3s", refs=["sheet_B"])]), KNOWN, "start: clip_h3max_768_3s needs a first frame"),
          "voice_without_a_voice": (_card(R1S2, items=[_item("voice.el1", "voice_el_v4")]), None, "voice: voice_el_v4 needs a voice"),
          "text_of_blanks": (_card(items=[_item("sheet_B", text="   ")]), None, "not only blanks"),
          "try_with_a_leading_zero": (_card(items=[_item("V1.fig1#01")]), None, "at most one #n (n 1-9)"),
          "24001_bytes": (CARD_RAW + b" " * (24001 - len(CARD_RAW)), None, "24001 bytes")}


@pytest.mark.parametrize("case", sorted(BROKEN))
def test_check_card_refuses_each_broken_field(case):
    from whatifs import samples as SMP
    card, known, want = BROKEN[case]
    assert SMP.check_card(CARD_RAW) == [] and SMP.check_card(CARD_RAW, {}) == [] and SMP.check_card(R1S2_RAW) == [] and SMP.check_card(R1S2_RAW, KNOWN) == []
    got = SMP.check_card(card, known); assert any(want in p for p in got), got


def test_r2_card_needs_no_main_change():
    """R13 (1): one schema for every step - a run-2 card of purchases passes main's check as it is (N7 closed)."""
    from whatifs import samples as SMP
    r2 = _card(R1S2, step="r2", prev_runs=["101", "102"], items=[_item("open2.fig1", refs=["sheet_B"]), dict(_CLIP, key="clip.open2"),
                                                                 _item("long.voice", "voice_google", voice="Kore"), _item("long.bed", "music_1min")])
    assert SMP.check_card(r2) == [] and SMP.check_card(r2, KNOWN) == []


def test_count_inr_counts_every_state():
    from whatifs import samples as SMP
    assert SMP.count_inr(LEDGER) == pytest.approx((0.04 + 0.06 + 0.06 + 0.07) * 117)            # paid, asked, unsettled, over; failed and held 0
    rows = [_row("a", "clock"), _row("b", "held"), _row("c", "unsettled", bound=0.175)]
    assert SMP.count_inr(dict(LEDGER, rows=rows, usd_inr=95)) == pytest.approx(0.175 * 117) and SMP.count_inr(dict(LEDGER, rows=rows, usd_inr=121)) == pytest.approx(0.175 * 121)      # JOB 30 E4: the floor is 117 - a rate under it counts at it, a rate over it as it is
    with pytest.raises(SMP.Refused): SMP.count_inr(dict(LEDGER, rows=[_row("a", "maybe")]))


def test_gate_hands_one_ceiling_by_step(world):
    from whatifs import samples as SMP, governor
    c = SMP.ceiling; r1 = lambda inr, s="r1s1": {"inr": inr, "step": s}
    assert c("r1s2", {}, 5000) == 300 and c("r1s2", {"a": r1(120)}, 5000) == 180 and c("r1s2", {"a": r1(200), "b": r1(280, "r2")}, 5000) == 20
    assert c("r1s1", {}, 50) == 50 and c("r2", {"a": r1(300), "b": r1(0, "r1s2")}, 5000) == 200 and c("r1s2", {"a": r1(400)}, 5000) == 0
    for cell, want in (("95", 117), ("99", 117), ("121", 121)):      # JOB 30 E4: under the floor (the old 99 too) = the floor; over it = the cell
        world.core.set_setting("USD_INR", cell); world.core._settings_cache = None
        g, gh, _ = _gate(world); assert g["go"] and g["usd_inr"] == want and g["ceiling_inr"] == pytest.approx(300 - 2.04 * want), g
    world.core.set_setting("USD_INR", "117"); world.core._settings_cache = None
    governor.remaining_inr = lambda: 0.0
    g, gh, p = _gate(world); assert not g["go"] and "no money" in g["why"] and gh["go"] == "false"


def test_gate_counts_past_runs_rows_then_ledger_then_gate_ceiling(world):
    from whatifs import samples as SMP
    rows = [{"episode_id": "SMP101", "inr": 40, "role": "sample:test-card:r1s1:sheet_B#1"}]
    hub = Hub({101: _run(), 102: _run(ledger=_ledger(102, rows=_worth(30))), 103: _run(gate_inr=300), 104: _run(buy="skipped")})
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
    assert g["go"] and g["held"] == ["V1.fig1", "sheet_B"] and json.load(open(p))["held"] == g["held"]
    assert g["ceiling_inr"] == pytest.approx(300 - 0.13 * 117 - 0.07 * 117 - 2.04 * 117, abs=0.01)


@pytest.mark.parametrize("case", ["another_card", "not_stage1", "bought_nothing", "pictures_gone", "unknown_run", "r2_before_r1s2", "in_order", "r2_in_order",
                                  "picture_not_bought"])
def test_gate_refuses_steps_out_of_order(world, case):
    s1 = _ledger(101, rows=[_row("sheet_B", "paid", usd=0.05), _row("V1.fig1", "paid", usd=0.05)])
    s2 = dict(_ledger(102, step="r1s2", h=""), rows=[_row("clip.heygen.V1", "paid", kind="clip_heygen_768_5s", usd=0.175)])
    runs = {"another_card": {101: _run(ledger=dict(s1, card_id="other-card"), full=True)},
            "not_stage1": {101: _run(ledger=dict(s1, step="r1s2", card_hash=""), full=True)},
            "bought_nothing": {101: _run(buy="skipped", full=True)},
            "pictures_gone": {101: _run(ledger=s1, full=True, expired=["sample-bought"])},
            "unknown_run": {102: _run(ledger=s1, full=True)}, "r2_before_r1s2": {101: _run(ledger=s1, full=True)}, "in_order": {101: _run(ledger=s1, full=True)},
            "r2_in_order": {101: _run(ledger=s1, full=True), 102: _run(ledger=s2, full=True)},
            "picture_not_bought": {101: _run(ledger=dict(s1, rows=[_row("sheet_B", "paid", usd=0.05), _row("V1.fig1", "failed")]), full=True)}}[case]
    card = {"r2_before_r1s2": _card(R1S2, step="r2"), "r2_in_order": _card(R1S2, step="r2", prev_runs=["101", "102"],
                                                                                  items=[i for i in R1S2["items"] if i["key"] != "clip.heygen.V1"])}.get(case, R1S2_RAW)      # R15 S2: run 102's key is not asked again
    g, gh, p = _gate(world, Hub(runs), card=card)
    if case in ("in_order", "r2_in_order"):
        step, prev = ("r1s2", ["101"]) if case == "in_order" else ("r2", ["101", "102"])
        assert g["go"] and gh == {"go": "true", "step": step, "prev": "true"} and g["prev_runs"] == prev, g
        assert g["known"]["V1.fig1"] == "101/V1.fig1.png" and (case == "in_order" or g["known"]["clip.heygen.V1"] == "102/clip.heygen.V1.mp4")
        assert (world.tmp / "out" / "prev" / "101" / "V1.fig1.png").read_bytes() == b"PNG"
        assert (world.tmp / "out" / "card.json").read_bytes() == (R1S2_RAW if case == "in_order" else json.dumps(card, indent=1).encode())      # BUY's copy
    else: assert not g["go"] and gh["go"] == "false" and not p.exists(), g
    if case == "r2_before_r1s2": assert "before r1s2" in g["why"], g
    if case == "picture_not_bought": assert "'V1.fig1' is no picture an earlier run bought" in g["why"], g


def test_gate_reads_and_writes_nothing(world):
    world.core.set_setting("PAUSED", "TRUE"); world.core._settings_cache = None; del world.writes[:]
    rows = [{"episode_id": "SMP101", "inr": 20, "role": "sample:test-card:r1s1:sheet_B#1"}]; world.st.d["Cost_Log"] += rows      # JOB 30 E4: at Rs 117 the stage-2 reserve is Rs 238.68 (was 201.96) -
    g, gh, p = _gate(world, Hub({101: _run(), 102: _run(ledger=_ledger(102, rows=_worth(15)))}))                                  # the past runs' 40 + 30 would leave no ceiling; 20 + 15 keeps the gate on its go path
    assert g["go"] and world.writes == [] and world.core.S("PAUSED", bool) and g["ceiling_inr"] == pytest.approx(265 - 2.04 * 117)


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
        ("sample_pic_google", "google", "measured", "sample:test-card:r1s1:sheet_B"), ("sample_pic_google", "google", "bound", "sample:test-card:r1s1:sheet_A"),
        ("sample_pic_google", "google", "bound", "sample:test-card:r1s1:V1.fig1"), ("sample_pic_google", "google", "measured", "sample:test-card:r1s1:V1.fig2")]
    assert {t: json.dumps(world.st.d[t]) for t in world.st.d if t != "Cost_Log"} == before
    assert governor.own_spend_inr() - own == pytest.approx(SMP.count_inr(LEDGER), abs=0.02)
    assert specials.spent_this_month() == sp and governor.breakout_spend_inr() == brk
    clips = _ledger(1002, step="r1s2", rows=[_row("clip.omni.V1", "paid", kind="clip_omni_720_3s", bound=0.25, usd=0.2),
                                             _row("clip.heygen.V1", "asked", kind="clip_heygen_768_5s", bound=0.175)])
    assert SMP.book([clips]) == 2                                  # each kind is booked under the provider main's table names
    assert [(r["item"], r["provider"]) for r in world.st.rows("Cost_Log") if r["episode_id"] == "SMP1002"] == [
        ("sample_clip_omni_720_3s", "google"), ("sample_clip_heygen_768_5s", "fal")]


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
    fal, gem = "https://queue.fal.run/fal-ai/flux/schnell", "https://generativelanguage.googleapis.com/v1beta/interactions"      # BUY's two sellers
    for cmd in ("gate", "book", "send", "buy"):
        with SMP._guard(SMP.WRITES[cmd]):
            for m, u in bad:
                with pytest.raises(SMP.Refused): requests.request(m, u)
            assert requests.get("https://sheets.googleapis.com/v4/spreadsheets/S1/values/Settings") == "sent"
            if cmd == "buy":                                         # BUY holds no Google sign-in and writes no Sheet: its keys ask the sellers only
                for u in ("https://oauth2.googleapis.com/token", "https://generativelanguage.googleapis.com/v1beta/models/x:generateContent"):
                    with pytest.raises(SMP.Refused): requests.post(u)
            else:
                assert requests.post("https://oauth2.googleapis.com/token") == "sent"
                for u in (fal, gem):
                    with pytest.raises(SMP.Refused): requests.post(u)
            if cmd != "book":
                with pytest.raises(SMP.Refused): requests.post("https://sheets.googleapis.com/v4/spreadsheets/S1/values/Cost_Log!A1:append?valueInputOption=RAW")
    with SMP._guard(SMP.WRITES["book"]): requests.post("https://sheets.googleapis.com/v4/spreadsheets/S1/values/Cost_Log!A1:append?valueInputOption=RAW")
    with SMP._guard(SMP.WRITES["send"]):
        requests.post("https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable"); requests.put("https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&upload_id=U")
    with SMP._guard(SMP.WRITES["buy"]): requests.post(fal); requests.post(gem)
    assert requests.Session.request is rec and len([s for s in seen if s[0] != "GET"]) == 3 + 1 + 2 + 2 and not [s for s in seen if "youtube" in s[1] or "gmail" in s[1]]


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


def test_bounds_are_mains_one_table(world):
    """R14 (3): the bounds are the table of whatifs/samplekinds.py and nothing else; gate.json hands exactly them (the bounds' prices: tests/test_m0_kinds.py)."""
    from whatifs import samples as SMP, samplekinds as SK
    assert SMP.BOUND_USD == {k: v["bound"] for k, v in SK.KINDS.items()}
    g, gh, p = _gate(world)
    assert g["go"] and json.load(open(p, encoding="utf-8"))["bounds"] == SMP.BOUND_USD


def test_samples_calls_no_setting_or_message():
    tree = ast.parse(open(os.path.join(ROOT, "whatifs", "samples.py"), encoding="utf-8").read())
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not names & {"set_setting", "flush_log", "log", "notify", "wa", "send_message", "dispatch", "email", "yt_upload", "ig_reel", "fb_reel"}, names
    mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "whatifs" for a in n.names}
    assert mods == {"core", "eleven", "governor", "looks", "publish", "samplekinds"}, mods      # looks (the desk, 22 Dec): the kept sheet, read only; eleven (28 Dec): the live price of its letters


def test_a_book_that_died_partway_is_finished_once(world):
    from whatifs import samples as SMP
    L = _ledger(1003, rows=[_row(f"k{i}", "paid", usd=0.05) for i in range(13)]); hub = Hub({1003: _run(ledger=L)}); calls = []
    def dying(*a, **k):
        calls.append(1)
        if len(calls) > 6: raise RuntimeError("the job died")
        return world.core.cost(*a, **k)
    with pytest.raises(RuntimeError): SMP.book([L], cost=dying)
    mine = lambda: [r for r in world.st.rows("Cost_Log") if r["episode_id"] == "SMP1003"]
    assert len(mine()) == 6 and SMP.past_spend(hub, world.st.rows("Cost_Log"), "999")["1003"]["inr"] == pytest.approx(13 * 0.05 * 117)
    assert SMP.book([L]) == 7 and len(mine()) == 13 and len({r["role"] for r in mine()}) == 13
    assert SMP.past_spend(hub, world.st.rows("Cost_Log"), "999")["1003"]["inr"] == pytest.approx(13 * 0.05 * 117)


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


def test_a_run_whose_buy_step_never_started_counts_0(world):
    """B1: no ledger and a gate figure - the buy STEP skipped, queued, absent or its job absent counts 0 (no key existed outside it); started, the figure."""
    from whatifs import samples as SMP
    runs = {101: "skipped", 102: None, 103: "no_step", 104: "pending", 105: "success", 106: "failure", 107: "cancelled"}
    past = SMP.past_spend(Hub({k: _run(gate_inr=300, buy=b) for k, b in runs.items()}), [], "999")
    assert {k: v["inr"] for k, v in past.items()} == {"101": 0, "102": 0, "103": 0, "104": 0, "105": 300, "106": 300, "107": 300}
    assert past["105"]["step"] == "r1s1" and past["105"]["card_id"] == "test-card"          # gate.json picked by its name beside card.json


def test_a_second_card_counts_the_first_cards_run_1(world):
    """R4: run 1's Rs 300 is summed over every card_id; the second card's r1s1 also keeps the stage-2 reserve."""
    cheap = _card(card_id="second-card", items=[_item("V1.plain1", "pic_plain")])
    g, gh, p = _gate(world, Hub({101: _run(ledger=_ledger(101, card="first-card", rows=_worth(40), h="1" * 64))}), card=cheap)      # JOB 30 E4: 40, not 90 - at Rs 117 the reserve leaves Rs 61.32 of run 1
    assert g["go"] and g["ceiling_inr"] == pytest.approx(300 - 40 - 2.04 * 117)


# ------------------------------------------------------------------ M0 v3 T-E: the reader's points (NOTES/SAMPLE_READER_M0.md) and R14 (4)
def test_r1s1_keeps_the_stage_2_reserve(world):
    """R14 (4): run 1's r1s1 may use Rs 300 less run 1 counted less R1S2_RESERVE_USD (USD 2.04: the stage-2 purchases at main's bounds); a card whose
    purchases at their bounds pass its ceiling is refused before any call."""
    from whatifs import samples as SMP
    B = SMP.BOUND_USD
    stage2 = 2 * B["clip_heygen_768_5s"] + B["clip_h3max_768_3s"] + B["clip_h3turbo_768_3s"] + B["clip_omni_720_3s"] + 6 * B["voice_el_v4"] + 2 * B["voice_google"] + B["music_1min"]
    assert SMP.R1S2_RESERVE_USD == 2.04 and stage2 == pytest.approx(2.04)
    assert SMP.ceiling("r1s1", {}, 5000) == pytest.approx(300 - 238.68) and SMP.ceiling("r1s1", {}, 5000, 121) == pytest.approx(300 - 2.04 * 121)      # JOB 30 E4: the reserve at Rs 117 (was 201.96 at 99)
    assert SMP.ceiling("r1s2", {}, 5000) == 300 and SMP.ceiling("r2", {}, 5000) == 500
    g, gh, p = _gate(world, Hub({101: _run(ledger=_ledger(101, card="first-card", rows=_worth(50), h="1" * 64))}))      # 300 - 50 - 238.68 = 11.32 < 14.39 (JOB 30 E4: was 300 - 90 - 201.96 = 8.04 < 12.18)
    assert not g["go"] and "pass this run's ceiling" in g["why"] and not p.exists(), g


def test_the_room_counts_sample_spend_not_yet_booked(world, monkeypatch):
    """S4: the month's room less what past runs count above their Cost_Log rows (a BOOK that has not run yet)."""
    from whatifs import governor
    monkeypatch.setattr(governor, "remaining_inr", lambda: 40.0); world.st.d["Cost_Log"] += [{"episode_id": "SMP102", "inr": 10, "role": "sample:test-card:r1s1:k"}]      # JOB 30 E4: Rs 40 left, not 60 - the ROOM must stay the
    g, gh, p = _gate(world, Hub({102: _run(ledger=_ledger(102, rows=_worth(30)))}))          # counted 30, booked 10: 20 not in the room yet                                  # binding figure (run 1's own is 300 - 30 - 238.68 = 31.32 at Rs 117)
    assert g["go"] and g["ceiling_inr"] == pytest.approx(20), g


def test_rows_of_a_run_github_no_longer_lists_are_counted(world):
    """S5: Cost_Log rows SMP<id> of a run GitHub does not list count at their sum (this run's own rows aside)."""
    from whatifs import samples as SMP
    rows = [{"episode_id": "SMP555", "inr": 15, "role": "sample:test-card:r1s1:sheet_B"}, {"episode_id": "SMP555", "inr": 10, "role": "sample:test-card:r1s1:V1.fig1"},      # JOB 30 E4: 15 + 10, not 30 + 20 (the reserve at Rs 117)
            {"episode_id": "SMP999", "inr": 70, "role": "sample:test-card:r1s1:x"}, {"episode_id": "SP12", "inr": 99, "role": "special"}]
    past = SMP.past_spend(Hub({}), rows, "999")
    assert {k: (v["inr"], v["step"], v["card_id"]) for k, v in past.items()} == {"555": (25, "r1s1", "test-card")}
    world.st.d["Cost_Log"] += rows[:2]
    g, gh, p = _gate(world)
    assert g["go"] and g["ceiling_inr"] == pytest.approx(300 - 25 - 238.68) and g["held"] == ["V1.fig1", "sheet_B"]      # 27 Dec 2026: a run GitHub no longer lists still holds its keys from Cost_Log - bought once, not bought again for age alone


def test_a_refused_tap_ends_red_with_its_reason(world, tmp_path, monkeypatch):
    """S6: a refused tap writes its why to the run's summary page and ends red; BUY names each item it did not pay for there."""
    from whatifs import samples as SMP, samplekinds as SK
    page = tmp_path / "summary.md"; monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(page)); monkeypatch.setattr(SMP, "_hub", lambda: Hub({}))
    assert SMP.main(["gate", _branch(world, card=None), str(tmp_path / "out")]) == 1 and "No card on this branch - nothing is made" in page.read_text(encoding="utf-8")
    assert SMP.main(["gate", _branch(world), str(tmp_path / "out")]) == 0
    raw, g = _gj(THREE); gd = tmp_path / "g"; gd.mkdir(); (gd / "card.json").write_bytes(raw); (gd / "gate.json").write_text(json.dumps(g), encoding="utf-8")
    monkeypatch.setattr(SK, "call", Seller({2: {"state": "failed", "usd": 0, "data": None, "why": "422"}}))
    assert SMP.main(["buy", str(gd), str(tmp_path / "prev"), str(tmp_path / "bo")]) == 1 and "b (pic_google): failed" in page.read_text(encoding="utf-8")


def test_count_refuses_an_unknown_kind_or_a_negative_number(world):
    """S3 / M18: a ledger row counts and books at the higher of its bound and main's; a kind main has no bound for, or a number below 0, is refused."""
    from whatifs import samples as SMP
    assert SMP.count_inr(dict(LEDGER, rows=[_row("a", "asked", bound=0.0)])) == pytest.approx(0.06 * 117)
    for bad in (_row("a", "asked", kind="pic_magic"), _row("a", "paid", usd=-3.0), _row("a", "unsettled", bound=-1.0), _row("a", "paid", usd=float("nan"))):
        with pytest.raises(SMP.Refused): SMP.count_inr(dict(LEDGER, rows=[bad]))
        with pytest.raises(SMP.Refused): SMP.book([_ledger(1009, rows=[bad])])
    assert SMP.book([_ledger(1010, rows=[_row("a", "asked", bound=0.0)])]) == 1
    assert [float(r["inr"]) for r in world.st.rows("Cost_Log") if r["episode_id"] == "SMP1010"] == [pytest.approx(0.06 * 117, abs=0.01)]
    assert not [r for r in world.st.rows("Cost_Log") if r["episode_id"] == "SMP1009"]


def test_book_raises_when_rows_stay_unwritten(world, monkeypatch):
    """M4: rows the Sheet did not take make BOOK red (the next BOOK writes them)."""
    from whatifs import samples as SMP
    monkeypatch.setattr(world.core, "flush_costs", lambda: None)
    with pytest.raises(RuntimeError, match="were not written"): SMP.book([LEDGER])
    world.core._cost_buf.clear()


def test_unzip_refuses_a_file_that_leaves_its_folder(tmp_path):
    """M14: an artifact file whose name leaves its folder is refused before it is written."""
    from whatifs import samples as SMP
    for name in ("../evil.png", "a/../../evil.png", "/abs/evil.png"):
        with pytest.raises(SMP.Refused, match="leaves its folder"): SMP._unzip({name: b"x"}, str(tmp_path / "prev" / "101"))
    assert not (tmp_path / "evil.png").exists() and not (tmp_path / "prev" / "evil.png").exists()
    SMP._unzip({"V1.fig1.png": b"PNG"}, str(tmp_path / "prev" / "101")); assert (tmp_path / "prev" / "101" / "V1.fig1.png").read_bytes() == b"PNG"


def _transport(monkeypatch, answer):
    """requests over a fake transport (HTTPAdapter.send): every request recorded, `answer(request)` -> (status, json body or bytes, headers); no socket."""
    import socket, requests
    from requests.adapters import HTTPAdapter
    seen = []
    def send(self, req, **kw):
        seen.append((req.method, req.url)); status, body, headers = answer(req)
        r = requests.Response(); r.status_code, r.url, r.request = status, req.url, req
        r.headers.update(headers or {}); r._content = body if isinstance(body, bytes) else json.dumps(body).encode()
        return r
    monkeypatch.setattr(HTTPAdapter, "send", send)
    def no_net(*a, **k): raise OSError("no network in this test")
    monkeypatch.setattr(socket.socket, "connect", no_net)
    return seen


def test_github_reads_attempt_1s_jobs(monkeypatch):
    """M16: the GitHub reader over a fake transport - the jobs of attempt 1 (only attempt 1 buys), every page of runs, an artifact's files."""
    from urllib.parse import parse_qsl, urlsplit
    from whatifs import samples as SMP
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as f: f.writestr("ledger.json", "{}")
    def answer(req):
        u = urlsplit(req.url)
        if u.path.endswith("/zip"): return 200, z.getvalue(), {}
        if u.path.endswith("/jobs"): return 200, {"jobs": [{"name": "buy"}]}, {}
        if u.path.endswith("/runs"): return 200, {"workflow_runs": [{"id": i} for i in range(100 if dict(parse_qsl(u.query))["page"] == "1" else 1)]}, {}
        return 200, {"artifacts": [{"id": 7, "name": "sample-ledger-1"}]}, {}
    seen = _transport(monkeypatch, answer)
    gh = SMP.GitHub("owner/repo", "test-token")
    assert gh.jobs("5") == [{"name": "buy"}] and urlsplit(seen[-1][1]).path == "/repos/owner/repo/actions/runs/5/attempts/1/jobs"
    assert len(gh.runs()) == 101 and [urlsplit(u).path for m, u in seen[-2:]] == ["/repos/owner/repo/actions/workflows/sample.yml/runs"] * 2
    assert gh.artifacts("5") == [{"id": 7, "name": "sample-ledger-1"}] and gh.files(7) == {"ledger.json": b"{}"}
    assert {m for m, u in seen} == {"GET"}


def test_book_and_send_pass_the_guard_through_the_real_callers(tmp_path, monkeypatch):
    """S7: BOOK and SEND inside main() through the real SheetStore.append (core.py:412) and publish.drive_upload (publish.py:689-692) over a fake
    transport: their writes pass the guard; a Settings write in the same command raises before it leaves."""
    from urllib.parse import urlsplit, unquote
    from whatifs import samples as SMP, core, publish
    def answer(req):
        u = urlsplit(req.url)
        if u.hostname == "oauth2.googleapis.com": return 200, {"access_token": "test-token", "expires_in": 3600}, {}
        if req.method == "GET" and "/values/" in u.path:
            tab = unquote(u.path.split("/values/", 1)[1])
            return 200, {"values": [core.TABS[tab]] + ([["USD_INR", "99", ""]] if tab == "Settings" else [])} if tab in core.TABS else {"values": []}, {}
        if req.method == "POST" and u.path == "/upload/drive/v3/files": return 200, {}, {"Location": "https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&upload_id=U1"}
        if req.method == "PUT": return 200, {"id": "F1"}, {}
        return 200, {"valueRanges": []} if "batchGet" in u.path else {}, {}
    seen = _transport(monkeypatch, answer)
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(publish, "FAKE", False); monkeypatch.setattr(core, "_store", core.SheetStore("S1"))
    monkeypatch.setattr(core, "_settings_cache", None); monkeypatch.setattr(SMP, "_hub", lambda: Hub({}))
    for k in ("G_CLIENT_ID", "G_CLIENT_KEY", "G_REFRESH", "G_REFRESH_DRIVE"): monkeypatch.setenv(k, "test")
    for k in ("main", "drive"): monkeypatch.setitem(core._gtok, k, {"v": None, "exp": 0, "scope": ""})
    assert SMP.main(["book", os.path.join(FIX, "sample_ledger.json")]) == 0
    d = tmp_path / "full"; d.mkdir(); (d / "V1.mp4").write_bytes(b"x"); (d / "for_owner.json").write_text('["V1.mp4"]', encoding="utf-8")
    assert SMP.main(["send", str(d)]) == 0
    writes = [(m, urlsplit(u).hostname, unquote(urlsplit(u).path)) for m, u in seen if m != "GET"]
    assert ("POST", "sheets.googleapis.com", "/v4/spreadsheets/S1/values/Cost_Log!A1:append") in writes, writes
    assert ("POST", "www.googleapis.com", "/upload/drive/v3/files") in writes and ("PUT", "www.googleapis.com", "/upload/drive/v3/files") in writes, writes
    assert {w[1] for w in writes} == {"oauth2.googleapis.com", "sheets.googleapis.com", "www.googleapis.com"} and not [w for w in writes if "permissions" in w[2]]
    real_book = SMP.book
    def book_and_a_setting(*a, **k):
        n = real_book(*a, **k); core.store().append("Settings", [{"key": "TEST", "value": "1", "note": ""}]); return n
    monkeypatch.setattr(SMP, "book", book_and_a_setting); del seen[:]
    with pytest.raises(SMP.Refused, match="no write of this command"): SMP.main(["book", os.path.join(FIX, "sample_ledger.json")])
    assert not [s for s in seen if s[0] != "GET" and "Settings" in unquote(s[1])], seen


# ------------------------------------------------------------------ M0 v3 T-C: BUY on main (a FAKE seller; no socket, no key)
THREE = _card(items=[_item("a"), _item("b"), _item("c", "pic_plain")])          # three purchases that need nothing bought before them


class Seller:
    """A fake samplekinds.call: answer n (1-based) from `answers` (a dict, or a function of the call), else paid at half the bound; every call recorded."""
    def __init__(self, answers=None, during=None): self.calls, self.answers, self.during = [], answers or {}, during
    def __call__(self, kind, text, start=None, refs=(), voice=None, http=None, seed=None):
        self.calls.append({"kind": kind, "text": text, "start": start, "refs": list(refs), "voice": voice, "seed": seed})
        if self.during: self.during(len(self.calls))
        a = self.answers.get(len(self.calls), {})
        return dict({"state": "paid", "usd": SK_BOUND(kind) / 2, "data": f"DATA {len(self.calls)}".encode(), "extra": None, "model": "test-model", "why": ""}, **a)


def SK_BOUND(kind):
    from whatifs import samplekinds as SK
    return SK.KINDS[kind]["bound"]


def _gj(card, ceiling=300.0, held=(), known=None, prev=()):
    """gate.json as GATE hands it to BUY."""
    raw = card if isinstance(card, bytes) else json.dumps(card, indent=1).encode()
    c = json.loads(raw)
    return raw, {"run_id": "999", "card_id": c["card_id"], "step": c["step"], "card_hash": hashlib.sha256(raw).hexdigest(), "ceiling_inr": ceiling, "usd_inr": 117,
                 "held": list(held), "prev_runs": list(prev), "known": dict(known or {})}


def _buy(tmp, card, call, prev_dir=None, **kw):
    from whatifs import samples as SMP
    raw, g = _gj(card, **kw)
    L = SMP.buy(raw, g, str(prev_dir or tmp / "prev"), str(tmp / "out"), call=call)
    assert json.load(open(tmp / "out" / "ledger" / "ledger.json", encoding="utf-8")) == L          # the ledger on disk is the one returned
    return L, [r["state"] for r in L["rows"]]


def test_buy_asks_nothing_past_the_ceiling(tmp_path):
    s = Seller({1: {"state": "unsettled", "usd": None, "data": None}})                # the first counts at its bound, Rs 5.94
    L, st = _buy(tmp_path, THREE, s, ceiling=8.0)
    assert st == ["unsettled", "held", "paid"] and [c["kind"] for c in s.calls] == ["pic_google", "pic_plain"], (st, s.calls)
    assert "ceiling" in L["rows"][1]["why"] and L["rows"][1]["usd"] == 0
    from whatifs import samples as SMP
    assert SMP.count_inr(L) <= 8.0


def test_one_try_an_item_never_a_loop(tmp_path):
    s = Seller({1: {"state": "failed", "usd": 0, "data": None, "why": "422"}, 2: {"state": "unsettled", "usd": None, "data": None}})
    L, st = _buy(tmp_path, THREE, s)
    assert st == ["failed", "unsettled", "paid"] and [c["text"] for c in s.calls] == ["TEST WORDS"] * 3 and len(s.calls) == 3
    assert sorted(os.listdir(tmp_path / "out" / "bought")) == ["c.png"] and (tmp_path / "out" / "bought" / "c.png").read_bytes() == b"DATA 3"


def test_a_seed_a_key_so_a_retry_is_another_take(tmp_path):
    """The desk, 18 Dec: BUY passes seed = crc32(key) % 2**31 - "V1.fig1#2" is another take than "V1.fig1"; the same key asked again, the same seed."""
    import zlib
    from whatifs import samples as SMP
    card = _card(items=[_item("V1.fig1"), _item("V1.fig1#2"), _item("sheet_B")])
    s1, s2 = Seller(), Seller()
    _buy(tmp_path / "1", card, s1); _buy(tmp_path / "2", card, s2)
    want = [zlib.crc32(k.encode()) % 2**31 for k in ("V1.fig1", "V1.fig1#2", "sheet_B")]
    assert [c["seed"] for c in s1.calls] == [c["seed"] for c in s2.calls] == want and len(set(want)) == 3
    assert all(0 <= w < 2**31 for w in want) and SMP._seed("V1.fig1") == want[0]


def test_the_ledger_is_written_before_and_after_every_call(tmp_path):
    seen = []
    def during(n):
        seen.append([r["state"] for r in json.load(open(tmp_path / "out" / "ledger" / "ledger.json", encoding="utf-8"))["rows"]])
        if n == 3: raise SystemExit("the job was killed")
    with pytest.raises(SystemExit): _buy(tmp_path, THREE, Seller(during=during))
    assert seen == [["asked"], ["paid", "asked"], ["paid", "paid", "asked"]], seen
    L = json.load(open(tmp_path / "out" / "ledger" / "ledger.json", encoding="utf-8"))
    from whatifs import samples as SMP
    assert [r["state"] for r in L["rows"]] == ["paid", "paid", "asked"] and SMP.count_inr(L) == pytest.approx((0.03 + 0.03 + 0.003) * 117)


def test_an_item_whose_source_failed_is_held(tmp_path):
    s = Seller({1: {"state": "failed", "usd": 0, "data": None}})
    L, st = _buy(tmp_path, CARD_RAW, s)                                                # V1.fig1 takes sheet_B as its reference
    assert st == ["failed", "held", "paid"] and [c["kind"] for c in s.calls] == ["pic_google", "pic_plain"] and "sheet_B" in L["rows"][1]["why"]
    s = Seller(); L, st = _buy(tmp_path / "2", CARD_RAW, s)
    assert st == ["paid", "paid", "paid"] and s.calls[1]["refs"] == [(b"DATA 1", "image/png")]      # this run's own picture, read back from bought/


def test_a_clip_start_comes_only_from_a_prev_run(tmp_path):
    from whatifs import samples as SMP
    (tmp_path / "prev" / "101").mkdir(parents=True)
    (tmp_path / "prev" / "101" / "V1.fig1.png").write_bytes(b"PNG V1"); (tmp_path / "prev" / "101" / "sheet_B.png").write_bytes(b"PNG B")
    s = Seller({4: {"extra": {"words": [["TEST", 0.0, 0.4]]}}})
    L, st = _buy(tmp_path, R1S2_RAW, s, known=KNOWN, prev=["101"])
    assert st == ["paid"] * 6, st
    clips = {c["kind"]: c for c in s.calls}
    assert clips["clip_heygen_768_5s"]["start"] == (b"PNG V1", "image/png") and clips["clip_heygen_768_5s"]["refs"] == []
    assert clips["clip_h3max_768_3s"]["start"] == (b"PNG V1", "image/png") and clips["clip_h3max_768_3s"]["refs"] == [(b"PNG B", "image/png")]
    assert clips["voice_el_v4"]["voice"] == "test-voice-1" and clips["voice_google"]["voice"] == "Kore" and clips["music_1min"]["voice"] is None
    assert json.load(open(tmp_path / "out" / "bought" / "voice.el1.json", encoding="utf-8")) == {"words": [["TEST", 0.0, 0.4]]}
    assert sorted(os.listdir(tmp_path / "out" / "bought")) == ["V1.fig1#2.png", "bed.wav", "clip.h3max.V1.mp4", "clip.heygen.V1.mp4", "voice.el1.json",
                                                             "voice.el1.wav", "voice.g1.wav"]
    made_here = _card(R1S2, items=[_item("V1.fig1#2", refs=["sheet_B"]), _item("clip.x", "clip_heygen_768_5s", start="V1.fig1#2")])
    s = Seller()
    with pytest.raises(SMP.Refused, match="a clip moves only a picture"): _buy(tmp_path / "2", made_here, s, known=KNOWN, prev=["101"])
    assert s.calls == []
    (tmp_path / "prev" / "101" / "V1.fig1.png").unlink(); s = Seller()                 # the prev run's file did not come down: its clips are held
    L, st = _buy(tmp_path / "3", R1S2_RAW, s, known=KNOWN, prev=["101"], prev_dir=tmp_path / "prev")
    assert st == ["paid", "held", "held", "paid", "paid", "paid"] and "V1.fig1" in L["rows"][1]["why"]


def test_buy_skips_held_keys_of_the_same_card_and_step(tmp_path):
    s = Seller(); L, st = _buy(tmp_path, THREE, s, held=["b"])
    assert st == ["paid", "held", "paid"] and [c["kind"] for c in s.calls] == ["pic_google", "pic_plain"] and "earlier run" in L["rows"][1]["why"]


def test_a_kind_that_cost_more_than_its_bound_is_asked_no_more(tmp_path):
    s = Seller({1: {"usd": 0.09}})
    L, st = _buy(tmp_path, THREE, s)
    assert st == ["over", "held", "paid"] and L["rows"][0]["usd"] == 0.09 and len(s.calls) == 2


def test_buy_asks_nothing_after_minute_40(tmp_path):
    from whatifs import samples as SMP
    t = iter([0.0, 10.0, 2399.0, 2401.0, 2402.0]); s = Seller(); raw, g = _gj(THREE)
    L = SMP.buy(raw, g, str(tmp_path / "prev"), str(tmp_path / "out"), call=s, now=lambda: next(t))
    assert [r["state"] for r in L["rows"]] == ["paid", "paid", "clock"] and len(s.calls) == 2


def test_buy_reads_no_branch_file(tmp_path, monkeypatch):
    """BUY reads the card GATE copied (gate/card.json, its hash in gate.json) - never samples/card.json of the branch; exit 0 only if every item was paid."""
    from whatifs import samples as SMP, samplekinds as SK
    monkeypatch.chdir(tmp_path); (tmp_path / "samples").mkdir(); (tmp_path / "samples" / "card.json").write_bytes(json.dumps(_card(THREE, items=[_item("z", text="BRANCH WORDS")])).encode())
    raw, g = _gj(THREE); (tmp_path / "gate").mkdir(); (tmp_path / "gate" / "card.json").write_bytes(raw)
    (tmp_path / "gate" / "gate.json").write_text(json.dumps(g), encoding="utf-8")
    s = Seller(); monkeypatch.setattr(SK, "call", s)
    assert SMP.main(["buy", "gate", "prev", "out"]) == 0 and [c["text"] for c in s.calls] == ["TEST WORDS"] * 3
    s2 = Seller({2: {"state": "failed", "usd": 0, "data": None}}); monkeypatch.setattr(SK, "call", s2)
    assert SMP.main(["buy", "gate", "prev", "out2"]) == 1 and len(s2.calls) == 3
    (tmp_path / "gate" / "card.json").write_bytes(raw.replace(b"TEST WORDS", b"OTHER WORDS")); s3 = Seller(); monkeypatch.setattr(SK, "call", s3)
    with pytest.raises(SMP.Refused, match="not the card GATE checked"): SMP.main(["buy", "gate", "prev", "out3"])
    assert s3.calls == [] and json.load(open(tmp_path / "out3" / "ledger" / "ledger.json", encoding="utf-8"))["rows"] == []      # S1 (R15): the empty ledger, counted 0


# ------------------------------------------------------------------ the fresh reader of M0 v3 (NOTES/SAMPLE_READER_M0V3.md; ruling R15)
def test_a_buy_that_dies_before_reading_leaves_a_ledger_that_counts_0(world, tmp_path, monkeypatch):
    """S1: main's buy writes out/ledger/ledger.json {"run_id", "rows": []} before it reads anything; a step that died before its first call counts 0."""
    from whatifs import samples as SMP
    monkeypatch.setenv("GITHUB_RUN_ID", "101"); gd = tmp_path / "gate_empty"; gd.mkdir()
    with pytest.raises(OSError): SMP.main(["buy", str(gd), str(tmp_path / "prev"), str(tmp_path / "out")])
    L = json.load(open(tmp_path / "out" / "ledger" / "ledger.json", encoding="utf-8"))
    assert L == {"run_id": "101", "rows": []}
    hub = Hub({101: _run(ledger=L, gate_inr=300, buy="failure")})
    assert SMP.past_spend(hub, [], "999")["101"]["inr"] == 0
    monkeypatch.delenv("GITHUB_RUN_ID")
    g, gh, p = _gate(world, hub); assert g["go"] and g["ceiling_inr"] == pytest.approx(300 - 2.04 * 117), g


def test_a_measure_past_3x_its_bound_is_booked_at_3x(world, tmp_path, monkeypatch):
    """S4: the reader's reply (10**8 output tokens -> "paid 3000.0") stays in the ledger and in the books at 3 x the bound, unsettled, and its kind is asked no more.
    S4b (mends reader SF1 (a)): the real figure is kept in the row's own field usd_measured and named in its why and on the run's page; what is counted and
    booked does not change, and every reader of a ledger (count, past_spend, GATE, BOOK) takes the row with that field."""
    from whatifs import samples as SMP, samplekinds as SK
    s = Seller({1: {"state": "paid", "usd": 3000.0, "data": b"PNG"}})
    L, st = _buy(tmp_path, THREE, s)
    r = L["rows"][0]; b = SK_BOUND("pic_google")
    assert st == ["unsettled", "held", "paid"] and r["usd"] == pytest.approx(3 * b) and r["why"] == "measure USD 3000.00 past 3x bound: read the bill", L["rows"]
    assert r["usd_measured"] == 3000.0 and [k for k in L["rows"][2] if k == "usd_measured"] == []          # only the capped row holds it
    assert SMP.count_inr(L) == pytest.approx((3 * b + SK_BOUND("pic_plain") / 2) * 117) and len(s.calls) == 2
    got = []; SMP.book([L], cost=lambda *a, **k: got.append(a[3]))
    assert got == [pytest.approx(3 * b), pytest.approx(SK_BOUND("pic_plain") / 2)]
    past = SMP.past_spend(Hub({1012: _run(ledger=dict(L, run_id="1012"))}), [], "999")
    assert past["1012"]["inr"] == pytest.approx((3 * b + SK_BOUND("pic_plain") / 2) * 117)
    g, gh, p = _gate(world, Hub({1012: _run(ledger=dict(L, run_id="1012", card_hash=""))})); assert g["go"], g
    assert SMP.book([dict(L, run_id="1012")]) == 2
    page = tmp_path / "summary.md"; monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(page))
    raw, gj = _gj(THREE); gd = tmp_path / "g"; gd.mkdir(); (gd / "card.json").write_bytes(raw); (gd / "gate.json").write_text(json.dumps(gj), encoding="utf-8")
    monkeypatch.setattr(SK, "call", Seller({1: {"state": "paid", "usd": 3000.0, "data": b"PNG"}}))
    assert SMP.main(["buy", str(gd), str(tmp_path / "prev"), str(tmp_path / "o2")]) == 1
    assert "BUY a (pic_google): unsettled measure USD 3000.00 past 3x bound: read the bill" in page.read_text(encoding="utf-8")


def test_send_that_sent_nothing_ends_red(tmp_path, monkeypatch):
    """S6 (X's part): SEND exits 1 when it sent 0 files, with a plain line on the run's summary page."""
    from whatifs import samples as SMP
    page = tmp_path / "summary.md"; monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(page))
    d = tmp_path / "full"; d.mkdir(); (d / "for_owner.json").write_text("[]", encoding="utf-8")
    assert SMP.main(["send", str(d)]) == 1 and "nothing was sent" in page.read_text(encoding="utf-8")
    e = tmp_path / "none"; e.mkdir()
    assert SMP.main(["send", str(e)]) == 1


@pytest.mark.parametrize("bad", ["usd_not_a_number", "bound_missing", "usd_a_list", "row_not_an_object", "rows_not_a_list", "run_id_missing"])
def test_a_ledger_that_is_not_numbers_is_refused_never_a_crash(world, tmp_path, monkeypatch, bad):
    """N4: a non-number, a missing field or a wrong type in a ledger is Refused (GATE: its summary line), never a ValueError / KeyError / TypeError."""
    from whatifs import samples as SMP
    L = {"usd_not_a_number": _ledger(1011, rows=[_row("a", "paid", usd="abc")]),
         "bound_missing": _ledger(1011, rows=[{k: v for k, v in _row("a", "asked").items() if k != "bound_usd"}]),
         "usd_a_list": _ledger(1011, rows=[_row("a", "paid", usd=[1])]),
         "row_not_an_object": _ledger(1011, rows=["a"]),
         "rows_not_a_list": dict(_ledger(1011), rows={"a": 1}),
         "run_id_missing": {k: v for k, v in _ledger(1011, rows=[_row("a", "asked")]).items() if k != "run_id"}}[bad]
    with pytest.raises(SMP.Refused): SMP.book([L])
    assert not [r for r in world.st.rows("Cost_Log") if r["episode_id"] == "SMP1011"]
    if bad == "run_id_missing": return          # BOOK's field; GATE counts a run by its own id
    with pytest.raises(SMP.Refused): SMP.count_inr(L)
    page = tmp_path / "summary.md"; monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(page))
    g, gh, p = _gate(world, Hub({1011: _run(ledger=L)}))
    assert not g["go"] and "ledger" in g["why"] and "nothing is made" in page.read_text(encoding="utf-8"), g


def test_a_known_path_that_leaves_the_prev_folder_is_held(tmp_path):
    """Gap S13: a known file "../x.png" is outside the prev folder - _source finds no picture, the clip is held, nothing is asked."""
    (tmp_path / "x.png").write_bytes(b"OUTSIDE"); (tmp_path / "prev").mkdir()
    s = Seller(); card = _card(R1S2, items=[dict(_CLIP, refs=[])])
    L, st = _buy(tmp_path, card, s, known={"V1.fig1": "../x.png"})
    assert st == ["held"] and L["rows"][0]["why"] == "source not bought: V1.fig1" and s.calls == []


@pytest.mark.parametrize("usd", [None, -1.0, "abc"])
def test_a_paid_answer_with_no_figure_counts_the_bound(tmp_path, usd):
    """Gap S25: a seller answering paid with no figure, a negative one or a word counts its bound, never 0."""
    s = Seller({1: {"state": "paid", "usd": usd, "data": b"PNG"}})
    L, st = _buy(tmp_path, THREE, s)
    assert st == ["paid", "paid", "paid"] and L["rows"][0]["usd"] == SK_BOUND("pic_google")
