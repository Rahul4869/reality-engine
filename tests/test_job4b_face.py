"""JOB 4B (the owner's face, the second closed list, 11 Dec 2026): the money he sees, the voice price of 2027, an optional title pick for a
Short and the one voice trial. Every rule is run through the real code path; the voice is the fake one."""
import json, os, re
from whatifs import core, notify as NT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _read(rel): return open(os.path.join(ROOT, rel), encoding="utf-8").read()


# ------------------------------------------------------------------ F1: the month's money he sees is his own, never the stale Rs 5,350
def test_f1_the_page_sample_and_his_texts_show_his_money_not_the_stale_5350():
    html = _read("mission_control/mission_control.html")
    m = re.search(r"money: \{\s*month_spend: \d+, cap: (\d+),", html)
    assert m and m.group(1) == "5800", "the sample's month money is the cap cells his Sheet holds (Rs 5,800, his items 548 and 560)"
    assert re.search(r'id: "standard", name: "Standard", cost: 5800,', html)
    for f in ("mission_control/mission_control.html", "mission_control/worker.js", "whatifs/notify.py", "whatifs/wa.py", "whatifs/dash.py"):
        assert not re.search(r"5,?350", _read(f)), f                                    # nothing he reads names the old figure
    from tools import gen_docs as GEN
    money = next(l for l in GEN.render().splitlines() if l.startswith("- Money:"))
    assert "Rs 6,500 a month allowed as a ceiling, everything included" in money and "Rs 5,800" in money, money
    assert "hard cap Rs 5,350 a month, everything included" not in money, money


# ------------------------------------------------------------------ F2: the voice INPUT price switches on 1 Jan 2027, the way the output price does
def test_f2_the_voice_input_price_switches_on_1_jan_2027(monkeypatch, setting):
    import datetime as dt, inspect
    from whatifs import tts_gemini as TG
    assert core.DEFAULTS["PRICE_GEM_TTS_IN"][0] == "0.5" and core.DEFAULTS["PRICE_GEM_TTS_IN_2027"][0] == "1"      # Google's page (VOICE_NOTE.txt): USD 0.50 -> 1.00
    setting("PRICE_GEM_TTS_IN", "0.5"); setting("PRICE_GEM_TTS_IN_2027", "1")
    monkeypatch.setattr(TG, "now_utc", lambda: dt.datetime(2026, 12, 31, 23, 59, tzinfo=dt.timezone.utc))
    assert TG.price_in() == 0.5 and TG.price_out() == core.S("PRICE_GEM_TTS_OUT", float)
    monkeypatch.setattr(TG, "now_utc", lambda: dt.datetime(2027, 1, 1, 0, 1, tzinfo=dt.timezone.utc))
    assert TG.price_in() == 1.0 and TG.price_out() == core.S("PRICE_GEM_TTS_OUT_2027", float)
    src = inspect.getsource(TG.synth)
    assert 'S("PRICE_GEM_TTS_IN", float)' not in src and src.count("price_in()") == 3      # every cost row of a voice request reads the switch
