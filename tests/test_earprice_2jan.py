"""The ear that hears the whole voice stands in the month's estimate with its usual price and its most."""
from whatifs import costguard as CG, voiceear as EAR
from whatifs.core import S


def _line(): return next((x for x in CG.paid_steps("long") if x["key"] == "voice_ear"), None)


def test_the_ear_has_its_usual_price_and_its_most_in_the_estimate(setting):
    setting("VOICE_EAR_ON", "TRUE"); line = _line()
    assert line and 8 < line["usual_inr"] < line["most_inr"] == S("VOICE_EAR_MAX_INR", float), line
    setting("VOICE_EAR_MAX_INR", "5"); line = _line(); assert line["usual_inr"] == line["most_inr"] == 5
    setting("VOICE_EAR_ON", "FALSE"); assert _line() is None
