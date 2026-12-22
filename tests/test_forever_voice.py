"""FOREVER 3 (22 Dec 2026, the audit's A4): a newer ElevenLabs version speaks a Short only after ONE test line in the Shorts' own voice (George) passed the
voice checks the pipeline already has - his voice or none, every word in the service's own timings, readable sound; until then the version in use stays.
Fake mode, no key, no network."""
import datetime as dt, json
import pytest, time_machine
from whatifs import changes as CH, core, costguard as CG, drift as DR, eleven as EL, formats as FMT, looks as LK, scout as SC, shorts2 as SH, steward as ST

V5 = "elevenlabs/tts/eleven-v5"; V4 = EL.TTS["v4"]
T0 = dt.datetime(2027, 3, 7, 6, 0, tzinfo=dt.timezone.utc)
FULL = {k: {} for k in ("text", "voice", "stability", "seed", "output_format", "timestamps")}


def _asks(): core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r["item"] == "eleven_tts"]
def _cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "model_new"]
def _told(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("voice_new|")]

@pytest.fixture
def live(monkeypatch, setting):
    """fal's live list with v4 and a new v5; the service answers as the offline stand-in does. bed = what a test may change."""
    bed = {"ids": [V4, V5], "schema": dict(FULL, voice={"examples": ["George", "Brian"]}), "prices": {V4: 0.08, V5: 0.08}, "sent": [], "reply": EL._fake}
    setting("SHORT_VOICE_D", "voice_el_v4|George"); setting("PAUSED", "FALSE"); EL._LIVE.clear()
    monkeypatch.setattr(EL, "FAKE", False); monkeypatch.setattr(EL, "env", lambda n: "k" if n == "FAL_KEY" else ""); monkeypatch.setattr(EL, "door", lambda *a, **k: (True, "ok"))
    monkeypatch.setattr(SC, "_get", lambda url, params=None, headers=None: {"models": [{"endpoint_id": i, "metadata": {"status": "active"}} for i in bed["ids"]]})
    monkeypatch.setattr(EL, "listed", lambda mid: mid in bed["ids"])
    monkeypatch.setattr(EL, "_schema_input", lambda mid: bed["schema"]); monkeypatch.setattr(SC, "fal_prices", lambda ids: {i: {"unit_price": bed["prices"][i]} for i in ids if i in bed["prices"]})
    monkeypatch.setattr(EL, "_call", lambda mid, args: (bed["sent"].append((mid, dict(args))), bed["reply"](mid, args))[1])
    monkeypatch.setattr(EL, "_fetch", lambda url: open(url, "rb").read())
    yield bed; EL._LIVE.clear()


def test_a_listed_newer_version_is_not_used_before_its_test_line(live):
    assert EL.model_id("v4") == V4 and live["sent"] == [], "until then v4"


def test_one_line_in_his_own_voice_opens_the_new_version_and_he_is_asked_once(live):
    """The join of 23 Dec 2026: the test line opens the CARD (SAFECHANGE 7: no code can hear whether it says the numbers rightly), his tap opens the voice."""
    with time_machine.travel(T0, tick=False): assert EL.prove_new() == "passed"
    (mid, a), = live["sent"]; assert mid == V5 and a["voice"] == "George" and len(a["text"]) <= 200, "one line, the Shorts' own voice"
    r, = _asks(); assert r["model"] == V5 and float(r["inr"]) < 3
    assert EL.model_id("v4") == V4, "it passed, and the one in use is still there: his ear decides"
    EL._LIVE.clear(); assert EL.model_id("v4") == V4; c, = _cards(); assert V5 in c["text"] and "test line" in c["text"] and "$0.08" in c["text"] and "without your tap" in c["text"] and _told() == []
    with time_machine.travel(T0 + dt.timedelta(days=7), tick=False): assert EL.prove_new() == ""
    assert len(live["sent"]) == 1 and len(_cards()) == 1
    assert DR.answer_new(c, json.loads(c["buttons"])[0][1]) == "switched"
    assert EL.model_id("v4") == V5; EL._LIVE.clear(); assert EL.model_id("v4") == V5, "kept in a cell, not in this process"
    r, = [x for x in core.store().rows("Model_Changes") if x["role"] == "eleven_v4"]; assert (r["from"], r["to"]) == (V4, V5), "and in the book, so that it can go back"


def test_a_lasting_voice_no_list_names_still_gets_its_test_line(live, setting):
    """The join of 23 Dec 2026: the Shorts' voice since 22 December (Darian) is asked by its id and fal's list never names it - the free look may not wait for that name for ever."""
    setting("SHORT_VOICE_D", "voice_el_v4|Darian"); assert "Darian" not in live["schema"]["voice"]["examples"]
    with time_machine.travel(T0, tick=False): assert EL.prove_new() == "passed"
    assert [a["voice"] for _m, a in live["sent"]] == [EL.LASTING["Darian"][0]]


def test_a_refused_test_line_never_takes_the_shorts_voice_away(live, setting):
    """A new version that refuses Darian: one request, no stand-in asked, no card of a lost voice, and Darian still speaks in the version in use."""
    setting("SHORT_VOICE_D", "voice_el_v4|Darian"); live["reply"] = _refused; EL._GONE.clear()
    with time_machine.travel(T0, tick=False): assert EL.prove_new().startswith("failed")
    assert len(live["sent"]) == 1 and EL.spoken("Darian") == "Darian" and not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "voice_gone"]


