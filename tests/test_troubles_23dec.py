"""TROUBLES_BRIEF of 22 Dec 2026: each trouble the 70-day test life found (DUET/REPORT_LIVESIM.md), one test per rule of its mend. The lives themselves
are `tools/livesim.py --trouble "<its words>"`; what they said is in DUET/REPORT_TROUBLES.md."""
import datetime as dt, json, os
import pytest
from whatifs import core, notify as NT
from whatifs.core import store


def rows(kind=None, key=""):
    return [r for r in store().rows("Owner_Actions") if (kind is None or r.get("kind") == kind) and str(r.get("dedupe_key") or "").startswith(key)]

def at(day, hour=9): return dt.datetime.fromisoformat(f"{day}T{hour:02d}:00:00+00:00")


# ------------------------------------------------------------------ trouble 1: Claude's credit ends (10 January 2027)
def _ends(day):
    from whatifs.org import finance as FIN
    FIN.forget(); return FIN.credit_ends(at(day))

def test_he_is_told_7_and_2_days_before_the_credit_ends_each_time_once():
    assert _ends("2027-01-02") == 0 and not rows("recharge")
    assert _ends("2027-01-03") == 1 and _ends("2027-01-03") == 0 and _ends("2027-01-05") == 0
    (c,) = rows("recharge", "credit_end|"); assert NT.asks_him(c), c
    assert "10 January 2027" in c["text"] and "https://platform.claude.com/settings/billing" in c["text"] and "7 days" in c["text"], c["text"]
    assert _ends("2027-01-08") == 1 and _ends("2027-01-09") == 0
    told = rows("recharge", "credit_end|"); assert len(told) == 2 and [NT.asks_him(r) for r in told].count(True) == 1, told      # one card at a time
    assert _ends("2027-01-11") == 0 and len(rows("recharge", "credit_end|")) == 2

def test_a_day_the_clock_missed_is_made_up_for():
    assert _ends("2027-01-04") == 1 and "6 days" in rows("recharge", "credit_end|")[0]["text"]

def test_his_own_lines_say_when_it_ends_and_a_line_he_expects_means_it_does_not(setting):
    setting("CLAUDE_CREDIT_LINES", '[{"usd": 200, "from": "2027-01-11", "until": "2027-02-10"}]')
    assert _ends("2027-01-04") == 0 and _ends("2027-02-03") == 1 and "10 February 2027" in rows("recharge", "credit_end|")[0]["text"]
    setting("CLAUDE_CREDIT_PENDING", '[{"usd": 200, "from": "2027-02-11", "until": "2027-03-10"}]')
    assert _ends("2027-02-08") == 0

def test_a_recharge_he_told_closes_the_card_and_the_second_never_comes():
    from whatifs import dash as D
    assert _ends("2027-01-03") == 1
    assert D.funded("claude", "20")[0] and not [r for r in rows("recharge", "credit_end|") if r["status"] == "OPEN"]
    assert _ends("2027-01-08") == 0 and len(rows("recharge", "credit_end|")) == 1

def test_the_page_that_recharges_itself_needs_no_card(setting):
    setting("AUTO_RELOAD_ON", "TRUE"); assert _ends("2027-01-03") == 0 and not rows("recharge")

def test_both_ticks_ask_it_the_paused_one_and_the_normal_one():
    """The live caller: the clock's tick, in a pause (the pipeline is paused when the credit ends) and out of it."""
    import inspect
    from whatifs import manage as MG
    src = inspect.getsource(MG.tick); assert src.count("FINA.credit_ends()") == 2, "both branches of the tick"

def test_no_card_says_it_will_end_while_one_says_it_ended():
    from whatifs import steward as STW
    assert STW.tell_account("claude", "claude 400: Your credit balance is too low to access the Anthropic API")
    (c,) = rows("recharge"); assert "Your Shorts go on: Google's models write and check them" in c["text"], c["text"]      # true since psyche_g: lived alone, 10 made and 7 public in ten days without Claude
    assert _ends("2027-01-08") == 0

