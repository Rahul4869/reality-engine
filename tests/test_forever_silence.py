"""FOREVER 1 (22 Dec 2026, the audit's A0): the pipeline runs and nothing goes public - ONE urgent card after SILENCE_DAYS days with the last true reason
and what he can do, again weekly while it lasts, closed by itself when a video goes out. Counted from his Resume, never from the pause; quiet while
the plan has no slot. The whole tick is run, not the module alone."""
import datetime as dt, json
import pytest, time_machine
from whatifs import core, manage as MG, notify as NT, publicdoor as DOOR, silence as SIL, shorts2 as SH2
from tests.test_v12_owner import _mailbox, _window, _wire

T0 = dt.datetime(2026, 12, 26, 6, 0, tzinfo=dt.timezone.utc)      # his Resume
D, H = dt.timedelta(days=1), dt.timedelta(hours=1)


def _z(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
def _rows(status=None): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == SIL.KEY and status in (None, r["status"])]
def _at(t): return time_machine.travel(t, tick=False)


def _public(sid, t, vid=None):
    core.store().append("Specials", [{"ts": _z(t - 6 * H), "id": sid, "kind": "short", "title": "What if the Moon left?", "format": "D", "yt_id": vid or f"V{sid}", "status": "POSTED", "made": _z(t - 6 * H)}])
    core.store().append("Ladder", [{"ts": _z(t), "id": sid, "yt_id": vid or f"V{sid}", "posted": _z(t), "state": "POSTED"}])


@pytest.fixture
def live(setting, monkeypatch):
    """His running pipeline: both screens on, the wire and the mailbox recorded, the judge ready unless a test says else."""
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("PAUSED", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("SHORT_SHEET_FILE", "SHEET1"), ("DIGEST_DAILY_SENT", "2099-01-01")): setting(k, v)
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, "ready"))
    core.store().append("Premise_Bench", [{"bench_id": "B1", "added": _z(T0), "premise": "the Moon left tonight", "status": "READY", "src": "owner"}])
    bodies = _wire(monkeypatch); box = _mailbox(monkeypatch); _window(False); return bodies, box


def test_four_quiet_days_after_his_resume_are_one_urgent_card(live, setting):
    """He was paused for weeks; the days of the pause never count. Day 3: nothing. Day 4: one card, and the ticks after it add none."""
    bodies, box = live; _public("SH202611120700", T0 - 40 * D)
    setting("PAUSED", "TRUE")
    with _at(T0 - H): assert MG.tick() == {"action": "paused"}
    assert _rows() == []
    setting("PAUSED", "FALSE"); setting("RESUMED_AT", _z(T0))
    for h in (0, 24, 71, 95):
        with _at(T0 + h * H): MG.tick()
    assert _rows() == [], "nothing is said before four whole days"
    with _at(T0 + 97 * H): MG.tick()
    r, = _rows(); assert r["kind"] == "pipeline_stop" and r["status"] == "OPEN" and r["urgent"] == "TRUE" and r["tier"] == "now"
    assert "Nothing has gone public since you started the pipeline on Sat 26 Dec" in r["text"] and "closes by itself" in r["text"], r["text"]
    for h in (98, 110, 130):
        with _at(T0 + h * H): MG.tick()
    assert len(_rows()) == 1 and len([m for m in box if "gone public" in str(m)]) == 1


def test_a_pause_ended_without_the_resume_button_counts_from_its_end(live, setting):
    """A timed pause runs out by itself, or he types FALSE in the Sheet: RESUMED_AT is not written - the first running tick is the start."""
    setting("RESUMED_AT", _z(T0 - 30 * D)); setting("PAUSED_UNTIL", _z(T0))
    with _at(T0 - 2 * H): MG.tick()
    with _at(T0 + H): MG.tick()
    with _at(T0 + 4 * D): MG.tick()
    assert _rows() == []
    with _at(T0 + 4 * D + 2 * H): MG.tick()
    assert len(_rows("OPEN")) == 1


