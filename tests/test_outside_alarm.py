"""OUTSIDE 1 and 2 (22 Dec 2026, NO_HANDS row 25): the alarm that lives outside GitHub (mission_control/worker.js) - its own tests run here by name, so a
break run sees a break of the Worker; what it reads from the pipeline (the snapshot's pause) and what it copies from the code (the ONE template) stay equal;
every key it reads has its line in the owner's steps."""
import datetime as dt, os, re, shutil, subprocess
import pytest
from whatifs import core, dash as D, wa as WA

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _read(*p): return open(os.path.join(ROOT, *p), encoding="utf-8").read()


def test_the_workers_own_alarm_tests_pass():
    if not shutil.which("node"): pytest.skip("node not installed")
    r = subprocess.run(["node", "--test", "--test-reporter=tap", "--test-name-pattern", "OUTSIDE 1", "mission_control/test_worker.mjs"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0 and re.search(r"(?m)^# pass 12$", r.stdout), r.stdout[-3000:]


def test_the_snapshot_tells_a_pause_for_good_from_one_with_an_end(setting):
    """The Worker is quiet only while he paused for good: a pause that ends by itself carries its end, one of his own (PAUSED) carries none."""
    until = core.iso(core.now_utc() + dt.timedelta(days=5))
    assert D.build_snapshot()["engine"]["paused_until"] == ""
    setting("PAUSED_UNTIL", until); e = D.build_snapshot()["engine"]; assert (e["status"], e["paused_until"]) == ("paused", until)
    setting("PAUSED", "TRUE"); e = D.build_snapshot()["engine"]; assert (e["status"], e["paused_until"]) == ("paused", "")
    setting("PAUSED", "FALSE"); setting("PAUSED_UNTIL", "2020-01-01T00:00:00Z"); e = D.build_snapshot()["engine"]; assert (e["status"], e["paused_until"]) == ("running", "")


def test_the_worker_sends_the_one_template_as_the_pipeline_does():
    js = _read("mission_control", "worker.js"); d = {k: core.DEFAULTS[k][0] for k in ("WA_GRAPH_VERSION", "WA_OPEN_TEMPLATE", "WA_TEMPLATE_LANG")}
    assert f"graph.facebook.com/{d['WA_GRAPH_VERSION']}/" in js and f'name: "{d["WA_OPEN_TEMPLATE"]}"' in js and f'language: {{ code: "{d["WA_TEMPLATE_LANG"]}" }}' in js
    assert WA.open_template()["components"][0]["text"].count("{{") == 2 and js.count('{ type: "text", text') == 2      # two places in the template, two filled


def test_every_key_the_worker_reads_is_in_the_owners_steps():
    """OUTSIDE 2: the Worker reaches Cloudflare by his hand only (no workflow deploys it), so a key it reads and no paper names is a dead alarm."""
    js, paper = _read("mission_control", "worker.js"), _read("mission_control", "MISSION_CONTROL_BUILD_AND_DEPLOY.md")
    head = js.split("*/", 1)[0]; keys = set(re.findall(r"env\.([A-Z][A-Z_]+)", js))
    assert "WA_TOKEN" in keys
    for k in keys: assert k in paper, k
    for k in keys - {"RE_KV"} - {k for k in keys if k.startswith("WATCHDOG_")}: assert k in head, k
    for f in os.listdir(os.path.join(ROOT, ".github", "workflows")): assert "wrangler" not in _read(".github", "workflows", f) and "workers/scripts" not in _read(".github", "workflows", f), f
    steps = paper.split("## Amendment OUTSIDE", 1)[1]
    for word in ("re-relay", "Edit code", "Deploy", "WA_TOKEN", "Settings", "Variables and Secrets", "*/10 * * * *", "The alarm outside GitHub is on"): assert word in steps, word


def test_a_dead_whatsapp_key_names_both_places_it_is_typed_in(monkeypatch):
    """The Worker holds its own copy of WA_TOKEN: a card that sends him to GitHub alone would leave the outside alarm with a dead key, silently."""
    from whatifs import drift as DR
    monkeypatch.setenv("WA_TOKEN", "x"); monkeypatch.setenv("META_TOKEN", "y")
    how, why = DR.probe_tokens(("WA_TOKEN", "META_TOKEN"), meta=lambda t: (200, {"is_valid": False}))
    wa_, other = why.split("; META_TOKEN"); assert how == "changed" and "Cloudflare" in wa_ and "re-relay" in wa_ and "Cloudflare" not in other
