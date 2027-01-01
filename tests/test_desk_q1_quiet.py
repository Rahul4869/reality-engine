"""DESK Q1 (22 Dec 2026; his items 570, 638): ONE MATTER, ONE MESSAGE. On 21 Dec 2026, 16:10 to 20:31 UTC, twelve WhatsApp alarms were sent while he
had the pipeline paused - one matter (the watchdog "has not run", which is what a pause does) under four keys, one a day, each pushed again at every
tick because Meta marked every push "failed". The twelve are replayed here from their times and rows; the real alarms are proved to still arrive."""
import datetime as dt, json
import pytest, time_machine
from whatifs import core, manage as MG, notify as NT, settle as SETTLE, wa as WA
from whatifs.org import runner as RUN
from tests.test_v12_owner import _alarms_told, _mailbox, _row, _window, _wire

STOPPED = "2026-12-17T17:40:00Z"                    # the watchdog's last pass before the pause
FIRED = [("A1", "2026-12-18T16:06:25Z", 22), ("A2", "2026-12-19T15:19:11Z", 46), ("A3", "2026-12-20T15:55:27Z", 70)]      # the daily job's alarm of 18, 19 and 20 Dec
DAILY_21 = "2026-12-21T19:32:59Z"                   # ... and of 21 Dec
BEFORE = [("A1", "2026-12-18T16:06:28Z"), ("A1", "2026-12-18T16:41:07Z"), ("A1", "2026-12-18T17:31:09Z"), ("A2", "2026-12-19T15:19:12Z"),
          ("A2", "2026-12-19T15:30:51Z"), ("A1", "2026-12-19T16:20:49Z"), ("A2", "2026-12-19T16:20:58Z"), ("A1", "2026-12-19T17:10:49Z"),
          ("A1", "2026-12-19T17:32:26Z"), ("A3", "2026-12-20T15:55:29Z"), ("A2", "2026-12-20T16:01:16Z"), ("A3", "2026-12-20T16:01:18Z"),
          ("A1", "2026-12-20T16:50:52Z"), ("A2", "2026-12-20T16:50:55Z"), ("A3", "2026-12-20T16:50:56Z"), ("A1", "2026-12-20T17:41:01Z"),
          ("A2", "2026-12-20T17:41:10Z"), ("A1", "2026-12-20T18:30:59Z")]                                                  # every push before that day, all "failed"
TICKS_21 = ["2026-12-21T16:10:53Z", "2026-12-21T17:00:52Z", "2026-12-21T17:50:55Z", "2026-12-21T18:41:01Z", "2026-12-21T18:50:20Z",
            "2026-12-21T19:40:47Z", "2026-12-21T20:31:06Z"]                                                                # the paused ticks of that evening
THE_12 = ["16:10 A2", "16:10 A3", "17:00 A1", "17:00 A2", "17:00 A3", "17:50 A1", "17:50 A2", "17:50 A3", "18:41 A1", "19:32 A4", "19:40 A4", "20:31 A4"]


def _words(h): return f"The organisation's deadline watchdog has not run for {h} hours. Memo deadlines are not being enforced until the tick job works again."


def _live(setting, monkeypatch, paused="TRUE"):
    """His cells of that week, the stand-in wire recorded, the window closed (every push is the template); returns (bodies, mails)."""
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("PAUSED", paused), ("ORG_ON", "TRUE"), ("PALACE_ON", "TRUE"), ("ORG_WATCHDOG_AT", STOPPED)): setting(k, v)
    bodies = _wire(monkeypatch); box = _mailbox(monkeypatch); _window(False); return bodies, box


def _refuse():
    """Meta takes a push and marks it "failed" a moment later: every row of the outbox, as it was."""
    for r in core.store().rows("WA_Outbox"):
        if r.get("wamid") and r.get("status") != "failed": core.store().update_where("WA_Outbox", {"wamid": r["wamid"], "action_id": r["action_id"]}, {"status": "failed"})


def _at(when): return time_machine.travel(core.parse_iso(when) if isinstance(when, str) else when, tick=False)


def _watchdogs(status=None): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "org_watchdog" and status in (None, r["status"])]


