"""Job 26 T17 (F61): a "now" message says only what happened - a mail that did not go is not stamped delivered, does not fill the daily cap,
and its row stays OPEN on his dashboard. Run with TWO_SCREENS_ON TRUE, as production. Fake mode."""
from whatifs import core, notify as NT, publish as PUB, wa as WA


def _row(kind="contract_hold"):      # a kind that still starts a message of its own under the law of few messages (1 Jan 2027); build_wait stands on the dashboard alone
    aid = NT._new_id()
    row = {"id": aid, "created": core.iso(), "tier": "now", "kind": kind, "episode_id": "", "text": f"A {kind} row.", "buttons": "[]", "default_action": "",
           "expires_at": "", "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": "", "dedupe_key": f"{kind}|{aid}", "urgent": ""}
    core.store().append("Owner_Actions", [row]); return row


def _get(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)


def _setup(setting, monkeypatch, mail_ok):
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(NT, "in_quiet_hours", lambda *a, **k: False)
    calls = []; monkeypatch.setattr(WA, "send_action", lambda row: "")      # WhatsApp takes nothing: the mail is the road
    monkeypatch.setattr(PUB, "email", lambda *a, **k: calls.append(a) or mail_ok)
    return calls


def test_a_failed_mail_is_not_stamped_delivered(setting, monkeypatch):
    _setup(setting, monkeypatch, False)
    r = _row(); assert NT._deliver_now(r) is False
    got = _get(r["id"])
    assert (got["status"], got["delivered_at"], got["channel"]) == ("OPEN", "", "dashboard"), got
    _setup(setting, monkeypatch, True)                                                    # guard: a mail that went is stamped as before
    r2 = _row(); assert NT._deliver_now(r2) is True
    got = _get(r2["id"]); assert got["status"] == "OPEN" and got["channel"] == "email" and got["delivered_at"]


def test_a_failed_mail_does_not_fill_the_daily_cap(setting, monkeypatch):
    calls = _setup(setting, monkeypatch, False); setting("NOTIFY_NOW_MAX_PER_DAY", "2")
    rows = [_row() for _ in range(3)]
    for r in rows: NT._deliver_now(r)
    assert len(calls) == 3, calls                                                         # the third is still tried
    assert all(_get(r["id"])["status"] == "OPEN" for r in rows)


def test_a_dashboard_only_row_is_never_parked(setting, monkeypatch):
    _setup(setting, monkeypatch, False); setting("NOTIFY_NOW_MAX_PER_DAY", "1")
    for _ in range(3):
        r = _row(); NT._deliver_now(r)
        assert _get(r["id"])["status"] == "OPEN"                                          # never QUEUED by a mail that did not go
        assert any(x["id"] == r["id"] for x in NT.open_rows())                            # it stands on his dashboard


def test_an_alarm_still_goes_by_alarm_and_alarm_retry(setting, monkeypatch):
    _setup(setting, monkeypatch, True)
    def no(row): raise AssertionError("an alarm never reaches _deliver_now")
    monkeypatch.setattr(NT, "_deliver_now", no)
    aid = NT.send("pipeline_stop", "Production stopped: a planted alarm.", tier="now", dedupe_key="pipeline_stop|t17")
    got = _get(aid); assert got["kind"] == "pipeline_stop" and got["status"] == "OPEN"
    import inspect
    assert "_deliver_now" not in inspect.getsource(NT._alarm)
