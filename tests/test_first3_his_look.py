"""FIRST3 (desk, 22 Dec 2026): THE FIRST THREE SHORTS BY HIS OWN LOOK, only if the stills proof FAILED (cell FIRST3_BY_LOOK, ships FALSE). The film judge's
own half stands; only the look over the pictures is unproven, and his tap on the film replaces that half alone: judged in full, then HIS Good on THIS film,
at most 3 films, and nothing else lets one out - not silence, not a switch, not an older card. Offline (WI_FAKE=1), the looks stubbed."""
import ast, datetime as dt, json, os, shutil, subprocess, tempfile
import pytest
from whatifs import core, publicdoor as PD, filmjudge as FJ, shorts2 as SH, touches as TO, notify as NT, release as REL, publish as PUB, specials as SP, stillsproof as SPF
from tests import first3_grid as GRID
from tests.s1j_kit import make_film, GOOD
from tests.test_partb_to import clock                                   # noqa: F401 - the one clock every module reads
from tests.test_s1d_joins import _looks, YES, Reached

T0 = dt.datetime(2026, 12, 21, 6, 0, tzinfo=dt.timezone.utc); H = dt.timedelta(hours=1)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK, TAP = "stills_unproven", "first3_tap"          # the pass's mark and his tap's row, as the design names them


_FILM = []

@pytest.fixture
def film():
    """A 12-second upright film all three platforms take (30 frames a second), made once for this file (a test file asks for no `tmp_path_factory`: test_v12_floor)."""
    if not _FILM:
        d = tempfile.mkdtemp(prefix="first3_"); a = make_film(os.path.join(d, "a.mp4"), 12, shot=1.6, size="540x960")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a), "-r", "30", "-c:a", "copy", os.path.join(d, "film.mp4")], check=True); _FILM.append(os.path.join(d, "film.mp4"))
    return _FILM[0]

@pytest.fixture(autouse=True)
def _world(monkeypatch, setting, clock):          # noqa: F811
    """The real door (no legacy), the clock at T0, uploads open, no mail; the code half and the small copy stood in - the film judge's own tests measure real films."""
    from whatifs import launch as LA, stranger as ST
    monkeypatch.setattr(PD, "LEGACY", False); clock[0] = T0; setting("TWO_SCREENS_ON", "TRUE"); setting("SHORT_EYE_ON", "TRUE"); setting("RELEASE_SHEET_ON", "TRUE"); setting("OWNER_VERDICT_ON", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); monkeypatch.setattr(LA, "uploads_open", lambda: True)
    monkeypatch.setattr(FJ, "measures", lambda p, script="": dict(GOOD)); monkeypatch.setattr(ST, "small_copy", lambda a, b: shutil.copy(a, b))
    SP.register()

def calibrated(form="D", status="pass", version=None):
    """The film judge's own calibration row and nothing else (test_s1d_look.calibrated also writes a PASS of the stills proof, and one PASS shuts this road for ever)."""
    PD._put("JUDGE-" + form, PD.CALIBRATED, status, {"form": form, "version": PD._judge_version() if version is None else version, "mark": 6.5, "marks": {}, "rupees": 0, "run": "t"})

def proof(status, version=None):
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": PD.STILLS_EP, "stage": PD.STAGE, "feature": PD.STILLS_PROOF, "status": status,
                                            "evidence": json.dumps({"version": version or SPF.version(), "marks": {}, "rupees": 0, "run": "t"}), "promise": ""}])

def road(setting, cell="TRUE"):
    """Everything the rule asks for: the switch, the film judge calibrated for form D now, the stills proof failed."""
    setting("FIRST3_BY_LOOK", cell); calibrated("D"); proof("fail")

def short(sid, film, form="D", stills="pass", reviewed=5, clock_=None):
    """A checked Short of form D as shorts2 makes it, handed over on its LIVE road (shorts2._route): its card is written, or Publishing has it."""
    fid, _ = PUB.drive_upload(film, sid + ".mp4")
    rec = {"ts": core.iso(), "id": sid, "kind": "short", "title": "The road tonight", "format": form, "status": "MADE", "made": core.iso(), "file": "drive:" + fid, "sha": REL.sha(film),
           "script": "You wake up at noon.", "premise": "What if a tornado crossed your road?", "sec": "12"}
    core.store().append("Specials", [rec])
    if stills: PD.record_stills(sid, stills, {"noes": ["figure"] if stills == "fail" else [], "inserts": []})
    SH._route(rec, rec["title"], ["You wake up at noon."], None, None, reviewed, core.now_utc())
    return sid

