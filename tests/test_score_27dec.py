"""27 Dec 2026: THE MUSIC FOLLOWS THE STORY (whatifs/score.py): a long film's bed is scored part by part - borders at its chapters (or at
changes of place), a mood by the seconds of its faces, deeds and tones, another piece than the part before, joins on the frame, a level that
rises to a strike and begins lower after it, one stretch of rooms alone before the last big moment, and no clicks. A Short and a film without
rows stay byte for byte as before. Synthetic scripts, invented words, no network, no key (WI_FAKE=1 from conftest)."""
import os

import numpy as np
import pytest
import soundfile as sf

from whatifs import comicfilm as CF, core, score as SC, stagesound as SO, storysound as SS

SR = SS._SR


def build(specs, line_s=10.0, chapters="each5", stage=False):
    """(script, clock, total) of invented lines: `specs` is one dict a line ({face, move/action, tone, place, strike, crowd, to_spot})."""
    lines, rows, words, clock_lines = [], [], [], []
    places = ["kitchen", "garden"]
    for i, s in enumerate(specs):
        s = dict(s)
        say = f"w{i}a w{i}b w{i}c w{i}d"
        lines.append({"say": say, "who": "", "tone": s.get("tone", ""), **({"strike": True} if s.get("strike") else {})})
        a = i * line_s
        for j, w in enumerate(say.split()):
            words.append({"w": w, "t0": round(a + j * line_s / 4, 3), "t1": round(a + (j + 1) * line_s / 4, 3)})
        clock_lines.append({"first": 4 * i, "last": 4 * i + 3, "who": ""})
        place = s.get("place", places[i % 2])
        if stage:
            who = [{"person": "hero", "spot": "back", "to_spot": s.get("to_spot"), "action": s.get("action", s.get("move") or "idle"),
                    "face": s.get("face", "calm")}]
            if s.get("second"):
                who.append({"person": "nina", "spot": "front", "to_spot": s.get("to_spot"), "action": s.get("action", s.get("move") or "idle"),
                            "face": s.get("face", "calm")})
            row = {"line": i, "word": 0, "kind": "scene", "place": place, "light": "day", "who": who, "sound": "", "wants": s.get("wants", "")}
        else:
            row = {"line": i, "word": 0, "kind": "pair", "place": place, "crop": "whole", "light": "day",
                   "who": [{"person": "hero", "pose": s.get("pose", "stand"), "face": s.get("face", "calm"), "at": [0.4, 0.9], "scale": 1.0}],
                   "move": s.get("move", ""), "camera": "still", "thing": None, "words": "", "sound": "", "wants": s.get("wants", "")}
        if s.get("crowd"):
            row["crowd"] = s["crowd"]
        rows.append(row)
    script = {"rows": rows, "lines": lines, "plan": {"palette": "warm"}, "paper": {}}
    if chapters == "each5":
        script["chapters"] = [{"name": f"part {k}", "line": i} for k, i in enumerate(range(0, len(specs), 5))]
    elif chapters:
        script["chapters"] = chapters
    return script, {"words": words, "lines": clock_lines}, float(len(specs) * line_s)


def plain(n):
    return [{} for _ in range(n)]


def db(x, a, b):
    seg = np.asarray(x)[int(a * SR):int(b * SR)]
    return 20 * np.log10(float(np.sqrt(np.mean(np.asarray(seg, np.float64) ** 2))) + 1e-12) if len(seg) else -240.0


def rms(x, a, b):
    seg = np.asarray(x)[int(a * SR):int(b * SR)]
    return float(np.sqrt(np.mean(np.asarray(seg, np.float64) ** 2))) if len(seg) else 0.0


def sine(n, freq=220.0, offset_s=0.0, level=0.1):
    t = (np.arange(n) + offset_s * SR) / SR
    return level * np.sqrt(2) * np.sin(2 * np.pi * freq * t)


def const_fetch(record, freq=220.0):
    def fetch(piece, mood, n, offset, seed):
        record.append({"piece": (piece or {}).get("name") if isinstance(piece, dict) else piece, "mood": mood, "n": n, "offset": offset})
        return sine(n, freq, offset)
    return fetch