def test_the_two_older_reminders_say_what_really_stops():
    """Without Claude the Shorts go on; without Google or fal nothing new is made. Both said the opposite."""
    import inspect
    from whatifs import manage as MG
    from whatifs.org import finance as FIN
    m, f = inspect.getsource(MG.money_check), inspect.getsource(FIN.morning)
    assert "once the fal or the Google credit runs out" in m and "Without Claude the Shorts go on" in m and "fal or Claude credit" not in m
    assert "If it runs out, no new Short is made" in f and "checks to Claude" not in f


# ------------------------------------------------------------------ trouble 3: YouTube refuses the sign-in
from tests.test_hitjoin_22dec import T, world      # noqa: E402,F401 (the live cells, the proven judge, a clock)
H = dt.timedelta(hours=1)

@pytest.fixture
def yt():
    from whatifs import publish as PUB
    PUB.FAKE_FAULTS.clear(); yield PUB.FAKE_FAULTS; PUB.FAKE_FAULTS.clear()

def _dead(yt, said="401 authError"): yt["youtube"] = {"account": said, "fail": True}
def _film(sid, made, note="", state="RETRY", tries=0, nid="", posted=""):
    """A finished Short on record, with YouTube's row on the release sheet and its clock on the ladder."""
    store().append("Specials", [{"ts": made, "id": sid, "kind": "short", "status": "POSTED" if nid else f"UPLOAD_WAITING ({note[:80]})", "made": made, "checks": "pass", "yt_id": nid}])
    store().append("Release_Sheet", [{"ts": made, "id": sid, "platform": "youtube", "kind": "short", "state": state, "native_id": nid, "tries": tries, "note": note, "checked": made if nid else ""}])
    store().append("Ladder", [{"id": sid, "yt_id": nid, "posted": posted, "state": "POSTED" if posted else "MADE"}])

@pytest.mark.parametrize("said,url,step", [("401 authError", "/actions/workflows/google_signin.yml", 'run "Google Sign-in (one time)" with the box empty'),
                                           ("403 insufficientPermissions", "/actions/workflows/google_signin.yml", "the secret G_REFRESH"),
                                           ("403 channelSuspended", "https://studio.youtube.com", "do the step it names")])
def test_youtube_is_asked_before_every_short_and_a_dead_sign_in_costs_nothing(world, yt, monkeypatch, said, url, step):
    """Before, it was asked only after two failed uploads: the films made meanwhile were paid (Rs 2,252 in the life). The card names the one step that cures it."""
    from whatifs import publicdoor as DOOR
    monkeypatch.setenv("GH_REPO", "o/r"); _dead(yt, said)
    ok, why = DOOR.may_start("short", T("2026-12-27 10:00")); assert not ok and DOOR.skipped(why) == "youtube", why
    (c,) = rows("uploads_private"); assert url in c["text"] and step in c["text"] and "Nothing is paid for meanwhile" in c["text"], c["text"]

def test_the_films_that_waited_go_out_one_by_one_at_the_normal_distance(world, yt, monkeypatch):
    from whatifs import makeup as MU, publicdoor as DOOR, release as REL
    now = T("2027-01-08 10:00"); world.now = now; monkeypatch.setattr(MU, "apart_h", lambda now: 12.0)
    for i in range(3): _film(f"SHW{i}", f"2026-12-3{i}T10:00:00Z" if i < 2 else "2027-01-01T10:00:00Z", REL.YT_WAIT + " (401 authError)")
    went = []
    def short(sid, now=None, **k):
        went.append((sid, now)); store().update_where("Release_Sheet", {"id": sid}, {"native_id": "v" + sid, "state": "DONE", "note": "", "checked": core.iso(now)})
        store().update("Ladder", "id", sid, {"posted": core.iso(now), "yt_id": "v" + sid}); return {}
    monkeypatch.setattr(REL, "short", short); monkeypatch.setattr("whatifs.launch.uploads_open", lambda: True)
    _dead(yt); assert REL.settle(now) == [] and went == []
    yt.clear(); starts = []
    for h in range(0, 60):
        world.now = now + h * H; REL.settle(world.now)
        if DOOR.may_start("short", world.now)[0]: starts.append(h)
    assert [(s, (t - now) / H) for s, t in went] == [("SHW0", 0.0), ("SHW1", 12.0), ("SHW2", 24.0)], went      # the oldest first, never two at once
    assert starts and starts[0] == 24, starts[:3]                              # no new film is bought while finished ones wait; a new one goes out a day after it is made at the earliest: the distance is there by itself

