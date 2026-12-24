"""A PROVIDER THAT IS AWAY (24 Dec 2026, the lives of 21 days): four days of "503 overloaded" left the channel silent for twelve, a writer that brought the same story five times for three, and an account WhatsApp had blocked was asked again at every tick.
Offline stand-ins only: no key, no network, no money."""
import copy, datetime as dt, re, subprocess
import pytest, requests
from whatifs import core, dash as DS, digests as DG, drift as DR, models as M, notify as NT, samplekinds as SK, sellers as SL, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST, wa as WA
from tests.test_nolostday_24dec import due, month, row      # noqa: F401 - fixtures
from tests.test_story_run import NOW, go, quick, road      # noqa: F401 - fixtures

H = lambda n: dt.timedelta(hours=n)
CARDS = lambda key="": [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(key)]
OFF = f"FAILED ({SH.AWAY if hasattr(SH, 'AWAY') else 'a provider was away'} [Google answered 503]: held: no maker gave a clip for shot 5)"
def _last(): return SH._rows()[-1]


# ------------------------------------------------------------------ 1a: what the weather is, in every provider's own words
WEATHER = ["Claude 529: overloaded_error", "Gemini 503: The model is overloaded.", "all models failed for story_writer: Claude 529: overloaded_error", "batch create 502: bad gateway", "Gemini TTS 500: internal", "Google image 503: overloaded",
           "Google refused the request (429)", "Google answered 503", "Google answered 503: it may be billed", "Google: no connection", "Google unanswered (ReadTimeout): it may be billed", "fal refused the job (401)", "fal submit answered 502: it may be queued and billed",
           "fal: no connection", "fal submit 503: down", "fal result 504: x", "fal timeout", "Sheets 503: backend", "Google Drive sign-in failed (503)", "503 Server Error: Service Unavailable for url: x", "429 Client Error: Too Many Requests for url: x",
           "no maker gave a clip for shot 5 (Google answered 503)", "HTTPSConnectionPool(host='x'): Max retries exceeded with url: /", "('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))"]
FAULTS = ["Claude 400: bad", "Gemini 404: no such model", "Google refused the request (400)", "fal refused the job (422)", "404 Client Error: Not Found for url: x", "clip: 404 - nothing billed", "a fault stays in the picture of shot 3 (hands: six fingers)",
          "no maker gave a clip for shot 5", "the job's time ran out before its pictures: 8 minutes were left, 20 are needed", "money: Rs 503 for its pictures", "its words need 80.0 s"]
@pytest.mark.parametrize("said", WEATHER)
def test_every_providers_own_words_are_known(said): assert DR.weather(RuntimeError(said)) and DR.away(said)
@pytest.mark.parametrize("said", FAULTS)
def test_what_is_no_weather_stays_a_fault(said): assert not DR.weather(RuntimeError(said)) and not DR.away(said)

def test_the_cause_under_an_error_counts_a_tool_of_ours_and_our_own_money_do_not():
    from whatifs.governor import NoRoom
    try:
        try: raise requests.exceptions.ReadTimeout("slow")
        except Exception as e: raise SP.Held("the look gave no answer") from e
    except SP.Held as e: assert DR.weather(e) and DR.away(e)
    assert DR.weather(requests.exceptions.SSLError("eof")) and not DR.weather(subprocess.TimeoutExpired(["ffmpeg"], 60)) and DR.weather(NoRoom("no room")) and not DR.away(NoRoom("no room"))


# ------------------------------------------------------------------ 1a and 1b: no failed film, no lost day, longer waits
def test_the_weather_never_brings_the_stop_and_waits_one_three_six_twelve_hours(due):
    at = dt.datetime(2026, 12, 26, 3, 0); say = lambda t: f"{t:%Y-%m-%d %H:%M}"
    for i, h in enumerate((1, 3, 6, 12, 12)):
        row(say(at), OFF); ok, why = due(say(at + H(h) - dt.timedelta(minutes=10))); assert not ok and f"the next try comes {h} hours after it" in why, (i, why)
        at += H(h); ok, why = due(say(at)); assert ok, (i, why)
    assert not [c for c in core.store().rows("Owner_Actions") if "No new Short is started" in str(c.get("text"))]