@pytest.fixture
def fetched(monkeypatch):
    seen = []
    monkeypatch.setattr(SC, "fetch_piece", const_fetch(seen))
    return seen


def scored(script, clock, total, name="SCSCORE"):
    y, laid = SC.wave(script, clock, total, name)
    assert len(y) == int(total * SR)
    return y, laid


# ------------------------------------------------------------------ borders
def test_borders_are_the_chapter_frames_and_cover_the_film():
    script, clock, total = build(plain(45))
    got = SC.sections(script, clock, total)
    assert [round(s[0]) for s in got] == list(range(0, 450, 50)) and got[-1][1] == 450.0
    assert all(len(s) == 4 and s[2] in SC.MOODS for s in got)
    script2 = dict(script, chapters=None, paper={"chapters": script["chapters"]})
    assert [round(s[0]) for s in SC.sections(script2, clock, total)] == list(range(0, 450, 50))      # a desk paper's chapters, in its paper


def test_a_part_over_80_is_cut_at_the_place_change_nearest_its_middle():
    script, clock, total = build(plain(20), chapters=[{"name": "one", "line": 0}])                   # one chapter, places change every line
    assert [round(s[0]) for s in SC.sections(script, clock, total)] == [0, 50, 100, 150]
    script, clock, total = build(plain(20), chapters=[{"name": "a", "line": 0}, {"name": "b", "line": 10}])
    assert [round(s[0]) for s in SC.sections(script, clock, total)] == [0, 50, 100, 150]


def test_without_chapters_each_part_lasts_30_to_75_at_changes_of_place():
    script, clock, total = build(plain(45), chapters=None)
    got = SC.sections(script, clock, total)
    assert got[0][0] == 0.0 and got[-1][1] == 450.0
    assert all(30.0 - 1e-6 <= s[1] - s[0] <= 75.0 + 1e-6 for s in got)
    assert all(abs(s[0] / 10 - round(s[0] / 10)) < 1e-6 for s in got[1:])                              # on a change of place (every 10 s here)


# ------------------------------------------------------------------ moods
def test_moods_follow_faces_deeds_and_tones_by_weight_of_seconds():
    specs = ([{"face": "scared"}] * 5 + [{"move": "run", "pose": "run"}] * 5 + [{"face": "sad", "move": "hug", "pose": "hug"}] * 5
             + [{"tone": "low"}] * 5 + plain(5))
    script, clock, total = build(specs)
    assert [s[2] for s in SC.sections(script, clock, total)][:4] == ["MYSTERY", "EPIC", "TENDER", "MYSTERY"]
    specs = [{"face": "scared"}] * 3 + plain(2) + [{"move": "run", "pose": "run"}] * 2 + plain(3) + [{"tone": "soft"}] * 5
    script, clock, total = build(specs)
    assert [s[2] for s in SC.sections(script, clock, total)] == ["MYSTERY", "EPIC", "TENDER"]           # 30 s of scared beats 20 s of running; soft is tender


def test_a_crowd_that_jumps_back_and_a_stage_chase_are_epic():
    specs = ([{"crowd": [{"n": 3, "deed": "jump_back"}]}] * 5
             + [{"action": "walk_rec", "to_spot": "front", "second": True}] * 5
             + [{"face": "happy"}] * 5)
    script, clock, total = build(specs, stage=True)
    assert [s[2] for s in SC.sections(script, clock, total)] == ["EPIC", "EPIC", "PLAYFUL"]


def test_a_strike_in_the_last_third_is_mystery_not_one_before_it():
    specs = plain(5) + plain(5) + [{"face": "happy"}] * 5
    specs[4]["strike"] = True                                                                          # line 4 starts at 40 s: the last third of part one
    specs[5]["strike"] = True                                                                          # line 5 opens part two
    script, clock, total = build(specs)
    moods = [s[2] for s in SC.sections(script, clock, total)]
    assert moods[0] == "MYSTERY" and moods[1] == "PLAYFUL"


