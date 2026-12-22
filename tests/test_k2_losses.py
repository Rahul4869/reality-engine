"""Desk K2 (22 Dec 2026): five losses closed before the pipeline resumes. (1) one Drive error at sending lost a Short on all three platforms; (2) a Short
kept for want of a verdict in one month and passed in the next was refused; (3) a film judge's no left the card open for three days; (4) old holds stopped
the Shorts for 72 hours in silence; (5) an automatic model move made a paid proof worthless. No keys, no network, no money."""
import ast, datetime as dt, json, os, subprocess
import pytest, requests
from whatifs import core, publicdoor as DOOR, release as REL, publish as PUB, notify as NT, specials as SP, shorts2 as SH, makeup as MU, caretaker as CT, drift as DR, models as M
from tests.conftest import OLD_DRIFT
from tests.test_v12_release import _count, _row, _recs, _quiet, NOW, H, _no_faults      # noqa: F401 (the last is a fixture)

D = dt.timedelta(days=1)
JUDGE, PICTURES = "gem_pro", "gem_flash"


def _proven(forms=("D",)):
    """The film judge and the stills look, both proven on the models in use now."""
    from whatifs import stillsproof as SPF
    for f in forms: DOOR._put(f"JUDGE-{f}", DOOR.CALIBRATED, "pass", {"form": f, "version": DOOR._judge_version()})
    DOOR._put(DOOR.STILLS_EP, DOOR.STILLS_PROOF, "pass", {"version": SPF.version()})


_CLIP = []          # made once a process: a test file asks for no `tmp_path_factory` (test_v12_floor)

@pytest.fixture(scope="module")
def clip():
    """Five seconds of a real film (Instagram and Facebook take it): these tests are about what happens AFTER a Short is made, so none is rendered."""
    if _CLIP: return _CLIP[0]
    from tests.conftest import _TMP
    d = os.path.join(_TMP, "k2_losses"); os.makedirs(d, exist_ok=True); p = os.path.join(d, "clip.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=blue:s=360x640:d=5:r=30", "-f", "lavfi", "-i", "sine=d=5", "-shortest", "-preset", "ultrafast", "-pix_fmt", "yuv420p", p], check=True)
    _CLIP.append(p); return p


@pytest.fixture
def short(monkeypatch, setting, clip):
    """A made Short whose every check passed, as the maker leaves it: its row, its master in Drive, its one card (Good / Don't publish)."""
    _quiet(monkeypatch); setting("SHORT_THUMB_ON", "FALSE")
    from whatifs import formats as FMT
    _proven([f for f in FMT.SHORTS if f != "D"] + ["D"])
    def make(sid, now=NOW, waits=True):
        core.store().append("Specials", [{"ts": core.iso(now), "id": sid, "kind": "short", "title": "What if the Moon left?", "format": "D", "status": "AWAITING_APPROVAL", "made": core.iso(now),
                                          "sha": REL.sha(clip), "checks": "pass", "premise": "What if the Moon left?", "hook": "The Moon is gone.", "sec": 1, "script": "[]", "file": f"drive:{sid}.mp4"}])
        up = SP._await_review(clip, {"title": "What if the Moon left?", "format": "D"}, "short", sid, [], checks="pass"); core.store().update("Specials", "id", sid, up)
        if not waits: REL.queue(sid, now)
        assert _row(sid)["status"] == "AWAITING_APPROVAL" and _row(sid)["file"] == f"drive:{sid}.mp4"
    return make


def _acts(**kw): return [r for r in core.store().rows("Owner_Actions") if all(r.get(k) == v for k, v in kw.items())]


def _passed_but_away(short, sid):
    """A Short with the film judge's pass, handed to Publishing, whose file is only in Drive (another machine sends it)."""
    from whatifs import launch as LA
    short(sid, waits=False); DOOR.record(sid, "pass", {}, _row(sid)["sha"], "j1"); assert LA.upload_check() == "passed"