def test_the_twelve_alarms_of_21_december_are_not_sent(monkeypatch, setting):
    """The Sheet as it stood at 16:10 UTC on 21 Dec (three open alarms, eighteen refused pushes), then that evening's seven ticks and its daily job."""
    with _at(TICKS_21[0]):
        bodies, box = _live(setting, monkeypatch); setting("DIGEST_DAILY_SENT", "2026-12-21"); setting("NEEDS_SENT", "2026-12-21")      # both went earlier that day
        core.store().append("Owner_Actions", [{"id": a, "created": t, "tier": "now", "kind": "org_watchdog", "text": _words(h), "buttons": json.dumps([["Seen", "SEEN"]]), "status": "OPEN",
                                               "delivered_at": max(x for b, x in BEFORE if b == a), "dedupe_key": f"org_watchdog|{t[:10]}", "urgent": "TRUE", "count": 1,
                                               "last_at": t, "last_text": _words(h)} for a, t, h in FIRED])
        core.store().append("WA_Outbox", [{"ts": t, "wamid": f"wamid.OLD{i}", "action_id": a, "kind": "alarm", "status": "failed"} for i, (a, t) in enumerate(BEFORE)])
    name = {a: a for a, _t, _h in FIRED}
    for when in sorted(TICKS_21 + [DAILY_21]):
        with _at(when):
            if when == DAILY_21: RUN.daily_check()
            else: assert MG.tick() == {"action": "paused"}
            for r in _watchdogs(): name.setdefault(r["id"], "A4")
            _refuse()
    sent = [f"{r['ts'][11:16]} {name[r['action_id']]}" for r in _alarms_told()[len(BEFORE):]]
    assert sent == [], (sent == THE_12, sent)                                    # before the mend: (True, the twelve, one by one)
    assert bodies == [] and box == [] and _watchdogs("OPEN") == []               # nothing in his mailbox either, and the three that stood open have left
    assert {(r["channel"], r["answer"].split(": ")[0]) for r in _watchdogs()} == {("self", "closed by itself")}, _watchdogs()


def test_a_pause_of_many_days_opens_no_watchdog_alarm(monkeypatch, setting):
    """The watchdog runs inside the tick, after the point where a paused tick returns: in a pause its silence is no fault. Both pauses count - his
    PAUSED and a timed one (PAUSED_UNTIL)."""
    with _at(FIRED[0][1]): bodies, box = _live(setting, monkeypatch)
    for i, t in enumerate([x[1] for x in FIRED] + [DAILY_21]):
        with _at(t):
            if i == 2: setting("PAUSED", "FALSE"); setting("PAUSED_UNTIL", "2026-12-28T00:00:00Z")
            assert RUN.daily_check()["told"] is False
    assert _watchdogs() == [] and bodies == [] and box == []


@pytest.mark.parametrize("few", ["FALSE", "TRUE"])
def test_a_watchdog_that_really_stopped_is_told_after_a_day_as_one_matter(few, monkeypatch, setting):
    """Not paused: the alarm stands on the dashboard at once and is said when it still stands after a day (24 Dec 2026: it mostly heals by itself, and he got a push and an URGENT mail each time); the next days
    are counted on the same row, it leaves at the tick that sees the watchdog run again, and a later stop is a new row. Under the law of few messages (1 Jan 2027, as it ships) it stands on the dashboard alone, counted the same way."""
    setting("MESSAGES_FEW_ON", few); told = int(few == "FALSE")
    with _at(FIRED[0][1]):
        bodies, box = _live(setting, monkeypatch, paused="FALSE")
        assert RUN.daily_check()["told"] is True and len(_watchdogs("OPEN")) == 1 and bodies == [] and box == []      # the dashboard only
        assert NT.alarm_retry() == 0 and SETTLE.run() == 0 and bodies == [] and len(_watchdogs("OPEN")) == 1
    for n, (_a, t, _h) in enumerate(FIRED[1:], start=2):
        with _at(core.parse_iso(t) + dt.timedelta(hours=n)): RUN.daily_check(); NT.alarm_retry()
        rows = _watchdogs(); assert len(rows) == 1 and int(rows[0]["count"]) == n and len(box) == told and len(bodies) == told, rows      # one matter: one row, one mail, one push
    with _at("2026-12-21T16:10:53Z"):
        setting("ORG_WATCHDOG_AT", "2026-12-21T16:00:00Z"); assert SETTLE.run() == 1 and _watchdogs("OPEN") == [] and "the watchdog ran again" in _watchdogs()[0]["answer"]
    with _at("2026-12-22T16:10:53Z"): assert RUN.daily_check()["told"] is True and len(_watchdogs()) == 2 and len(_watchdogs("OPEN")) == 1 and len(bodies) == told