def test_three_faults_of_our_own_still_stop_it_and_a_made_film_starts_the_waits_anew(due):
    for d in ("2026-12-26 03:00", "2026-12-26 13:00", "2026-12-27 03:00"): row(d, "FAILED (the Short failed (KeyError))")
    row("2026-12-27 10:00", OFF); ok, why = due("2026-12-27 20:00"); assert not ok and "72 hours" in why
    row("2026-12-27 21:00", "SCHEDULED", True); row("2026-12-28 22:00", OFF); assert "comes 1 hours after it" in due("2026-12-28 22:30")[1]

@pytest.mark.parametrize("said, word", [("no maker gave a clip for shot 5 (Google answered 503)", "FAILED (a provider was away [Google answered 503]: held: no maker"), ("no maker gave a clip for shot 5", "FAILED (held: no maker")])
def test_the_row_of_a_stopped_film_says_whose_fault_it_was(quick, monkeypatch, said, word):
    def make(*a, **k): raise SP._no({5: said})
    monkeypatch.setattr(SP, "make", make); go(); assert _last()["status"].startswith(word), _last()["status"]

def test_the_makers_own_word_reaches_the_row(monkeypatch, tmp_path):
    """storypics keeps every error to itself: without its cause a stopped film looked like a fault of ours."""
    ep = "SHW1"; SP._FILM.pop(ep, None); SP._count(ep).setdefault("why", {})["mp4", 5] = "clip: Google answered 503 - nothing billed"
    assert "Google answered 503" in SP._off(ep, "mp4", [5]) and SP._off(ep, "mp4", [6]) == "" and SP._off(ep, "png", [5]) == ""

def test_a_look_that_got_no_answer_says_why(monkeypatch, tmp_path):
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: None); monkeypatch.setattr(M, "vision_down", lambda: "Gemini 503: overloaded")
    from tests.test_story_pics import _pic
    p = _pic(tmp_path / "x.png")
    with pytest.raises(SP.Held, match=r"gave no answer.*\(Gemini 503"): SP.look(p, ST.first_list()[0], 1, p, "SHW2")

def test_the_same_story_goes_on_and_what_a_later_story_has_is_not_touched(quick, monkeypatch):
    make = SP.make; n = []
    def once(*a, **k):
        n.append(1)
        if len(n) < 4: raise SP._no({5: "no maker gave a clip for shot 5 (Google answered 503)"})
        return make(*a, **k)
    monkeypatch.setattr(SP, "make", once); at = NOW
    for h in (0, 2, 4, 7): at += H(h); r = go(now=at)
    assert r["ok"] and len({x["slate"] for x in SH._rows()}) == 1 and len(SH._rows()) == 4, [(x["slate"], x["status"]) for x in SH._rows()]

def test_a_story_no_provider_ever_answers_for_lets_the_others_go_first_and_ends_in_the_drawer():
    st = ST.first_list()[0]
    for i in range(12):
        core.store().append("Specials", [{"id": f"SHX{i}", "kind": "short", "ts": core.iso(NOW + H(i)), "status": OFF, "slate": ST.MARK + st["id"], "made": ""}]); core.store().append(ST.TAB, [{"kind": "story", "id": st["id"], "short_id": f"SHX{i}", "json": "{}"}])
        had = next(h for x, h in ST._films() if x["id"] == st["id"]); assert (ST.first()["id"] == st["id"]) == (i < 4) and ST._used_up(had) == (i >= 7), i

def test_a_story_that_was_just_written_is_not_written_again(quick, monkeypatch):
    new = copy.deepcopy(ST.first_list()[3]); new.pop("id"); new.pop("set", None); new["title"] = "What If Nobody Could Lie To You At Night?"; wrote = []
    monkeypatch.setattr(ST, "first_list", lambda: []); monkeypatch.setattr(ST, "open_idea", lambda: None); monkeypatch.setattr(ST, "wish", lambda now=None: None); monkeypatch.setattr(ST, "write", lambda *a, **k: wrote.append(1) or (copy.deepcopy(new), []))
    zero = SP.frame_zero; n = []
    def once(*a, **k):
        n.append(1)
        if len(n) == 1: raise SP.Held("no maker gave a picture for shot 1 (Google answered 503)")
        return zero(*a, **k)
    monkeypatch.setattr(ST, "_late", lambda st, told: False); monkeypatch.setattr(SP, "frame_zero", once); go(); assert SH.away(_last()), _last()["status"]
    go(now=NOW + H(2)); assert len(wrote) == 1 and len({r["slate"] for r in SH._rows()}) == 1, [(r["slate"], r["status"]) for r in SH._rows()]