# ------------------------------------------------------------------ 1. Drive
class _Answer:
    def __init__(self, code, body=b""): self.status_code, self.body = code, body
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def raise_for_status(self):
        if self.status_code >= 400: raise requests.HTTPError(f"{self.status_code} for url: drive", response=self)
    def iter_content(self, n):
        for part in self.body if isinstance(self.body, list) else [self.body]:
            if isinstance(part, Exception): raise part
            yield part


def _drive(monkeypatch, *answers):
    asked = []; left = list(answers)
    def get(url, **k): asked.append(url); a = left.pop(0) if len(left) > 1 else left[0]; return a if not isinstance(a, Exception) else (_ for _ in ()).throw(a)
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gdrive_headers", lambda: {}); monkeypatch.setattr(PUB.requests, "get", get)
    monkeypatch.setattr(core.time, "sleep", lambda s: None); return asked


def test_a_drive_that_stumbles_is_asked_again_and_a_cut_copy_never_stays(monkeypatch, tmp_path):
    p = str(tmp_path / "f.mp4")
    asked = _drive(monkeypatch, _Answer(503), requests.ConnectionError("reset"), _Answer(200, b"film")); assert PUB.drive_download("F1", p) == p
    assert open(p, "rb").read() == b"film" and len(asked) == 3
    q = str(tmp_path / "g.mp4"); asked = _drive(monkeypatch, _Answer(200, [b"half", requests.ConnectionError("cut")]))
    with pytest.raises(requests.ConnectionError): PUB.drive_download("F1", q)
    assert len(asked) == 3 and not os.path.exists(q)                      # a half copy left here would read as a changed master at the next pass


def test_a_file_drive_does_not_have_is_asked_once(monkeypatch, tmp_path):
    asked = _drive(monkeypatch, _Answer(404))
    with pytest.raises(PUB.DriveGone): PUB.drive_download("F1", str(tmp_path / "x"))
    assert len(asked) == 1


def test_a_drive_error_at_sending_costs_no_platform_and_the_short_goes_out_once_drive_is_well(monkeypatch, short):
    n = _count(monkeypatch); sid = "SHK201"; _passed_but_away(short, sid); real = PUB.drive_download
    def down(*a, **k): raise requests.HTTPError("503 Server Error")
    monkeypatch.setattr(PUB, "drive_download", down); REL.settle(NOW + H)
    recs = _recs(sid); assert all(r["state"] in (REL.QUEUED, REL.RETRY) and not int(float(r["tries"] or 0)) for r in recs.values()), recs      # RED: FAILED on all three
    assert _row(sid)["status"].startswith("UPLOAD_WAITING") and n == {"youtube": 0, "instagram": 0, "facebook": 0} and not REL.missing(sid)
    monkeypatch.setattr(PUB, "drive_download", real); REL.settle(NOW + 2 * H)
    assert _row(sid)["status"] == "POSTED" and n == {"youtube": 1, "instagram": 1, "facebook": 1}
    REL.settle(NOW + 3 * H); assert n == {"youtube": 1, "instagram": 1, "facebook": 1}      # never twice


def test_a_short_already_on_youtube_stays_posted_when_drive_is_down_for_the_rest(monkeypatch, short):
    n = _count(monkeypatch); sid = "SHK202"; _passed_but_away(short, sid); PUB.FAKE_FAULTS["instagram"] = {"fail": True}
    REL.settle(NOW + H); assert _recs(sid)["instagram"]["state"] == REL.RETRY and _row(sid)["status"] == "POSTED" and n["youtube"] == 1
    PUB.FAKE_FAULTS.clear(); real = PUB.drive_download; import shutil
    shutil.rmtree(os.path.join(core.WORK, sid), ignore_errors=True)                         # the next tick is another machine
    monkeypatch.setattr(PUB, "drive_download", lambda *a, **k: (_ for _ in ()).throw(requests.ConnectionError("down"))); REL.settle(NOW + 2 * H)
    assert _recs(sid)["youtube"]["state"] == REL.DONE and _recs(sid)["instagram"]["state"] == REL.RETRY and _row(sid)["status"] == "POSTED"
    monkeypatch.setattr(PUB, "drive_download", real); REL.settle(NOW + 3 * H)
    assert _recs(sid)["instagram"]["state"] == REL.DONE and n["youtube"] == 1