def test_it_is_said_again_weekly_with_the_reason_of_that_day_and_closes_when_a_video_goes_out(live, setting, monkeypatch):
    bodies, _box = live; told = lambda: [x for x in core.store().rows("WA_Outbox") if x.get("kind") == "alarm"]
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (False, "the film judge is not calibrated for form D yet"))
    with _at(T0): MG.tick()
    with _at(T0 + 4 * D + H): MG.tick()
    r, = _rows("OPEN"); n = len(told()); assert "film judge" in r["text"] and n == 1, (r["text"], n)
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, "ready"))
    core.store().append("Specials", [{"ts": _z(T0 + 6 * D), "id": "SH202701010600", "kind": "short", "format": "D", "status": "HELD (short_plain)", "yt_id": "", "made": ""}])
    with _at(T0 + 7 * D): MG.tick()
    r, = _rows("OPEN"); assert len(told()) == n and "film judge" not in r["text"] and "checks" in r["text"], r["text"]      # the card holds the reason of now; no second push
    with _at(T0 + 11 * D + 2 * H): MG.tick()
    assert len(told()) == n + 1 and len(_rows()) == 1, "one repeat a week, on the same card"
    _public("SH202701061200", T0 + 11 * D + 5 * H)
    with _at(T0 + 11 * D + 6 * H): MG.tick()
    r, = _rows(); assert r["status"] == "ANSWERED" and "went public" in r["answer"]
    with _at(T0 + 15 * D): MG.tick()
    assert len(_rows()) == 1
    with _at(T0 + 15 * D + 7 * H): MG.tick()
    assert len(_rows("OPEN")) == 1 and len(_rows()) == 2, "a later silence is a new card"


def test_seen_is_respected_until_the_next_week(live):
    with _at(T0): MG.tick()
    with _at(T0 + 4 * D + H): MG.tick()
    NT.answer(_rows()[0]["id"], "SEEN")
    with _at(T0 + 9 * D): MG.tick()
    assert _rows("OPEN") == []
    with _at(T0 + 11 * D + 2 * H): MG.tick()
    assert len(_rows("OPEN")) == 1


@pytest.mark.parametrize("why", ["paused", "full", "track", "off"])
def test_quiet_while_paused_while_the_month_is_all_out_and_with_the_cell_at_nought(live, setting, monkeypatch, why):
    full = [why == "full"]
    monkeypatch.setattr(DOOR, "month_full", lambda kind, fid, now=None: "all out" if full[0] else "")
    if why == "paused": setting("PAUSED", "TRUE")
    if why == "track": setting("SHORTS_TRACK_ON", "FALSE")
    if why == "off": setting("SILENCE_DAYS", "0")
    for d in (0, 5, 12):
        with _at(T0 + d * D): MG.tick()
    assert _rows() == []
    if why == "full":                                      # the new month opens a slot: counted from there, never from the last video of the old month
        full[0] = False
        with _at(T0 + 13 * D): MG.tick()
        with _at(T0 + 16 * D): MG.tick()
        assert _rows() == []
        with _at(T0 + 17 * D + H): MG.tick()
        assert len(_rows("OPEN")) == 1


def test_a_pause_closes_the_open_card(live, setting):
    with _at(T0): MG.tick()
    with _at(T0 + 5 * D): MG.tick()
    assert len(_rows("OPEN")) == 1
    setting("PAUSED", "TRUE")
    with _at(T0 + 5 * D + H): MG.tick()
    assert _rows("OPEN") == [] and "paused" in _rows()[0]["answer"] and not core.S("SILENCE_SINCE")