# ------------------------------------------------------------------ 1b: a finished film whose judge went away in the middle of its looks (the life: two films stood for ever, and with them the whole road)
def _judge_of(monkeypatch, tmp_path, code):
    from tests import test_s1d_joins as J
    from whatifs import filmjudge as FJ, judgejob as JJ, publicdoor as PD
    monkeypatch.setattr(PD, "LEGACY", False); J.calibrated("D"); J._made("SHV1", J.make_film(tmp_path / "f.mp4", 60, shot=1.6)); core.store().update("Specials", "id", "SHV1", {"slate": ST.MARK + "x"}); asked = []
    def look(*a, **k):
        asked.append(1); ok = asked[1:2] and len(asked) >= look.back or len(asked) == 1
        FJ._VOID["why"] = "" if ok else code; return dict(J.YES) if ok else None
    look.back = 99; monkeypatch.setitem(FJ._VOID, "why", ""); monkeypatch.setattr(FJ, "look", look); return look, asked, FJ, PD, JJ

def test_a_judge_that_goes_away_between_two_looks_spends_no_try_and_the_look_it_gave_is_never_paid_twice(monkeypatch, tmp_path):
    look, asked, FJ, PD, JJ = _judge_of(monkeypatch, tmp_path, "transport")
    for _ in range(6): assert FJ.film_verdict("SHV1", "short")[0] == "void"
    assert FJ.tries_of("SHV1") == 0 and len(asked) == 7 and len(PD._rows("SHV1", FJ.SEEN)) == 1 and JJ._asked("SHV1")[0] < JJ.STARTS
    look.back = 8; assert FJ.film_verdict("SHV1", "short")[0] == "pass" and len(asked) == 8, "one more look is asked for, not two"

def test_dropped_lines_may_cost_money_so_they_end_but_not_after_three(monkeypatch, tmp_path):
    look, asked, FJ, PD, JJ = _judge_of(monkeypatch, tmp_path, "lost")
    for _ in range(12): FJ.film_verdict("SHV1", "short")
    assert FJ.tries_of("SHV1") == FJ.LIVE_TRIES and len(PD._rows("SHV1", FJ.TRIED)) == FJ.LOST_TRIES + FJ.LIVE_TRIES and len(asked) == 9

@pytest.mark.parametrize("said, tries", [("Gemini 503: overloaded", 0), ("", 3)])
def test_a_finished_film_whose_last_look_could_not_run_is_not_given_up_in_an_outage(monkeypatch, setting, said, tries):
    from tests import test_stage1b as B
    calls = B._kept_short(monkeypatch, setting, "SHR9"); monkeypatch.setattr(M, "ask_video", lambda *a, **k: calls.append(1)); monkeypatch.setattr(M, "vision_down", lambda: said); t0 = core.now_utc()
    for n in range(6): SH.relook(now=t0 + H(SH.RELOOK_GAP_H * n))
    assert B._steps("SHR9")["relook"]["tries"] == tries and len(calls) == (3 if tries else 6)


# ------------------------------------------------------------------ 1c and 1d: he hears one line, or at once when only he can help
def _stop(monkeypatch, said):
    def make(*a, **k): raise SP._no({5: f"no maker gave a clip for shot 5 ({said})"})
    monkeypatch.setattr(SP, "make", make)

def test_the_weather_is_one_line_once_it_lasts_about_a_day(quick, monkeypatch):
    _stop(monkeypatch, "Google answered 503"); at = NOW
    for h in (0, 1, 3, 6): at += H(h); go(now=at)
    assert not CARDS("special|")
    for h in (12, 12, 12): at += H(h); go(now=at)
    c = CARDS("special|"); assert len(c) == 1 and c[0]["kind"] == "slot_skipped" and "Google has stopped every new Short since" in c[0]["text"] and "Nothing for you to do" in c[0]["text"], c