def row(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)
def cards(sid): return [r for r in core.store().rows("Owner_Actions") if r.get("episode_id") == sid and r.get("kind") in ("special_ready", "special_review")]
def good(sid): return str(NT.answer(cards(sid)[-1]["id"], f"SPECIAL GOOD {sid}", who="dash"))
def taps(): return [r["episode_id"] for r in core.store().rows("Feature_Ledger") if r.get("stage") == PD.STAGE and r.get("feature") == TAP]
def told(key): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == key]

@pytest.fixture
def sent(monkeypatch):
    """Every call that sends a film to a platform, with what the Sheet held at that moment: [(platform, the taps on record)]."""
    out = []
    for name in ("yt_upload", "ig_reel", "fb_reel"):
        real = getattr(PUB, name)
        monkeypatch.setattr(PUB, name, lambda *a, _r=real, _n=name, **k: (out.append((_n, taps())), _r(*a, **k))[1])
    return out

def every_road(now):
    """Every road that can send a film without him: the tick's sweeps, the cards' defaults, the older cards asked again, Publishing's own pass."""
    PD.sweep_private(now); PD.sweep(now); NT.expire_defaults(now=now); SP.ready_sweep(); REL.settle(now)


# ------------------------------------------------------------------ CELL OFF = TODAY'S DOOR
def test_with_the_switch_off_the_door_answers_byte_for_byte_as_before():
    assert core.DEFAULTS["FIRST3_BY_LOOK"][0] == "FALSE"
    now = GRID.marks("FALSE"); assert now == GRID.BEFORE, [k for k in GRID.BEFORE if now.get(k) != GRID.BEFORE[k]]
    on = GRID.marks("TRUE")          # and the grid can see the road: with the switch on, the ONE set of records the rule names answers otherwise, and no other
    assert [k for k in GRID.BEFORE if on[k] != GRID.BEFORE[k]] == ["judge pass; proof fail"]

def test_the_switch_ships_false_and_a_blank_or_odd_cell_is_false(setting):
    road(setting, "FALSE"); assert PD.first3("D") is False and not PD.may_start("short", T0, "D")[0]
    for v in ("", "maybe", "0"): setting("FIRST3_BY_LOOK", v); assert PD.first3("D") is False, v
    setting("FIRST3_BY_LOOK", "TRUE"); assert PD.first3("D") is True and PD.may_start("short", T0, "D")[0]


# ------------------------------------------------------------------ OPEN: a judged pass AND his tap = out
def test_a_judged_pass_and_his_tap_let_the_short_out(monkeypatch, setting, film, sent):
    road(setting); seen = _looks(monkeypatch, [YES]); sid = short("SHF1", film)
    c = cards(sid); assert len(c) == 1 and c[0]["kind"] == "special_review" and not c[0]["expires_at"] and not c[0]["default_action"], c      # no clock, no default
    t = c[0]["text"]; assert t.startswith("Your new Short 'The road tonight' waits for YOUR look. The check that compares its pictures is not proven yet, so nothing posts it but your tap."), t
    for x in ("watch it with sound", "is it the same man, in the same style, all through?", "Good posts it.", "Don't publish keeps it off.", "Watch: https://drive.google.com/file/d/"): assert x in t, (x, t)
    assert "silence" not in t and "goes public" not in t and json.loads(c[0]["buttons"]) == [["Good", f"SPECIAL GOOD {sid}"], ["Don't publish", f"SPECIAL STOP {sid}"]], t
    assert PD.sweep(T0)["judged"] == [sid] and len(seen) == 2                       # judged in full, though the stills proof is missing
    r = PD._rows(sid, PD.VERDICT)[-1]; assert r["status"] == "pass" and PD._ev(r)[MARK] is True and PD.verdict(sid) == (MARK, REL.sha(film))      # a pass that says what stands behind it
    ok, why = PD.may_go_public(sid, "R1", film, "short", T0); assert not ok and why == "YouTube Short: waits for his own tap"
    assert good(sid) == f"posted {sid}" and row(sid)["status"] == "POSTED" and PD.may_go_public(sid, "R4", None, "short", T0) == (True, "pass")
    assert [n for n, _t in sent] == ["yt_upload", "ig_reel", "fb_reel"] and all(t == [sid] for _n, t in sent), sent      # his tap was on record BEFORE anything was sent

