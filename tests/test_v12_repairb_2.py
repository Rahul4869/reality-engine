"""v12 B7b step 2 - ONE road to him for a run that keeps stopping (DESIGN_B7b step 2, issue 15): who told him first owns the road. Three FAILED
videos: the alarm goes at once, names the class in plain words, and every live stop memo of those videos is marked as told and taken off the card
road AFTER the mail went. He already holds the card of every such memo: no alarm. No memo, the loop off, or a fault in the loop: the alarm of today."""
import datetime as dt
import sys
import pytest
from whatifs import core, manage as MG, notify as NT, publish as PUB
from whatifs.org import memos as MEM, repairs as RP, runner as RUN

NOW = dt.datetime(2026, 11, 27, 9, 0, tzinfo=dt.timezone.utc)
EPS = ("EPB7B2A", "EPB7B2B", "EPB7B2C")

def _clock(monkeypatch, t):
    """CR-B7b_2 1 (B7c's one-clock form, tests/test_v12_repairc_1.py `_clock`): core's `now_utc` and each whatifs module's imported copy read `t`."""
    def fixed(): return t
    fixed.b7c_wall = getattr(core.now_utc, "b7c_wall", core.now_utc)
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "now_utc", None) if name == "whatifs" or name.startswith("whatifs.") else None
        if f is not None and (f is fixed.b7c_wall or hasattr(f, "b7c_wall")): monkeypatch.setattr(mod, "now_utc", fixed)

def _wall_back():
    """A module first imported during a test took the fixed clock from core: it gets the wall clock back, so no later test inherits a frozen one."""
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "now_utc", None) if name == "whatifs" or name.startswith("whatifs.") else None
        if hasattr(f, "b7c_wall"): setattr(mod, "now_utc", f.b7c_wall)

@pytest.fixture(autouse=True)
def loop(setting, monkeypatch):
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    _clock(monkeypatch, NOW)                                        # CR-B7b_2 1: ONE clock - core's `now_utc` (which `iso()` and FAIL_MAIL_AT's stamp read) and every whatifs module's imported copy
    yield setting
    _wall_back()

@pytest.fixture
def sent(monkeypatch):
    out = {"mail": [], "send": []}
    monkeypatch.setattr(NT, "mail", lambda kind, subject, html="", **k: out["mail"].append((kind, html)))
    monkeypatch.setattr(NT, "send", lambda kind, *a, **k: out["send"].append(kind) or f"AID{len(out['send'])}")
    return out

def _card(mid, reminders=0):
    """The memo stands at his level (2), on the card road, never told."""
    core.store().update(MEM.TAB, "id", mid, {"level": 2, "owner_visible": "TRUE", "reminders": reminders})
    return mid

def _memo(ep, err, check=None, reminders=0):
    m = RUN._crash_memo("D6", "render", ep, err, "SESSB7B2", NOW)
    if check: m["body"]["check"] = check
    return _card(MEM.write(dict(m, episode_id=ep), now=NOW)["id"], reminders)

def _three(memos=True, reminders=0):
    core.store().append("Episodes", [{"episode_id": e, "status": "FAILED", "notes": f"planted note of {e}"} for e in EPS])
    return [_memo(e, RuntimeError("the encoder stopped"), reminders=reminders) for e in EPS] if memos else []

def _logged(*w): return any(all(x in str(r.get("message")) for x in w) for r in core._logbuf + core.store().rows("Run_Log"))

def _marked(mid):
    m = MEM.get(mid); return bool(m["owner_notified"]) and not m["owner_visible"]

def _age(times=4):
    for k in range(1, times + 1): MEM.watchdog(now=NOW + dt.timedelta(days=10 * k))

def test_three_failed_videos_send_one_alarm_and_no_card_follows(sent):
    ms = _three(); MG.failure_watch()
    assert [k for k, _ in sent["mail"]] == ["pipeline_stop"] and all(_marked(m) for m in ms)
    assert all(MEM.get(m)["sla_due"] < core.iso(NOW + dt.timedelta(days=10)) for m in ms)      # aged PAST sla_due by the first pass below
    _age(); assert "org_stuck" not in sent["send"] and len(sent["mail"]) == 1