def test_a_short_that_went_out_as_always_holds_nothing_back(world, yt):
    from whatifs import publicdoor as DOOR
    """Every Short goes out a day after it is made (his 24 hours of silence). Lived 65 days: that was read as "it had waited", and in quiet times each film that went out held the next one back."""
    now = T("2027-01-08 10:00"); world.now = now; _film("SHN1", "2027-01-07T08:00:00Z", nid="v1", state="DONE", posted="2027-01-08T09:00:00Z")
    assert DOOR.may_start("short", now)[0]

def test_the_normal_distance_is_the_cadences_own(world, setting):
    from whatifs import makeup as MU, shorts2 as SH
    setting("MAKEUP_ON", "FALSE"); assert MU.apart_h(T("2027-01-08 10:00")) == SH.gap_h()
    setting("MAKEUP_ON", "TRUE"); assert MU.OWED_GAP_MIN_H <= MU.apart_h(T("2027-01-08 10:00")) <= SH.gap_h()


# ------------------------------------------------------------------ trouble 5: a healed trouble no longer costs three days
GONE = "pic_google: Google refused the request (404) - nothing billed"

@pytest.fixture
def cadence(setting, monkeypatch):
    """The cadence with room in the week, the month and the money: only the failed tries decide."""
    from whatifs import shorts2 as SH, makeup as MU
    for k in ("REPAIR_LOOP_ON", "ORG_ON", "PALACE_ON"): setting(k, "TRUE")
    setting("SPLIT_ON", "FALSE"); setting("SHORTS_PER_WEEK", "7"); setting("SHORTS_PER_MONTH", "30"); setting("RESUMED_AT", ""); monkeypatch.setattr(MU, "on", lambda: False)
    def failed(*tries):
        store().append("Specials", [{"ts": core.iso(t), "id": f"SHX{i}", "kind": "short", "title": "x", "status": s} for i, (t, s) in enumerate(tries)])
    return SH, failed

def _maker(monkeypatch, alive):
    from whatifs import steward as STW
    monkeypatch.setattr(STW, "maker_alive", lambda kind: alive["is"])

def _status(err):
    from whatifs import shorts2 as SH
    return SH.failed_as(err)

def test_a_failure_the_maker_caused_is_marked_and_no_longer_counts_once_the_maker_is_back(cadence, monkeypatch):
    SH, failed = cadence; alive = {"is": False}; _maker(monkeypatch, alive); s = _status(RuntimeError(GONE)); now = at("2027-01-08")
    assert s.startswith("FAILED (outside, maker: pic_google: Google refused"), s
    failed(*[(now - dt.timedelta(hours=h), s) for h in (72, 50, 26)])
    ok, why = SH.cadence(now); assert not ok and "72 hours" in why, "the maker is still gone: the wait stands, no try is paid"
    alive["is"] = True
    assert SH.cadence(now) == (True, ""), "back: the next Short is due 24 hours after the last try, never three days"

def test_the_days_wait_after_a_failed_try_stands_so_a_maker_that_only_looks_alive_costs_one_try_a_day(cadence, monkeypatch):
    SH, failed = cadence; alive = {"is": False}; _maker(monkeypatch, alive); s = _status(RuntimeError(GONE)); now = at("2027-01-08")
    failed(*[(now - dt.timedelta(hours=h), s) for h in (60, 40, 10)]); alive["is"] = True
    ok, why = SH.cadence(now); assert not ok and "24 hours after it" in why, why