@pytest.mark.parametrize("said, who", [("fal refused the job (401)", "fal"), ("Google refused the request (403)", "Google")])
def test_a_refused_key_is_said_at_the_second_try_and_leaves_when_a_film_is_made(quick, monkeypatch, said, who):
    make = SP.make; _stop(monkeypatch, said); go(); assert not CARDS("special|"); go(now=NOW + H(1)); c = CARDS("special|")
    assert len(c) == 1 and c[0]["kind"] == "pipeline_stop" and c[0]["text"].startswith(f"{who} refuses our key") and "Nothing for you to do" not in c[0]["text"], c
    monkeypatch.setattr(SP, "make", make); assert go(now=NOW + H(4))["ok"] and CARDS("special|")[0]["status"] == "ANSWERED"


# ------------------------------------------------------------------ 1e: what a crowded seller is asked again costs nothing twice
class _Http:
    def __init__(self, *codes): self.codes, self.n = list(codes), 0
    def post(self, *a, **k):
        self.n += 1; c = self.codes.pop(0); r = requests.Response(); r.status_code = c; r._content = b"{}"; return r

def test_a_5xx_of_google_is_a_refusal_and_is_not_booked(): assert SK._gem({"contents": []}, _Http(503))[0] == "failed" and SK._gem({"contents": []}, _Http(302))[0] == "unsettled"

def test_a_crowded_seller_is_asked_twice_more_inside_the_same_held_money(monkeypatch, tmp_path):
    from tests.test_s1d_sellers import _paid_road, _png, _rows
    waits = []; monkeypatch.setattr(SL.time, "sleep", waits.append); no = {"state": "failed", "usd": 0, "data": None, "why": "Google answered 503"}; line = [no, no, dict(no, state="paid", usd=0.04, data=_png(), why="")]
    sent = _paid_road(monkeypatch, lambda *a, **k: line.pop(0)); p = str(tmp_path / "a.png"); assert SL.buy("pic_google", "a road", "SHW4", p) == p
    assert waits == [5, 20] and len(sent) == 3 and len(_rows("SHW4")) == 1

def test_a_seller_that_stays_away_is_asked_no_further_and_nothing_is_booked(monkeypatch, tmp_path):
    from tests.test_s1d_sellers import _paid_road, _rows
    monkeypatch.setattr(SL.time, "sleep", lambda s: None); sent = _paid_road(monkeypatch, lambda *a, **k: {"state": "failed", "usd": 0, "data": None, "why": "Google answered 503"})
    with pytest.raises(RuntimeError, match="nothing billed"): SL.buy("pic_google", "a road", "SHW5", str(tmp_path / "a.png"))
    assert len(sent) == 3 and _rows("SHW5") == []


# ------------------------------------------------------------------ 2: a writer that is stuck
def _told_again(monkeypatch):
    st = copy.deepcopy(ST.first_list()[1]); st.pop("id", None); return st

@pytest.fixture
def stuck(setting, monkeypatch):
    setting("STORY_ON", "TRUE")
    for k in ("STORY_SECOND_WORDS_ON", "STORY_DRAW_ON", "STORY_RETELL_ON", "STORY_SECOND_READER_ON"): setting(k, "FALSE")
    paid = []; monkeypatch.setattr(ST, "_draft", lambda p, ep: paid.append(("draft", p)) or (_told_again(monkeypatch), [])); monkeypatch.setattr(ST, "judge", lambda *a, **k: paid.append(("judge", "")) or ([], 0, "")); return paid

def test_after_two_stories_we_have_told_the_next_order_goes_elsewhere_and_a_third_is_thrown_away_unread(stuck):
    for i in range(2):
        with pytest.raises(ST.Held, match="this is the story of|nearly the same"): ST.write(f"SH{i}", now=NOW)
    assert "THIS TIME the story comes from the well" not in stuck[0][1] and any(k == "judge" for k, _ in stuck)
    say = ST.ask_words(now=NOW); well = re.search(r"THIS TIME the story comes from the well (\w+) and from no other", say)[1]; st = _told_again(None)
    assert well in ST.WELLS and well != st["well"] and st["title"] in say.split("STORIES WE HAVE TOLD ALREADY")[1]
    del stuck[:]
    with pytest.raises(ST.Held): ST.write("SH3", now=NOW)
    assert [k for k, _ in stuck] == ["draft"], "one draft is paid, and no judge and no rewrite"

