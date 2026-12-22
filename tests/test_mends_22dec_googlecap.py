"""MENDS 22 Dec 2026, point 4 (his item 1034; recheck 8): GOOGLE'S OWN MONTHLY SPEND CAP. Google answers it with the same 429 RESOURCE_EXHAUSTED as a
busy minute; only the words differ ("Your project has exceeded its monthly spending cap", the developers' forum, Aug and Sep 2026). It is a money
matter: Google is not asked again every minute (nor by the next job), he has ONE card with what he can do on Google's page, no paid work that needs
Google starts, and nothing is lost. The busy answer stays what it was: that one model waits a minute. The real roads against a planted network."""
import datetime as dt, json
import pytest
from whatifs import core, models as M, steward as STW, publicdoor as DOOR, sellers as SL, notify as NT
from tests import duet_outage_kit as K
from tests.test_duet_outage_text import live, OK_CLAUDE, OK_GEM, GEM_QUOTA, ANTH, GEM          # noqa: F401 (live is a fixture)

CAP = K.Resp(429, {"error": {"code": 429, "message": "Your project has exceeded its monthly spending cap. Please go to AI Studio at https://ai.studio/spend to manage it.", "status": "RESOURCE_EXHAUSTED"}})
NOW = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)
PNG = b"\x89PNG\r\n\x1a\n"


@pytest.fixture
def clock(monkeypatch):
    """The product's clock, moved by hand; a new job = what one process remembers is forgotten."""
    t = {"now": NOW}
    for m in (core, STW, DOOR): monkeypatch.setattr(m, "now_utc", lambda: t["now"], raising=False)
    monkeypatch.setattr(core, "iso", lambda x=None: (x or t["now"]).strftime("%Y-%m-%dT%H:%M:%SZ")); monkeypatch.setattr(STW, "iso", core.iso)
    def move(minutes): t["now"] += dt.timedelta(minutes=minutes); M._REFUSED.clear(); STW._ANSWERED.clear()
    M._REFUSED.clear(); STW._ANSWERED.clear(); t["move"] = move; monkeypatch.setattr(STW, "FAKE", False)
    yield t
    M._REFUSED.clear(); STW._ANSWERED.clear()


def _net(monkeypatch, google):
    box = {"google": google}
    def answer(method, url, kw):
        if ANTH in url: return K.Resp(200, OK_CLAUDE)
        if GEM in url: return box["google"]
        raise AssertionError(f"a request to an unplanted address: {url}")
    net = K.install(monkeypatch, answer); net.box = box; K.waits(monkeypatch); return net


def _critic(): return M.ask("critic", "You are a test.", "Say ok.", want_json=True, max_tokens=200)
def _cards(kind="google_cap"): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]
def _open(kind="google_cap"): return [r for r in _cards(kind) if r.get("status") in ("OPEN", "QUEUED")]


def test_the_cap_is_told_from_busy_by_its_words():
    cap, busy = (f"Gemini 429: {x.text[:300]}" for x in (CAP, GEM_QUOTA))
    assert STW.account_fault(cap) == "money" and STW.google_capped(cap)
    assert STW.account_fault(busy) is None and not STW.google_capped(busy)
    assert not STW.google_capped("Gemini 429: Resource has been exhausted (e.g. check quota).")
    assert STW.account_fault("Gemini 429: Your prepayment credits are depleted.") == "money"          # the other money answer that comes as a 429


def test_the_cap_is_not_asked_again_every_minute_nor_by_the_next_job_and_claude_goes_on(live, monkeypatch, clock):
    net = _net(monkeypatch, CAP)
    assert _critic() == {"ok": 1} and net.count(GEM) == 1, net.count(GEM)          # one refusal closes Google, not two a model
    for _ in range(5): clock["move"](10); assert _critic() == {"ok": 1}            # five jobs of the next 50 minutes
    assert net.count(GEM) == 1, f"Google was asked {net.count(GEM)} times inside the hour"
    clock["move"](15); assert _critic() == {"ok": 1} and net.count(GEM) == 2       # an hour on it is asked ONCE again, by itself
    clock["move"](15); assert _critic() == {"ok": 1} and net.count(GEM) == 2


def test_one_card_says_what_he_can_do_and_leaves_by_itself(live, monkeypatch, clock):
    net = _net(monkeypatch, CAP)
    for _ in range(4): _critic(); clock["move"](61)
    assert len(_cards()) == 1 and not _cards("recharge"), [r["text"] for r in _cards() + _cards("recharge")]
    t = _open()[0]["text"]
    assert STW.CAP_PAGE in t and "cap" in t and "1st" in t and "Nothing is lost" in t, t
    assert "balance ran out" not in t and "stand-in voice" not in t, t                                # nothing untrue: his balance is not the matter
    net.box["google"] = K.Resp(200, OK_GEM); assert _critic() == {"ok": 1}
    assert not _open() and not str(core.S("GOOGLE_STOP_AT") or "").strip()


def test_a_busy_answer_stays_a_busy_answer(live, monkeypatch, clock):
    net = _net(monkeypatch, GEM_QUOTA); assert _critic() == {"ok": 1}
    n = net.count(GEM); assert n == 2                                              # each Google model once
    clock["move"](2); _critic(); assert net.count(GEM) == n + 2                    # asked again after its minute
    assert not _cards() and not _cards("recharge") and not str(core.S("GOOGLE_STOP_AT") or "").strip()
    assert DOOR.may_start("short")[1] != "" and STW.google_ready() == (True, "")