def test_a_failure_of_quality_and_one_whose_maker_answers_count_as_before(cadence, monkeypatch):
    SH, failed = cadence; _maker(monkeypatch, {"is": True}); now = at("2027-01-08")
    s = _status(RuntimeError("pic_plain: fal result 422 - booked at its bound, USD 0.003")); assert s.startswith("FAILED (pic_plain: fal result 422"), s
    failed((now - dt.timedelta(hours=72), "HELD (short_plain)"), (now - dt.timedelta(hours=50), "FILE_HELD (short_moving)"), (now - dt.timedelta(hours=26), s))
    ok, why = SH.cadence(now); assert not ok and "72 hours" in why, why

def test_a_read_that_did_not_answer_heals_nothing_and_marks_nothing(cadence, monkeypatch):
    SH, failed = cadence; alive = {"is": None}; _maker(monkeypatch, alive); now = at("2027-01-08")
    assert _status(RuntimeError(GONE)).startswith("FAILED (pic_google")
    failed(*[(now - dt.timedelta(hours=h), f"FAILED (outside, maker: {GONE})") for h in (72, 50, 26)])
    assert "72 hours" in SH.cadence(now)[1]

def test_the_sheet_and_the_sign_in_are_healed_the_moment_the_cadence_reads_the_row(cadence):
    SH, failed = cadence; now = at("2027-01-08")
    a, b = _status(RuntimeError("Sheets busy after retries")), _status(core.GoogleSignInDead("Google sign-in failed (400): invalid_grant"))
    assert a.startswith("FAILED (outside, sheet: ") and b.startswith("FAILED (outside, sign-in: "), (a, b)
    assert _status(RuntimeError("Sheets 400: a cell of ours is too long")).startswith("FAILED (Sheets 400"), "our own fault is not an outside one"
    failed((now - dt.timedelta(hours=72), a), (now - dt.timedelta(hours=50), b), (now - dt.timedelta(hours=26), a))
    assert SH.cadence(now) == (True, "")

def test_an_empty_balance_is_healed_when_he_told_his_recharge_or_the_service_answered(cadence, setting):
    from whatifs import dash as D, steward as STW
    SH, failed = cadence; now = core.now_utc(); err = RuntimeError("fal result 403: User is locked. Reason: Exhausted balance. Top up your balance")
    s = _status(err); assert s.startswith("FAILED (outside, money fal: "), s
    failed(*[(now - dt.timedelta(hours=h), s) for h in (72, 50, 26)]); STW.tell_account("fal", err)
    assert "72 hours" in SH.cadence(now)[1]
    D.funded("fal", "20"); assert not [r for r in rows("recharge", "recharge|fal") if r["status"] == "OPEN"], "his word closes the card that asked for it"
    assert SH.cadence(now) == (True, "")

def test_googles_own_money_is_healed_when_google_answers_again(cadence, setting):
    SH, failed = cadence; now = core.now_utc(); s = _status(RuntimeError("Gemini 429: Your project has exceeded its monthly spending cap"))
    assert s.startswith("FAILED (outside, money google: "), s
    failed(*[(now - dt.timedelta(hours=h), s) for h in (72, 50, 26)]); setting("GOOGLE_STOP_AT", core.iso(now))
    assert "72 hours" in SH.cadence(now)[1]
    setting("GOOGLE_STOP_AT", ""); assert SH.cadence(now) == (True, "")

def test_a_makers_life_is_one_free_read_of_its_own_page(monkeypatch):
    """The free reads: Google's model by its name, fal's own listing. No answer = None (nothing is known)."""
    import requests
    from whatifs import steward as STW, scout as SC
    monkeypatch.setattr(STW, "FAKE", False); asked = []
    class A:
        def __init__(self, c): self.status_code = c
    monkeypatch.setattr(requests, "get", lambda url, **k: asked.append(url) or A(404)); assert STW.maker_alive("pic_google") is False and asked[0].endswith("/v1beta/models/gemini-nano-banana-3")
    monkeypatch.setattr(requests, "get", lambda url, **k: A(200)); assert STW.maker_alive("pic_google") is True
    monkeypatch.setattr(requests, "get", lambda url, **k: A(503)); assert STW.maker_alive("pic_google") is None
    monkeypatch.setattr(SC, "fal_status", lambda ids: {i: "missing" for i in ids}); assert STW.maker_alive("clip_heygen_768_5s") is False
    def off(ids): raise RuntimeError("no connection")
    monkeypatch.setattr(SC, "fal_status", off); assert STW.maker_alive("clip_heygen_768_5s") is None


