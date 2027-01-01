"""1 January 2027: the narrator is the same man in every film. His whole voice is measured when it is made, before a picture is paid, beside our first films; what is other is told to the ear and once to the owner. Made sounds only."""
import numpy as np, pytest, soundfile as sf
from whatifs import comicfilm as CF, notify as NT, sameman as SM, voiceear as VE

SR = 16000
def units(wps, lines=10, who=""):
    out, at = [], .2
    for k in range(lines):
        ws = [{"w": "word", "s": round(at + j / wps, 3), "e": round(at + (j + 1) / wps, 3)} for j in range(8)]; out.append({"line": k, "who": who, "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws}); at = ws[-1]["e"] + .6
    return out
def voice(wd, f0, wps, gain=.1, who="", name="voice.wav"):
    """A made voice whose pitch glides round f0."""
    U = units(wps, who=who); y = np.zeros(int((U[-1]["end"] + .5) * SR))
    for u in U: i, j = int(u["start"] * SR), int(u["end"] * SR); t = np.arange(j - i) / SR; ph = 2 * np.pi * np.cumsum(f0 * 2 ** (np.sin(2 * np.pi * .7 * t) / 6)) / SR; y[i:j] += gain * sum(np.sin(k * ph) / k for k in range(1, 12))
    wd.mkdir(exist_ok=True); sf.write(str(wd / name), y.astype(np.float32), SR); return U
def measured(tmp_path, n, f0, wps, **k): U = voice(tmp_path / n, f0, wps, **k); return SM.measure(str(tmp_path / n / "voice.wav"), U)


def test_the_same_man_in_another_mood_is_the_same_man_and_another_one_is_not(tmp_path):
    first = [measured(tmp_path, f"f{k}", 120 + 3 * k, 2.6) for k in range(3)]; assert all(first) and abs(first[0]["pitch_st"] - 12 * np.log2(120 / 55)) < .5
    assert SM.steps(measured(tmp_path, "mood", 128, 2.9), first) == [] == SM.steps(measured(tmp_path, "fast", 122, 3.4, gain=.11), first)      # one step alone is the film's own manner
    got = SM.steps(measured(tmp_path, "new", 165, 3.3), first); assert len(got) == 2 and "higher" in got[0] and "faster" in got[1] and SM.steps(measured(tmp_path, "new", 165, 3.3), first[:2]) == []      # fewer than three films: only kept

def test_only_a_whole_voice_is_measured_and_only_the_narrators(tmp_path):
    U = voice(tmp_path / "a", 120, 2.6); assert SM.measure(str(tmp_path / "a" / "voice.wav"), U[:3]) is None and measured(tmp_path, "b", 120, 2.6, who="Ann") is None


@pytest.fixture
def film(tmp_path, monkeypatch):
    sent = []; monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append((a, k)) or "card"); base = [({}, {"id": f"F{k}", "voice_measure": {"pitch_st": 13.5, "spread_st": 3.0, "wpm": 156.0, "loud_db": -20.0}}) for k in range(3)]; monkeypatch.setattr(CF, "papers", lambda: base)
    def go(p, f0=165, wps=3.3): SM.keep(p, voice(tmp_path / p["id"], f0, wps), str(tmp_path / p["id"])); return p
    go.sent = sent; return go

def test_another_man_gives_one_card_a_word_to_the_ear_and_no_stop(film):
    p = film({"id": "NEW1", "title": "A made-up film"}); assert len(p["voice_steps"]) >= 2 and len(film.sent) == 1 and "A made-up film" in film.sent[0][0][1] and film.sent[0][1]["dedupe_key"] == "voice_same|NEW1" and "higher" in SM.hint(p)
    film(p); assert len(film.sent) == 1 and SM.hint({}) == ""      # the next job measures nothing again

def test_a_measure_that_fails_costs_the_film_nothing(film, tmp_path, monkeypatch):
    monkeypatch.setattr(SM, "measure", lambda *a: 1 / 0); p = film({"id": "NEW2"}); assert p == {"id": "NEW2"} and not film.sent

def test_the_cell_ships_on(): from whatifs import core; assert core.DEFAULTS["VOICE_SAME_ON"][0] == "TRUE"
