"""JOB 16 (the settled sweep): the ALARMS. An alarm is pinned on top of his dashboard, opens the morning message ("ALARM open: ...") and is pushed
on WhatsApp; it closes only by his "Seen", unless its own detector closes it (notify.SELF_CLOSE: org_watchdog and two keys of pipeline_stop,
notify.py:513-514). For every other alarm the REAL SOURCE that settles it (a month turned, the cap raised, the lock switched off on the
dashboard, the pause ended, the default that failed now ran) is read by nothing, so it stands on every face until he taps Seen.
"The next run" here is the real tick (manage.tick) in fake mode."""
import datetime as dt
from whatifs import core, notify as NT, dash as DS, manage as MG, digests as DG
from tests.test_duet_settled_faces import live, row, faces


def _alarm_rows(kind):
    return [r for r in NT.open_rows() if r.get("kind") == kind]


# ------------------------------------------------------------------ what WORKS: an alarm whose detector re-checks its cause (PK1)
def test_a_preflight_alarm_closes_itself_when_its_cause_is_gone_and_leaves_every_face(monkeypatch, setting):
    live(monkeypatch, setting)
    aid = NT.send("pipeline_stop", "Production stopped: a key is missing.", tier="now", urgent=True, dedupe_key="pipeline_stop|preflight|GEMINI")
    assert "dashboard: alarms" in faces(aid) and "ALARM open" in DG.head()
    assert NT.cleared("pipeline_stop|preflight|", "the key answers again", since=core.now_utc() + dt.timedelta(seconds=1)) == 1
    assert faces(aid) == [] and "ALARM open" not in DG.head() and NT.alarm_retry() == 0


# ------------------------------------------------------------------ GAP A1: "Monthly budget reached" stands after the cap is raised or the month turns
def test_gap_a1_the_budget_alarm_leaves_when_production_may_start_again(monkeypatch, setting):
    """manage.py:543-550 sends the alarm (at :548) money_stop (key money_stop|<month>; its words: "New videos resume on the 1st of next month, or raise the
    month's money ... Nothing else is needed"). Nothing ever reads governor.can_start_episode again to close it: after he raised the cap (or the
    month turned) it stays pinned on the dashboard and opens every morning message until he taps Seen; next month a second one comes with a new
    key. MUST CHANGE: manage.py:543-550 (when can_start_episode is ok again, close the open money_stop rows - notify.cleared, whose SELF_CLOSE /
    SELF_CLOSE_KEYS at notify.py:513-514 must then admit money_stop)."""
    from whatifs import governor as G
    live(monkeypatch, setting)
    mk = core.now_utc().strftime("%Y-%m")
    NT.mail("money_stop", "Monthly budget reached", dedupe_key=f"money_stop|{mk}", html="<p>The month's cap is reached.</p><p>Nothing else is needed.</p>")
    aid = _alarm_rows("money_stop")[0]["id"]
    assert "dashboard: alarms" in faces(aid)
    monkeypatch.setattr(G, "can_start_episode", lambda *a, **k: (True, ""))                        # he raised the cap: production may start again
    MG.tick()
    assert faces(aid) == [], f"the budget alarm still stands after production may start again: {faces(aid)}"


# ------------------------------------------------------------------ GAP A2: the upload lock switched off on the dashboard leaves its alarms open
def test_gap_a2_switching_the_upload_lock_off_on_the_dashboard_closes_the_lock_alarms(monkeypatch, setting):
    """launch.lock_detected (launch.py:79-95, the mail at :89) sends uploads_private ("When the audit is approved, switch off 'Upload lock' in your dashboard");
    risk.lock (org/risk.py:65-73) sends risk_lock. His switch on the dashboard (dash.route SET|upload_lock|off, dash.py:536-552) writes the cell
    and nothing else; launch.upload_check's pass (launch.py:63-64) does the same. Both alarms stay pinned. MUST CHANGE: dash.py:546 (after
    set_setting, a key of UPLOAD_LOCK closes the open uploads_private / risk_lock rows of the lock) and launch.py:64 likewise."""
    from whatifs import launch as LA
    from whatifs.org import risk as RISK
    live(monkeypatch, setting)
    LA.lock_detected("vidLOCK1", ["test upload came back private"])
    RISK.lock("vidGONE1", "a video was rejected", title="A video")
    ids = [r["id"] for r in _alarm_rows("uploads_private") + _alarm_rows("risk_lock")]
    assert len(ids) == 2, ids
    ok, note = DS.route("SET|upload_lock|off")
    assert ok and core.S("UPLOAD_LOCK") == "off", note
    MG.tick()
    still = {i: faces(i) for i in ids if faces(i)}
    assert not still, f"the uploads are open again, the lock alarms still stand: {still}"