# ------------------------------------------------------------------ trouble 6: the stranger's model is withdrawn
ANSWER = {"about": "What if you sank into a corn silo", "understood_at_s": 2, "voice": {"clear": "yes"}, "watch": 7, "mismatch": [], "defects": []}

@pytest.fixture
def eyes(monkeypatch, tmp_path):
    """The stranger with real roads (never the offline answer): `say(role) -> an exception or an answer`, and what was asked, in order."""
    from whatifs import models as M, stranger as ST
    film = tmp_path / "f.mp4"; film.write_bytes(b"x"); asked, ids = [], {"gem_pro": "g-pro-1", "gem_flash": "g-flash-1"}
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(ST, "FAKE", False); monkeypatch.setattr(ST.time, "sleep", lambda s: None); monkeypatch.setattr(ST, "_door", lambda *a: (True, ""))
    monkeypatch.setattr(ST, "small_copy", lambda p, out, seconds=None: str(film)); monkeypatch.setattr(M, "model", lambda r: ids.get(r)); monkeypatch.setattr(M, "_refresh_models", lambda r=None: ids.update(new) or None)
    new, says = {}, {}
    def gem(role, *a, **k):
        asked.append(ids[role]); s = says.get(ids[role])
        if isinstance(s, Exception): raise s
        import json; return json.dumps(s or ANSWER)
    monkeypatch.setattr(M, "_gemini", gem)
    return dict(film=str(film), asked=asked, new=new, says=says, ST=ST, M=M, look=lambda: ST.look(str(film), "What if you sank into a corn silo?", "Corn silo", "SH1", str(tmp_path)))

G404 = RuntimeError("Gemini 404: models/g-pro-1 is not found for API version v1beta")

def test_a_withdrawn_model_is_followed_by_the_newer_one_of_its_role_then_by_the_ladders_next(eyes):
    eyes["says"]["g-pro-1"] = G404; eyes["new"]["gem_pro"] = "g-pro-2"
    assert eyes["look"]()["status"] == "pass" and eyes["asked"] == ["g-pro-1", "g-pro-2"]
    eyes["asked"].clear(); eyes["says"]["g-pro-2"] = RuntimeError("Gemini 404: models/g-pro-2 is not found"); eyes["new"].clear()
    assert eyes["look"]()["status"] == "pass" and eyes["asked"] == ["g-pro-2", "g-flash-1"], "no newer one: the ladder's next look, as the picture checks have it"

def test_a_busy_minute_and_an_answer_nobody_can_read_never_go_to_the_smaller_model(eyes):
    eyes["says"]["g-pro-1"] = RuntimeError("Gemini 503: overloaded")
    assert eyes["look"]()["status"] == "unread" and set(eyes["asked"]) == {"g-pro-1"}
    eyes["asked"].clear(); eyes["says"]["g-pro-1"] = {"about": ""}
    r = eyes["look"](); assert r["status"] == "unread" and set(eyes["asked"]) == {"g-pro-1"} and not r["why"].startswith(eyes["ST"].NOBODY)

def test_with_no_model_at_all_he_reads_that_nobody_could_look(eyes, world):
    from whatifs import contract as CON, specials as SP
    eyes["says"].update({"g-pro-1": G404, "g-flash-1": RuntimeError("Gemini 404: models/g-flash-1 is not found")})
    r = eyes["look"](); assert r["status"] == "unread" and r["why"].startswith(eyes["ST"].NOBODY), r
    store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": "SH1", "stage": "short_file", "feature": "short_stranger", "status": CON.NA, "evidence": CON._stranger({"stranger": r})[1]}])
    SP.keep_short(None, "SH1", "not every check ran and passed (short_stranger)", fid="abc")
    (c,) = rows("special_held"); assert "nobody could look at it" in c["text"] and "again by itself" in c["text"] and "did not pass" not in c["text"] and "understood" not in c["text"], c["text"]