def test_the_alarm_says_the_class_in_plain_words(sent):
    _three(); MG.failure_watch()
    html = sent["mail"][0][1]
    assert _logged("D6 render: the render run stopped with RuntimeError: the encoder stopped") and "planted note" not in html and "RuntimeError" not in html      # FACE2 T6 (moved): his alarm lists each failed video in plain words; the reasons are the log's

def test_he_holds_the_card_already_so_no_alarm_is_sent(sent):
    ms = _three(reminders=1); MG.failure_watch()
    assert sent["mail"] == [] and "FAIL_MAIL_AT" not in MG.settings_keys() and not [m for m in ms if _marked(m)]

def test_failures_without_a_memo_alarm_as_before(sent):
    _three(memos=False); MG.failure_watch()
    assert [k for k, _ in sent["mail"]] == ["pipeline_stop"] and all(_logged(f"{e}: planted note of {e}") for e in EPS) and "planted note" not in sent["mail"][0][1]      # FACE2 T6 (moved): his alarm lists each failed video in plain words; the reasons are the log's

def test_a_gates_memo_is_not_marked_by_the_alarm(sent):
    ms = _three(); gate = _memo(EPS[0], ValueError("the gate held it"), check="opening_footage")      # its own key: not a recurrence of the crash memo
    MG.failure_watch()
    assert all(_marked(m) for m in ms) and not MEM.get(gate)["owner_notified"] and MEM.get(gate)["owner_visible"]

def test_a_fault_in_the_loop_never_loses_the_alarm(sent, monkeypatch):
    def boom(*a, **k): raise RuntimeError("the loop broke")
    _three(); monkeypatch.setattr(RP, "alarm", boom); MG.failure_watch()
    assert [k for k, _ in sent["mail"]] == ["pipeline_stop"] and _logged("EPB7B2A: planted note of EPB7B2A") and "planted note" not in sent["mail"][0][1] and "FAIL_MAIL_AT" in MG.settings_keys()      # FACE2 T6 (moved): his alarm lists each failed video in plain words; the reasons are the log's

def test_off_the_alarm_and_the_card_are_as_before(sent, setting):
    setting("REPAIR_LOOP_ON", "FALSE")
    ms = _three(); MG.failure_watch()
    assert [k for k, _ in sent["mail"]] == ["pipeline_stop"] and _logged("EPB7B2A: planted note of EPB7B2A") and "planted note" not in sent["mail"][0][1]      # FACE2 T6 (moved): his alarm lists each failed video in plain words; the reasons are the log's
    assert not [m for m in ms if MEM.get(m)["owner_notified"] or not MEM.get(m)["owner_visible"]]
    _age(1); assert "org_stuck" in sent["send"]

def test_a_mail_that_fails_marks_no_memo(sent, monkeypatch):
    def down(*a, **k): raise RuntimeError("the mail is down")
    ms = _three(); monkeypatch.setattr(NT, "mail", down)
    with pytest.raises(RuntimeError): MG.failure_watch()
    assert not [m for m in ms if MEM.get(m)["owner_notified"]] and all(MEM.get(m)["owner_visible"] for m in ms)

# ---------------- FIX-B7b-2: RULINGS_U3e 3 (silent only when he holds the card of EVERY failed video) and CODEREVIEW_B7b_1 4, 5 (b) (c) (e)
def test_one_reminded_memo_does_not_silence_three_failures(sent):
    _three(memos=False); _memo(EPS[0], RuntimeError("the encoder stopped"), reminders=1)      # he holds the card of EPS[0] only
    MG.failure_watch()
    assert [k for k, _ in sent["mail"]] == ["pipeline_stop"]
    html = sent["mail"][0][1]
    assert all(_logged(f"{e}: planted note of {e}") for e in EPS[1:]) and not _logged(f"planted note of {EPS[0]}") and "planted note" not in html      # FACE2 T6 (moved): his alarm lists each failed video in plain words; the reasons are the log's
    assert _logged("D6 render: the render run stopped with RuntimeError: the encoder stopped") and "RuntimeError" not in html

