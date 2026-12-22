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


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    """Five seconds of a real film (Instagram and Facebook take it): these tests are about what happens AFTER a Short is made, so none is rendered."""
    p = str(tmp_path_factory.mktemp("k2") / "clip.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=blue:s=360x640:d=5:r=30", "-f", "lavfi", "-i", "sine=d=5", "-shortest", "-preset", "ultrafast", "-pix_fmt", "yuv420p", p], check=True)
    return p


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