def test_his_tap_before_the_verdict_waits_for_the_judge_and_then_posts(monkeypatch, setting, film, sent):
    road(setting); _looks(monkeypatch, [YES]); sid = short("SHF2", film)
    good(sid); assert sent == [] and taps() == [sid] and row(sid)["status"] == PD.NO_VERDICT      # his tap never stands in for the film judge
    PD.sweep(T0 + H); REL.settle(T0 + H); assert row(sid)["status"] == "POSTED" and len(sent) == 3

def test_a_tap_in_a_pause_posts_at_resume(monkeypatch, setting, film, sent):
    from whatifs import manage as MG
    road(setting); _looks(monkeypatch, [YES]); sid = short("SHF3", film); PD.sweep(T0)
    monkeypatch.setattr(MG, "paused", lambda *a, **k: True); good(sid); assert sent == [] and taps() == [sid]
    monkeypatch.setattr(MG, "paused", lambda *a, **k: False); REL.settle(T0 + H); assert row(sid)["status"] == "POSTED" and len(sent) == 3

def test_dont_publish_keeps_it_off_and_uses_no_tap(monkeypatch, setting, film, sent):
    road(setting); _looks(monkeypatch, [YES]); sid = short("SHF4", film); PD.sweep(T0); assert PD.verdict(sid)[0] == MARK
    assert str(NT.answer(cards(sid)[0]["id"], f"SPECIAL STOP {sid}")).startswith("not published"); every_road(T0 + 400 * H)
    assert sent == [] and taps() == [] and row(sid)["status"].startswith(PD.HIS_WORD)

def test_nothing_is_sent_when_his_tap_could_not_be_written(monkeypatch, setting, film, sent):
    road(setting); _looks(monkeypatch, [YES]); sid = short("SHF5", film); PD.sweep(T0); assert PD.verdict(sid)[0] == MARK; real = PD._put
    monkeypatch.setattr(PD, "_put", lambda f, feature, *a: (_ for _ in ()).throw(RuntimeError("the Sheet did not answer")) if feature == TAP else real(f, feature, *a))
    good(sid); every_road(T0 + 400 * H); assert sent == [] and taps() == []


# ------------------------------------------------------------------ NO TAP = NEVER OUT
def test_no_tap_and_silence_never_let_it_out(monkeypatch, setting, film, sent, clock):          # noqa: F811
    road(setting); _looks(monkeypatch, [YES]); sid = short("SHN1", film)
    for h in (0, 24, 25, 72, 73, 13 * 24): clock[0] = T0 + h * H; every_road(clock[0])
    assert sent == [] and taps() == [] and PD.verdict(sid)[0] == MARK and row(sid)["status"] == "AWAITING_APPROVAL" and cards(sid)[0]["status"] == "OPEN"      # it still waits for him

def test_a_late_card_of_the_older_kind_never_lets_it_out(monkeypatch, setting, film, sent, clock):          # noqa: F811
    road(setting, "FALSE"); _looks(monkeypatch, [YES]); sid = short("SHN2", film); assert cards(sid)[0]["kind"] == "special_ready"      # its card had a clock: written before the switch
    setting("FIRST3_BY_LOOK", "TRUE"); PD.sweep(T0); assert PD.verdict(sid)[0] == MARK
    clock[0] = T0 + 25 * H; every_road(clock[0]); assert cards(sid)[0]["status"] == "DEFAULTED"          # his silence ran ...
    for h in (26, 60): clock[0] = T0 + h * H; every_road(clock[0])
    assert sent == [] and taps() == []                                                                    # ... and the door refused it

@pytest.mark.parametrize("reviewed", [0, 5])
def test_with_his_eye_switched_off_it_never_goes_out(monkeypatch, setting, film, sent, clock, reviewed):          # noqa: F811
    road(setting); setting("SHORT_EYE_ON", "FALSE"); _looks(monkeypatch, [YES]); sid = short(f"SHN3{reviewed}", film, reviewed=reviewed)
    for h in (0, 1, 73, 100): clock[0] = T0 + h * H; every_road(clock[0])
    if cards(sid): SP.approve(sid)                                                                        # an Approve of the older card is no answer to the question
    REL.settle(clock[0]); assert PD.verdict(sid)[0] == MARK and sent == [] and taps() == []
    assert not PD.may_start("short", clock[0])[0]                                                         # and no money goes into a Short no tap could reach


