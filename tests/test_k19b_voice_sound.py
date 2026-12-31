"""JOB K19, second pass, everything the viewer hears: one test a mend. Offline, made-up stories only."""
import re
import numpy as np
import pytest
import soundfile as sf
from whatifs import comicfilm as CF, score as SC, shortab as AB, stagesound as SO, storysound as SS, storyvoice as SV
from tests.test_k19_voice_sound import _painted


@pytest.fixture(autouse=True)
def _on(setting): setting("SCORE_ON", "TRUE"); setting("TELL_KINDS_ON", "TRUE")


# ------------------------------------------------------------------ 1. a love film's climax is not scored as a boss battle
def _climax(tmp_path, kind):
    script, clock, total = _painted()
    script["paper"]["tell_kind"] = kind; script["painted"]["shots"][15]["hits"] = [{"t": 106.0, "what": "door"}]
    laid = CF.bed(script, clock, total, "SCK19B" + kind, str(tmp_path / f"{kind}.wav"), 8000)
    return [str(n) for _t, n in laid if str(n).startswith("music:")], list(SO.LAST["blows"]), script, clock

@pytest.mark.parametrize("kind", ["LOVE", "MYSTERY", "WISH", "NATURE"])
def test_a_quiet_kinds_climax_keeps_its_silence_and_gets_no_great_piece_and_no_boom(tmp_path, kind):
    music, blows, script, clock = _climax(tmp_path, kind)
    assert music and not any(g in m for m in music for g in SS.GREAT), music
    assert [b for b in blows if b["deep"]] == [] and [(b["t"], b["name"]) for b in blows] == [(106.0, "door")]      # the deed keeps its own size
    y, _r = sf.read(str(tmp_path / f"{kind}.wav")); at = lambda a, b: float(np.sqrt(np.mean(y[int(a * 8000):int(b * 8000)] ** 2)))
    assert at(105.0, 105.9) < 0.3 * at(20.0, 30.0)      # ... and the music is still silent before it

@pytest.mark.parametrize("kind", ["POWER", "DANGER"])
def test_a_forceful_kinds_climax_keeps_the_great_piece_and_the_blow(tmp_path, kind):
    music, blows, _s, _c = _climax(tmp_path, kind)
    assert any(g in m for m in music for g in SS.GREAT) and [b["t"] for b in blows if b["deep"]] == [106.0]


# ------------------------------------------------------------------ 2. a place sounds like itself, never like the place before it
def test_a_told_films_places_never_carry_the_room_before_them():
    places = ["kitchen", "desert", "beach", "forest", "castle", "harbour"]
    rows = [{"kind": "scene", "place": p, "set": "square", "light": "day"} for p in places]; sp = [(90 * i, 90 * (i + 1)) for i in range(len(places))]
    heard = [SS.place(w) for _a, _b, w in SO._room_runs(rows, sp)]
    assert heard[:4] == ["kitchen", "desert_wind", "beach", "wind_leaves"] and heard[5] == "sea" and len(heard) == 6, heard
    y = SO.rooms(rows, sp, 18 * SS._SR, np.random.default_rng(1)); part = lambda i: float(np.abs(y[int((3 * i + 0.5) * SS._SR):int((3 * i + 2.5) * SS._SR)]).max())
    assert part(1) > 0 and part(3) > 0 and 0 < part(4) < .5 * part(3)      # 1 Jan 2027 (order 8.6): a place we have no recording of is quiet air through its walls, no longer dead silence; never its set's street

def test_a_window_is_not_heard_as_a_howling_wind():
    assert [SS.place(w) for _a, _b, w in SO._room_runs([{"kind": "scene", "place": "window", "light": "day"}], [(0, 90)])] == ["air"]      # no recording of that name

def test_a_card_still_keeps_the_room_it_stands_in():
    rows = [{"kind": "scene", "place": "kitchen", "light": "day"}, {"kind": "insert", "place": "kitchen"}, {"kind": "scene", "place": "kitchen", "light": "day"}]
    assert SO._room_runs(rows, [(0, 30), (30, 60), (60, 90)]) == [[0, 90, "kitchen"]]


