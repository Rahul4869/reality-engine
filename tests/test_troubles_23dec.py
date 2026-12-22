"""TROUBLES_BRIEF of 22 Dec 2026: each trouble the 70-day test life found (DUET/REPORT_LIVESIM.md), one test per rule of its mend. The lives themselves
are `tools/livesim.py --trouble "<its words>"`; what they said is in DUET/REPORT_TROUBLES.md."""
import datetime as dt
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
    assert starts and starts[0] == 36, starts[:3]                              # no new film is bought while finished ones wait, and the first one keeps the distance too

def test_a_short_that_went_out_as_always_holds_nothing_back(world, yt):
    from whatifs import publicdoor as DOOR
    now = T("2027-01-08 10:00"); world.now = now; _film("SHN1", "2027-01-08T08:00:00Z", nid="v1", state="DONE", posted="2027-01-08T09:00:00Z")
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