REAL = [k for k in NT.ALARM_KINDS if k != "org_watchdog"]
ONE_ROAD = ("kids_flag", "risk_gone", "input_unread")      # the law of few messages (1 Jan 2027, item 1882): WhatsApp, and the mail only when WhatsApp did not take it; the others stop the films and go by both
def test_what_whatsapp_could_not_deliver_in_a_pause_follows_by_mail_once(monkeypatch, setting):
    """Few messages (1 Jan 2027): a card that goes by one road and that Meta could not deliver is mailed by the next tick, a paused one too; then silent."""
    with _at("2026-12-21T16:10:53Z"):
        bodies, box = _live(setting, monkeypatch); a = NT.send("expiry", "planted: a key ends soon.", [["Done", "DONE"]], tier="now", default="it waits", dedupe_key="expiry|q1")
        assert _row(a)["channel"] == "whatsapp" and bodies and box == []; _refuse()
    for t in ("2026-12-21T17:00:52Z", "2026-12-21T17:50:55Z"):
        with _at(t): assert MG.tick() == {"action": "paused"} and len([m for m in box if "planted" in m]) == 1 and _row(a)["channel"] == "email", (box, _row(a))


def test_the_real_alarms_are_the_ones_he_must_have():
    assert {"kids_flag", "policy", "risk_lock", "risk_gone", "uploads_private", "money_stop", "pipeline_stop", "input_unread"} <= set(REAL)


@pytest.mark.parametrize("kind", REAL)
def test_a_real_alarm_in_a_pause_reaches_him_once_at_once(kind, monkeypatch, setting):
    """Money, policy, the channel's safety, a crash that stops videos: pushed in the minute they fire, and mailed too when the films stop, paused or not; then silent."""
    with _at("2026-12-21T16:10:53Z"):
        bodies, box = _live(setting, monkeypatch); a = NT.send(kind, f"planted: {kind} is real", dedupe_key=f"{kind}|q1")
        assert [r["action_id"] for r in _alarms_told()] == [a] and f"planted: {kind} is real" in json.dumps(bodies[0]) and len(box) == (kind not in ONE_ROAD), (bodies, box)
    with _at("2026-12-21T17:00:52Z"):                                                                        # the next paused tick, and the same matter fired again
        assert MG.tick() == {"action": "paused"} and _row(a)["status"] == "OPEN"
        assert NT.send(kind, f"planted: {kind} is real", dedupe_key=f"{kind}|q1") == a and len(_alarms_told()) == 1 and not [m for m in box[int(kind not in ONE_ROAD):] if "planted" in m], (box, _alarms_told())


def test_the_lost_sign_in_still_reaches_him_in_a_pause(monkeypatch, setting):
    """The Google sign-in is dead: the alarm that needs no Sheet goes at once, once a day, in a pause too."""
    _live(setting, monkeypatch); raw = []; monkeypatch.setattr(NT, "_OOB_SENT", set()); monkeypatch.setattr(WA, "wire_raw", lambda version, body: raw.append(body) or "wamid.OOB")
    assert NT.out_of_band("q1_signin", "The Google sign-in stopped working.", kv=None)["whatsapp"] is True and len(raw) == 1 and "sign-in stopped" in json.dumps(raw[0])
    assert NT.out_of_band("q1_signin", "The Google sign-in stopped working.", kv=None) is None and len(raw) == 1


THREE = (("money_stop", "The month's money is used."), ("policy", "YouTube changed a rule."), ("uploads_private", "Two uploads were kept private."))
def _three_untold(monkeypatch, setting):
    """Three real alarms WhatsApp did not take in the minute they fired."""
    bodies, _box = _live(setting, monkeypatch); ids = [NT.send(k, t, dedupe_key=f"{k}|q1") for k, t in THREE]
    assert len(bodies) == 3; _refuse(); return bodies, ids


