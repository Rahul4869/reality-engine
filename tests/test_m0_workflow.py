"""M0 v3 (NOTES/PLAN_SAMPLE_MAKER_18DEC.md R13 (4), T-D, the reader's N3 and S1): the workflow sample.yml - gate -> buy -> assemble -> send, and book.
Read as text; never started. GitHub's own behaviour (always() after a cancel, artifacts across attempts) is NOT CHECKED here."""
import os, shutil, subprocess, sys
import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_YML = os.path.join(ROOT, ".github", "workflows", "sample.yml")
GATE_KEYS = {"SHEET_ID", "G_CLIENT_ID", "G_CLIENT_KEY", "G_REFRESH"}
BUY_KEYS = {"FAL_KEY", "GEMINI_KEY"}
SEND_KEYS = {"G_CLIENT_ID", "G_CLIENT_KEY", "G_REFRESH_DRIVE"}
PIP = 'pip install -q "requests>=2.31,<3" "numpy>=1.26,<2.1" "pillow>=10,<13"'
PIP = PIP + ' --constraint=constraints.txt || { echo "::warning::the exact versions did not install, the newest inside our bounds are taken"; ' + PIP + " ; }"      # 1 Jan 2027: the proven versions, and a way out when one of them is withdrawn (tests/test_lock_1jan.py)
SHA, ONE = "${{ github.sha }}", "github.run_attempt == '1'"


def _y(): return yaml.safe_load(open(SAMPLE_YML, encoding="utf-8"))
def _keys(env): return {k for k, v in (env or {}).items() if str(v).startswith("${{ secrets.")}
def _uses(job, action): return [s for s in job["steps"] if str(s.get("uses", "")).startswith(action)]
def _step(job, name): return [s for s in job["steps"] if s.get("id") == name]


def test_the_sample_workflow_has_no_inputs_and_five_jobs():
    from whatifs import machine_time as MT
    y = _y(); on = y.get("on", y.get(True)); j = y["jobs"]
    assert y["name"] == "Sample" and on == {"workflow_dispatch": None}, on                     # started by hand only; the card names the step
    assert y["permissions"] == {} and y["concurrency"] == {"group": "sample", "cancel-in-progress": False} and "env" not in y
    assert list(j) == ["gate", "buy", "book", "assemble", "send"] and "needs" not in j["gate"] and "if" not in j["gate"]
    assert j["buy"]["needs"] == "gate" and j["buy"]["if"] == "needs.gate.outputs.ok == 'true'"
    assert {n: j[n]["needs"] for n in ("book", "assemble", "send")} == {"book": ["gate", "buy"], "assemble": ["gate", "buy", "book"], "send": ["gate", "assemble"]}
    ok = "always() && needs.gate.outputs.ok == 'true'"
    assert j["book"]["if"] == ok and j["assemble"]["if"] == ok + " && needs.book.result == 'success' && needs.gate.outputs.locked != 'true'"      # N7: the rows are in his Sheet before any branch code runs
    assert j["send"]["if"] == ok + " && needs.gate.outputs.step != 'r1s1' && needs.gate.outputs.locked != 'true'"                          # S3: run 1's stage 1 sends nothing to his Drive
    assert {n: (j[n]["runs-on"], j[n]["timeout-minutes"]) for n in j} == {"gate": ("ubuntu-slim", 10), "buy": ("ubuntu-latest", 60), "assemble": ("ubuntu-latest", 45),
                                                                         "send": ("ubuntu-slim", 10), "book": ("ubuntu-slim", 10)}
    assert {MT.klass("Sample", n) for n in j} == {"base"}                                      # machine_time.py:47-51: base time, never a video's
    assert j["gate"]["outputs"] == {"ok": "${{ steps.ok.outputs.ok }}", "step": "${{ steps.gate.outputs.step }}", "prev": "${{ steps.gate.outputs.prev }}", "locked": "${{ steps.gate.outputs.locked }}"}
    runs = {n: " ".join(str(s.get("run", "")) for s in j[n]["steps"]) for n in j}
    assert "python -m whatifs.samples gate branch" in runs["gate"] and "python -m whatifs.samples buy gate prev out" in runs["buy"]
    assert "python -m whatifs.samples send full" in runs["send"] and "python -m whatifs.samples book ledger/ledger.json" in runs["book"]
    assert "tools/sample_maker.py" in runs["assemble"] and "whatifs" not in runs["assemble"]