def test_a_master_that_left_drive_is_still_said_to_be_gone(monkeypatch, short):
    n = _count(monkeypatch); sid = "SHK203"; _passed_but_away(short, sid)
    os.remove(os.path.join(PUB._fake_drive(), f"{sid}.mp4")); REL.settle(NOW + H)
    assert all(r["state"] == REL.FAILED for r in _recs(sid).values()) and n["youtube"] == 0


# ------------------------------------------------------------------ 2. a verdict that comes in the next month
def _waits_for_the_judge(short, sid):
    from whatifs import launch as LA
    short(sid, now=NOW + 14 * D); assert LA.upload_check() == "passed"      # made on 30 December
    SP.approve(sid); assert _row(sid)["status"] == DOOR.NO_VERDICT


def _at(monkeypatch, t):
    for m in (core, REL, MU, DOOR, SH, NT): monkeypatch.setattr(m, "now_utc", lambda: t)


def test_a_short_that_waits_for_the_judge_over_the_months_turn_waits_on_and_is_posted_on_its_pass(monkeypatch, short):
    n = _count(monkeypatch); sid = "SHK211"; _at(monkeypatch, NOW + 14 * D); _waits_for_the_judge(short, sid)
    t = NOW + 16 * D; assert t.month == 1; _at(monkeypatch, t); REL.settle(t)
    assert _recs(sid)["youtube"]["state"] == REL.QUEUED and not _recs(sid)["youtube"]["checked"], _recs(sid)      # RED: closed for good before the judge spoke
    DOOR.record(sid, "pass", {}, _row(sid)["sha"], "j1"); REL.settle(t + H)
    assert _row(sid)["status"] == "POSTED" and n == {"youtube": 1, "instagram": 1, "facebook": 1}


def test_a_short_kept_for_a_fault_still_has_no_place_in_a_later_month(monkeypatch, short):
    sid = "SHK212"; _at(monkeypatch, NOW + 14 * D); _waits_for_the_judge(short, sid); _at(monkeypatch, NOW + 16 * D)
    assert "a month that has ended" in REL._no_place(dict(_row(sid), status="HELD (short_look)")) and REL._no_place(_row(sid)) == ""


def test_a_short_of_last_month_takes_no_place_of_this_months_count(monkeypatch, setting):
    setting("SHORTS_PER_MONTH", "1"); setting("PUSH_ON", "FALSE"); jan = NOW + 20 * D
    for sid, made in (("SHK213", NOW + 14 * D), ("SHK214", jan)):
        core.store().append("Specials", [{"id": sid, "kind": "short", "status": "POSTED", "ts": core.iso(made), "made": core.iso(made)}])
    core.store().append("Release_Sheet", [{"ts": core.iso(NOW + 17 * D), "id": "SHK213", "platform": "youtube", "kind": "short", "native_id": "V1", "state": "DONE", "sent": "{}"}])
    assert DOOR.month_full("short", "SHK214", jan) == ""                    # RED: "the month's shorts are all out" - January's own Short, paid, was refused at the door


# ------------------------------------------------------------------ 3. the film judge's no
def _judged(monkeypatch, word):
    monkeypatch.setattr(DOOR, "_judge", lambda: (lambda fid, kind, path: (word, {"digest": _row(fid)["sha"], "version": "j1"})))