# ------------------------------------------------------------------ GAP A3: Resume on the dashboard does not end a policy pause, and its alarm stays
def test_gap_a3_resume_on_the_dashboard_ends_the_policy_pause_and_closes_its_alarm(monkeypatch, setting):
    """manage.guardian (manage.py:745-760) pauses through PAUSED_UNTIL and sends the policy alarm with "Resume now". The dashboard's Resume
    (dash.route RESUME, dash.py:534-535; WhatsApp's typed "resume" takes the same road, wa.py:427-428) writes only PAUSED = FALSE: manage.paused()
    (manage.py:23-27) still reads PAUSED_UNTIL, so the channel stays paused while the dashboard answers "resumed", and the policy alarm stands.
    The card's own Resume (caretaker._policy_answer, caretaker.py:35-38) clears both cells. MUST CHANGE: dash.py:535 (the same writes as
    caretaker.py:38) and the close of the open policy rows."""
    live(monkeypatch, setting)
    MG.guardian([{"change": "AI content rule", "source": "https://support.google.com/youtube"}])
    pol = _alarm_rows("policy")
    assert MG.paused() and pol, "the guardian did not pause"
    ok, note = DS.route("RESUME")
    assert ok and note == "resumed", note
    assert not MG.paused(), "the dashboard said 'resumed' and the channel is still paused (PAUSED_UNTIL)"
    MG.tick()
    still = {r["id"]: faces(r["id"]) for r in pol if faces(r["id"])}
    assert not still, f"resumed, the policy alarm still stands: {still}"


# ------------------------------------------------------------------ GAP A4: "A default stopped with an error" stands after the default ran
def test_gap_a4_the_alarm_of_a_failed_default_closes_when_the_default_runs_at_the_next_tick(monkeypatch, setting):
    """notify.expire_defaults (notify.py:486-509): a default that raised opens its card again and sends pipeline_stop (key
    pipeline_stop|default|<id>: "the default is tried again at the next run"). When the next run's try succeeds the card is DEFAULTED - and the
    alarm stays: its key is not in SELF_CLOSE_KEYS (notify.py:514) and nothing closes it. MUST CHANGE: notify.py:498-508 (after a default that
    ran, close pipeline_stop|default|<its id>) and notify.py:514."""
    live(monkeypatch, setting)
    tries = []
    def flaky(r):
        tries.append(r["id"])
        if len(tries) == 1: raise RuntimeError("the Sheet answered 503")
    real = NT._ensure_handlers
    monkeypatch.setattr(NT, "_ensure_handlers", lambda: (real(), NT.register("advisor", on_default=flaky)))
    card = NT.send("advisor", "The advisor's note: keep the cadence.", [("Keep", "KEEP"), ("Change", "CHANGE")], default="keep the cadence", expires_h=1)
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=2))
    alarm = [r for r in _alarm_rows("pipeline_stop") if r.get("dedupe_key") == f"pipeline_stop|default|{card}"]
    assert alarm and row(card)["status"] == "OPEN", "the failed default did not raise its alarm"
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=3))
    assert row(card)["status"] == "DEFAULTED" and len(tries) == 2
    assert faces(alarm[0]["id"]) == [], f"the default ran; its alarm still stands: {faces(alarm[0]['id'])}"