def test_the_keys_sit_on_one_step_each():
    """N3: no job-level env anywhere; gate, buy, send and book hold their keys on their one python step (not even on the pip step); assemble none."""
    j = _y()["jobs"]; txt = open(SAMPLE_YML, encoding="utf-8").read()
    assert not [n for n in j if "env" in j[n]]
    for n, want in (("gate", GATE_KEYS), ("buy", BUY_KEYS), ("send", SEND_KEYS), ("book", GATE_KEYS)):
        keyed = [s for s in j[n]["steps"] if s.get("env") and s.get("id") != "box"]      # box (28 Dec 2026): the job's own token, no key of a seller - tests/test_locked_voices_28dec.py
        assert len(keyed) == 1 and keyed[0]["id"] == n and _keys(keyed[0]["env"]) == want, (n, keyed)
        assert keyed[0]["run"].startswith("python -m whatifs.samples " + n) and "pip" not in keyed[0]["run"] and "\n" not in keyed[0]["run"].strip(), n
        assert set(keyed[0]["env"]) == want | ({"GH_TOKEN"} if n in ("gate", "book") else set()), n
    assert _step(j["gate"], "gate")[0]["env"]["GH_TOKEN"] == _step(j["book"], "book")[0]["env"]["GH_TOKEN"] == "${{ github.token }}"
    assert not [s for s in j["assemble"]["steps"] if s.get("env")] and "secrets." not in yaml.safe_dump(j["assemble"]) and "github.token" not in yaml.safe_dump(j["assemble"])
    import re
    assert set(re.findall(r"secrets\.([A-Z_]+)", txt)) == GATE_KEYS | BUY_KEYS | SEND_KEYS and txt.count("github.token") == 3 and _step(j["buy"], "box")[0]["env"] == {"GH_TOKEN": "${{ github.token }}"}
    for bad in ("WA_", "META_", "CF_", "OWNER_", "GH_MERGE_TOKEN", "ANTHROPIC_KEY", "AA_API_KEY", "GH_ACTIONS_TOKEN", "github.repository"):
        assert bad not in txt, bad                                                                # tests/test_v11_audit.py:12-21 keys off GH_REPO


def test_every_job_token_is_cut():
    j = _y()["jobs"]
    assert j["gate"]["permissions"] == j["book"]["permissions"] == {"contents": "read", "actions": "read"}
    assert j["buy"]["permissions"] == j["assemble"]["permissions"] == j["send"]["permissions"] == {"contents": "read"}
    co = [(n, s) for n in j for s in _uses(j[n], "actions/checkout")]
    assert all((s.get("with") or {}).get("persist-credentials") is False for _n, s in co), co
    assert [(n, (s.get("with") or {}).get("ref")) for n, s in co] == [("gate", "main"), ("gate", SHA), ("buy", "main"), ("book", "main"), ("assemble", SHA), ("send", "main")]
    br = _uses(j["gate"], "actions/checkout")[1]["with"]
    assert br["path"] == "branch" and br["sparse-checkout"].split() == ["samples/card.json", ".github/workflows/sample.yml"] and br["sparse-checkout-cone-mode"] is False


def test_buy_runs_mains_code_on_attempt_1_only():
    """R13 (2): the buying is main's code - BUY checks out main only, buys on the first attempt only, ONE step holds the keys; ASSEMBLE runs the branch with no key."""
    j = _y()["jobs"]; b, a = j["buy"], j["assemble"]; st = b["steps"]
    assert SHA not in yaml.safe_dump(b) and "github.sha" not in yaml.safe_dump(b) and len(_uses(b, "actions/checkout")) == 1
    buy = _step(b, "buy"); assert len(buy) == 1; buy = buy[0]
    assert buy["name"] == "buy" and buy["if"] == ONE and buy["run"] == "python -m whatifs.samples buy gate prev out" and "continue-on-error" not in buy
    assert buy["env"] == {k: "${{ secrets.%s }}" % k for k in BUY_KEYS}
    downs = _uses(b, "actions/download-artifact")
    assert [(d["with"]["name"], d["with"]["path"], d["if"]) for d in downs] == [("sample-gate-1", "gate", ONE),
                                                                                 ("sample-prev", "prev", ONE + " && needs.gate.outputs.prev == 'true'")]
    i = st.index; ups = [u for u in _uses(b, "actions/upload-artifact") if u["with"]["name"] != "sample-lock"]
    assert max(i(d) for d in downs) < i(buy) < min(i(u) for u in ups) and [s["run"] for s in st if "pip install" in str(s.get("run", ""))] == [PIP]
    assert not [s for s in st if s.get("uses") == "./.github/actions/ffmpeg" or "fonts" in str(s.get("run", ""))]      # BUY makes nothing: it only buys
    co = _uses(a, "actions/checkout"); assert len(co) == 1 and co[0]["with"]["ref"] == SHA
    heavy = [s for s in a["steps"] if s.get("uses") == "./.github/actions/ffmpeg" or str(s.get("uses", "")).startswith("actions/cache") or "fonts" in str(s.get("run", ""))]
    assert len(heavy) == 3 and all(s["if"] == "needs.gate.outputs.step != 'r1s1'" for s in heavy), heavy
    mk = [s for s in a["steps"] if "tools/sample_maker.py" in str(s.get("run", ""))]; assert len(mk) == 1 and "env" not in mk[0]
    for n in j:
        assert all(PIP == s["run"] for s in j[n]["steps"] if "pip install" in str(s.get("run", ""))), n          # tests/test_v12_b0b.py:193-215