def test_a_short_kept_private_by_the_gate_is_not_public(live):
    """The word POSTED is not the public: a gated Short counts from the hour the gate opened it."""
    core.store().append("Specials", [{"ts": _z(T0), "id": "SH202612260600", "kind": "short", "format": "D", "yt_id": "VG", "status": "POSTED", "made": _z(T0)}])
    core.store().append("HD_Wait", [{"vid": "VG", "kind": "short", "uploaded": _z(T0), "state": "WAITING", "public_at": ""}])
    with _at(T0 + 2 * D): assert SIL.last_public() is None
    core.store().update("HD_Wait", "vid", "VG", {"state": "PUBLIC", "public_at": _z(T0 + D)})
    with _at(T0 + 2 * D): assert SIL.last_public() == T0 + D


def test_a_slower_plan_waits_longer(live, setting):
    """One Short a week: four days without one is the plan, not a fault."""
    setting("SHORTS_PER_WEEK", "1"); _public("SH202612260601", T0)
    with _at(T0): MG.tick()
    with _at(T0 + 8 * D): MG.tick()
    assert _rows() == []
    with _at(T0 + 9 * D + H): MG.tick()
    assert len(_rows("OPEN")) == 1


REASONS = [
    ("lock", "YouTube keeps", "Studio"), ("judge", "film judge", "Calibrate the film judge"), ("approve", "waits for your Approve", "Approve"), ("github", "GitHub", "key"),
    ("money", "money", "1st"), ("topic", "no what-if", "what-if"), ("failed", "broke off", "Claude"), ("held", "did not pass", "by itself"), ("unknown", "no single cause", "Claude")]

@pytest.mark.parametrize("case,word,act", REASONS)
def test_the_reason_is_the_door_that_is_shut_in_plain_words(live, setting, monkeypatch, case, word, act):
    now = T0 + 5 * D; st = core.store(); short = lambda **k: st.append("Specials", [dict({"ts": _z(now - 5 * H), "id": "SH202612310100", "kind": "short", "format": "D"}, **k)])
    if case == "topic": st.update("Premise_Bench", "bench_id", "B1", {"status": "USED"})
    monkeypatch.setattr(SH2, "_budget_ok", lambda est, now=None: (case != "money", "Rs 12 left after this"))
    if case == "lock": setting("UPLOAD_LOCK", "on")
    if case == "judge": monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (False, "the film judge changed since its last calibration"))
    if case == "approve": short(status="AWAITING_APPROVAL", made=_z(now - 5 * H))
    if case == "github": NT.send("pipeline_stop", "GitHub refused to start the job.", tier="now", dedupe_key="pipeline_stop|github|special.yml")
    if case == "failed": short(status="FAILED (clip_heygen_768_5s: fal refused the job (404) - nothing billed)")
    if case == "held": short(status="HELD (short_plain)")
    with _at(now): why, do = SIL.reason(now, T0)
    assert word in why and act in do, (why, do)
    for t in (why, do): assert "_" not in t and "None" not in t and t.isascii(), t      # never the code's own word
    assert len(why) <= 300 and len(do) <= 300


def test_his_own_lock_is_the_reason_and_he_is_told_the_cell(live, setting):
    """The join with group 2 (23 Dec 2026, his item 1081): no Short starts before a joined scene made him feel it. The card must say so, never "no single cause"."""
    now = T0 + 5 * D; setting("SCENE_FELT_OK", "FALSE")
    with _at(now): why, do = SIL.reason(now, T0)
    assert "ten-second scene" in why and "SCENE_FELT_OK" in do and "TRUE" in do and "_" not in why, (why, do)
    setting("SCENE_FELT_OK", "TRUE")
    with _at(now): assert "ten-second" not in SIL.reason(now, T0)[0]


