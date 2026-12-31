"""Group 2b (23 Dec 2026): what a fresh reader of pull request 63 found, and January's count as main has it. a: a hit whose series ends because two tries were held
is told, once. b: with two hits at once the older one's card says where the daily follow-ups go. c: a check at the door that crashes is told the second time in a row and the
repair hears it. d: a YouTube that could not be asked is no yes. e: the rupee card promises nothing that no code does. f: what Google AI Pro credit paid is not taken from the
prepaid balance. j: January's count is push.py's alone (27 by its rate), and December's unmade ones are not carried on top."""
import datetime as dt, json, os
import pytest, time_machine
from tests.test_hit_22dec import H, NOW, _their_own_day, _won, ours, pushing, queue      # noqa: F401
from tests.test_hitjoin_22dec import T, world      # noqa: F401
from tests.test_v12_ladder import _monitored, _short
from tests.test_youtube_refuses_22dec import DAY, alarms, rec
from whatifs import breakout as BRK, core, dash as DS, governor as G, ladder as LAD, makeup as MU, publicdoor as DOOR, publish as PUB, push as PU, release as REL, shorts2 as SH, wa as WA
from whatifs.org import finance as FIN

def acts(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]
def hit_card(yt): return next(r for r in acts("breakout") if r.get("dedupe_key") == f"breakout|{yt}")


# ------------------------------------------------------------------ a. a hit whose series is over
def test_a_series_ended_by_two_held_tries_is_told_once_and_its_card_leaves(monkeypatch, ours, pushing):
    _won(monkeypatch); told = lambda: [r for r in acts("strategy") if "LEFT" in r["text"]]
    LAD.order_tried("SHH", "held at the short gate (short_open)", H(1)); assert not told() and hit_card("yt_SHH")["status"] != "ANSWERED"      # one held try: the next one comes
    LAD.order_tried("SHH", "no money (the fund is empty)", H(8)); assert not told()                                                             # no held try
    LAD.order_tried("SHH", "held at the short gate (short_open)", H(14))
    t = told(); assert len(t) == 1 and "2 tries" in t[0]["text"] and "no further" in t[0]["text"] and "Nothing to do" in t[0]["text"], t
    assert hit_card("yt_SHH")["status"] == "ANSWERED" and SH.order_due(H(40)) is None
    LAD.order_tried("SHH", "held at the short gate (short_open)", H(40)); assert len(told()) == 1


# ------------------------------------------------------------------ b. two hits at once
def _second(monkeypatch, at):
    _short("SHB", "What if rain burned?", 0, now=at - dt.timedelta(hours=9)); core.store().update("Specials", "id", "SHB", {"title": "What if rain BURNED?"})
    _monitored(monkeypatch, {"yt_SHB": 30000}); BRK.monitor(at)

def test_a_newer_hit_makes_the_older_ones_card_true(monkeypatch, ours, pushing):
    _won(monkeypatch); was = hit_card("yt_SHH"); assert "one a day while they pull" in was["text"]
    with time_machine.travel(H(30)): _second(monkeypatch, H(30))
    a, b = hit_card("yt_SHH"), hit_card("yt_SHB")
    assert "BURNED" in a["text"] and "one a day while they pull" not in a["text"] and "the newer hit" in a["text"] and "https://youtu.be/yt_SHH" in a["text"], a["text"]
    assert "one a day while they pull" in b["text"] and (a["id"], a["created"], a["status"]) == (was["id"], was["created"], was["status"]) and len(acts("breakout")) == 2      # the same card, no second message
    assert "ONE follow-up" in a["text"] and SH.order_due(H(31))["video_key"] == "SHH" and SH.open_hit(H(31))["video_key"] == "SHB"                                     # and the words are what the code does

def test_an_older_hit_whose_first_follow_up_is_made_is_promised_none(monkeypatch, ours, pushing):
    _won(monkeypatch); LAD.order_done("SHH", "BRK1", H(7))
    with time_machine.travel(H(30)): _second(monkeypatch, H(30))
    assert "ONE follow-up" not in hit_card("yt_SHH")["text"] and "BURNED" in hit_card("yt_SHH")["text"]