# ------------------------------------------------------------------ HIS TAP CHANGES NO OTHER NO
@pytest.mark.parametrize("case", ["stills no", "stills void", "stills missing", "judge no", "judge void", "code gate no", "another cut"])
def test_his_tap_never_overrules_another_no(monkeypatch, setting, film, sent, tmp_path, case):
    """The road is open and a sound film goes out on it by his tap (the control); the film beside it, tapped just the same, never does."""
    road(setting); _looks(monkeypatch, [YES]); ok = short("SHOK", film); PD.sweep(T0); assert good(ok) == f"posted {ok}"; n, had = len(sent), taps(); assert (n, had) == (3, [ok])
    _looks(monkeypatch, [dict(YES, captions_ok=False)] if case == "judge no" else [None] if case == "judge void" else [YES])
    if case == "code gate no": monkeypatch.setattr(FJ, "measures", lambda p, script="": dict(GOOD, median_shot_s=3.4))
    sid = short("SHX", film, stills={"stills no": "fail", "stills void": "void", "stills missing": None}.get(case, "pass"))
    if case == "another cut": PD.record(sid, "pass", {MARK: True}, "0" * 64, "j")
    PD.sweep(T0); good(sid)
    for h in (1, 30, 100): every_road(T0 + h * H)
    assert len(sent) == n and not PD.may_go_public(sid, "R1", film, "short", T0)[0], (case, PD.verdict(sid))
    if case in ("stills no", "judge no", "code gate no"): assert PD.verdict(sid)[0] == "fail" and taps() == had      # a film the judge refused uses up none of the three

def test_a_marked_pass_and_a_tap_never_overrule_a_later_stills_no(monkeypatch, setting, film):
    road(setting); _looks(monkeypatch, [YES]); sid = short("SHX2", film); PD.sweep(T0); PD.first3_good(sid)
    assert PD.may_go_public(sid, "R1", film, "short", T0)[0]
    PD.record_stills(sid, "fail", {"noes": ["figure"]}); assert not PD.may_go_public(sid, "R1", film, "short", T0)[0]      # its pictures made again, and the look said no


# ------------------------------------------------------------------ AT MOST THREE, RESTART OR NOT
def _restart(tmp=None):
    """A new process: nothing is remembered but what the Sheet holds."""
    core._store = core.LocalStore(core._store.path); core._settings_cache = None

def test_a_fourth_tap_is_refused_also_after_a_restart(monkeypatch, setting, film, sent):
    road(setting); _looks(monkeypatch, [YES]); ids = [short(f"SHT{i}", film) for i in range(4)]; PD.sweep(T0)
    assert [PD.verdict(x)[0] for x in ids] == [MARK] * 4
    for x in ids[:3]: assert good(x) == f"posted {x}"; _restart()
    n = len(sent); assert n == 9 and PD.first3("D") is False                                             # three carry his tap: the road is shut
    said = good(ids[3]); assert said.startswith("not posted") and "3 Shorts" in said and taps() == ids[:3] and row(ids[3])["status"] == "AWAITING_APPROVAL", said
    _restart(); SP.approve(ids[3]); every_road(T0 + 30 * H); assert len(sent) == n
    PD._put(ids[3], TAP, "good", {}); assert not PD.may_go_public(ids[3], "R1", film, "short", T0)[0]      # even a fourth row, however it came there, opens nothing
    assert PD.may_go_public(ids[2], "R4", None, "short", T0)[0]                                            # and the three stay out

def test_the_same_film_tapped_twice_is_one_of_the_three(monkeypatch, setting, film):
    road(setting); _looks(monkeypatch, [YES]); a, b, c = (short(f"SHU{i}", film) for i in range(3)); PD.sweep(T0)
    for x in (a, a, a, b): assert PD.first3_good(x) == ""
    assert taps() == [a, b] and PD.first3("D") is True and PD.first3_good(c) == "" and PD.first3("D") is False