def test_the_last_part_is_never_playful_unless_every_face_in_it_is_happy():
    specs = [{"move": "run", "pose": "run"}] * 5 + plain(5)
    script, clock, total = build(specs)
    assert SC.sections(script, clock, total)[-1][2] in ("TENDER", "EPIC")                              # calm faces: no playful ending
    specs = [{"move": "run", "pose": "run"}] * 5 + [{"face": "happy"}, {"face": "laugh"}] * 2 + [{"face": "happy"}]
    script, clock, total = build(specs)
    assert SC.sections(script, clock, total)[-1][2] == "PLAYFUL"


def test_never_the_same_mood_three_parts_running():
    for specs in ([{"move": "run", "pose": "run"}] * 25, plain(20) + [{"face": "happy"}] * 5):
        script, clock, total = build(specs)
        moods = [s[2] for s in SC.sections(script, clock, total)]
        assert all(not (a == b == c) for a, b, c in zip(moods, moods[1:], moods[2:])), moods
    specs = [{"move": "run", "pose": "run"}] * 25
    script, clock, total = build(specs)
    assert [s[2] for s in SC.sections(script, clock, total)][1] != "EPIC"                               # the middle one took its second choice


# ------------------------------------------------------------------ pieces
def test_a_piece_differs_from_the_part_before_and_reuse_begins_elsewhere(monkeypatch, fetched):
    by_mood = {"EPIC": [{"name": "alpha"}, {"name": "beta"}], "PLAYFUL": [{"name": "gamma"}],
               "MYSTERY": [{"name": "delta"}], "TENDER": [{"name": "epsilon"}]}
    monkeypatch.setattr(SS, "_choices", lambda mood, name="", story="": by_mood[mood])
    specs = [{"move": "run", "pose": "run"}] * 10 + plain(5) + [{"move": "run", "pose": "run"}] * 5
    script, clock, total = build(specs)
    _y, laid = scored(script, clock, total)
    assert [f[1].split()[2] for f in laid] == ["alpha", "beta", "gamma", "alpha"]
    assert [f["piece"] for f in fetched] == ["alpha", "beta", "gamma", "alpha"]
    assert fetched[0]["offset"] == 0.0 and fetched[3]["offset"] > 0.0                                  # begun at another place when used again
    assert [s[2] for s in SC.sections(script, clock, total)] == ["EPIC", "EPIC", "PLAYFUL", "EPIC"]


def test_no_piece_we_have_the_music_is_made_by_code(monkeypatch):
    calls = []
    monkeypatch.setattr(SS, "_choices", lambda mood, name="", story="": [])
    def tune(mood, n, rng):
        calls.append((mood, n)); return sine(n)
    monkeypatch.setattr(SS, "tune", tune)                                                              # the real fetch, over the made tune
    specs = [{"move": "run", "pose": "run"}] * 5 + [{"face": "happy"}] * 10
    script, clock, total = build(specs)
    _y, laid = scored(script, clock, total)
    assert [f[1].split()[2] for f in laid] == ["tune", "tune", "tune"]
    assert any(n > 30 * SR for _m, n in calls)                                                         # a later use begins further into it


# ------------------------------------------------------------------ the silent stretch
MOMENT = {"line": 17, "word": "", "at": -10.0, "build": [], "out_from": -1.6, "out_to": 0.0, "hit_sound": "slap",
          "face_from": 0.2, "face_to": 1.4}


def test_one_long_stretch_without_music_right_before_the_last_big_moment(fetched):
    script, clock, total = build(plain(20))
    script["moments"] = [dict(MOMENT)]
    assert SC.silent_stretch(script, clock, total) == pytest.approx([162.0, 170.0])
    y, _laid = scored(script, clock, total)
    assert rms(y, 164, 168) < 1e-4 and rms(y, 150, 158) > 0.05


def test_the_silence_is_never_while_somebody_runs(fetched):
    specs = plain(20)
    for i in (16, 17):
        specs[i] = {"move": "run", "pose": "run"}
    script, clock, total = build(specs)
    script["moments"] = [dict(MOMENT)]
    got = SC.silent_stretch(script, clock, total)
    assert got is not None and 6.0 <= got[1] - got[0] <= 10.0 and got[1] <= 160.0                     # moved before the running starts