# ------------------------------------------------------------------ 3. a figure is never "calm" because its feeling had another word
def _said(tone):
    st = {"figures": [], "beats": [{"lines": [{"who": "hero", "say": "I will not go back there.", "tone": ""}]}, {"lines": [{"who": "hero", "say": "Get away from that door now.", "tone": tone}]}]}
    return SV._units(st)[1][0].mark

def test_a_feeling_in_the_writers_own_word_reaches_the_figures_voice():
    for tone in ("sad", "crying", "furious", "excited", "desperate", "nervous", "mocks", "Begging", "tender"):
        assert _said(tone) != "[calmly]" and re.fullmatch(r"\[[a-z]+\]", _said(tone)), (tone, _said(tone))
    for tone in ("", "sings", "singing", "calm", "close", "none", "neutral", "very very sad", "[shouts]", "ok"):
        assert _said(tone) == "[calmly]", (tone, _said(tone))


# ------------------------------------------------------------------ 4. the blow is the deed's, and nothing else strikes inside the silence before it
@pytest.mark.parametrize("kind", ["POWER", "LOVE"])
def test_the_silence_before_the_greatest_deed_holds_and_the_blow_is_the_deeds_not_a_chairs(tmp_path, kind):
    script, clock, total = _painted(); script["paper"]["tell_kind"] = kind
    script["painted"]["shots"][14]["hits"] = [{"t": 100.0, "what": "chair"}, {"t": 104.9, "what": "chair"}]      # one long before, one inside the hush
    script["painted"]["shots"][14]["layers"] = [{"piece": "hit", "t0": 6.9}]      # ... and the picture strikes there too
    CF.bed(script, clock, total, "SCK19B4", str(tmp_path / "bed.wav"), SS._SR)
    assert [(b["t"], b["name"]) for b in SO.LAST["blows"] if b["deep"]] == ([(106.0, "thud")] if kind == "POWER" else [])
    assert [b["t"] for b in SO.LAST["blows"] if b.get("great") and 104.8 <= b["t"] < 106.0] == []      # or the whole mix, voice too, would dip for it
    r, n = SS._SR, int(total * SS._SR); v = np.zeros(n); v[r:20 * r] = 0.3 * np.sin(2 * np.pi * 300 * np.arange(19 * r) / r)
    mix = str(tmp_path / "mix.wav"); sf.write(mix, np.stack([v, v], 1).astype(np.float32), r); sf.write(AB.stem_paths(mix)["voice"], v.astype(np.float32), r, subtype="FLOAT")
    SO.lift(mix); y = sf.read(mix)[0][:, 0]; at = lambda a, b: float(np.abs(y[int(a * r):int(b * r)]).max())
    assert at(100.0, 100.5) > 0.02 and at(104.9, 105.4) < 0.15 * at(100.0, 100.5)
    assert at(106.0, 106.3) > 0.9 * at(100.0, 100.5) and at(106.0, 106.04) > 0.5 * float(np.abs(SS._rec("thud")[:int(0.04 * r)]).max()) * at(106.0, 106.3)      # the deed itself is not touched, not its first instant


# ------------------------------------------------------------------ 5. the music hears the danger and the sorrow the writer marked
def _moods(marks, kind):
    lines = [dict(marks) for _ in range(3)]; clock = {"words": [{"w": "a", "t0": 40.0 * i, "t1": 40.0 * i + 30} for i in range(3)], "lines": [{"first": i, "last": i} for i in range(3)]}
    return [s[2] for s in SC.sections({"lines": lines, "rows": [{"line": i, "place": f"p{i}"} for i in range(3)], "paper": {"tell_kind": kind}}, clock, 120.0)]

def test_the_writers_marks_of_danger_and_sorrow_move_the_music():
    assert _moods({}, "WISH")[0] == "PLAYFUL"
    assert _moods({"danger": True}, "WISH")[0] == "MYSTERY" and _moods({"felt": "suspense"}, "WISH")[0] == "MYSTERY"
    assert _moods({"sad": True}, "WISH")[0] == "TENDER" and _moods({"felt": "warm"}, "POWER")[0] == "TENDER"
    assert _moods({"danger": "false", "sad": False, "felt": ""}, "WISH")[0] == "PLAYFUL"