def test_the_card_about_kept_shorts_says_it_too_and_never_calls_it_a_fault_of_the_film(world, setting):
    from whatifs import shorts2 as SH, contract as CON
    store().append("Specials", [{"ts": core.iso(), "id": "SH1", "kind": "short", "title": "x", "made": core.iso(), "status": "HELD (short_stranger)", "file": "drive:abc"}])
    store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": "SH1", "stage": "short_file", "feature": "short_stranger", "status": CON.NA, "evidence": "COULD NOT LOOK"}])
    SH._breaker(store().rows("Specials")); (c,) = rows("shorts_kept")
    assert "nobody could look at it" in c["text"] and "did not pass" not in c["text"] and "fault the pipeline found" not in c["text"], c["text"]
    store().update("Feature_Ledger", "episode_id", "SH1", {"status": "FAIL", "evidence": "A stranger ... never understood"}); store().update("Owner_Actions", "id", c["id"], {"status": "ANSWERED", "dedupe_key": "old"})
    SH._breaker(store().rows("Specials")); assert "did not pass" in rows("shorts_kept")[-1]["text"], "a stranger who looked and did not understand it is said as before"


# ------------------------------------------------------------------ trouble 6: the film judge's own model is withdrawn (lived: 13 Shorts paid, Rs 3,187, not one judged)
@pytest.fixture
def judge(world, setting, monkeypatch):
    """The film judge proven, one finished Short waiting for it; `page["there"]` = what its model's own free page says."""
    from whatifs import publicdoor as DOOR, steward as STW, filmjudge as FJ
    import json
    monkeypatch.setattr(DOOR, "LEGACY", False); monkeypatch.setattr(DOOR, "stills_proven", lambda: (True, "the stills proof passed")); monkeypatch.setattr(FJ, "_model", lambda: "g-judge-1")
    for k in ("google_short", "youtube_refuses"): monkeypatch.setattr(DOOR, k, lambda *a: "")
    for ep in ("JUDGE-D", "JUDGE"): store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": ep, "stage": DOOR.STAGE, "feature": DOOR.CALIBRATED, "status": "pass", "evidence": json.dumps({"version": DOOR._judge_version()})}])
    store().append("Specials", [{"ts": core.iso(), "id": "SHW1", "kind": "short", "format": "D", "status": DOOR.NO_VERDICT, "made": core.iso(), "checks": "pass"}])
    page = {"there": True, "asked": [], "fn": []}
    monkeypatch.setattr(STW, "google_model_there", lambda mid: page["asked"].append(mid) or page["there"], raising=False)
    monkeypatch.setattr(DOOR, "_judge", lambda: lambda fid, kind, path: page["fn"].append(fid) or ("void", {}))
    page["job"] = lambda: getattr(DOOR, "_JUDGE_PAGE", {}).clear()                                   # the next job: nothing remembered
    page["job"](); yield DOOR, page; page["job"]()

def test_a_judge_whose_model_is_gone_starts_nothing_and_he_reads_it_once(judge):
    DOOR, page = judge; assert DOOR.may_start("short", form="D")[0] and page["asked"] == ["g-judge-1"]
    page["there"] = False
    for _tick in range(3): page["job"](); ok, why = DOOR.may_start("short"); assert not ok and "no longer offers" in why, why
    (c,) = rows("judge_void", DOOR.VOID_KEY); assert c["status"] in ("OPEN", "QUEUED") and "No Short or video is made or paid for meanwhile" in c["text"] and "no longer offers the film judge's model" in c["text"], c["text"]
    page["there"] = True; page["job"](); assert DOOR.may_start("short")[0] and rows("judge_void", DOOR.VOID_KEY)[-1]["status"] not in ("OPEN", "QUEUED"), "it opens and the card closes by itself"