def test_the_judges_no_closes_the_card_at_once_and_the_place_is_owed(monkeypatch, short):
    sid = "SHK221"; short(sid)
    card = _acts(dedupe_key=f"special|{sid}")[0]; assert card["status"] in ("OPEN", "QUEUED"); mk = _row(sid)["ts"][:7]; assert MU.short_made(mk) == 1
    _judged(monkeypatch, "fail"); DOOR.sweep(NOW + H)
    assert _row(sid)["status"] == "FILE_HELD (film_verdict)" and MU.short_made(mk) == 0 and MU.short_lost(mk) == 1      # RED: AWAITING_APPROVAL, counted as made
    card = _acts(dedupe_key=f"special|{sid}")[0]; assert card["status"] == "ANSWERED"
    said = NT.answer(card["id"], f"SPECIAL GOOD {sid}")                      # his Good comes late
    assert "the film judge did not pass it" in said and "a new Short is made in its place" in said and "approved" not in said, said
    assert _row(sid)["status"] == "FILE_HELD (film_verdict)"


def test_the_judges_no_in_the_next_month_carries_the_place(monkeypatch, short):
    from whatifs import governor as G
    monkeypatch.setattr(G, "month_fit", lambda *a, **k: {"fits": True, "free_inr": 1.0})      # MENDS 22 Dec 2: an old place is taken over only while the new month's money pays it (tests/test_mends_22dec_carry.py)
    sid = "SHK222"; core.set_setting("MAKEUP_ON", "TRUE"); _at(monkeypatch, NOW + 14 * D); short(sid, now=NOW + 14 * D)
    t = NOW + 16 * D; _at(monkeypatch, t); MU.turn(t); c0 = MU.carried(t.strftime("%Y-%m"))[0]
    _judged(monkeypatch, "fail"); DOOR.sweep(t); assert MU.carried(t.strftime("%Y-%m"))[0] == c0 + 1      # it had counted as made when its month turned


def test_a_pass_changes_nothing_on_the_card(monkeypatch, short):
    sid = "SHK223"; short(sid)
    _judged(monkeypatch, "pass"); DOOR.sweep(NOW + H)
    assert _row(sid)["status"] == "AWAITING_APPROVAL" and _acts(dedupe_key=f"special|{sid}")[0]["status"] in ("OPEN", "QUEUED")


def test_his_good_before_or_after_the_verdict_gets_a_true_answer(monkeypatch, short):
    from whatifs import launch as LA
    short("SHK224"); assert LA.upload_check() == "passed"
    said = SP.approve("SHK224"); assert "waits" in said and "film judge" in said and "upload did not go through" not in said, said
    short("SHK225"); DOOR.record("SHK225", "fail", {}, _row("SHK225")["sha"], "j1")
    said = SP.approve("SHK225"); assert "not posted" in said and "the film judge did not pass it" in said and "approved" not in said, said


# ------------------------------------------------------------------ 4. the 72-hour stop
def _runs_on(setting):
    for k in ("REPAIR_LOOP_ON", "ORG_ON", "PALACE_ON"): setting(k, "TRUE")
    setting("SPLIT_ON", "FALSE")


def _row_of(sid, t, status, made=""): core.store().append("Specials", [{"ts": core.iso(t), "id": sid, "kind": "short", "status": status, "made": made, "file": f"drive:{sid}"}])


def _stop_lines(): return [r for r in _acts() if str(r.get("dedupe_key") or "").startswith("shortstop|")]


def test_holds_from_before_his_resume_do_not_stop_the_shorts(monkeypatch, setting):
    _runs_on(setting); _quiet(monkeypatch)
    for i in range(3): _row_of(f"SHK23{i}", NOW - (8 - i) * D, "HELD (short_plain)")
    monkeypatch.setattr(CT, "now_utc", lambda: NOW - 26 * H); setting("PAUSED", "TRUE"); assert CT._policy_answer({}, "RESUME") == "resumed"
    _row_of("SHK233", NOW - 25 * H, "FAILED (a crash)")                        # the first failure after Resume (a try is 24 hours after it, as ever)
    assert SH.cadence(NOW) == (True, "") and not _stop_lines()                 # RED: "4 Shorts in a row were held or crashed: the next try waits 72 hours"
    _row_of("SHK234", NOW - H, "FAILED (a crash)"); _row_of("SHK235", NOW - H / 2, "HELD (short_plain)")
    assert SH.cadence(NOW)[1].startswith("3 Shorts in a row")                  # three after Resume still stop