def _dropped(mid, args): j = EL._fake(mid, args); return dict(j, timestamps=j["timestamps"][:4])      # half the line is not said
def _refused(mid, args): raise RuntimeError("fal result 422: voice George not found")
def _silent(mid, args): return {"audio": {}}
def _hushed(mid, args):
    import numpy as np
    j = EL._fake(mid, args); ts = j["timestamps"]; return dict(j, audio={"url": EL._fake_path(np.zeros(int((ts[-1]["end"] + 0.5) * EL.SR), np.float32), EL.SR, mid)})

@pytest.mark.parametrize("reply,why", [(_dropped, "not every word was said"), (_refused, "voice George not found"), (_silent, "no audio"), (_hushed, "nothing is heard")])
def test_a_test_line_that_fails_a_check_keeps_the_version_in_use(live, reply, why):
    """No other voice, no second line: George in the new version or v4 as before. The same version is tried again four weeks later, not every week."""
    live["reply"] = reply
    with time_machine.travel(T0, tick=False): said = EL.prove_new()
    assert said.startswith("failed") and why in said, said
    assert EL.model_id("v4") == V4 and {a["voice"] for _m, a in live["sent"]} == {"George"} and _told() == []; n = len(live["sent"]); assert n == 1
    with time_machine.travel(T0 + dt.timedelta(days=7), tick=False): EL.prove_new()
    assert len(live["sent"]) == n
    live["reply"] = EL._fake
    assert _cards() == [], "a version that failed is never offered to him"
    with time_machine.travel(T0 + dt.timedelta(days=28), tick=False): assert EL.prove_new() == "passed"
    assert len(_cards()) == 1


@pytest.mark.parametrize("what", ["voice", "input", "price", "noprice", "unread", "money", "paused"])
def test_nothing_is_paid_when_the_free_look_says_no(live, setting, monkeypatch, what):
    if what == "voice": live["schema"] = dict(FULL, voice={"examples": ["Brian", "Alice"]})
    if what == "input": live["schema"] = {k: v for k, v in live["schema"].items() if k != "timestamps"}
    if what == "price": live["prices"][V5] = 0.16
    if what == "noprice": live["prices"].pop(V5)
    if what == "unread": live["schema"] = {}
    if what == "money": monkeypatch.setattr(EL, "door", lambda *a, **k: (False, "the month's cap is reached"))
    if what == "paused": setting("PAUSED", "TRUE")
    with time_machine.travel(T0, tick=False): assert EL.prove_new().startswith("waits")
    assert live["sent"] == [] and EL.model_id("v4") == V4


def test_with_the_old_version_gone_the_new_one_is_tested_before_the_script_is_paid(live, setting):
    """v4 is off the list: asked before every Short (must) - no four weeks' wait, once a day at most, and a dearer price is taken into the plan's own cell."""
    live["ids"] = [V5]; live["prices"] = {V4: 0.08, V5: 0.12}; live["reply"] = _refused; EL._LIVE.clear()
    with time_machine.travel(T0, tick=False): assert EL.prove_new(must=True).startswith("failed") and EL.prove_new(must=True).startswith("waits")
    assert EL.model_id("v4") == V4 and core.store().rows("Model_Changes") == [], "not even now without a line that passed"
    live["reply"] = EL._fake
    with time_machine.travel(T0 + dt.timedelta(days=1, hours=1), tick=False): assert EL.prove_new(must=True) == "passed"
    assert EL.model_id("v4") == V5 and core.S("PRICE_ELEVEN_V4_USD_1K", float) == pytest.approx(0.12) and _cards() == []
    t, = _told(); assert "George" in t["text"] and "Nothing for you to do" in t["text"], t["text"]
    r, = core.store().rows("Model_Changes"); assert r["role"] == "eleven_v4" and "no longer" in r["why"] and not CH.can_go_back(r)


def test_must_does_nothing_while_the_version_in_use_is_listed(live):
    with time_machine.travel(T0, tick=False): assert EL.prove_new(must=True) == "" and live["sent"] == []


def test_the_switch_off_leaves_the_card_alone(live, setting):
    """MOVED at the join of 23 Dec 2026: before, off = the newest listed version spoke at once. SAFECHANGE 7 took that away while the one in use is there."""
    setting("VOICE_NEW_TEST_ON", "FALSE"); assert EL.model_id("v4") == V4 and EL.prove_new() == "" and live["sent"] == [] and "its price was not read" in _cards()[0]["text"]
    live["ids"] = [V5]; EL._LIVE.clear(); assert EL.model_id("v4") == V5, "the one in use is gone: followed at once"


def test_the_live_callers(monkeypatch, tmp_path, setting):
    """The Sunday block of the learning job (manage) and a Short's own run before its script (shorts2.run)."""
    from tests.test_s1d_clips import _d_run
    import inspect; from whatifs import manage as MG
    src = inspect.getsource(MG); assert src.index("STWD.watch()") < src.index("prove_new()") < src.index("STWD.test_candidates()")
    _d_run(monkeypatch, tmp_path, setting); order = []
    monkeypatch.setattr(EL, "prove_new", lambda now=None, must=False: order.append(("voice", must)) or "")
    def write(*a, **k): order.append("write"); raise RuntimeError("the test ends here")
    monkeypatch.setattr(SH, "write", write); SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHV1"); assert order == [("voice", True), "write"]


def test_its_line_in_the_one_cost_model(setting):
    l = next(x for x in CG.lines("org") if x["key"] == "voice_proof"); assert l["n"] == 1 and 0 < l["inr"] < 3 and l["item"] == "eleven_tts", l
    setting("VOICE_NEW_TEST_ON", "FALSE"); assert not [x for x in CG.lines("org") if x["key"] == "voice_proof"]