def test_a_film_that_waits_loses_no_try_and_no_day_while_the_judges_model_is_gone(judge):
    DOOR, page = judge; now = core.now_utc(); page["there"] = False
    for h in range(4): page["job"](); DOOR.sweep(now + dt.timedelta(hours=6 * h))
    assert page["fn"] == [] and DOOR.waited_h("SHW1") == 0
    page["there"] = True; page["job"](); DOOR.sweep(now + dt.timedelta(hours=25)); assert page["fn"] == ["SHW1"]

def test_a_page_that_does_not_answer_stops_nothing_and_a_job_asks_it_once(judge):
    DOOR, page = judge; page["there"] = None
    for _ in range(4): assert DOOR.judge_ready("D")[0]
    assert page["asked"] == ["g-judge-1"]


# ------------------------------------------------------------------ trouble 12: Google's own word is the last one on its balance
def test_a_refusal_is_never_booked_as_billed_and_a_money_stop_is_named():
    from whatifs import samplekinds as SK
    class A:
        status_code = 429
        def __init__(self, t): self.t = t
        @property
        def text(self):
            if self.t is None: raise OSError("the connection broke")
            return self.t
    for t, end in ((None, "(429)"), ("slow down", "(429)"), ("Your project has exceeded its monthly spending cap.", "its monthly spending cap is reached")):
        state, data, why = SK._gem({}, type("H", (), {"post": lambda self, *a, **k: A(t)})()); assert state == "failed" and data is None and why.endswith(end), (t, state, why)

def test_the_card_of_an_empty_google_stands_while_google_says_so_whatever_our_own_count_says(world, setting, monkeypatch):
    from whatifs import settle as SE, steward as STW, dash as D, publicdoor as DOOR
    monkeypatch.setattr(DOOR, "google_short", lambda *a: ""); monkeypatch.setattr(D, "_balance_rows", lambda: [{"id": "google", "name": "Google", "state": "OK"}])
    STW.tell_account("google", "Gemini 429: Your prepayment credits are depleted"); (c,) = rows("recharge", "recharge|google")
    assert SE.balance_settled(c) == "", "the life closed it and sent it anew 30 times in ten days"
    assert "No new Short is made until it is topped up" in c["text"]
    setting("GOOGLE_STOP_AT", ""); assert SE.balance_settled(c) == "Google reads enough again"


# ------------------------------------------------------------------ trouble 15: words that were untrue or of no use
def test_the_price_duty_the_code_does_by_itself_is_never_asked_and_an_old_one_closes(world, setting):
    from whatifs.org import duties as DU
    setting("DUTIES_ON", "TRUE"); now = at("2026-12-28"); DU.seed(store(), now); assert not [r for r in store().rows("Duties") if "Flash text price" in r["what"]]
    old = DU.GONE[0]; store().append("Duties", [{"date": "2027-01-01", "what": old, "where": "", "cells": "PRICE_GEM_FLASH_IN", "done": "", "told": core.iso(now), "late": "", "was": "{}", "every": ""}])
    NT.send("duty", "x", [("Done", "x")], dedupe_key=f"duty|2027-01-01|{old}"); DU.sweep(now=at("2027-01-05"))
    assert str(next(r for r in store().rows("Duties") if r["what"] == old)["done"]).endswith("(the code does it by itself)") and not [r for r in rows("duty") + rows("duty_late") if r["status"] == "OPEN"]

def test_his_answer_to_the_kept_shorts_card_promises_no_moment(world, monkeypatch):
    from whatifs import shorts2 as SH, specials as SP
    monkeypatch.setattr(SH, "judged_only", lambda r: True); SH._breaker([{"id": "SH1", "ts": core.iso(), "made": core.iso(), "status": "FILE_HELD (short_stranger)", "file": "drive:abc"}])
    (c,) = rows("shorts_kept"); assert "at once" not in c["text"] and "at its normal time" in c["text"] and "with no answer the next Short is made after a 72-hour wait" in c["text"], c["text"]
    assert "at once" not in SP._kept_answer({}, "SHORTS KEPT KEEP SH1")