# ------------------------------------------------------------------ c. a check at the door that crashes; d. YouTube that could not be asked
def test_a_door_check_that_crashes_twice_in_a_row_is_told_once_and_left_for_the_repair(world, monkeypatch, tmp_path):
    f = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(f)); boom = {"on": True}; real = DOOR.google_short
    monkeypatch.setattr(DOOR, "google_short", lambda form=None: {}["a cell"] if boom["on"] else real(form)); told = lambda: [r for r in acts("judge_void") if r.get("dedupe_key") == DOOR.NO_ANSWER_KEY]
    assert DOOR.tick_start("short")[0] is False and not told() and not f.exists()                       # once is weather: the next check asks again
    ok, why = DOOR.tick_start("short"); assert not ok and "KeyError" in why and len(told()) == 1 and "no new Short is started" in told()[0]["text"]
    assert "KeyError" in f.read_text(encoding="utf-8")                                                  # the record a red job hands to the Repair Bot
    f.unlink(); DOOR.tick_start("short"); assert len(told()) == 1 and not f.exists()                    # neither he nor the bot is told a third time
    boom["on"] = False; DOOR.tick_start("short"); assert told()[0]["status"] == "ANSWERED" and core.S("DOOR_NO_ANSWER", int) == 0

def test_the_tick_asks_the_door_through_it_and_its_job_turns_red_on_the_record():
    src = open(os.path.join(os.path.dirname(core.__file__), "manage.py"), encoding="utf-8").read(); assert 'DOOR.tick_start("short")' in src and 'DOOR.may_start("short")' not in src
    import yaml
    job = yaml.safe_load(open(os.path.join(os.path.dirname(os.path.dirname(core.__file__)), ".github", "workflows", "pipeline.yml"), encoding="utf-8"))["jobs"]["tick"]["steps"]
    i = next(k for k, s in enumerate(job) if s.get("if") == "hashFiles('last_error.txt') != ''"); assert "exit 1" in job[i]["run"] and "cli tick" in job[i - 1]["run"] and job[i + 1]["if"] == "failure()"

def test_a_youtube_that_could_not_be_asked_is_no_yes(world, monkeypatch):
    rec("SH1", "2026-12-26T10:00:00Z", REL.DONE, "yt1", 1); rec("SH2", "2026-12-27T08:00:00Z", REL.RETRY, tries=2, note="try 2: 500")
    monkeypatch.setattr(PUB, "yt_account", lambda unknown="": unknown); told = lambda: [r for r in acts("judge_void") if r.get("dedupe_key") == DOOR.NO_ANSWER_KEY]
    ok, why = DOOR.tick_start("short"); assert not ok and "could not be asked" in why and alarms() == [] and not told()
    DOOR.tick_start("short"); assert len(told()) == 1 and "YouTube" in told()[0]["text"] and alarms() == []
    monkeypatch.setattr(PUB, "yt_account", lambda unknown="": ""); assert DOOR.tick_start("short")[0] and told()[0]["status"] == "ANSWERED"


# ------------------------------------------------------------------ e. the rupee card
def test_the_rupee_card_promises_nothing_no_code_does(monkeypatch):
    class R:
        status_code = 200
        def json(s): return {"currency": "USD"}
    monkeypatch.setenv("WA_TOKEN", "t"); monkeypatch.setenv("WA_WABA_ID", "1"); WA.currency_watch(get=lambda *a, **k: R()); t = acts("wa_currency")[0]["text"]
    assert "it is prepared" not in t and "say yes in your chat with Claude" in t and "10 January" in t and "the pipeline cannot do it" in t, t


# ------------------------------------------------------------------ f. Google's balance in January
def _google(ts, usd): core.store().append("Cost_Log", [{"ts": ts, "provider": "google", "item": "gemini_pro", "role": "x", "inr": usd * core.S("USD_INR", float), "units": 1}])
def _left(): core.refresh_spend(); FIN._cache.clear(); return round(G.gemini_left_usd(), 2)