def test_a_new_story_ends_it_and_another_reason_never_begins_it(stuck):
    no = lambda note: core.store().append(ST.TAB, [{"kind": "refused", "title": "t", "well": "LOVE", "power": "p", "note": note, "json": "{}"}])
    no("this is the story of 'a' again"); no("something bloody"); no("this is the story of 'a' again"); assert not ST.stuck(); no("its title says nearly the same as 'b', a story of ours"); assert len(ST.stuck()) == 2
    core.store().append(ST.TAB, [{"kind": "ahead", "id": "n", "json": "{}"}]); assert not ST.stuck()

def test_the_next_waiting_story_is_filmed_when_the_writer_is_stuck(setting, monkeypatch):
    """The last films were left, so the writer opens another way (storycold) - but not when it only brings what was told."""
    from whatifs import storycold as COLD
    setting("STORY_ON", "TRUE"); plan = COLD.plan; monkeypatch.setattr(COLD, "plan", lambda *a: dict(plan(*a), left=2)); lies = next(x for x in ST.first_list() if not x.get("set")); monkeypatch.setattr(ST, "untold", lambda now=None: copy.deepcopy(lies))
    def write(*a, **k): raise ST.Held(ST._refused(copy.deepcopy(lies), "SH1", "this is the story of 'a' again"))
    monkeypatch.setattr(ST, "write", write)
    with pytest.raises(ST.Held): ST.story("SH1", now=NOW)
    assert ST.story("SH2", now=NOW)["title"] == lies["title"]


# ------------------------------------------------------------------ 3: WhatsApp refuses everything
@pytest.fixture
def shut(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); sent = []; monkeypatch.setattr(WA, "_wire", lambda body: sent.append(body) or ""); monkeypatch.setattr(WA, "in_window", lambda now=None: True); return sent

def test_any_refusal_is_a_row_and_is_said_on_the_dashboard(shut):
    assert WA.send_text("x", kind="alarm") == ""; assert [r["status"] for r in core.store().rows("WA_Outbox")] == ["refused_send"]
    said = DS._health()["wa_refused"]; assert said.startswith("WhatsApp: Meta refused 1 message in 48 hours") and "dashboard carry every alarm" in said

def test_after_three_refused_alarms_one_try_in_six_hours(shut):
    import time_machine
    t0 = dt.datetime(2027, 1, 5, 6, tzinfo=dt.timezone.utc); tries = []
    with time_machine.travel(t0, tick=False): NT.send("pipeline_stop", "The outside clock stands still.", tier="now", dedupe_key="pipeline_stop|x")
    for k in range(1, 97):      # two days, a tick each half hour
        with time_machine.travel(t0 + H(k / 2), tick=False):
            n = len(shut); NT.alarm_retry()
            if len(shut) > n: tries.append(k / 2)
    assert len(tries) <= 10 and all(b - a >= 6 for a, b in zip(tries[2:], tries[3:])), tries

@pytest.mark.parametrize("wire, via", [("", "whatsapp_failed"), ("wamid.1", "template")])
def test_the_brief_says_what_became_of_it(monkeypatch, setting, wire, via):
    setting("TWO_SCREENS_ON", "FALSE"); monkeypatch.setattr(DG, "FAKE", False); monkeypatch.setattr(WA, "configured", lambda: True); monkeypatch.setattr(WA, "in_window", lambda now=None: False); monkeypatch.setattr(WA, "_wire", lambda body: wire)
    monkeypatch.setattr(DG, "compose", lambda *a: ("*Brief*\nx", None)); assert DG._send_old("daily", now=NOW)["via"] == via


def test_the_practice_drive_keeps_a_files_new_name():
    from tools import livesim_world as W
    w = W.World.__new__(W.World); w.drive = {"d1": {"name": "SH1", "data": b"film", "at": 0, "trashed": False}}
    st, _h, body, _s = w.drives(0, None, "PATCH", "/drive/v3/files/d1", {}, {}, b'{"name": "What If It Rained Up.mp4"}', None)
    assert st == 200 and w.drive["d1"]["name"] == "What If It Rained Up.mp4" and w.drive["d1"]["data"] == b"film"
