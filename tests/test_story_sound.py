"""THE STORY ROAD, piece 4 (23 Dec 2026): the sound of a story - the heart on the picture's frames, its rising rate, two hearts that fall into one, true silence,
a room heard before it is seen, and every sound on the frame of its cause (whatifs/storysound.py). By code, Rs 0, no keys."""
import numpy as np
import pytest
import soundfile as sf
from whatifs import shortab as AB, sound as SD, storyshort as ST, storysound as SS

def story(**beat):
    """The offline stand-in's story with `beat`'s sound in its third beat (4.8 s) and nothing but its room elsewhere."""
    import json, os
    st = ST.read(json.load(open(os.path.join(ST.DATA, "fake.json"), encoding="ascii"))["story"])
    for b in st["beats"]: b["sound"].update(heart=[], hits=[], silence=0, inside_of="", event="", breath="", music="bed", room="cafe")
    st["beats"][2]["sound"].update(beat); return st

REAL = SS._rec; PLACES = {k for _rx, k in SS.ROOMS} | set(SS.PLACE.values())
@pytest.fixture(autouse=True)
def library(monkeypatch):
    """Every sound has a recording: our own where we have it, else a short knock (a place: noise)."""
    def rec(name):
        if REAL(name) is not None: return REAL(name)
        r = SS._rng(name); return SS._peak(r.standard_normal(2 * SS._SR)) if name in PLACES else SS._peak(np.sin(2 * np.pi * 180 * np.arange(SS._SR // 4) / SS._SR) * np.exp(-np.arange(SS._SR // 4) / 1500))
    monkeypatch.setattr(SS, "_rec", rec)

def third(st): ck = SS.plain_clock(st); c = next(x for x in ck if x["beat"] == 3); return ck, c["start"], c["end"]
def level(x, a, b): return float(np.sqrt(np.mean(x[int(a * SS._SR):int(b * SS._SR)] ** 2)))
def made(st, tmp_path, ck=None):
    ck = ck or SS.plain_clock(st); r = SS.track(st, ck, ck[-1]["end"], "S", str(tmp_path / "s.wav")); x, sr = sf.read(r["path"]); assert sr == SS._SR; return x[:, 0], r


def test_every_heartbeat_falls_on_a_frame_and_the_rate_rises():
    st = story(heart=[60, 140], inside_of="YOU"); ck, a, e = third(st); h = [t for t, _g, _k in SS.score(st, ck, 46)["hearts"]]
    assert all(abs(t * SS.FPS - round(t * SS.FPS)) < 1e-6 and a <= t < e for t in h) and 6 <= len(h) <= 10
    gaps = np.diff(h); assert 0.8 <= gaps[0] <= 1.05 and gaps[-1] < 0.55 and all(b <= c + 0.05 for c, b in zip(gaps, gaps[1:]))

def test_a_heart_that_goes_on_keeps_its_step():
    st = story(heart=[60, 60]); st["beats"][3]["sound"]["heart"] = [60, 60]; h = [t for t, _g, _k in SS.score(st, SS.plain_clock(st), 46)["hearts"]]
    assert all(abs(g - 1.0) < 0.05 for g in np.diff(h))

def _pairs(event):
    st = story(heart=[80, 80], event=event, inside_of="BOTH"); ck, a, e = third(st); return SS.score(st, ck, 46)["hearts"], a, e
def test_two_hearts_fall_into_one_or_stay_apart():
    h, a, e = _pairs("join"); early = sorted(t for t, _g, _k in h if t < a + 1.0); late = [t for t, _g, _k in h if t > a + 0.7 * (e - a)]
    assert len(set(early)) == len(early) >= 3 and len(late) == 2 * len(set(late)) >= 2      # late: both on the same frame
    h, a, e = _pairs("apart"); assert len({t for t, _g, _k in h}) == len(h)

def test_one_beat_is_missing_and_a_heart_one_leaves_gets_fainter():
    base = len(SS.score(story(heart=[80, 80]), *(lambda c: (c, 46))(SS.plain_clock(story())))["hearts"]); st = story(heart=[80, 80], event="miss")
    h = [t for t, _g, _k in SS.score(st, SS.plain_clock(st), 46)["hearts"]]; assert len(h) == base - 1 and max(np.diff(h)) > 1.4 * min(np.diff(h))
    st = story(heart=[84, 48], event="away"); g = [g for _t, g, _k in SS.score(st, SS.plain_clock(st), 46)["hearts"]]; assert g[-1] < 0.4 * g[0]

def test_a_phone_can_play_our_heart():
    def high(x): X = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / SS._SR); return float(np.sqrt(X[f > SD.PHONE_HZ].sum() / X.sum()))
    assert high(SD.texture("heartbeat", 3.0, "x", SS._SR).mean(1)) < 0.05 and (REAL("heart") is None or high(REAL("heart")) > 0.15)


def test_the_heart_is_heard_on_its_frames_and_the_music_stands_on_it(tmp_path):
    st = story(heart=[70, 110], inside_of="YOU", music="heart"); x, r = made(st, tmp_path); _ck, a, _e = third(st); p = r["score"]["pulses"]; assert len(p) >= 5
    for t in p[1:]: assert level(x, t, t + 0.06) > 3 * level(x, t - 0.10, t - 0.02), t
    assert r["score"]["music"][1][3] == "heart" and r["score"]["inside"] == [pytest.approx((a, a + 4.8))]

def test_half_a_second_of_nothing_is_nothing(tmp_path):
    st = story(heart=[90, 90], silence=1); x, r = made(st, tmp_path); (a, b), = r["score"]["silences"]; assert b - a == pytest.approx(SS.SILENCE_S)
    n, m = int((a + 0.02) * SS._SR), int((b - 0.02) * SS._SR); assert np.max(np.abs(x[n:m])) == 0.0 and np.max(np.abs(r["curve"][n:m])) == 0.0 and level(x, a - 0.5, a - 0.05) > 0.01 and level(x, b + 0.1, b + 0.6) > 0.01

def test_the_room_goes_when_we_go_inside_and_comes_back(tmp_path):
    st = story(inside_of="YOU", music="out", heart=[40, 40]); st["beats"][1]["sound"]["music"] = st["beats"][3]["sound"]["music"] = "out"; x, r = made(st, tmp_path); _c, a, e = third(st)
    h = [t for t, _g, _k in r["score"]["hearts"]]; quiet = next((u, v) for u, v in zip(h, h[1:]) if u > a + 0.6); quiet = (quiet[0] + 0.65, quiet[1] - 0.03)
    assert level(x, *quiet) < 0.02 * level(x, a - 2, a - 0.2) and level(x, e + 0.6, e + 2) > 0.01
    c = r["curve"]; i = lambda t: int(t * SS._SR); assert c[i(a - 0.1)] == 1.0 and 0.2 < c[i(a + 0.25)] < 0.8 and c[i(a + 0.6)] == 0.0 and c[i(e + 0.7)] == 1.0

def test_a_new_room_is_heard_before_it_is_seen_and_the_end_runs_into_the_start():
    st = story(); st["beats"][4]["sound"]["room"] = "rain"; ck = SS.plain_clock(st); a = next(c["start"] for c in ck if c["beat"] == 5); s = SS.score(st, ck, ck[-1]["end"])["rooms"]
    assert 0.3 <= SS.EARLY_S <= 0.6 and [r[2] for r in s] == ["cafe", "rain", "cafe"] and s[1][0] == pytest.approx(a - SS.EARLY_S)
    for b in st["beats"][5:]: b["sound"]["room"] = "rain"
    s = SS.score(st, ck, ck[-1]["end"])["rooms"]; assert [r[2] for r in s] == ["cafe", "rain", "cafe"] and s[-1][0] == pytest.approx(ck[-1]["end"] - SS.EARLY_S)

def test_a_sound_stands_on_the_frame_of_its_cause_in_the_real_length(tmp_path):
    st = story(hits=[{"what": "bell", "shot": 1, "at": 2.4}], music="out"); ck = SS.plain_clock(st); i = next(i for i, c in enumerate(ck) if c["beat"] == 3)
    for c in ck[i:]: c["end"] += 2.4; c["start"] += 2.4 if c is not ck[i] else 0      # the voice needs 7.2 s where 4.8 were planned
    t, what = SS.score(st, ck, ck[-1]["end"])["hits"][0]; assert what == "bell" and t == pytest.approx(ck[i]["start"] + 3.6, abs=1 / SS.FPS)
    for b in st["beats"]: b["sound"]["room"] = ""
    x, _r = made(st, tmp_path, ck); assert level(x, t, t + 0.1) > 0.03 and level(x, t - 0.2, t - 0.02) < 0.001

def test_the_mood_turns_and_comes_back():
    st = ST.first_list()[0]; assert [SS.mood_at(st, k) for k in (1, 8, 9, 11, 12)] == ["PLAYFUL", "PLAYFUL", "TENDER", "TENDER", "PLAYFUL"]
    assert {SS.mood_at(ST.first_list()[4], k) for k in (6, 12)} == {"EPIC"}

@pytest.mark.parametrize("mood", ST.MOODS)
def test_every_mood_has_its_own_music_at_the_bed_s_level(mood):
    n = 12 * SS._SR; x = SS.tune(mood, n, SS._rng("a")); assert float(np.sqrt(np.mean(x ** 2))) == pytest.approx(AB.BED_RMS, rel=0.01)
    other = SS.tune(ST.MOODS[(ST.MOODS.index(mood) + 1) % 4], n, SS._rng("a")); assert abs(float(np.corrcoef(x, other)[0, 1])) < 0.5

def test_every_recording_starts_at_once_and_a_place_is_long_enough_to_go_round():
    for n in names():
        x = REAL(n); assert np.max(np.abs(x)) == pytest.approx(1.0), n
        if SS.library()[n].get("place"): assert len(x) > 5 * SS._SR, n
        else: assert np.max(np.abs(x[:int(0.25 * SS._SR)])) > 0.05 and len(x) < (5 if n == "boss_roar" else 4) * SS._SR, n      # the boss shouts all the way to the trolley: three pictures

def test_every_room_word_of_the_first_five_has_a_room_and_every_voice_a_name():
    kinds = {b["sound"]["room"]: SS.room_kind(b["sound"]["room"]) for st in ST.first_list() for b in st["beats"] if b["sound"]["room"]}
    assert kinds["restaurant"] == "talk" and kinds["hospital"] == "ward" and kinds["wind"] == "wind" and kinds["water"] == "water" and kinds["street"] == "street" and kinds["night"] == "air"
    from whatifs import eleven as EL; assert SS.CAST["SHE"] == "Elara" and EL.CLOSEST["Elara"] == "Jade"      # the voice test of 24 Dec 2026; a refused one is never followed by the narrator, a man
    assert set(SS.CAST) == set(ST.VOICES) and all(v in EL.LASTING for v in SS.CAST.values() if v) and [k for k, v in SS.CAST.items() if not v] == [ST.NARRATOR]      # FOLLOW2 row 5: "" = the narrator's own voice

def test_a_whole_story_of_the_first_five_can_be_heard(tmp_path, capsys):
    SS.main(["whole-day", str(tmp_path / "c.wav")]); x, sr = sf.read(str(tmp_path / "c.wav")); assert len(x) / sr == pytest.approx(ST.seconds(ST.first_list()[0]), abs=0.5) and "heartbeats" in capsys.readouterr().out
    assert not np.isnan(x).any() and np.max(np.abs(x)) < 3

def _voice(tmp_path, spans, total):
    n = int(total * SS._SR); t = np.arange(n) / SS._SR; v = np.zeros(n)
    for a, b in spans: m = (t >= a) & (t < b); v[m] = 0.25 * np.sin(2 * np.pi * 180 * t[m]) * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * t[m]))
    p = str(tmp_path / "v.wav"); sf.write(p, v.astype(np.float32), SS._SR); return p