def test_several_alarms_owed_in_one_tick_go_as_one_message(monkeypatch, setting):
    """Outside the 24-hour window: one template that names all three; Meta's "failed" on it is read on all three, and once it is taken they are silent."""
    from whatifs import dash as DS
    bodies, ids = _three_untold(monkeypatch, setting)
    assert NT.alarm_retry() == 3 and len(bodies) == 4, bodies                                                 # one more message, not three
    p = bodies[-1]["template"]["components"]; words = p[0]["parameters"][1]["text"]
    assert words.startswith("3 alarms: ") and all(t.rstrip(".") in words and NT.name(k) in words for k, t in THREE) and len(words) <= 700, words
    assert p[1]["parameters"][0]["payload"] == "OPEN|alarms"
    last = _alarms_told()[-3:]; assert {r["action_id"] for r in last} == set(ids) and len({r["wamid"] for r in last}) == 1
    monkeypatch.setattr(DS, "decrypt", lambda x: x)
    WA.handle_inbound({"messages": [], "statuses": [{"id": last[0]["wamid"], "status": "failed"}]})
    assert [r["status"] for r in _alarms_told()[-3:]] == ["failed"] * 3                                       # one message, three rows: each reads its fate
    assert NT.alarm_retry() == 3 and len(bodies) == 5 and NT.alarm_retry() == 0 and len(bodies) == 5          # said again as one; taken: silent


def test_the_one_message_inside_the_window_is_a_list_and_open_shows_the_alarms(monkeypatch, setting):
    """Inside the window: one list, a row an alarm, each opening its own card with its buttons; the template's Open answers with the same list."""
    from whatifs import dash as DS
    bodies, ids = _three_untold(monkeypatch, setting); _window(True)
    assert NT.alarm_retry() == 3 and len(bodies) == 4
    rows = bodies[-1]["interactive"]["action"]["sections"][0]["rows"]; assert {r["id"] for r in rows} == {f"CARD|{i}" for i in ids}, rows
    monkeypatch.setattr(DS, "decrypt", lambda x: x); bodies.clear()
    WA.handle_inbound({"messages": [{"id": "m1", "type": "button", "payload": "OPEN|alarms"}], "statuses": []})
    assert {r["id"] for r in bodies[0]["interactive"]["action"]["sections"][0]["rows"]} == {f"CARD|{i}" for i in ids}, bodies
    for i in ids: core.store().update("Owner_Actions", "id", i, {"status": "ANSWERED"})
    bodies.clear(); WA.handle_inbound({"messages": [{"id": "m2", "type": "button", "payload": "OPEN|alarms"}], "statuses": []})
    assert [b["type"] for b in bodies] == ["text"]                                                            # all settled meanwhile: said in words, never an empty list


def test_a_settle_test_that_cannot_look_never_holds_an_alarm_back(monkeypatch, setting):
    """Only a reason that was READ keeps an open alarm from being said again; an error, or the switch SETTLE_ON off, sends it."""
    bodies, _box = _live(setting, monkeypatch, paused="FALSE"); NT.send("money_stop", "The month's money is used.", dedupe_key="money_stop|q1"); _refuse()
    def boom(row): raise RuntimeError("planted: the Sheet is busy")
    monkeypatch.setitem(SETTLE.TESTS, "money_stop", boom); assert NT.alarm_retry() == 1 and len(bodies) == 2; _refuse()
    monkeypatch.setitem(SETTLE.TESTS, "money_stop", lambda row: "planted: settled"); assert NT.alarm_retry() == 0 and len(bodies) == 2
    setting("SETTLE_ON", "FALSE"); assert NT.alarm_retry() == 1 and len(bodies) == 3


def test_the_alarms_code_asks_no_mute():
    """Item 180 holds for the new code too: no quiet hours, no daily cap, no money cap."""
    import inspect
    from tests.test_v12_owner import MUTERS, _names
    for fn in (WA._push_alarms, NT._tell_together, SETTLE.settled, SETTLE.watchdog_settled): assert not _names(inspect.getsource(fn)) & MUTERS, fn.__name__