def test_without_moments_the_silence_is_before_the_last_strike(fetched):
    for moments in (None, []):
        specs = plain(20)
        specs[17]["strike"] = True
        script, clock, total = build(specs)
        if moments is not None:
            script["moments"] = moments
        assert SC.silent_stretch(script, clock, total) == pytest.approx([162.0, 170.0])


# ------------------------------------------------------------------ tension, joins, level
def test_the_level_rises_to_a_strike_begins_lower_after_it_and_dips_under_quiet_lines(fetched):
    specs = plain(18)
    specs[1]["tone"] = "whisper"
    specs[5]["strike"] = True                                                                          # 50 s: the last line of part one
    specs[8]["strike"] = True                                                                          # 80 s: inside part two
    script, clock, total = build(specs, chapters=[{"name": f"p{k}", "line": i} for k, i in enumerate((0, 6, 12))])
    assert [s[3] for s in SC.sections(script, clock, total)] == pytest.approx([0.0, 0.0, 0.0])
    y, _laid = scored(script, clock, total)
    assert 1.8 < db(y, 47, 49) - db(y, 2, 4) < 2.8                                                      # risen towards the strike
    assert -2.5 < db(y, 50.6, 52.0) - db(y, 2, 4) < -1.2                                               # begun again, 2 dB lower
    assert db(y, 12, 18) < db(y, 2, 9) - 1.2 and db(y, 12, 18) < db(y, 21, 27) - 1.2                    # quieter under a whisper


def test_a_film_with_many_strikes_does_not_fade_away(fetched):
    """Our first long film has eleven strikes: 2 dB taken off for each would leave its end 22 dB under its beginning."""
    specs = plain(30)
    for i in range(2, 28, 2): specs[i]["strike"] = True
    script, clock, total = build(specs, chapters=[{"name": f"p{k}", "line": i} for k, i in enumerate((0, 7, 13, 19, 25))])
    y, _laid = scored(script, clock, total)
    assert min(s[3] for s in SC.sections(script, clock, total)) >= -2.0
    assert abs(db(y, 292, 298) - db(y, 2, 8)) < 3.5


def test_no_click_at_any_join(fetched):
    specs = [{"move": "run", "pose": "run"}] * 5 + [{"face": "scared"}] * 5 + [{"face": "sad", "move": "hug", "pose": "hug"}] * 5 + plain(5)
    script, clock, total = build(specs)
    y, _laid = scored(script, clock, total)
    assert float(np.max(np.abs(np.diff(y)))) <= 0.02


def test_a_moment_at_a_border_is_the_join(fetched):
    script, clock, total = build(plain(20))
    script["moments"] = [{"line": 9, "word": "", "at": 0.5, "build": [], "out_from": -1.6, "out_to": 0.2,
                          "hit_sound": "slap", "face_from": 0.2, "face_to": 1.4}]                      # lands at 100.5 s, on the border at 100 s
    y, _laid = scored(script, clock, total)
    assert rms(y, 99.2, 100.4) < 0.005 and rms(y, 102, 106) > 0.03
    assert abs(float(y[int(100 * SR)] - y[int(100 * SR) - 1])) <= 0.02


def test_the_whole_stays_at_the_beds_level_where_there_is_music(fetched):
    specs = plain(20)
    specs[17]["strike"] = True
    script, clock, total = build(specs)
    y, _laid = scored(script, clock, total)
    quiet = SC.silent_stretch(script, clock, total)
    mask = np.ones(len(y), bool)
    if quiet:
        mask[int(quiet[0] * SR):int(quiet[1] * SR)] = False
    level = float(np.sqrt(np.mean(y[mask] ** 2)))
    assert abs(20 * np.log10(level / 0.1)) <= 0.5


# ------------------------------------------------------------------ used, and not used
def _tone(mood, n, name):
    return sine(n, 220.0)