def test_a_stop_is_told_once_in_plain_words_with_what_happens_next(monkeypatch, setting):
    _runs_on(setting); _quiet(monkeypatch)
    for i, s in enumerate(("FAILED (a crash)", "HELD (short_plain)", "FAILED (a crash)")): _row_of(f"SHK24{i}", NOW - (3 - i) * H, s)
    for h in (0, 1, 30, 70): assert SH.cadence(NOW + h * H)[0] is False
    lines = _stop_lines(); assert len(lines) == 1, lines                       # RED: none - three silent days
    t = lines[0]["text"]; assert NT.his_time(NOW - H + 72 * H) in t and "2 broke off while being made" in t and "1 did not pass its checks" in t and "by itself" in t and "Nothing for you to do" in t, t
    core.store().update("Owner_Actions", "id", lines[0]["id"], {"status": "EXPIRED"}); SH.cadence(NOW + 71 * H - H); assert len(_stop_lines()) == 1      # closed: still told once
    assert SH.cadence(NOW + 72 * H)[0] is True and len(_stop_lines()) == 1
    _row_of("SHK243", NOW + 73 * H, "FAILED (a crash)"); SH.cadence(NOW + 74 * H); assert len(_stop_lines()) == 2      # the next try failed too: a new stop, told once


def test_a_stop_of_kept_shorts_keeps_its_one_card_and_no_card_comes_after_the_stop(monkeypatch, setting):
    _runs_on(setting); _quiet(monkeypatch)
    for i in range(3): _row_of(f"SHK25{i}", NOW - (3 - i) * H, "FILE_HELD (short_moving)", made=core.iso(NOW))
    SH.cadence(NOW); SH.cadence(NOW + H); cards = _acts(kind=SH.BREAKER); assert len(cards) == 1 and not _stop_lines()
    core.store().update("Owner_Actions", "id", cards[0]["id"], {"status": "EXPIRED"})
    assert SH.cadence(NOW + 72 * H)[0] is True and len(_acts(kind=SH.BREAKER)) == 1      # RED: a second card, "made after a 72-hour wait", once the wait was over


# ------------------------------------------------------------------ 5. a model a paid proof stands on
OLD_ID, NEW_ID = "old-", "new-"


@pytest.fixture
def judged(monkeypatch):
    for k in OLD_DRIFT: core.set_setting(k, core.DEFAULTS[k][0])
    from whatifs import governor
    core.store().replace("Models", [{"role": r, "provider": "google", "model": OLD_ID + r, "chosen_at": "t"} for r in (JUDGE, PICTURES)])
    monkeypatch.setattr(M, "_models", None); monkeypatch.setattr(DR, "_REVIVED", {})
    monkeypatch.setattr(governor, "extras_allowed", lambda est, kind="extra": (True, "ok")); monkeypatch.setattr(governor, "month_spend_of", lambda p: 0.0)
    _proven(); assert DOOR.judge_ready()[0] is True


def _tab(): return {r["role"]: r["model"] for r in core.store().rows("Models")}
def _kinds(k): return [r for r in core.store().rows("Model_Changes") if r.get("kind") == k]
def _ready(): M._models = None; return DOOR.judge_ready()[0]
def _state(role, **kw): core.set_setting("TEXT_MODEL_STATE", json.dumps({role: kw}))


def _held_lines(): return [r for r in _acts() if str(r.get("dedupe_key") or "").startswith("drift|held|")]