def test_the_third_film_tapped_before_its_verdict_is_still_judged(monkeypatch, setting, film, sent):
    road(setting); _looks(monkeypatch, [YES]); a, b, c = (short(f"SHV{i}", film) for i in range(3))
    for x in (a, b, c): good(x)
    assert taps() == [a, b, c] and sent == [] and PD.first3("D") is False                                  # shut for a new Short ...
    assert sorted(PD.sweep(T0)["judged"]) == [a, b, c]; REL.settle(T0 + H); assert [row(x)["status"] for x in (a, b, c)] == ["POSTED"] * 3      # ... never for the three that carry his tap


# ------------------------------------------------------------------ IT CLOSES BY ITSELF
def test_one_pass_of_the_proof_shuts_it_for_ever_also_after_a_model_move(monkeypatch, setting):
    road(setting); assert PD.first3("D") is True
    proof("pass"); assert PD.first3("D") is False and PD.may_start("short", T0, "D")[0] and PD.judge_ready("D")[0]      # the ordinary door is open now
    monkeypatch.setattr(SPF, "version", lambda: "a-later-model"); assert not PD.judge_ready("D")[0] and PD.first3("D") is False and not PD.may_start("short", T0, "D")[0]
    proof("fail"); assert PD.first3("D") is False and not PD.may_start("short", T0, "D")[0]                             # not even a new fail opens it again

def test_a_film_that_waits_when_the_proof_passes_keeps_waiting_for_his_tap(monkeypatch, setting, film, sent):
    road(setting); _looks(monkeypatch, [YES]); sid = short("SHP1", film); PD.sweep(T0); proof("pass"); every_road(T0 + 100 * H)
    assert sent == [] and not PD.may_go_public(sid, "R1", film, "short", T0)[0]
    assert good(sid) == f"posted {sid}" and len(sent) == 3

def test_a_film_judged_after_the_proof_passed_is_an_ordinary_pass(monkeypatch, setting, film):
    road(setting); _looks(monkeypatch, [YES]); sid = short("SHP2", film); proof("pass"); PD.sweep(T0)
    assert PD.verdict(sid)[0] == "pass" and MARK not in PD._ev(PD._rows(sid, PD.VERDICT)[-1]) and PD.may_go_public(sid, "R1", film, "short", T0)[0]

def test_the_switch_turned_off_holds_even_a_tapped_film(monkeypatch, setting, film):
    road(setting); _looks(monkeypatch, [YES]); sid = short("SHP3", film); PD.sweep(T0); PD.first3_good(sid); assert PD.may_go_public(sid, "R1", film, "short", T0)[0]
    setting("FIRST3_BY_LOOK", "FALSE"); ok, why = PD.may_go_public(sid, "R1", film, "short", T0); assert not ok and "FIRST3_BY_LOOK" in why

@pytest.mark.parametrize("judge", ["none", "fail", "an older version", "another form"])
def test_with_the_film_judge_itself_unproven_it_is_shut(monkeypatch, setting, film, judge):
    setting("FIRST3_BY_LOOK", "TRUE"); proof("fail"); seen = _looks(monkeypatch, [YES])
    if judge == "fail": calibrated("D"); calibrated("D", status="fail")
    if judge == "an older version": calibrated("D", version="v0")
    if judge == "another form": calibrated("A")
    sid = short("SHJ", film); assert PD.first3("D") is False and PD.first3() is False and not PD.may_start("short", T0, "D")[0]
    assert PD.sweep(T0)["judged"] == [] and seen == [] and PD.verdict(sid)[0] == "void"

def test_without_a_failed_proof_it_is_shut(setting):
    setting("FIRST3_BY_LOOK", "TRUE"); calibrated("D"); assert PD.first3("D") is False                      # never tried: the proof comes first
    proof("fail"); assert PD.first3("D") is True and PD.first3("A") is False and PD.first3("") is False       # form D alone


# ------------------------------------------------------------------ LONG VIDEOS AND SAMPLES: NEVER
@pytest.mark.parametrize("kind", ["long", "compilation", "casefiles"])
def test_no_other_kind_is_started_by_his_look(monkeypatch, setting, kind):
    road(setting); ok, why = PD.may_start(kind, T0); assert not ok and "no proven film judge" in why
    assert len(told(PD.LONG_KEY)) == 1 and not told(PD.VOID_KEY)                                             # the line he gets is true: long videos wait, Shorts do not
    monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long", "compilation", "casefiles")); monkeypatch.setattr(PD, "LEGACY", True)
    assert not PD.may_start(kind, T0)[0]                                                                      # not even the day the long judge exists