@pytest.mark.parametrize("shut,n", [(True, 0), (False, 1)])
def test_his_last_words_are_asked_only_while_a_long_video_can_be_made(world, setting, monkeypatch, shut, n):
    from whatifs import governor as G
    from whatifs.org import verdicts as VER
    now = core.now_utc(); day = dt.timedelta(days=1); setting("MAKER_LINE_ON", "TRUE"); setting("OWNER_VERDICT_ON", "TRUE"); setting("OWNER_VERDICT_SINCE", core.iso(now - 20 * day)); monkeypatch.setattr(G, "_long_shut", lambda: shut)
    store().append("Ladder", [{"id": "SHA", "yt_id": "v1", "state": "PUBLIC", "posted": core.iso(now - day / 2), "topic": "x", "title": "A"}, {"id": "SHB", "yt_id": "v2", "state": "PUBLIC", "posted": core.iso(now - 15 * day), "topic": "y", "title": "B"}])
    store().append("Owner_Actions", [{"id": f"A{i}", "kind": "special_ready", "episode_id": s, "status": "ANSWERED", "created": core.iso(now)} for i, s in enumerate(("SHA", "SHB"))])
    store().append("Owner_Verdicts", [dict(VER.EMPTY, ref=s, kind="short", title=s, via="eye", action_id=f"A{i}") for i, s in enumerate(("SHA", "SHB"))])
    VER.sync(now); assert [r["episode_id"] for r in rows("maker_line")] == ["SHA"] * n, "and never for a Short of two weeks ago the day the door opens"

def test_the_ready_card_says_that_the_film_judge_has_the_last_word(world, monkeypatch):
    from whatifs import touches as TO, publicdoor as DOOR
    monkeypatch.setattr(DOOR, "LEGACY", False); TO.eye_card("SH1", "A", 24, ""); (c,) = rows("special_ready")
    assert "posted by your silence" in c["text"] and "The film judge has not passed it yet: it goes out only once it does" in c["text"], c["text"]
    DOOR.record("SH2", "pass", {}, "d", "j"); TO.eye_card("SH2", "B", 24, ""); assert "film judge" not in rows("special_ready")[-1]["text"]


# ------------------------------------------------------------------ trouble 8: the second picture maker's proof, prepared - nothing bought
def test_the_second_makers_card_is_whole_and_fits_what_the_sample_stops_leave():
    """The three pictures with the man in the set our own stills proof passes (own2, own4, own6_back), the same words, drawn by the second maker from the kept sheet.
    23 Dec, read from the runs' ledgers: Rs 53.1 of the 70 for pictures and Rs 480.5 of the 500 for all samples are spent - no stop is raised for it."""
    from whatifs import samples as SMP, samplekinds as SK
    raw = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "DUET", "SECOND_MAKER_PROOF.json"), "rb").read(); card = json.loads(raw)
    assert SMP.check_card(raw, {}) == [] and card["step"] == "stills" and [i["kind"] for i in card["items"]] == ["pic_second"] * 3
    assert all(i["refs"] == ["kept:sheet_B"] for i in card["items"])
    past = {"p": {"inr": 53.1, "step": "stills"}, "o": {"inr": 427.4, "step": "r2"}}
    assert sum(SK.KINDS[i["kind"]]["bound"] for i in card["items"]) * SMP.USD_INR_FLOOR <= SMP.ceiling("stills", past, 1e9)

def test_the_second_maker_is_in_the_table_only_and_no_short_can_draw_with_it():
    """Until it is proven it is a row a sample run may buy: no job of a Short names it."""
    import glob
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assert [os.path.basename(f) for f in glob.glob(os.path.join(root, "whatifs", "**", "*.py"), recursive=True) if "pic_second" in open(f, encoding="utf-8").read()] == ["samplekinds.py"]
