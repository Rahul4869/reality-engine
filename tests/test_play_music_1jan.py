"""1 Jan 2027: NO COMEDY MUSIC IN A FILM FOR GROWN-UPS (PLAY_MUSIC_ON FALSE, whatifs/score.py): nothing named = a low mystery, a funny place without a piece of music,
a long one on a low bed, the music back on the next feeling, and never more than a third of a film without any. Invented lines, no network (WI_FAKE=1)."""
import numpy as np
import pytest

from whatifs import comicfilm as CF, musicmade as MM, score as SC, stagesound as SO, storysound as SS

SR = SS._SR


@pytest.fixture
def cell(setting):
    """Set the cell: cell("TRUE")."""
    put = lambda v: setting("PLAY_MUSIC_ON", v); put("FALSE"); return put


def film(specs, line_s=4.0, painted=True):
    """(script, clock, total): one line of `line_s` seconds a spec, each with its marks."""
    lines, rows, words, cl = [], [], [], []
    for i, s in enumerate(specs):
        lines.append({"say": f"w{i}a w{i}b", "who": "", **s}); rows.append({"line": i, "word": 0, "kind": "scene", "place": "hall", "who": [], "sound": "", "wants": ""})
        for j in range(2): words.append({"w": f"w{i}{j}", "t0": i * line_s + j * line_s / 2, "t1": i * line_s + (j + 1) * line_s / 2})
        cl.append({"first": 2 * i, "last": 2 * i + 1, "who": ""})
    return {"rows": rows, "lines": lines, "plan": {}, "paper": {}, **({"painted": {}} if painted else {})}, {"words": words, "lines": cl}, len(specs) * line_s


def bare(y, least=0.1):
    """The seconds of `y` without any music."""
    w = int(least * SR); return sum(least for i in range(0, len(y) - w, w) if np.max(np.abs(y[i:i + w])) < 1e-5)


def level(y, a, b): return 20 * np.log10(float(np.sqrt(np.mean(np.asarray(y)[int(a * SR):int(b * SR)] ** 2))) + 1e-9)


def test_a_short_without_a_known_palette_gets_a_low_mystery(cell):
    s, c, t = film([{}] * 10)
    assert SC.one_mood(s, c, t, "") == ("MYSTERY", -SC.LOW_DB)
    assert SC.one_mood(s, c, t, "PLAYFUL")[0] == "TENDER" and SC.one_mood(s, c, t, "EPIC") == ("EPIC", 0.0)
    assert SC.one_mood(film([{"face": "sad"}] * 10)[0], c, t, "")[0] == "TENDER"      # its own lines say it
    assert SC.one_mood(film([{}] * 10, painted=False)[0], c, t, "") == ("PLAYFUL", 0.0)      # a film of the old stage stays
    cell("TRUE"); assert SC.one_mood(s, c, t, "") == ("PLAYFUL", 0.0)


def test_a_part_of_a_long_film_without_a_word_of_mood_is_a_low_mystery(cell):
    s, c, t = film([{}] * 45)
    p = SC.plan(s, c, t); assert p["parts"] and p["low"] == list(range(len(p["parts"]))) and "PLAYFUL" not in {m for _a, _b, m, _l in p["parts"]} and p["parts"][0][2] == "MYSTERY"
    glad = SC.plan(*film([{"face": "happy"}] * 45)); assert {m for _a, _b, m, _l in glad["parts"]} <= {"TENDER", "MYSTERY"}
    wish = film([{}] * 45); wish[0]["paper"] = {"kind": "WISH"}; assert "PLAYFUL" not in {m for _a, _b, m, _l in SC.plan(*wish)["parts"]}
    cell("TRUE"); s["rows"][22:] = [{**r, "place": "hill"} for r in s["rows"][22:]]      # two parts: the last one is never playful (score.plan), on the old way too
    assert [m for _a, _b, m, _l in SC.plan(s, c, t)["parts"]] == ["PLAYFUL", "EPIC"]


def test_a_funny_part_of_12_seconds_has_no_music_and_its_own_sound_stands_nearer(cell):
    s, c, t = film([{"danger": True}] * 10 + [{"joke": 2}] * 3 + [{"danger": True}] * 12)      # funny from 40 to 52
    assert SC.funny_places(s, c, t) == [(40.0, 52.0)]
    y = np.random.default_rng(1).normal(0, 0.1, int(t * SR)); rooms = np.full(len(y), 0.01); hits = [{"t": 45.0, "name": "a", "gain": 1.0}, {"t": 70.0, "name": "b", "gain": 1.0}]
    out, h, r = SC.rests(s, c, t, "f1", y, hits, rooms)
    assert np.max(np.abs(out[int(40.05 * SR):int(51.95 * SR)])) == 0 and np.array_equal(out[:int(39 * SR)], y[:int(39 * SR)]) and abs(level(out, 54, 60) - level(y, 54, 60)) < 0.1
    assert 1.0 <= 20 * np.log10(r[int(46 * SR)] / 0.01) <= 2.0 and r[int(80 * SR)] == 0.01 and h[0]["gain"] > 1.1 and h[1]["gain"] == 1.0
    cell("TRUE"); assert SC.rests(s, c, t, "f1", y, hits, rooms)[0] is y


