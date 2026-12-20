"""P5 (the desk read Google's pricing page on 18 Dec 2026): the Flash voice's four prices and the date they step on (1 Jan 2027), pinned; the
2027 output price names its page and read date (it said "verify")."""
import datetime as dt
from whatifs import core, tts_gemini as TG

def _at(monkeypatch, s):
    t = dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc); monkeypatch.setattr(TG, "now_utc", lambda: t)

def test_the_four_voice_prices_and_their_date(monkeypatch):
    D = core.DEFAULTS
    assert [D[k][0] for k in ("PRICE_GEM_TTS_IN", "PRICE_GEM_TTS_OUT", "PRICE_GEM_TTS_IN_2027", "PRICE_GEM_TTS_OUT_2027")] == ["0.5", "9", "1", "18"]
    assert TG.TOK_PER_SEC == 25                                                       # 25 audio tokens a second, as the page says
    _at(monkeypatch, "2026-12-31 23:59")
    assert (TG.price_in(), TG.price_out()) == (0.5, 9.0)
    _at(monkeypatch, "2027-01-01 00:00")
    assert (TG.price_in(), TG.price_out()) == (1.0, 18.0)

def test_the_2027_voice_out_price_names_its_page_and_read_date():
    note = core.DEFAULTS["PRICE_GEM_TTS_OUT_2027"][1]
    assert "aistudio.google.com/docs/pricing" in note and "18 Dec 2026" in note and "verify" not in note, note