def test_music_and_heart_go_down_under_the_words_and_come_back(tmp_path):
    st = story(); ck = SS.plain_clock(st); total = ck[-1]["end"]; v = _voice(tmp_path, [(10.0, 16.0)], total); g = SS.under(v, int(total * SS._SR)); i = lambda t: int(t * SS._SR)
    assert g[i(9.5)] == 1.0 and g[i(13)] == pytest.approx(10 ** (-SS.DUCK_DB / 20), rel=0.01) and g[i(17.5)] == pytest.approx(1.0, abs=0.01) and np.all(SS.under(None, 100) == 1.0)
    make = lambda voice: sf.read(SS.track(st, ck, total, "S", str(tmp_path / "t.wav"), voice=voice)["path"])[0][:, 0]; free, low = make(None), make(v)
    assert level(low, 11, 15.5) < 0.4 * level(free, 11, 15.5) and level(low, 5, 9.5) == pytest.approx(level(free, 5, 9.5), rel=0.001)
    st = story(heart=[100, 100], inside_of="YOU", music="out"); _c, a, e = third(st); v = _voice(tmp_path, [(a, e)], total); x = [sf.read(SS.track(st, ck, total, "S", str(tmp_path / "t.wav"), voice=w)["path"])[0][:, 0] for w in (None, v)]
    assert 0.4 < level(x[1], a + 1, e - 0.5) / level(x[0], a + 1, e - 0.5) < 0.75      # the heart goes down less than the music: it is what the scene is about

