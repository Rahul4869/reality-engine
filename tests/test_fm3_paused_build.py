"""Mend 3 of 5 before the Resume (desk, 22 Dec 2026; point 3 of the read of pull request 56): the paused tick calls machine_time.each_tick, and it started a
paid build of his that had waited for machine time. No keys, no network."""
import json
import pytest
from whatifs import builds as BLD, core, machine_time as MT, manage as MG
from tests.test_pr10_machine_time import _open, _rows

ORDER = {"spec": "make the title bigger", "kind": "tweak"}


@pytest.mark.parametrize("pause", ["on", "until a date", "unread"])
def test_his_pause_keeps_an_order_that_waited_for_machine_time_and_his_resume_starts_it_once(monkeypatch, setting, pause):
    went = []; monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": went.append((wf, inputs)) or True)
    second = dict(ORDER, spec="and its colour"); _open(setting); core.set_setting("MACHINE_HELD_BUILDS", json.dumps([ORDER, second])); real = MG.paused
    if pause == "on": setting("PAUSED", "TRUE")
    elif pause == "until a date": setting("PAUSED_UNTIL", "2099-01-01T00:00:00Z")
    else: monkeypatch.setattr(MG, "paused", lambda: (_ for _ in ()).throw(RuntimeError("Sheets busy after retries")))
    MT.each_tick(); MT.each_tick()
    assert went == [] and json.loads(core.S("MACHINE_HELD_BUILDS")) == [ORDER, second]                 # RED: a paid build in his pause. Nothing bought, and nothing of his lost
    monkeypatch.setattr(MG, "paused", real); setting("PAUSED", "FALSE"); setting("PAUSED_UNTIL", "")
    MT.each_tick(); assert went == [("claude-build.yml", ORDER)] and json.loads(core.S("MACHINE_HELD_BUILDS")) == [second]      # one a tick, as before
    MT.each_tick(); MT.each_tick(); assert [i for _w, i in went] == [ORDER, second] and json.loads(core.S("MACHINE_HELD_BUILDS")) == []


def test_a_pause_he_tapped_after_this_run_began_is_seen(monkeypatch, setting):
    """The cell is read from his Sheet at that moment, never from the copy this run read when it began."""
    went = []; monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: went.append(a) or True)
    _open(setting); core.set_setting("MACHINE_HELD_BUILDS", json.dumps([ORDER])); core.settings(refresh=True)
    kept = dict(core.settings()); core.store().update("Settings", "key", "PAUSED", {"value": "TRUE"})
    if not any(r.get("key") == "PAUSED" for r in core.store().rows("Settings")): core.store().append("Settings", [{"key": "PAUSED", "value": "TRUE"}])
    core._settings_cache = kept; assert MG.paused() is False                                             # this run's own copy still says: running
    MT.each_tick(); assert went == [] and json.loads(core.S("MACHINE_HELD_BUILDS")) == [ORDER]