def test_a_reminder_on_one_card_of_three_does_not_silence_the_alarm(sent):
    ms = _three(); _card(ms[0], 1)                                  # every video covered, one card reminded: he does not hold them all
    MG.failure_watch()
    assert [k for k, _ in sent["mail"]] == ["pipeline_stop"] and all(_marked(m) for m in ms)

def test_a_stop_memo_of_a_video_that_did_not_fail_is_not_marked(sent):
    ms = _three(); other = _memo("EPB7B2D", RuntimeError("the encoder stopped"))      # a fourth video, never among the FAILED rows
    MG.failure_watch()
    assert all(_marked(m) for m in ms) and not MEM.get(other)["owner_notified"] and MEM.get(other)["owner_visible"]

def test_the_alarm_escapes_the_crash_text(sent):
    core.store().append("Episodes", [{"episode_id": e, "status": "FAILED", "notes": f"planted note of {e}"} for e in EPS])
    for e in EPS: _memo(e, RuntimeError("the <encoder> & the muxer stopped"))
    MG.failure_watch(); html = sent["mail"][0][1]
    assert "encoder" not in html and _logged("the <encoder> & the muxer stopped")      # FACE2 T6 (moved): his alarm lists each failed video in plain words; the reasons are the log's (nothing raw is left to escape)

def test_a_mail_that_did_not_go_marks_no_memo(setting, monkeypatch):
    went = []; setting("TWO_SCREENS_ON", "FALSE")                   # the switch off: notify.mail answers with PUB.email's own result (notify.py `mail`)
    monkeypatch.setattr(PUB, "email", lambda subject, html, kind="essential": (went.append(subject), False)[1])      # no sender or a Gmail >= 400: False, never a raise
    ms = _three(); MG.failure_watch()
    assert went == ["Needs a look (3 failed tries)"]
    assert not [m for m in ms if MEM.get(m)["owner_notified"]] and all(MEM.get(m)["owner_visible"] for m in ms)
    assert "FAIL_MAIL_AT" not in MG.settings_keys()                 # READERS_B7bc_sf 2: a mail that did not go leaves no 3-day gap behind it

# ---------------- FIX-B7d: READERS_B7bc_tg 4 and its "beside" line (a failed video's note reaches the mail escaped on BOTH roads)
def test_a_failed_videos_note_in_the_alarm_is_escaped(sent):
    core.store().append("Episodes", [{"episode_id": e, "status": "FAILED", "notes": f"planted note of {e}"} for e in EPS[:2]] +
                        [{"episode_id": EPS[2], "status": "FAILED", "notes": "the <encoder> & co"}])
    _memo(EPS[0], RuntimeError("the encoder stopped"))               # EPS[1], EPS[2] have no stop memo: they join the alarm by their Episodes note (`rest`)
    MG.failure_watch(); html = sent["mail"][0][1]
    assert "encoder" not in html and _logged("the <encoder> & co"), html      # FACE2 T6 (moved): his alarm lists each failed video in plain words; the reasons are the log's (nothing raw is left to escape)

def test_a_failed_videos_note_with_no_memo_at_all_is_escaped(sent):
    core.store().append("Episodes", [{"episode_id": e, "status": "FAILED", "notes": "<urlopen error [Errno 11001] getaddrinfo failed>"} for e in EPS])
    MG.failure_watch(); html = sent["mail"][0][1]                    # no stop memo: the reasons are the raw notes of today's alarm
    assert "urlopen" not in html and _logged("<urlopen error"), html      # FACE2 T6 (moved): his alarm lists each failed video in plain words; the reasons are the log's (nothing raw is left to escape)