@pytest.mark.parametrize("role", (JUDGE, PICTURES))
def test_a_newer_model_never_takes_the_place_of_a_proven_one(judged, monkeypatch, role):
    ran = []
    def canary(r, cur, cand, ask=None):
        ran.append(r); rows = [{"kind": "look", "task": t, "named": "cand"} for t in "aabbcc"] + [{"kind": "planted", "named": "whole"}] + [{"kind": "mech", "task": t, "ok": True} for t in "abc"]
        DR.log_change(r, cur, cand, "canary", "test", json.dumps(rows), limit=40000); return "PASS"
    monkeypatch.setattr(DR, "canary", canary); _state(role, state="canary", cand=NEW_ID + role, cur=OLD_ID + role)
    for _ in range(3): DR.advance(NOW)
    assert _tab()[role] == OLD_ID + role and _ready(), (_tab(), DOOR.judge_ready())      # RED: moved, "the film judge changed since its last calibration"
    assert ran == [] and len(_held_lines()) == 1 and len(_kinds("held")) == 1            # no paid test of a move that cannot be made; told once


@pytest.mark.parametrize("role", (JUDGE, PICTURES))
def test_a_proven_model_on_probation_is_never_rolled_back_by_a_look_or_by_failures(judged, monkeypatch, role):
    """His Sheet on 22 Dec: gem_pro stands in probation (it was put in when Google stopped serving the older id)."""
    looked = []
    monkeypatch.setattr(DR, "closing_look", lambda r, ask=None, now=None: (looked.append(r), DR.roll_back(r, "its closing look failed"))[1])
    _state(role, state="probation", cand=OLD_ID + role, cur=OLD_ID + role, prev="gone-" + role, since="2026-12-01T00:00:00+00:00")
    for d in range(3): DR.advance(NOW + d * D)
    assert _tab()[role] == OLD_ID + role and _ready() and looked == []                   # RED: rolled back to an id Google no longer serves
    for _ in range(5): DR.report_failure(role, RuntimeError("Gemini 400: invalid request"))
    DR.report_failure(role, RuntimeError("Gemini 404: not found"))
    assert _tab()[role] == OLD_ID + role and _ready() and len(_held_lines()) == 1 and not _kinds("rollback")


def _google(monkeypatch, dead):
    """Google's list shows both ids of the role; an id in `dead` answers 404 to a one-token call, any other answers."""
    asked = []
    monkeypatch.setattr(DR, "_answers", lambda role, mid: (asked.append(mid), (False, "RuntimeError: Gemini 404: no longer available") if mid in dead else (True, ""))[1])
    monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(DR, "discover", lambda dead=(), get=None: {"chosen": {r: OLD_ID + r for r in (JUDGE, PICTURES)}, "claude": {}, "dead": {r: OLD_ID + r for r in dead},
                                                                    "gemini": {"ranked": {r: [NEW_ID + r, OLD_ID + r] for r in (JUDGE, PICTURES)}}}); return asked


@pytest.mark.parametrize("role,priced", ((JUDGE, False), (JUDGE, True), (PICTURES, False), (PICTURES, True)))
def test_one_stray_not_found_never_moves_a_proven_model_that_still_answers(judged, monkeypatch, role, priced):
    asked = _google(monkeypatch, dead=())
    if priced:
        core.set_setting("MODEL_PRICES", json.dumps({NEW_ID + role: {"in": 1, "out": 3}})); real = DR.discover
        monkeypatch.setattr(DR, "discover", lambda dead=(), get=None: (lambda f: dict(f, chosen=dict(f["chosen"], **{role: NEW_ID + role})))(real(dead)))
    for _ in range(2): M._refresh_models(role)
    assert _tab()[role] == OLD_ID + role and _ready() and NEW_ID + role not in asked, (_tab(), asked)      # RED: moved on one 404
    assert not _acts(kind="model_dead") and not _acts(kind="text_model_switch") and len(_held_lines()) == 1


