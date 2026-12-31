"""DUET 20 finding 18 (its second part): a Short's opening-line retry prices its new voice on the SHORT's voice line (costguard.voice_inr
short=True), never the long video's: in a month where only the long videos' new voice yields, the long line prices Google's voice while the Short
still speaks (and pays) the new one. Fake mode."""
from whatifs import shorts2 as SH, costguard as CG, eleven as EL, governor as G


def test_the_retry_asks_the_shorts_voice_line(monkeypatch):
    seen = []
    monkeypatch.setattr(CG, "voice_inr", lambda seconds, short=False, google=False: seen.append(short) or 0.0)
    monkeypatch.setattr(CG, "lines", lambda *a, **k: [])
    monkeypatch.setattr(SH.SEAT, "open_report", lambda *a, **k: {"hook_end_s": 3.0, "hook_by_s": 1.5, "hook_words": 12, "hook_max": 8})
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (False, "refused here"))      # desk A3: the stand-in takes the run's day
    out = SH._open_retry_once({"beats": [{"line": "A first line that runs far too long for its moment."}]}, {"timeline": {"units": []}, "seconds": 20.0},
                              {"shots": [], "seconds": 20.0}, {}, "SHX", "S1", "", [], "", "", False, 0)
    assert out is None and seen == [True], seen


def test_the_two_lines_differ_when_only_the_long_voice_yields(monkeypatch, setting):
    setting("TTS_ENGINE", "gemini")
    monkeypatch.setattr(EL, "picked", lambda: True)
    monkeypatch.setattr(G, "tool_on", lambda item, now=None: item != "voice_long")
    assert CG.voice_inr(20.0, short=True) != CG.voice_inr(20.0)                     # the Short's line is the new voice's price, the long line Google's
