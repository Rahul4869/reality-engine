"""v12 V4c step 4 (RULINGS_U3ab NR4, F8): the script doctor's two call sites reached by a REAL run, not by a source pin - a script written inside a whole fake
production (SERIAL-LONG: a whole production, run alone as the coordinator's TEST row) and a pre-production draft. The recorder returns its input, so the run goes on as it did."""
from whatifs import core, doctor as DOC, hooks as HOOKS, episode as EP, preview as PV
from tests.test_v12_floor import _start_e2e

PROD_ID = "EP209901050900"          # an id no other test file uses


def test_the_doctor_reads_a_script_written_in_production(monkeypatch, setting):
    """No adopted preview, so `_stage_plan` writes the script itself: the doctor is called once with the produced id, before the first hook gate."""
    from tests import test_v12_opening_e2e as E2E
    _start_e2e(monkeypatch, setting)
    seen = []
    monkeypatch.setattr(DOC, "run", lambda script, ep="", playbook="", now=None: seen.append((str(ep), script)) or script)
    real = HOOKS.run_hooks
    def hooks_spy(*a, **k): seen.append(("HOOKS", None)); return real(*a, **k)
    monkeypatch.setattr(HOOKS, "run_hooks", hooks_spy)
    r = EP.produce(E2E._slot(10), episode_id=PROD_ID); assert r.get("ok"), r
    doc = [x for x in seen if x[0] != "HOOKS"]
    assert len(doc) == 1 and doc[0][0] == PROD_ID, seen
    assert seen[0][0] == PROD_ID and any(x[0] == "HOOKS" for x in seen[1:]), seen


def test_the_doctor_reads_a_preproduction_draft(monkeypatch):
    """The pre-production draft is read once, under its DRAFT id; the draft the run saved holds the text the doctor returned."""
    core.set_setting("PREPROD_ON", "TRUE"); core.set_setting("ORG_SINCE", "2026-01-01T00:00:00Z")
    seen = []
    monkeypatch.setattr(DOC, "run", lambda script, ep="", playbook="", now=None: seen.append((str(ep), script)) or script)
    out = PV.run(mode="preprod"); assert out["ok"], out
    assert len(seen) == 1 and seen[0][0].startswith("DRAFT"), seen
    rows = [r for r in core.store().rows("Script_Previews") if r.get("draft_id") == out["draft"]]; assert len(rows) == 1
    assert PV._unpack(rows[0]["room_json"])["room"]["script"]["script"] == seen[0][1]
