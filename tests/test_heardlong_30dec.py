"""RULES 53 and 54 (30 Dec 2026, the first film the pipeline planned alone): a long told passage beside a short quoted line keeps its own words' times; the hero of the lines and the name in the pictures are one being; a mend
of the painter's sheets brings the sheets that are to be mended."""
import json
import numpy as np
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, paintfilm as PF, paintplan as PP

RATE = 16000


def spoken(spans, take=True):
    """Five sentences in one breath and a short line after them, each with 0.3 s of silence behind it: (units as the seller times them, the sound)."""
    x = np.zeros(int((spans[-1][1] + 0.5) * RATE), np.float32); units = []
    for k, (a, b) in enumerate(spans):
        n = int(b * RATE) - int(a * RATE); x[int(a * RATE):int(b * RATE)] = 0.3 * np.sin(2 * np.pi * 180 * np.arange(n) / RATE); mid = (a + b) / 2
        units.append(dict({"line": k, "start": a, "end": b + 0.3, "words": [{"w": "one", "s": a, "e": mid}, {"w": "two.", "s": mid, "e": b}]}, **({"take": "0.0"} if take and k < len(spans) - 1 else {})))
    return units, x


@pytest.mark.parametrize("take", [True, False])
def test_a_long_passage_keeps_its_times_beside_a_short_line(take):
    spans = [(0.05, 2.2), (2.6, 4.25), (4.65, 6.45), (6.8, 8.6), (9.05, 10.05), (10.55, 11.0)]; units, x = spoken(spans, take)
    got = CF.heard(units, x, RATE)
    assert all(abs(u["words"][0]["s"] - a) < 0.25 and abs(u["words"][-1]["e"] - b) < 0.35 for u, (a, b) in zip(got, spans)), [(u["words"][0]["s"], u["words"][-1]["e"]) for u in got]


def test_the_hero_of_the_lines_is_the_one_the_pictures_name():
    script = {"paper": {"people": [{"name": "Ilse"}, {"name": "Tom"}]}, "lines": [{"say": "Stop.", "who": "hero", "seen": "Ilse lifts a hand"}, {"say": "Why?", "who": "Tom", "seen": "Tom frowns"}, {"say": "It stops.", "who": "", "seen": "the wave stands"}], "rows": []}
    shots = PF.paper_shots(script); assert [s["who"] for s in shots] == ["Ilse", "Tom", ""]
    assert "hero" not in set().union(*[PP._beings(s) for s in shots])
    del script["paper"]; assert PF.paper_shots(script)[0]["who"] == "hero"      # no name known: as before


def test_a_mend_of_the_sheets_brings_the_sheets_that_are_named(setting):
    setting("PAINTED_ON", "TRUE"); asked = []
    e = ValueError("give back ONLY the sheets named here: sheet 'a': too dark"); e.again = "\n\nTHE SHEETS NAMED: " + json.dumps([{"id": "a"}])
    def read(d):
        if len(asked) == 1: raise e
        return d
    def ask(role, prompt, system="", max_tokens=0, episode=None, step="", **kw): asked.append(prompt); return "{}"
    CW.ask_read(CW.Purse("T53", spent=lambda ep: 0.0, keep=0.0, stop=9999.0), ask, "strangers", "S", "P", read)
    assert "THE SHEETS NAMED" not in asked[0] and asked[1].rstrip().endswith('[{"id": "a"}]') and "too dark" in asked[1]


def test_a_mans_pose_makes_him_no_winged_being_and_every_being_is_asked_for_what_it_always_has():
    """RULES 56: a coat flung open "like broken wings" in a fall made a young man a being that needs its features, twice, and the sheets were asked again."""
    fig = {"id": "f", "kind": "figure", "of": "Tom", "look": "Tom, he, a broad young man with black curls in a brown coat", "fields": [{"name": "falls", "text": "his coat is flung open like broken wings"}]}
    assert not PP._is_nonordinary(fig) and not [x for x in PP.sheet_faults([fig], []) if "expects" in x]
    assert PP._is_nonordinary(dict(fig, look="Tom, he, a young man with great white wings"))
    a, b = dict(fig, of="the storm being", expects=["body of cloud", "rain face", "long arms", "lit eyes"]), dict(fig, id="g", kind="faces", of="the storm being", expects=["a body of cloud", "rain face", "long arms", "lit eyes"])
    assert not [x for x in PP.sheet_faults([a, b], []) if "expects differs" in x]