def test_a_long_video_and_a_sample_never_pass_by_his_look(monkeypatch, setting, film):
    road(setting); _looks(monkeypatch, [YES]); d = REL.sha(film)
    core.store().append("Episodes", [{"episode_id": "EPL", "title": "t", "status": "AWAITING_APPROVAL", "yt_id": "VL", "slot_et": core.iso(T0 + 30 * H), "updated": core.iso(T0)}])
    for h in (0, 100, 1000): PD.sweep(T0 + h * H)
    assert PD.verdict("EPL")[0] == "void" and PD.waited_h("EPL") == 0.0                                       # not judged, and no day of its wait counted: no proven judge could look
    for x in ("EPL", "SMP1"): PD.record_stills(x, "pass", {}); PD.record(x, "pass", {MARK: True}, d, "j"); PD._put(x, TAP, "good", {}); PD.record_sent(x, d)
    for r in PD.ROADS: assert not PD.may_go_public("EPL", r, None, "long", T0)[0] and not PD.may_go_public("SMP1", r, None, "short", T0)[0], r
    assert not PD.may_go_public("EPL", "R11", None, "carousel", T0)[0]
    monkeypatch.setattr(PUB, "yt_set_privacy", lambda vid, p: True); assert PD.sweep_private(T0) == ["EPL"]      # its clock comes off as for a film with no pass


# ------------------------------------------------------------------ WHAT MAY BE STARTED: taps + waiting films under 3, films made this way under 6
def _made(n, status, sid="SHM", ts=T0):
    core.store().append("Specials", [{"ts": core.iso(ts), "id": f"{sid}{i}", "kind": "short", "format": "D", "status": status, "made": "" if status == SH.MAKING else core.iso(ts)} for i in range(n)])

def test_a_short_starts_while_taps_and_waiting_films_are_under_three(setting):
    road(setting); _made(2, "POSTED", "SHOLD", T0 - 100 * H)                                                 # made before the proof ever ran: none of this road
    assert PD.may_start("short", T0)[0] and PD.may_start("short", T0, "D")[0]
    _made(1, "AWAITING_APPROVAL", "SHA"); PD._put("SHB0", TAP, "good", {}); _made(1, "POSTED", "SHB"); assert PD.may_start("short", T0)[0]      # one waits, one tapped
    _made(1, SH.MAKING, "SHC"); ok, why = PD.may_start("short", T0); assert not ok          # and one in the making: three
    t = told(PD.VOID_KEY)[0]["text"]; assert "3 Shorts are the most for your own look: 1 went by it, 2 wait for it" in t and " his " not in t, t      # he reads it: it speaks to him
    core.store().update("Specials", "id", "SHC0", {"status": TO.STOPPED, "made": core.iso(T0)}); assert PD.may_start("short", T0)[0]      # he said Don't publish: its place is free
    PD.record("SHA0", "fail", {}, "c" * 64, "j"); _made(1, "AWAITING_APPROVAL", "SHD"); assert PD.may_start("short", T0)[0]      # a film the judge refused waits for nothing

def test_never_more_than_six_are_made_this_way(setting):
    road(setting); _made(5, "FILE_HELD (film_verdict)"); assert PD.may_start("short", T0)[0]
    _made(1, "FILE_HELD (film_verdict)", "SHZ"); ok, why = PD.may_start("short", T0); assert not ok and "6" in why
    assert PD.may_start("long", T0)[0] is False and PD.may_start("short", T0)[0] is False                     # a long video that asks in between does not close his line ...
    m = told(PD.VOID_KEY); assert len(m) == 1 and m[0]["status"] == "OPEN" and "6 Shorts were made for your own look, that is the most" in m[0]["text"], m      # ... he is told once that nothing is made, and why

def test_the_outage_line_closes_when_the_road_opens(setting):
    road(setting, "FALSE"); assert not PD.may_start("short", T0)[0] and told(PD.VOID_KEY)[0]["status"] == "OPEN"
    setting("FIRST3_BY_LOOK", "TRUE"); assert PD.may_start("short", T0)[0] and told(PD.VOID_KEY)[0]["status"] == "ANSWERED"

