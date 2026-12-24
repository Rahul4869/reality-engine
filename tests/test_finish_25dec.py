"""The faults the first finished film showed (25 Dec 2026): each would have come back in every film. Rs 0: made-up takes, made-up clips, no seller, no network."""
import copy, json, os, subprocess
import numpy as np, pytest
from whatifs import core, eleven as EL, storyshort as ST, storysound as SS, voice as V

SR = EL.SR

# ------------------------------------------------------------------ A: a line is cut from the take where the take is quiet
SAID = ["Your shoes always point at the one you love.", "So you walk past her like this.", "They point at Tom.", "My turn."]

def _take_of(lines, off, gap=0.3, hiss=0.12):
    """A take whose every word is a steady tone behind a soft hiss (the S of "So"): (audio, the times the seller reports - `off` seconds beside the real ones, [(line, its own real start, its real end)])."""
    rng = np.random.default_rng(3); t = 0.6; words, spans, a = [], [], np.zeros(int(SR * 16), np.float32)
    for k, l in enumerate(lines):
        first = t
        for w in l.split():
            n = 0.1 + 0.03 * len(w); i, j, h = int(t * SR), int((t + n) * SR), int((t + min(n / 2, hiss)) * SR); a[i:h] = 0.03 * rng.standard_normal(h - i); a[h:j] = 0.2 * np.sin(2 * np.pi * (150 + 40 * k) * np.arange(j - h) / SR)
            words.append((w, max(0.0, t + off), max(0.01, t + n + off))); t += n + 0.03
        spans.append((first, t - 0.03)); t += gap
    a = a[:int((t + 0.4) * SR)] + 0.0004 * rng.standard_normal(int((t + 0.4) * SR)).astype(np.float32); return a, words, spans

@pytest.mark.parametrize("off", [-0.25, 0.0, 0.25])
@pytest.mark.parametrize("cached", [False, True])
@pytest.mark.parametrize("ep", ["SHA1|short", "EP1"])
def test_every_word_stays_whole_in_its_own_line_when_the_reported_times_are_off(monkeypatch, off, cached, ep):
    audio, words, spans = _take_of(SAID, off); units = [V.Unit(x, speaker="NARRATOR") for x in SAID]; be = EL.ElevenBackend({"NARRATOR": "Darian"}, episode=ep, take=True)
    monkeypatch.setattr(EL, "speak", lambda *a, **k: (audio, words, cached)); be._one([0, 1, 2, 3], units); at = 0
    for k, (s, e) in enumerate(spans):
        n = len(be.parts[k]); assert at <= s * SR + 1 and at + n >= e * SR - 1, f"line {k + 1} runs from {s:.2f} to {e:.2f} s and was cut from {at / SR:.2f} to {(at + n) / SR:.2f} s"
        ws = be.words[k]; assert [w["w"] for w in ws] == SAID[k].split() and ws[0]["s"] >= 0 and ws[-1]["e"] <= n / SR + 1e-3 and all(x["s"] < x["e"] <= y["s"] + 1e-3 for x, y in zip(ws, ws[1:])); at += n
    assert at == len(audio)

def test_a_take_without_one_quiet_place_is_cut_where_it_is_lowest():
    a = (0.2 * np.sin(2 * np.pi * 200 * np.arange(SR * 2) / SR)).astype(np.float32); a[int(1.1 * SR):int(1.16 * SR)] *= 0.4
    assert 1.1 <= EL._quiet_at(a, 0.8, 1.4) <= 1.16 and 0.8 <= EL._quiet_at(a[:SR], 0.8, 0.9) <= 0.9 and EL._quiet_at(a, 0.9, 0.9) == 0.9