def test_the_loud_heart_does_not_keep_the_whole_film_quiet(tmp_path, setting):
    setting("SHORT_LUFS", "-14"); setting("SHORT_TRUE_PEAK_DB", "-1")
    st = story(heart=[100, 100], inside_of="YOU"); ck = SS.plain_clock(st); total = ck[-1]["end"]; v = _voice(tmp_path, [(1.0, 12.0), (20.0, 40.0)], total); b = SS.track(st, ck, total, "S", str(tmp_path / "b.wav"), voice=v)["path"]
    m = AB.mix(b, v, str(tmp_path / "m.wav"), under_db=SS.UNDER_DB); lu = SS.loud(m); r = AB.master(m, [{"start": 1.0, "end": 12.0}, {"start": 20.0, "end": 40.0}]); assert lu == pytest.approx(-14, abs=1) and AB.LUFS_BAND[0] <= r["lufs"] <= AB.LUFS_BAND[1] and r["peak"] <= -0.9

def names():
    import os
    return sorted(f[:-4] for f in os.listdir(SS.RECORDED) if f.endswith(".ogg") and f[:-4] in SS.library())      # a struck sound keeps its file and has no line (test_pr2_mends_24dec holds the list)

def test_the_recordings_are_free_whole_and_used():
    import hashlib, json, os
    d = json.load(open(os.path.join(SS.RECORDED, "list.json"), encoding="ascii"))["sounds"]; assert sorted(x["name"] for x in d) == names()
    for x in d: assert x["licence"] == ("our own" if x["maker"] == "our own code" else "CC0 1.0") and x["maker"] and x["from"] and x["what"] and hashlib.sha256(open(os.path.join(SS.RECORDED, x["name"] + ".ogg"), "rb").read()).hexdigest() == x["sha256"] and REAL(x["name"]) is not None
    assert "bell" in SS.placed() and "cafe" not in SS.placed() and not set(SS.BODY) & set(SS.placed())