def test_with_the_drift_book_switched_off_a_proven_model_is_not_switched_in_silence(judged, monkeypatch):
    core.set_setting("DRIFT_ON", "FALSE"); monkeypatch.setattr(M, "FAKE", True)      # the made-up list names other ids for every role
    M.discover_models(); assert _tab()[JUDGE] == OLD_ID + JUDGE and _ready()             # RED: moved, no word to anybody
    M.discover_models(dead=(JUDGE,)); assert _tab()[JUDGE] == "fake-pro"


@pytest.mark.parametrize("role,name", ((JUDGE, "film_judge"), (PICTURES, "stills_look")))
def test_a_proven_model_that_is_really_gone_is_replaced_its_proof_marked_and_he_is_told_once(judged, monkeypatch, role, name):
    _google(monkeypatch, dead=(OLD_ID + role,)); was = DR.proofs_on(role); assert [p["proof"] for p in was] == [name]
    for _ in range(3): M._refresh_models(role)
    assert _tab()[role] == NEW_ID + role and not _ready()                      # production goes on with a model that answers; nothing is judged by an unproven one
    fell = _kinds("proof_fell"); assert len(fell) == 1 and (fell[0]["from"], fell[0]["to"]) == (OLD_ID + role, NEW_ID + role)
    assert json.loads(fell[0]["detail"]) == {"proof": name, "version": was[0]["version"]}      # what K1's own start of the proof will read
    c = _acts(kind="text_model_switch"); assert len(c) == 1 and c[0]["tier"] == "now" and "no Short or video is made" in c[0]["text"] and "Rs " in c[0]["text"], c


def test_a_model_no_proof_stands_on_moves_as_before(judged, monkeypatch):
    DOOR._put("JUDGE-D", DOOR.CALIBRATED, "fail", {"form": "D", "version": DOOR._judge_version()})
    assert DR.proofs_on(JUDGE) == [] and DR.proofs_on("sonnet") == [] and [p["proof"] for p in DR.proofs_on(PICTURES)] == ["stills_look"]
    _state(JUDGE, state="probation", cand=OLD_ID + JUDGE, cur=OLD_ID + JUDGE, prev="gone-" + JUDGE)
    for _ in range(3): DR.report_failure(JUDGE, RuntimeError("Gemini 400: invalid request"))
    assert _tab()[JUDGE] == "gone-" + JUDGE


# ------------------------------------------------------------------ 6. an upload whose job was cut off before its record (the desk's sixth item)
class _JobEnded(BaseException):
    """The machine is gone: nothing after this line runs, no except clause included."""


def _cut_off_after_the_upload(monkeypatch, setting, short, sid, others, on_file=None):
    """YouTube takes the upload (private: his HD gate is on), its row stands on Upload_Hashes, and the job ends before the Short's own record. The next
    passes adopt it. `others`: Instagram and Facebook are connected, so they are sent after it - each writes a sent row of its own. `on_file`: the hash the
    ledger's row holds instead of the real one."""
    from whatifs import launch as LA
    setting("HD_GATE_ON", "TRUE"); setting("ANTI_MYTH_ON", "TRUE"); n = _count(monkeypatch); real = DOOR.record_sent; cut = []
    if not others: monkeypatch.setattr(REL, "connected", lambda p: "" if p == "youtube" else "not connected")
    short(sid, waits=False); core.store().update("Specials", "id", sid, {"script": json.dumps([{"who": "N", "line": f"The Moon is gone, says {sid}."}])})
    DOOR.record(sid, "pass", {}, _row(sid)["sha"], "j1"); assert LA.upload_check() == "passed"
    def ends(fid, digest, vid=""): cut.append(vid); raise _JobEnded()
    monkeypatch.setattr(DOOR, "record_sent", ends)
    with pytest.raises(_JobEnded): REL.settle(NOW + H)
    monkeypatch.setattr(DOOR, "record_sent", real)
    led = [r for r in core.store().rows(PUB.LEDGER) if r["yt_id"] == cut[0]]; assert len(cut) == 1 and [r["file_sha"] for r in led] == [_row(sid)["sha"]] and not _recs(sid)["youtube"]["native_id"]
    if on_file is not None: core.store().update(PUB.LEDGER, "yt_id", cut[0], {"file_sha": on_file})
    for h in (2, 3, 4): REL.settle(NOW + h * H)
    assert n["youtube"] == 1 and _recs(sid)["youtube"]["native_id"] == cut[0] and n["instagram"] == n["facebook"] == int(others), n      # adopted, never a second copy
    return cut[0]