def test_the_makers_job_leaves_its_last_stop_and_the_card_says_it(live, setting, monkeypatch):
    """What stopped the job that makes the Shorts is known only inside that job: it leaves it in one cell, the card reads it."""
    now = T0 + 5 * D
    with _at(now - 3 * H): SIL.note_stop({"ok": False, "skipped": "upload_check_unread"})
    with _at(now): why, _do = SIL.reason(now, T0)
    assert "upload check" in why, why
    with _at(now - 2 * H): SIL.note_stop({"ok": False, "skipped": "not due"}); assert "upload_check_unread" in core.S("SILENCE_STOP"), "a run that was not due is no stop"
    with _at(now - H): SIL.note_stop({"ok": True, "id": "SH1"})
    assert core.S("SILENCE_STOP") == ""


def test_the_command_that_makes_a_short_calls_it(monkeypatch, capsys):
    """The live caller of note_stop: python -m whatifs.cli special --kind short (special.yml)."""
    import sys
    from whatifs import cli, judgejob as JJ
    monkeypatch.setattr(SH2, "run", lambda **k: {"ok": False, "skipped": "record"}); monkeypatch.setattr(JJ, "here", lambda *a, **k: {})
    monkeypatch.setattr(sys, "argv", ["cli", "special", "--kind", "short"]); cli.main()
    assert "|record|" in core.S("SILENCE_STOP")


@pytest.mark.parametrize("why,do", list(SIL.STOPS.values()) + [("3 Shorts were tried and none came out: too hard to follow. The last one was held", SIL.ITSELF), ("the film judge is not calibrated yet, so no film may start or go out", "On GitHub, tab Actions, open 'Calibrate the film judge' and tap Run workflow. Or open Claude and paste this message.")])
def test_the_lines_his_phone_shows_hold_the_reason_and_what_he_can_do(monkeypatch, why, do):
    """A phone shows the first two sentences: the cause must be in the first, what he can do in the second."""
    monkeypatch.setattr(SIL, "reason", lambda now, start: (why, do)); said = SIL.text(T0 + 5 * D, T0, True)
    p = NT.phone({"kind": "pipeline_stop", "text": said, "default_action": "it is tried again by itself", "buttons": "", "urgent": "TRUE"})
    assert "Nothing has gone public since you started the pipeline on Sat 26 Dec" in p and why[:40] in p and NT.sentences(do)[0][:100] in p, p
    assert do in said and "closes by itself" in said


# ---- the join of 23 Dec 2026: the doors groups 2 and 3 added (publicdoor.may_start) shut the tick BEFORE the Short's job runs, so that job can note nothing
@pytest.mark.parametrize("door,says,do", [("tops_ready", "top Shorts", "Claude"), ("google_short", "Google", "Recharge Google"), ("youtube_refuses", "YouTube refuses our channel", "YouTube Studio")])
def test_the_card_names_every_door_the_tick_asks_before_a_short_starts(live, monkeypatch, door, says, do):
    said = {"tops_ready": lambda *a: (False, "only 1 of the top Shorts it compares ours with are still public on YouTube, 3 are needed"), "google_short": lambda *a: "Recharge Google: no new Short is started.", "youtube_refuses": lambda *a: "account suspended"}
    monkeypatch.setattr(DOOR, door, said[door])
    with _at(T0): MG.tick()
    with _at(T0 + 4 * D + H): MG.tick()
    r, = _rows("OPEN"); assert says in r["text"] and do in r["text"] and "no single cause" not in r["text"], r["text"]


def test_a_topic_gate_that_is_not_ready_is_never_the_reason(live, monkeypatch):
    """Group 3 (desk, A2): proven once and not ready now, the topic gate's word is advice and stops nothing - the card may not say it lets no topic through."""
    from whatifs import topicgate as TG
    monkeypatch.setattr(TG, "proven", lambda: True); monkeypatch.setattr(TG, "ready", lambda: (False, "the topic gate changed since its last calibration"))
    with _at(T0): MG.tick()
    with _at(T0 + 4 * D + H): MG.tick()
    r, = _rows("OPEN"); assert "topic gate" not in r["text"] and "no topic is let through" not in r["text"], r["text"]