def test_what_we_have_no_recording_of_is_left_out_and_said_never_made(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(SS, "_rec", lambda name: None); st = story(hits=[{"what": "bell", "shot": 1, "at": 1.0}], heart=[90, 90], breath="fast", music="out", room="rain")
    for b in st["beats"]: b["sound"]["music"] = "out"
    x, r = made(st, tmp_path); assert not x.any() and r["left_out"] == ["bell", "breath", "cafe", "heart", "rain"] and "no recording of bell, breath, cafe, heart, rain" in capsys.readouterr().out
    assert SS.room("cafe", SS._SR, SS._rng(1)) is None and len(SS.tune("PLAYFUL", SS._SR, SS._rng(1))) == SS._SR      # the music is another thing

def test_the_strings_open_when_two_hearts_meet_and_bend_when_they_part():
    a, b = SS.two("join", "TENDER", 3.0), SS.two("away", "TENDER", 3.0); assert level(a, 1.2, 2.0) > 3 * level(a, 0.0, 0.3) and level(b, 1.2, 2.0) > 0.05 and abs(np.corrcoef(a, b)[0, 1]) < 0.9
    assert SS.two("", "TENDER", 3.0) is None and SS.two("miss", "TENDER", 3.0) is None and SS.two("join", "TENDER", 0.5) is None

@pytest.mark.parametrize("narrator", ["Darian", "Sawyer", "Eldrin", "Caleb"])
def test_every_figures_voice_has_a_stand_in_of_its_own(narrator, setting):
    """A refused voice without one fell to the narrator: an old man then sounded like the one who tells the film (26 Dec 2026)."""
    from whatifs import eleven as EL
    setting("SHORT_VOICE_D", f"voice_el_v4|{narrator}")
    for kind, v in SS.CAST.items():
        if v: assert v in EL.CLOSEST and EL.stand_in([v], "figure") not in ("", v, narrator), (kind, v)