def _opened(vid):
    from whatifs import hdgate as HG
    why = HG.go_public(vid, NOW + 5 * H)[1]; return PUB.yt_read(vid).get("privacy") == "public", why


def _adopted_lines(vid): return _acts(dedupe_key=f"adopted|{vid}")


@pytest.mark.parametrize("others", (False, True))
def test_a_passed_short_whose_job_was_cut_off_after_the_upload_is_opened(monkeypatch, setting, short, others):
    vid = _cut_off_after_the_upload(monkeypatch, setting, short, "SHK261", others)
    opened, why = _opened(vid); assert opened, why                             # RED with YouTube alone: private for good, "the pass is for another cut"
    assert DOOR.sent_digest("SHK261", vid) == _row("SHK261")["sha"] and not _adopted_lines(vid)


@pytest.mark.parametrize("others", (False, True))
def test_an_adopted_upload_of_another_cut_stays_private(monkeypatch, setting, short, others):
    vid = _cut_off_after_the_upload(monkeypatch, setting, short, "SHK262", others, on_file="f" * 64)
    opened, why = _opened(vid); assert not opened and "another cut" in why, why      # RED with the others on: opened, on the word of Instagram's and Facebook's own rows


@pytest.mark.parametrize("others", (False, True))
def test_an_adopted_upload_with_no_hash_on_file_stays_private_and_he_is_told_once(monkeypatch, setting, short, others):
    vid = _cut_off_after_the_upload(monkeypatch, setting, short, "SHK263", others, on_file="")
    opened, why = _opened(vid); assert not opened, why                         # RED with the others on: opened on a guess
    lines = _adopted_lines(vid); assert len(lines) == 1 and "stays private" in lines[0]["text"], lines      # RED: no word to him


def _the_sent_line_of_a_long_video():
    """The one statement of episode._finish that writes which cut of a long video went up."""
    from whatifs import episode
    tree = ast.parse(open(episode.__file__, encoding="utf-8").read())
    hit = [n for n in ast.walk(tree) if isinstance(n, ast.Try) and len(n.body) == 1 and "record_sent" in ast.dump(n.body[0])]
    assert len(hit) == 1; return compile(ast.Module(body=hit, type_ignores=[]), "episode.py", "exec")


@pytest.mark.parametrize("on_file,opens", (("the judged cut", True), ("another cut", False), ("", False)))
def test_an_adopted_long_video_is_known_by_the_cut_that_went_up_never_by_todays_master(setting, clip, on_file, opens):
    ep, vid, judged = "EPK264", "VK264", REL.sha(clip); up = {"the judged cut": judged, "another cut": "f" * 64}.get(on_file, "")
    core.store().append("Episodes", [{"episode_id": ep, "title": "Case 9", "status": "AWAITING_APPROVAL", "yt_id": vid}])
    core.store().append(PUB.LEDGER, [{"ts": core.iso(NOW), "yt_id": vid, "kind": "long", "file_sha": up, "script_sha": "s", "public_at": ""}])
    DOOR.record(ep, "pass", {}, judged, "j1")
    for _ in range(2): exec(_the_sent_line_of_a_long_video(), {"DOOR": DOOR, "REL_": REL, "ep": ep, "vid": vid, "master": clip, "_adopted": True, "log": lambda *a, **k: None, "scrub": str})
    ok, why = DOOR.may_go_public(ep, "R6", None, "long", NOW); assert ok is opens and (opens or "another cut" in why), (ok, why)      # RED: today's master was written, so another cut could go public
    assert len(_adopted_lines(vid)) == (1 if not up else 0)