def test_a_short_and_a_film_without_rows_are_byte_for_byte_as_before(monkeypatch, tmp_path, setting):
    monkeypatch.setattr(CF, "music", _tone)
    script, clock, total = build(plain(6))                                                             # 60 s: a Short's length
    setting("SCORE_ON", "TRUE"); a = CF.bed(script, clock, total, "SCSHORT", str(tmp_path / "a.wav"), SR)
    setting("SCORE_ON", "FALSE"); b = CF.bed(script, clock, total, "SCSHORT", str(tmp_path / "b.wav"), SR)
    assert a == b and (tmp_path / "a.wav").read_bytes() == (tmp_path / "b.wav").read_bytes()
    setting("SCORE_ON", "TRUE")
    script["rows"] = []
    total = 300.0
    a = CF.bed(script, clock, total, "SCNOROWS", str(tmp_path / "c.wav"), SR)
    setting("SCORE_ON", "FALSE"); b = CF.bed(script, clock, total, "SCNOROWS", str(tmp_path / "d.wav"), SR)
    assert a == b and (tmp_path / "c.wav").read_bytes() == (tmp_path / "d.wav").read_bytes()


def test_a_long_film_takes_the_scored_music_in_place_of_its_one_mood(monkeypatch, tmp_path, fetched, setting):
    specs = ([{"move": "run", "pose": "run"}] * 5 + [{"face": "scared"}] * 5
             + [{"face": "sad", "move": "hug", "pose": "hug"}] * 5 + [{"face": "happy"}] * 5)
    script, clock, total = build(specs)
    called = []
    monkeypatch.setattr(CF, "music", lambda mood, n, name: called.append(mood) or np.zeros(n))
    setting("SCORE_ON", "TRUE")
    laid = CF.bed(script, clock, total, "SCLONG", str(tmp_path / "long.wav"), SR)
    music = [x for x in laid if str(x[1]).startswith("music: ")]
    assert [x[1].split()[1] for x in music] == [s[2] for s in SC.sections(script, clock, total)] == ["EPIC", "MYSTERY", "TENDER", "PLAYFUL"]
    assert called == []                                                                                # the one mood is not asked for
    setting("SCORE_ON", "FALSE")
    laid = CF.bed(script, clock, total, "SCLONG", str(tmp_path / "old.wav"), SR)
    assert not [x for x in laid if str(x[1]).startswith("music: ")] and called == ["TENDER"]           # warm, as before, the whole film


def test_stagesound_takes_the_scored_music_and_the_rooms_stay_in_the_silence(monkeypatch, tmp_path, fetched, setting):
    specs = plain(20)
    specs[17]["strike"] = True
    script, clock, total = build(specs, stage=True)
    for r in script["rows"]:
        r["place"] = "kitchen"
    asked = []
    setting("SCORE_ON", "TRUE")
    path = str(tmp_path / "stage.wav")
    laid = SO.bed(script, clock, total, "SFSTAGE", path, SR, music=lambda n: asked.append(n) or np.zeros(n))
    assert [0.0, "slap"] not in laid and [x for x in laid if str(x[1]).startswith("music: ")] and asked == []      # counted on 23 films, 27 Dec 2026: no made-up slap on the first frame (was laid[0] == [0.0, "slap"])
    x, _r = sf.read(path, dtype="float64"); x = x.mean(1) if x.ndim > 1 else x
    assert 0.01 < rms(x, 164, 168) < 0.08                                                                # the room alone
    assert rms(x, 150, 158) > 1.4 * rms(x, 164, 168)


def test_the_switch_ships_on_beside_comic_on():
    assert core.DEFAULTS["SCORE_ON"][0] == "TRUE"
    keys = list(core.DEFAULTS)
    assert keys[keys.index("COMIC_ON") + 1:keys.index("COMIC_ON") + 6] == ["OWN_SCENES_ON", "WHOLE_LOOK_ON", "SAIDSEEN_ON", "PLAY_MUSIC_ON", "SCORE_ON"]      # the switches of the same day, joined 27 Dec 2026; PLAY_MUSIC_ON beside them since 1 Jan 2027
