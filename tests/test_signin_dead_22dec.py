"""G2 step 5 (22 Dec 2026), break 2 of the test life: the whole Google sign-in ends. Every job dies at its first Sheet read, long before the pre-flight
check that holds the alarm which needs no Google - so nothing was made, posted or said, for ever. The job itself now sends that alarm as it dies."""
import json, sys
import pytest
from tests.test_v12_drift import _FakeKV
from whatifs import cli, core, dash as D, manage as MG, notify as NT, wa as WA

DEAD = 'Google sign-in failed (400): {"error": "invalid_grant", "error_description": "Token has been expired or revoked."}'


@pytest.fixture
def dead(monkeypatch):
    """Google refuses the sign-in: no Setting and no tab can be read or written; WhatsApp's wire and the dashboard's store are stand-ins."""
    w = type("W", (), {})(); w.kv = _FakeKV({"alarms": [], "docket": []}); w.sent = []; w.err = core.GoogleSignInDead(DEAD)
    monkeypatch.setattr(core, "_settings_cache", None, raising=False)
    monkeypatch.setattr(D, "_kv", lambda: w.kv); monkeypatch.setattr(NT, "_OOB_SENT", set()); monkeypatch.setattr(core, "_logbuf", [])
    monkeypatch.setattr(WA, "wire_raw", lambda version, body: w.sent.append(body["template"]["components"][0]["parameters"][1]["text"]) or "wamid.OOB")
    def boom(*a, **k): raise w.err
    for mod, attr in ((MG, "tick"), (MG, "paused"), (core, "settings"), (core, "store"), (NT, "store"), (NT, "S")): monkeypatch.setattr(mod, attr, boom)
    monkeypatch.setattr(sys, "argv", ["cli", "tick"])
    return w


def test_a_job_that_dies_of_the_dead_sign_in_tells_him_without_google_once_a_day(dead):
    with pytest.raises(core.GoogleSignInDead): cli.main()                      # the job is still red
    assert len(dead.sent) == 1 and "Google sign-in is dead" in dead.sent[0] and "Google Sign-in (one time)" in dead.sent[0], dead.sent      # what to press, in GitHub's own words
    assert json.loads(dead.kv.d["snapshot"])["alarms"][0]["id"] == "OOB-google_signin_dead"
    NT._OOB_SENT.clear()                                                        # the next job of the day is another machine: the key in KV holds it
    with pytest.raises(core.GoogleSignInDead): cli.main()
    assert len(dead.sent) == 1


@pytest.mark.parametrize("err", [RuntimeError("Google sign-in failed (500): backend_error"), KeyError("x")])
def test_any_other_crash_is_no_dead_sign_in(dead, err):
    dead.err = err
    with pytest.raises(type(err)): cli.main()
    assert dead.sent == [] and "alarm_oob:google_signin_dead" not in dead.kv.d


def test_the_alarm_never_hides_the_first_error(dead, monkeypatch):
    monkeypatch.setattr(NT, "out_of_band", lambda *a, **k: 1 / 0)
    with pytest.raises(core.GoogleSignInDead): cli.main()


def test_a_job_without_the_once_a_day_key_leaves_it_to_the_tick(dead, monkeypatch):
    """The life of 22 Dec 2026: preprod.yml, brief.yml and special.yml's first job hold no key of the dashboard's store, so each of them would say it again,
    about eight times a day. The tick runs every day and says it."""
    monkeypatch.setattr(D, "_kv", lambda: None); monkeypatch.setattr(sys, "argv", ["cli", "preprod"])
    from whatifs import preprod as PP; monkeypatch.setattr(PP, "run", lambda *a, **k: (_ for _ in ()).throw(dead.err))
    with pytest.raises(core.GoogleSignInDead): cli.main()
    assert dead.sent == []
    monkeypatch.setattr(sys, "argv", ["cli", "tick"])
    with pytest.raises(core.GoogleSignInDead): cli.main()
    assert len(dead.sent) == 1


def _day(monkeypatch, day):
    """One job that dies on that day, on a machine of its own (nothing remembered in the process)."""
    import datetime as dt
    monkeypatch.setattr(NT, "now_utc", lambda: dt.datetime.fromisoformat(f"{day}T09:00:00+00:00")); NT._OOB_SENT.clear()
    with pytest.raises(core.GoogleSignInDead): cli.main()


def test_the_dead_sign_in_is_said_on_the_first_day_and_then_every_third_day(dead, monkeypatch):
    """TROUBLES 2 (23 Dec 2026): one message a day for weeks is a message he stops reading."""
    said = []
    for d in ("2026-12-31", "2027-01-01", "2027-01-02", "2027-01-03", "2027-01-04", "2027-01-05", "2027-01-06"):
        n = len(dead.sent); _day(monkeypatch, d); said += [d] * (len(dead.sent) - n)
    assert said == ["2026-12-31", "2027-01-03", "2027-01-06"], said


def test_a_sign_in_that_healed_and_ended_again_is_said_at_once(dead, monkeypatch):
    """The dashboard's next good page takes the alarm off: with it gone, a new end is a new first day."""
    _day(monkeypatch, "2026-12-31"); assert len(dead.sent) == 1
    dead.kv.d["snapshot"] = json.dumps({"alarms": []})                          # a good job published the page: the sign-in was made again
    _day(monkeypatch, "2027-01-01"); assert len(dead.sent) == 2
