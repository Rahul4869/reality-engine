"""DUET 20 finding 12: the blind voice card pays through the extras door. Its takes (two ElevenLabs, one Google Pro) are priced first and asked of
governor.extras_allowed, as the K12 card it replaces asks (a refusal is said in the log, nothing is paid, nothing stamped); while the month's plan
has the Shorts' new voice yield, nothing is paid for it; and ELEVEN_TRIAL_AT is stamped only once the card was really sent - a card that could not be
made is tried again after a later Short. Fake mode (the fal stand-in of tests/test_tools_v_eleven.py)."""
import datetime as dt
import pytest
from whatifs import core, governor as G, tts_gemini as TG, notify as NT, voice_trial as VL
from tests.test_tools_v_eleven import fal, tts      # noqa: F401  (the fixture and its TTS requests)


@pytest.fixture
def short(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); setting("VOICE_TRIAL_ON", "TRUE"); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    made = (core.now_utc() - dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Specials", [{"ts": made, "id": "SHBD1", "kind": "short", "title": "The Moon Hits The Pacific", "premise": "What if the Moon fell?", "format": "A",
                                      "script": "In ten seconds the Moon touches the sea.\nYou feel the floor tilt under you.\nThe tide never comes back.",
                                      "status": "POSTED", "yt_id": "v1", "made": made}])
    calls = []; real = TG.synth
    monkeypatch.setattr(TG, "synth", lambda turns, voices, episode=None, **kw: calls.append(kw.get("model")) or real(turns, voices, episode, **kw))
    return {"ok": True, "made": made}, calls


def test_a_shut_extras_door_pays_nothing_and_stamps_nothing(fal, short, monkeypatch):      # noqa: F811 (the fixture fal, imported above)
    sh, calls = short; asked = []
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: asked.append(est) or (False, "growth allowance used (Rs 600 of Rs 600)"))
    assert VL.trial(short=sh) == {}
    assert len(asked) == 1 and asked[0] > 0 and tts(fal) == [] and calls == [] and not core.S("ELEVEN_TRIAL_AT")
    assert [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "voice_trial"] == []


def test_an_open_door_is_asked_for_all_three_takes_and_the_card_goes(fal, short, monkeypatch):      # noqa: F811 (the fixture fal, imported above)
    sh, calls = short; asked = []; real = G.extras_allowed
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: asked.append(est) or real(est, kind, ref))
    out = VL.trial(short=sh)
    assert out and len(asked) == 1 and asked[0] >= out["inr"] - 0.01 and core.S("ELEVEN_TRIAL_AT"), (asked, out)      # the estimate covers what the takes cost


def test_the_stamp_waits_for_the_card(fal, short, monkeypatch):      # noqa: F811 (the fixture fal, imported above)
    sh, _calls = short
    def no(*a, **k): raise RuntimeError("take 1 was not voiced by eleven")
    monkeypatch.setattr(VL, "_say", no)
    assert VL.trial(short=sh) == {} and not core.S("ELEVEN_TRIAL_AT")          # no card: tried again after a later Short


def test_while_the_shorts_new_voice_yields_nothing_is_paid(fal, short, monkeypatch):      # noqa: F811 (the fixture fal, imported above)
    sh, calls = short; real = G.tool_on
    monkeypatch.setattr(G, "tool_on", lambda item, now=None: False if item == "voice_short" else real(item, now))
    assert VL.trial(short=sh) == {} and tts(fal) == [] and calls == [] and not core.S("ELEVEN_TRIAL_AT")