def test_a_funny_part_of_40_seconds_gets_a_low_bed_after_twenty(cell, monkeypatch):
    s, c, t = film([{"danger": True}] * 15 + [{"joke": 2}] * 10 + [{"danger": True}] * 20)      # funny from 60 to 100
    y = np.random.default_rng(2).normal(0, 0.1, int(t * SR)); out, _h, _r = SC.rests(s, c, t, "f2", y)
    assert 19 <= bare(out) <= 21.5 and bare(out[int(82 * SR):int(99 * SR)]) < 2 and level(out, 83, 98) < level(y, 83, 98) - 3
    asked = []; real = SS.piece; monkeypatch.setattr(SS, "piece", lambda mood, n, name: asked.append(mood) or real(mood, n, name)); SC.rests(s, c, t, "f2", y)
    assert asked == ["MYSTERY"]


def test_no_film_is_without_music_for_more_than_a_third_of_it(cell):
    y = lambda t: np.random.default_rng(3).normal(0, 0.1, int(t * SR))
    for specs in ([{"joke": 1}] * 12, [{"joke": 1}] * 60, ([{"joke": 1}] * 2 + [{"danger": True}] * 2) * 20, ([{"joke": 1}] * 5 + [{"danger": True}]) * 10):
        s, c, t = film(specs); assert bare(SC.rests(s, c, t, "f3", y(t))[0]) <= t / 3 + 1.5, specs[:6]


def test_the_music_comes_back_on_danger_on_the_great_blow_and_on_its_own_stroke(cell):
    s, c, t = film([{"danger": True}] * 5 + [{"joke": 2}] + [{}] + [{"danger": True}] * 20)      # the plain line after the joke waits with it
    assert SC.funny_places(s, c, t) == [(20.0, 28.0)] and SC.funny_places(s, c, t, back=[23.0]) == [(20.0, 23.0)]
    y = np.full(int(t * SR), 0.01); y[int(28.6 * SR):] = 0.2; out = SC.rests(s, c, t, "f4", y)[0]
    assert np.max(np.abs(out[int(28.1 * SR):int(28.5 * SR)])) == 0 and abs(out[int(28.75 * SR)] - 0.2) < 1e-6
    assert SC.funny_places(*film([{"joke": 1, "danger": True}] * 8)) == []      # a joke in danger keeps the danger's music


def test_the_bed_of_a_painted_short_is_laid_this_way(cell, monkeypatch, tmp_path):
    import soundfile as sf
    s, c, t = film([{"danger": True}] * 4 + [{"joke": 2}] * 2 + [{"danger": True}] * 6); asked = []
    monkeypatch.setattr(CF, "music", lambda mood, n, name: asked.append(mood) or np.full(n, 0.1)); monkeypatch.setattr(SO, "rooms", lambda rows, sp, n, *a: np.zeros(n))
    from whatifs import paintfilm as PF
    for name in ("breaths", "hits", "strikes", "huge"): monkeypatch.setattr(PF, name, lambda *a, **k: [])
    CF.bed(s, c, t, "sh1", str(tmp_path / "bed.wav"), SR); y, _r = sf.read(str(tmp_path / "bed.wav"))
    assert asked == ["MYSTERY"] and np.max(np.abs(y[int(17 * SR):int(23.5 * SR)])) < 1e-4 and abs(y[int(10 * SR)]) > 0.05


def test_the_films_own_music_is_not_ordered_as_a_comedy(cell):
    s, c, t = film([{}] * 60); s["paper"] = {"kind": "WISH"}
    paper = dict(MM.code_paper(s, c, t), instruments=["clarinet", "pizzicato strings", "marimba", "accordion", "celesta"]); paper["stretches"][1][2] = "light and playful"
    said = " ".join(o["words"] for o in MM.orders(s, c, t, paper=paper)).lower()
    assert not any(x in said for x in ("comedy", "playful", "pizzicato", "marimba", "accordion")) and "clarinet" in said
    cell("TRUE"); said = " ".join(o["words"] for o in MM.orders(s, c, t, paper=paper)).lower(); assert "playful" in said and "marimba" in said
