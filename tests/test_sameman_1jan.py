"""Job 103 B and job 105 (11, 12): the narrator is the same man in every film (one card a month when he is not), and the build to the great moment is never dropped for a small one. Made sounds only."""
import datetime as dt
import numpy as np
import soundfile as sf

from whatifs import sameman as SMN, stagesound as SO
from tests.test_k19_voice_sound import _painted

SR = 48000


def _write(path, y, sr=SR): sf.write(path, np.stack([y, y], 1).astype(np.float32), sr); return path


def _voice(n, units, sr=SR, f0=120.0, gain=0.1, seed=5):
    """A made voice: harmonics of f0 where a unit speaks, nothing between."""
    y = np.zeros(n); t = np.arange(n) / sr
    for u in units:
        i, j = int(u["start"] * sr), int(u["end"] * sr); tt = t[i:j]
        y[i:j] += gain * sum(np.sin(2 * np.pi * f0 * k * tt) / k for k in range(1, 16))
    return y


def _units(words_per_s, lines=3, who=""):
    out, at = [], 0.2
    for k in range(lines):
        ws, w = [], at
        for _ in range(8): ws.append({"w": "word", "s": round(w, 3), "e": round(w + 1.0 / words_per_s, 3)}); w += 1.0 / words_per_s
        out.append({"line": k, "who": who, "start": round(at, 3), "end": round(w, 3), "words": ws}); at = w + 0.6
    return out


def _measure(tmp_path, name, f0, wps):
    us = _units(wps); n = int((us[-1]["end"] + 0.5) * SR); p = _write(str(tmp_path / f"{name}.wav"), _voice(n, us, f0=f0)); return SMN.voice_measure(p, us, "")


def test_a_voice_a_third_higher_and_faster_gives_one_card_not_two(tmp_path, monkeypatch):
    from whatifs import notify as NT
    sent = []; monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append((a, k)) or "card")
    first = [_measure(tmp_path, f"f{k}", 120.0 + k, 2.5) for k in range(3)]
    m = _measure(tmp_path, "new", 160.0, 3.5)
    assert abs(m["pitch_st"] - first[0]["pitch_st"]) > 4, (m, first[0])
    got = SMN.same_man("C9", "The test film", m, first)
    assert len(got) >= 2 and len(sent) == 1 and "The test film" in sent[0][0][1], (got, sent)
    SMN.same_man("C9", "The test film", m, first); assert sent[0][1]["dedupe_key"] == sent[-1][1]["dedupe_key"]      # one card for the matter
    assert SMN.same_man("C8", "Same", _measure(tmp_path, "same", 121.0, 2.5), first) == []


def test_two_films_give_no_card(tmp_path, monkeypatch):
    from whatifs import notify as NT
    sent = []; monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append(a) or "card")
    first = [_measure(tmp_path, f"f{k}", 120.0, 2.5) for k in range(2)]
    assert SMN.same_man("C9", "x", _measure(tmp_path, "new", 160.0, 3.5), first) == [] and sent == []


def test_a_voice_that_changed_for_good_is_told_once_a_month(monkeypatch):
    from whatifs import notify as NT
    sent = []; monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append(k["dedupe_key"]) or "card"); d = lambda m: dt.datetime(2027, m, 3, tzinfo=dt.timezone.utc)
    first, new = [{"pitch_st": 13.0, "spread_st": 2.0, "wpm": 150.0, "loud_db": -20.0}] * 3, {"pitch_st": 18.0, "spread_st": 2.0, "wpm": 200.0, "loud_db": -20.0}
    for fid, m in (("C9", 2), ("C10", 2), ("C11", 3)): assert SMN.same_man(fid, "x", new, first, now=d(m))
    assert sent == ["voice_same|2027-02"] * 2 + ["voice_same|2027-03"]


def test_a_narrator_written_NARRATOR_is_measured(tmp_path):
    us = _units(2.5, who="NARRATOR"); n = int((us[-1]["end"] + 0.5) * SR); p = _write(str(tmp_path / "n.wav"), _voice(n, us))
    m = SMN.voice_measure(p, us, ""); assert m and m["wpm"] > 0, m
    gi = [dict(u, who="Giant") for u in us]; assert SMN.voice_measure(p, gi, "") is None      # a character is never taken for him


def test_the_build_to_the_great_moment_stays_when_a_small_moment_lands_just_before_it():
    script, clock, total = _painted()
    script["paper"]["moments"] = [{"line": 9, "word": "", "at": 0, "out_from": -1.2, "out_to": 0, "hit_sound": "thud"},
                                  {"line": 14, "word": "", "at": 3.5, "out_from": -1.2, "out_to": 0, "hit_sound": "thud"},      # lands 104.4 s, just before the silence of the deep one
                                  {"line": 15, "word": 0, "at": 1.0, "out_from": -1.2, "out_to": 0, "hit_sound": "thud"}]       # the deep one, 106 s
    got = SO.grows(script, clock, total, "SCJ105")
    assert got and got[-1][1]["line"] == 15, [(h, m["line"]) for h, m in got]      # the great one keeps its build
    g = got[-1][1]["build"][0]; assert g["gain"] == 1.0 and g["to"] - g["from"] == max(m["build"][0]["to"] - m["build"][0]["from"] for _h, m in got)
    assert SO.GROW_S[0] - 1e-6 <= g["to"] - g["from"] <= SO.GROW_S[1] + 1e-6
    spans = sorted((h + m["build"][0]["from"], h + m["build"][0]["to"], h) for h, m in got)
    assert all(b[0] >= a[2] + 0.5 - 1e-6 for a, b in zip(spans, spans[1:])), spans      # no build starts before the moment ahead of it has landed
    assert len(got) >= 2 and got[0][1]["line"] == 9      # the small one that has room keeps its own
