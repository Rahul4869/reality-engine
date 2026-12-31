"""Job 26 T20 (F45): the blind voice card never shows a voice under a label it is not - when Google's Pro voice model fails and today's
model speaks the take instead (tts_gemini's own fall-back), take 3 is offered as Google's voice, its button and its price that voice's. Fake mode."""
import json
from whatifs import voice_trial as VL, notify as NT, tts_gemini as TG


def test_a_pro_take_spoken_by_todays_model_is_labelled_as_it_was_heard(setting, monkeypatch):
    from tests.test_job4b_face import _rows_of
    from tests.test_tools_v_eleven import DUMMY
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("PHONE_SHAPE_ON", "TRUE"), ("VOICE_TRIAL_ON", "TRUE"), ("VOICE_TRIAL_AT", ""), ("SHORT_GUIDE_VOICE", ""), ("TTS_CACHE_ON", "FALSE")): setting(k, v)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setenv("FAL_KEY", DUMMY); setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")
    real = TG.synth
    def synth(turns, voices, ep, **k):
        if k.get("model"): raise TG.TTSFailed("404 model not found")                  # the Pro model fails; today's model speaks by itself
        return real(turns, voices, ep, **k)
    monkeypatch.setattr(TG, "synth", synth)
    row = {"id": "SHT20", "format": "A", "script": chr(10).join(("In ten seconds the Moon touches the sea.", "You feel the floor tilt under you.", "The tide never comes back."))}
    out = VL._blind(row)
    r = _rows_of("voice_trial")[-1]; btn = json.loads(r["buttons"])
    assert btn[-1][1] == "VOICETRIAL GOOGLE", btn                                      # not "GOOGLE PRO": he heard today's model
    use = [x for x in r["text"].splitlines() if x.startswith(f"Use {len(btn)}:")][0]
    assert use.endswith(f"about Rs {VL.month_inr('gemini', None):,.0f} a month."), use
    assert out["ways"][-1] == "GOOGLE"