def test_a_picture_of_google_meets_the_same_stop_and_no_rupee_is_booked(live, monkeypatch, clock, tmp_path):
    from whatifs import samplekinds as SK
    kind = next(k for k, v in SK.KINDS.items() if v["provider"] == "google" and v["ext"] == "png")
    K.real(monkeypatch, SL); monkeypatch.setattr(SL, "door", lambda kind: (True, ""))
    buy = lambda: SL.buy(kind, "a dog on a hill", "SH1", str(tmp_path / "p.png"))
    net = _net(monkeypatch, GEM_QUOTA)
    for _ in range(2):
        with pytest.raises(RuntimeError): buy()
    assert net.count(GEM) == 2 and not _cards()                                    # busy: asked again
    net.box["google"] = CAP
    with pytest.raises(RuntimeError, match="cap"): buy()
    with pytest.raises(STW.GoogleWaits): buy()
    assert net.count(GEM) == 3 and len(_open()) == 1                               # the cap: the next picture is not even asked for
    assert not [r for r in core.store().rows("Cost_Log") if str(r.get("episode_id")) == "SH1"]


def test_no_paid_start_while_google_is_stopped_and_it_starts_again_by_itself(live, monkeypatch, clock):
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, "ready (test)"))
    net = _net(monkeypatch, CAP); assert DOOR.may_start("short")[0] is True and net.count(GEM) == 0      # no stop: the door asks nobody
    _critic(); n = net.count(GEM)
    ok, why = DOOR.may_start("short"); assert not ok and "Google" in why and net.count(GEM) == n
    ok, why = DOOR.may_start("short", form="D"); assert not ok
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "judge_void"]          # one card in all, and not about the judge
    clock["move"](61); ok, _ = DOOR.may_start("short")
    assert not ok and net.count(GEM) == n + 1                                       # an hour on: ONE short question first, never a paid script to find out
    net.box["google"] = K.Resp(200, OK_GEM); clock["move"](61)
    assert DOOR.may_start("short")[0] is True and not _open()


def test_an_answer_that_is_not_the_cap_never_keeps_the_door_shut(live, monkeypatch, clock):
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, "ready (test)"))
    net = _net(monkeypatch, CAP); _critic(); clock["move"](61)
    net.box["google"] = K.Resp(400, {"error": {"code": 400, "message": "a field is not known", "status": "INVALID_ARGUMENT"}})
    assert DOOR.may_start("short")[0] is True                                       # nobody looks after the code: only the money answer stops the work


def test_a_film_that_waits_for_its_verdict_loses_no_day_to_the_stop(live, monkeypatch, clock):
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, "ready (test)")); monkeypatch.setattr(DOOR, "_judge", lambda: (lambda *a: ("void", {})))
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SHW", "kind": "short", "status": DOOR.NO_VERDICT, "made": core.iso(NOW)}])
    core.set_setting("GOOGLE_STOP_AT", core.iso(NOW));
    for _ in range(3):
        core.set_setting("GOOGLE_STOP_AT", core.iso(clock["now"])); DOOR.sweep(clock["now"]); clock["move"](50)
    assert DOOR.waited_h("SHW") == 0.0
    core.set_setting("GOOGLE_STOP_AT", ""); DOOR.sweep(clock["now"]); clock["move"](60); DOOR.sweep(clock["now"])
    assert DOOR.waited_h("SHW") > 0.9                                               # Google answers and the judge says nothing: those hours count as before


def test_a_short_google_stopped_half_way_keeps_its_script(monkeypatch, setting, clock):
    from whatifs import shorts2 as SH, publish as PUB
    setting("SHORT_FORMAT_FORCE", "S1"); setting("PSYCHE_TAGS_ON", "FALSE"); monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, "ready (test)"))
    core.store().append("Premise_Bench", [{"bench_id": "B9", "premise": "What if the Moon came twice as close tonight?", "status": "READY", "combined": 9}])
    said = {"write": 0}; real_w = SH.write
    monkeypatch.setattr(SH, "write", lambda *a, **k: (said.__setitem__("write", said["write"] + 1), real_w(*a, **k))[1])
    def voice(sc, ep, wd, sub="voice"):                                              # Google's cap is met on the way (any paid step of a Short after its script)
        STW.tell_account("google", RuntimeError("Gemini 429: " + CAP.text)); raise STW.GoogleWaits("Google is stopped")
    monkeypatch.setattr(SH, "voice", voice)
    r = SH.run(force=True, publish=False, now=clock["now"])
    row = next(x for x in core.store().rows("Specials") if x["id"] == r["id"])
    assert r["skipped"] == "google" and row["status"].startswith(SH.VOICE_WAITING) and "Google" in row["status"] and json.loads(row["draft"])["sc"]["title"], (r, row)
    core.set_setting("GOOGLE_STOP_AT", ""); clock["move"](120)
    assert SH.voice_waiting(clock["now"])["id"] == r["id"]                            # the next run goes on with the kept script
    monkeypatch.setattr(SH, "voice", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("stopped (test)")))
    SH.run(force=True, publish=False, now=clock["now"]); assert said["write"] == 1


def test_the_switch_off_is_the_old_road(live, monkeypatch, clock):
    core.set_setting("GOOGLE_STOP_MIN", "0"); net = _net(monkeypatch, CAP); _critic(); n = net.count(GEM)
    clock["move"](2); _critic(); assert net.count(GEM) == n + 1 and STW.google_ready() == (True, "")
