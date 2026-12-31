"""U3Q-319 (DEFERRED_TRIAGE 319; LAUNCH_PACK R1-109, CR-4-2 owed line): when Meta refuses the one template, WhatsApp is silent outside the 24-hour
window - nothing said so. A refused template is now a WA_Outbox row "refused_template" and the dashboard's Health says it, with its time, for 48 hours."""
import datetime as dt
from whatifs import core, wa as WA, dash as DS


def _refusing(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("WA_LAST_INBOUND_AT", "")                   # outside the window: only the template may go
    monkeypatch.setattr(WA, "_wire", lambda body: "")                                      # Meta answers with an error: no message id


def test_a_refused_template_is_kept_and_said_on_the_dashboard(monkeypatch, setting):
    _refusing(monkeypatch, setting)
    assert DS._health()["wa_refused"] == ""
    assert WA.send_open(WA.OPEN_LABELS["alarm"], "Set-up test: the one template, sent once.", "OPEN|menu", kind="alarm") == ""
    rows = core.store().rows("WA_Outbox")
    assert [(r["status"], r["kind"], r["wamid"]) for r in rows] == [("refused_template", "alarm", "")], rows
    said = DS._health()["wa_refused"]
    from whatifs import notify as _NT      # JOIN3 P3 (his item 638): the last refusal in his time (was "<ts> UTC")
    assert said == ("WhatsApp: Meta refused the message template 1 time in 48 hours, the last at " + _NT.his_time(rows[-1]["ts"]) +
                    ". Outside the 24-hour window WhatsApp is silent - the e-mail and this dashboard carry every alarm."), said
    WA.send_open(WA.OPEN_LABELS["needs"], "Needs you: 1 decision.", "OPEN|needs", kind="needs")
    assert " 2 times in 48 hours" in DS._health()["wa_refused"]


def test_a_template_that_went_and_a_refused_free_text_are_not_a_refused_template(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("WA_LAST_INBOUND_AT", "")
    assert WA.send_open(WA.OPEN_LABELS["alarm"], "x", "OPEN|menu", kind="alarm").startswith("wamid.")      # the stand-in takes it
    assert WA.send_text("free text outside the window", kind="alarm") == ""                                  # refused_window, as before
    assert [r["status"] for r in core.store().rows("WA_Outbox")] == ["refused_window"] and DS._health()["wa_refused"] == ""


def test_a_refusal_older_than_48_hours_is_no_longer_said(monkeypatch, setting):
    _refusing(monkeypatch, setting)
    old = core.iso(core.now_utc() - dt.timedelta(hours=49))
    core.store().append("WA_Outbox", [{"ts": old, "wamid": "", "action_id": "", "kind": "alarm", "status": "refused_template"}])
    assert DS._health()["wa_refused"] == ""


def test_the_controls_tab_shows_the_refusal(monkeypatch, setting, tmp_path):
    from tests.test_v12_owner_face import _full, _render
    s = _full(monkeypatch, setting)
    s["health"] = {"expiring": [], "last_runs": [], "read": "ok", "note": "", "expiry_read": True, "wa_refused": "WhatsApp: Meta refused the message template 1 time in 48 hours."}
    d = _render(s, tmp_path, "refused"); ctl = d["more"] + d["settled"]      # JOB 23 Part 2: health is under Settled (More on the older page)
    assert "WhatsApp: Meta refused the message template 1 time in 48 hours." in ctl and 'tag neg">Refused<' in ctl, ctl[-900:]
