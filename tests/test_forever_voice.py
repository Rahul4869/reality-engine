"""FOREVER 3 (22 Dec 2026, the audit's A4): a newer ElevenLabs version speaks a Short only after ONE test line in the Shorts' own voice (George) passed the
voice checks the pipeline already has - his voice or none, every word in the service's own timings, readable sound; until then the version in use stays.
Fake mode, no key, no network."""
import datetime as dt, json
import pytest, time_machine
from whatifs import core, costguard as CG, eleven as EL, formats as FMT, looks as LK, scout as SC, shorts2 as SH, steward as ST

V5 = "elevenlabs/tts/eleven-v5"; V4 = EL.TTS["v4"]
T0 = dt.datetime(2027, 3, 7, 6, 0, tzinfo=dt.timezone.utc)
FULL = {k: {} for k in ("text", "voice", "stability", "seed", "output_format", "timestamps")}


def _asks(): core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r["item"] == "eleven_tts"]
def _told(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("voice_new|")]

@pytest.fixture
def live(monkeypatch, setting):
    """fal's live list with v4 and a new v5; the service answers as the offline stand-in does. bed = what a test may change."""
    bed = {"ids": [V4, V5], "schema": dict(FULL, voice={"examples": ["George", "Brian"]}), "prices": {V4: 0.08, V5: 0.08}, "sent": [], "reply": EL._fake}
    setting("SHORT_VOICE_D", "voice_el_v4|George"); setting("PAUSED", "FALSE"); EL._LIVE.clear()
    monkeypatch.setattr(EL, "FAKE", False); monkeypatch.setattr(EL, "env", lambda n: "k" if n == "FAL_KEY" else ""); monkeypatch.setattr(EL, "door", lambda *a, **k: (True, "ok"))
    monkeypatch.setattr(SC, "_get", lambda url, params=None, headers=None: {"models": [{"endpoint_id": i, "metadata": {"status": "active"}} for i in bed["ids"]]})
    monkeypatch.setattr(EL, "_schema_input", lambda mid: bed["schema"]); monkeypatch.setattr(SC, "fal_prices", lambda ids: {i: {"unit_price": bed["prices"][i]} for i in ids if i in bed["prices"]})
    monkeypatch.setattr(EL, "_call", lambda mid, args: (bed["sent"].append((mid, dict(args))), bed["reply"](mid, args))[1])
    monkeypatch.setattr(EL, "_fetch", lambda url: open(url, "rb").read())
    yield bed; EL._LIVE.clear()


def test_a_listed_newer_version_is_not_used_before_its_test_line(live):
    assert EL.model_id("v4") == V4 and live["sent"] == [], "until then v4"


def test_one_line_in_his_own_voice_opens_the_new_version_and_he_is_told_once(live):
    with time_machine.travel(T0, tick=False): assert EL.prove_new() == "passed"
    (mid, a), = live["sent"]; assert mid == V5 and a["voice"] == "George" and len(a["text"]) <= 200, "one line, the Shorts' own voice"
    r, = _asks(); assert r["model"] == V5 and float(r["inr"]) < 3
    assert EL.model_id("v4") == V5; EL._LIVE.clear(); assert EL.model_id("v4") == V5, "kept in a cell, not in this process"
    with time_machine.travel(T0 + dt.timedelta(days=7), tick=False): assert EL.prove_new() == ""
    t, = _told(); assert len(live["sent"]) == 1 and "George" in t["text"] and "Nothing for you to do" in t["text"], t["text"]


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
    with time_machine.travel(T0 + dt.timedelta(days=28), tick=False): assert EL.prove_new() == "passed"
    assert EL.model_id("v4") == V5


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
    live["reply"] = EL._fake
    with time_machine.travel(T0 + dt.timedelta(days=1, hours=1), tick=False): assert EL.prove_new(must=True) == "passed"
    assert EL.model_id("v4") == V5 and core.S("PRICE_ELEVEN_V4_USD_1K", float) == pytest.approx(0.12)


def test_must_does_nothing_while_the_version_in_use_is_listed(live):
    with time_machine.travel(T0, tick=False): assert EL.prove_new(must=True) == "" and live["sent"] == []


def test_the_switch_off_takes_the_newest_as_before(live, setting):
    setting("VOICE_NEW_TEST_ON", "FALSE"); assert EL.model_id("v4") == V5 and EL.prove_new() == "" and live["sent"] == []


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