def test_the_job_that_makes_a_short_starts_by_this_road(monkeypatch, tmp_path, setting):
    """THE LIVE CALLER: shorts2.run asks the door twice before any paid call; with the switch off it stops there, with it on it reaches its first step."""
    from tests.test_s1d_clips import _d_run
    _d_run(monkeypatch, tmp_path, setting, judge=None); road(setting, "FALSE"); monkeypatch.setattr(SH, "est_inr", lambda fmt: (_ for _ in ()).throw(Reached(fmt)))
    r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHRUN"); assert r["skipped"] == "judge_void", r
    setting("FIRST3_BY_LOOK", "TRUE")
    with pytest.raises(Reached): SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHRUN")

def test_the_topic_gate_is_asked_as_ever(monkeypatch, setting):
    from whatifs import topicgate as TPG
    road(setting); monkeypatch.setattr(TPG, "proven", lambda: True); monkeypatch.setattr(TPG, "ready", lambda: (False, "the topic gate moved"))
    assert PD.may_start("short", T0) == (False, "the topic gate moved")


# ------------------------------------------------------------------ NO CALLER CAN READ THE MARKED PASS AS A PLAIN ONE
CALLERS = {("publicdoor.py", "may_go_public"), ("publicdoor.py", "sweep_private"), ("publicdoor.py", "waiting"), ("publicdoor.py", "_first3_full"), ("publicdoor.py", "first3_good"),
           ("release.py", "_door")}          # every function that calls publicdoor.verdict(); a new one is added here only after it is read for this

def _door_verdict_callers():
    out = set()
    for dp, _d, fs in os.walk(os.path.join(ROOT, "whatifs")):
        for f in fs:
            if not f.endswith(".py"): continue
            tree = ast.parse(open(os.path.join(dp, f), encoding="utf-8").read())
            names = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names if a.name == "publicdoor"}
            names |= {"." + (a.asname or a.name) for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and str(n.module or "").endswith("publicdoor") for a in n.names if a.name == "verdict"}
            for fn in ast.walk(tree):
                if not isinstance(fn, (ast.FunctionDef, ast.Lambda)): continue
                for n in ast.walk(fn):
                    if not isinstance(n, ast.Call): continue
                    c = n.func
                    if (isinstance(c, ast.Attribute) and c.attr == "verdict" and isinstance(c.value, ast.Name) and c.value.id in names) or \
                       (isinstance(c, ast.Name) and c.id == "verdict" and (f == "publicdoor.py" or ".verdict" in names)): out.add((f, getattr(fn, "name", "lambda")))
    return out

def test_every_caller_of_the_verdict_is_known_and_none_reads_the_marked_pass_as_plain(monkeypatch, setting, film):
    assert _door_verdict_callers() == CALLERS
    road(setting); d = REL.sha(film); PD.record_stills("SHQ", "pass", {}); PD.record("SHQ", "pass", {MARK: True}, d, "j"); assert PD.verdict("SHQ") == (MARK, d) and PD.verdict("SHQ")[0] not in PD.STATES      # a word of its own: == "pass" is never true of it
    PD.record("SHQ2", "pass", {MARK: False}, d, "j"); assert PD.verdict("SHQ2")[0] == MARK                    # the mark there at all = marked: a doubt is no plain pass
    PD.record("SHQ3", "pass", {}, d, "j"); assert PD.verdict("SHQ3") == ("pass", d)
    core.store().append("Specials", [{"id": "SHQ", "kind": "short", "format": "D", "status": "AWAITING_APPROVAL", "made": core.iso(T0), "ts": core.iso(T0)}])
    assert "SHQ" not in [x for x, _k, _p in PD.waiting(T0)]                                                   # judged: never judged twice
    assert REL._door("SHQ", row("SHQ"), film, {}, T0).endswith("waits for his own tap")                       # Publishing: refused, and not as a fail


# ------------------------------------------------------------------ THE PROOFS' WORDS DID NOT MOVE
def test_no_line_the_proofs_hash_has_moved(monkeypatch):
    from tests.test_job45_stills_gate import MAIN_VERSION, RUN2_MODEL
    monkeypatch.setattr(FJ, "_model", lambda: RUN2_MODEL); assert FJ.version() == MAIN_VERSION