def test_artifacts_and_retention():
    j = _y()["jobs"]
    ups = {(n, s["with"]["name"]): s for n in j for s in _uses(j[n], "actions/upload-artifact")}
    assert {k: v["with"]["retention-days"] for k, v in ups.items()} == {("gate", "sample-prev"): 1, ("gate", "sample-gate-${{ github.run_attempt }}"): 90,
                                                                       ("buy", "sample-lock"): 1, ("buy", "sample-ledger-${{ github.run_attempt }}"): 90, ("buy", "sample-bought"): 3,
                                                                       ("assemble", "sample-small"): 3, ("assemble", "sample-full"): 3}
    assert all(s["uses"] == "actions/upload-artifact@v6" for s in ups.values())
    later = {k: v for k, v in ups.items() if k[0] in ("buy", "assemble") and k[1] != "sample-lock"}
    assert {k: v["with"]["path"] for k, v in later.items()} == {("buy", "sample-ledger-${{ github.run_attempt }}"): "out/ledger/", ("buy", "sample-bought"): "out/bought/",
                                                                ("assemble", "sample-small"): "out/small/", ("assemble", "sample-full"): "out/full/"}
    assert all(v["if"] == "always()" and v["with"]["if-no-files-found"] == "ignore" for v in later.values())      # S2: kept after a failure, and nothing to keep is no fault
    gu = ups[("gate", "sample-gate-${{ github.run_attempt }}")]
    assert gu["with"]["path"].split() == ["out/gate.json", "out/card.json"]                     # the gate's figures and its copy of the card: BUY reads that copy
    g = j["gate"]["steps"]; gate_up = g.index(gu)
    assert gu["if"] == "steps.gate.outputs.go == 'true'" and ups[("gate", "sample-prev")]["if"] == "steps.gate.outputs.go == 'true' && steps.gate.outputs.prev == 'true'"
    assert g[-1]["id"] == "ok" and g[-1]["if"] == "steps.gate.outputs.go == 'true'" and gate_up == len(g) - 2 and g[-1]["run"] == 'echo "ok=true" >> "$GITHUB_OUTPUT"'
    downs = {(n, s["with"]["name"]): s for n in j for s in _uses(j[n], "actions/download-artifact")}
    assert set(downs) == {("buy", "sample-gate-1"), ("buy", "sample-prev"), ("assemble", "sample-bought"), ("assemble", "sample-prev"), ("send", "sample-full"),
                          ("book", "sample-ledger-1")}                                         # S1: BOOK takes attempt 1's ledger by its literal name - a re-run books it
    assert all(s["uses"] == "actions/download-artifact@v7" for s in downs.values()) and not [k for k in downs if "run_attempt" in k[1]]
    assert not [s for n in j for s in j[n]["steps"] if "continue-on-error" in s]                  # S6: nothing bought, or not fetched, is a red run
    assert "if" not in downs[("assemble", "sample-bought")] and downs[("assemble", "sample-prev")]["if"] == "needs.gate.outputs.prev == 'true'"
    assert {k: v["with"]["path"] for k, v in downs.items() if k[0] in ("assemble", "send", "book")} == {
        ("assemble", "sample-bought"): "bought", ("assemble", "sample-prev"): "prev", ("send", "sample-full"): "full", ("book", "sample-ledger-1"): "ledger"}


def test_without_an_assembler_the_bought_files_go_as_they_are(tmp_path):
    """R13 (4): a run whose branch has no tools/sample_maker.py still sends the bought files under their own clear names (for_owner.json lists them)."""
    bash = shutil.which("bash")
    if not bash: pytest.skip("no bash on this machine")
    run = [s for s in _y()["jobs"]["assemble"]["steps"] if "tools/sample_maker.py" in str(s.get("run", ""))][0]["run"]
    (tmp_path / "bought").mkdir(); (tmp_path / "bought" / "V1.fig1.png").write_bytes(b"P"); (tmp_path / "bought" / "voice.el1.wav").write_bytes(b"W")
    (tmp_path / "bought" / "voice.el1.json").write_text("[]")
    env = dict(os.environ, PATH=os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", ""))
    p = subprocess.run([bash, "-e", "-c", run], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr[-2000:]
    import json
    assert sorted(os.listdir(tmp_path / "out" / "full")) == ["V1.fig1.png", "for_owner.json", "voice.el1.json", "voice.el1.wav"]
    assert json.loads((tmp_path / "out" / "full" / "for_owner.json").read_text()) == ["V1.fig1.png", "voice.el1.wav"]


def test_an_empty_bought_folder_is_a_red_assemble(tmp_path):
    """S6: a run that bought nothing (or whose files did not arrive) never ends green with "sent 0 private file(s)": the assembler step fails."""
    bash = shutil.which("bash")
    if not bash: pytest.skip("no bash on this machine")
    run = [s for s in _y()["jobs"]["assemble"]["steps"] if "tools/sample_maker.py" in str(s.get("run", ""))][0]["run"]
    (tmp_path / "bought").mkdir()
    env = dict(os.environ, PATH=os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", ""))
    p = subprocess.run([bash, "-e", "-c", run], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60)
    assert p.returncode != 0 and not (tmp_path / "out" / "full" / "for_owner.json").exists(), (p.returncode, p.stderr[-500:])