def test_what_the_credit_paid_is_not_taken_from_the_prepaid_balance(setting):
    setting("GEMINI_FUNDED_USD", "50"); setting("GOOGLE_CREDIT_MONTH_INR", str(10 * core.S("USD_INR", float)))
    with time_machine.travel(T("2027-01-10 10:00")):
        _google("2026-12-20T08:00:00Z", 5); _google("2027-01-05T08:00:00Z", 20); assert _left() == 25                    # claimed, not proven: every dollar is counted, as before
        card = {"id": "A1", "dedupe_key": "google_proof|2027-01|1", "kind": "google_proof", "channel": "dash"}
        FIN._google_proved(card, FIN.PROOF_YES); assert _left() == 35                                                  # his Yes: 10 of January's 20 were the credit's
        _google("2027-01-09T08:00:00Z", 30); assert _left() == 5                                                         # 50 in January: the credit pays 10, he pays 40
        assert DS.funded("google", "12")[0] and _left() == 12                                                            # the balance he types is the balance
        setting("GOOGLE_CREDIT_PAUSED", "2027-01-10"); assert _left() == 2.0; setting("GOOGLE_CREDIT_PAUSED", "")       # Google holds the credit back: nothing of it is counted
    with time_machine.travel(T("2027-02-03 10:00")):
        _google("2027-02-02T08:00:00Z", 3); assert _left() == 9                                                          # February unproven: its 3 count, January's 10 stay the credit's


# ------------------------------------------------------------------ j. January's count is push.py's alone (his items 867, 873 and 1146)
def test_no_cell_that_ships_lowers_january_and_an_empty_cell_still_carries_decembers_unmade_ones():
    for k in ("PUSH_WEEK_SHORTS", "PUSH_MONTH_SHORTS", "MAKEUP_FROM", "MAKEUP_ON", "SHORTS_PER_WEEK", "SHORTS_PER_MONTH", "PUSH_SHORTS_PER_WEEK"): core.set_setting(k, core.DEFAULTS[k][0])
    assert "2027-01" not in PU.month_shorts() and core.DEFAULTS["MAKEUP_FROM"][0] == "2027-01"
    core.set_setting("PUSH_ON", "TRUE"); core.set_setting("MAKEUP_CARRY", ""); jan = T("2027-01-04 06:00")
    core.store().append("Specials", [{"ts": f"2026-12-{d:02d}T10:00:00Z", "id": f"SH{d}", "kind": "short", "status": "POSTED", "made": f"2026-12-{d:02d}T10:20:00Z"} for d in (7, 10)])
    with time_machine.travel(jan):
        assert PU.terms(jan, 3, 12)[1] == 27      # by the rate, like every month (25 Dec 2026: the code no longer decides 23 or 27)
        left = MU.short_left_over("2026-12"); assert left > 0 and MU.turn(jan) == (0, 0)
        core.set_setting("MAKEUP_CARRY", ""); core.set_setting("MAKEUP_FROM", ""); assert MU.turn(jan)[0] == left      # the cell itself still works for who empties it

def test_a_rate_he_typed_still_wins():
    jan = T("2027-01-10 06:00"); core.set_setting("PUSH_ON", "TRUE"); core.set_setting("PUSH_MONTH_SHORTS", '{"2027-01": 20}'); core.set_setting("PUSH_SHORTS_PER_WEEK", "7")
    with time_machine.travel(jan): assert PU.terms(jan, 3, 12)[:2] == (7, 20)


@pytest.fixture(autouse=True)
def push_months(monkeypatch):
    """26 Dec 2026 (ruling 28): the push's money and counts end with December (push.LAST_MONTH). These tests hold the push's own working for the months they were written with, so that last month is set far off."""
    from whatifs import push
    monkeypatch.setattr(push, "LAST_MONTH", "9999-12")
