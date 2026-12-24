"""STAGE 1, row 8 (24 Dec 2026): a story is heard in real recordings alone. Of nine sounds made by code a blind ear named one, so what we have no recording of is left out and the writer is told; a street that is
cut dead and a sound played backwards are recordings too, treated; and the music comes once."""
import json, os, re
import numpy as np, pytest, soundfile as sf
from whatifs import shortab as AB, storyshort as ST, storysound as SS
from tests.test_story_sound import level, made, story, third
from tests.test_story_write import raw

SR = SS._SR
FIRST = ("brushing", "tap_drip", "sock_steps", "busdoor", "shriek", "panic", "run_off", "pigeons", "wing_flap", "wings", "pencil", "wade", "paper_drip", "drip", "run_gravel", "umbrella_drop", "puddle_step")      # INVISIBLE's

def have(monkeypatch, places=(), **sounds):
    """A library of our own: places of steady noise, and each sound as it is given."""
    lib = dict({n: {"name": n, "place": True} for n in places}, **{n: {"name": n} for n in sounds}); monkeypatch.setattr(SS, "library", lambda: lib)
    monkeypatch.setattr(SS, "_rec", lambda n: SS._peak(SS._rng(n).standard_normal(6 * SR)) if n in places else sounds.get(n))

def rising(): return np.linspace(0.0, 1.0, SR // 2)      # half a second that grows: backwards it falls


def test_the_writer_is_offered_only_what_we_can_play_and_told_of_the_rest(monkeypatch):
    have(monkeypatch, ("rain",), bell=rising(), heart=rising()); assert SS.placed() == ["bell", "stop", "go"] and re.search(r'"what": "one of ([^"]*)"', ST.form())[1] == "bell, stop, go"
    r = raw(); r["beats"][0]["sound"]["hits"] = [{"what": "Gong!", "shot": 1, "at": 0}, {"what": "bell", "shot": 1, "at": 1, "backwards": True}]; st = ST.read(r)      # never a reason to refuse a story
    assert st["beats"][0]["sound"]["hits"] == [{"what": "gong", "shot": 1, "at": 0.0}, {"what": "bell", "shot": 1, "at": 1.0, "backwards": True}]
    said = [w for c, w in ST.faults(st) if c == "sound" and w.startswith("beat 1 ")]; assert len(said) == 1 and "'gong'" in said[0] and "sound" not in ST.BROKEN
    assert "THE MUSIC COMES ONCE" in ST.form()

def test_a_place_is_known_by_its_words_the_longest_name_first(monkeypatch):
    have(monkeypatch, ("rain", "rain_umbrella", "park", "street", "night_street", "bus", "cafe", "bathroom", "river"))
    want = {"the park": "park", "rain": "rain", "a park in the rain": "rain", "rain on an umbrella": "rain_umbrella", "inside the bus": "bus", "a street with a bus stop": "street", "the night street": "night_street", "a car park": "street", "bathroom": "bathroom",
            "restaurant": "cafe", "water": "river", "wind": "high_wind", "night": "air"}
    assert {w: SS.place(w) for w in want} == want and SS.room("wind", SR, SS._rng(1)) is None      # we have no wind here: nothing is heard, nothing is made

def test_a_recorded_place_goes_round_at_the_bed_s_level_without_a_gap(monkeypatch):
    have(monkeypatch, ("park",)); x = SS.room("the park", 20 * SR, SS._rng("p")); assert len(x) == 20 * SR and float(np.sqrt(np.mean(x ** 2))) == pytest.approx(AB.BED_RMS, rel=0.01) and x[:6 * SR] == pytest.approx(x[6 * SR:12 * SR])
    k = SR // 10; assert min(float(np.sqrt(np.mean(x[i:i + k] ** 2))) for i in range(0, len(x) - k, k)) > 0.5 * AB.BED_RMS

@pytest.mark.parametrize("where", ["rain", "cafe"])
def test_the_place_carries_the_film_until_the_music_comes_and_then_lies_low(tmp_path, monkeypatch, where):
    have(monkeypatch, ("rain", "cafe")); loud = {}
    for how in ("bed", "out"):
        st = story(room=where, music=how, silence=0); ck, a, e = third(st); x = sf.read(SS.track(st, ck, ck[-1]["end"], "S", str(tmp_path / f"{how}.wav"), music=lambda m, n: np.zeros(n))["path"])[0][:, 0]; loud[how] = level(x, a + 0.6, e - 0.6)
    assert loud["out"] == pytest.approx(loud["bed"] * SS.ALONE / SS.ROOM_UNDER, rel=0.05)

def quiet(st):
    for b in st["beats"]: b["sound"]["music"] = "out"
    return st

def test_everything_is_cut_dead_on_one_frame_and_back_on_another(tmp_path, monkeypatch):
    have(monkeypatch, ("cafe",), long=np.ones(2 * SR), step=np.ones(SR // 10)); st = quiet(story(hits=[{"what": w, "shot": 1, "at": at} for w, at in (("long", 0.5), ("stop", 1.0), ("step", 2.0), ("go", 3.0))])); _c, a, _e = third(st)
    x, r = made(st, tmp_path); assert r["score"]["dead"] == [(pytest.approx(a + 1.0, abs=0.02), pytest.approx(a + 3.0, abs=0.02))] and r["left_out"] == []
    assert level(x, a + 0.6, a + 0.95) > 0.2 and level(x, a + 1.02, a + 1.98) == 0.0 and level(x, a + 2.0, a + 2.08) > 0.2 and level(x, a + 2.15, a + 2.95) == 0.0 and level(x, a + 3.05, a + 3.3) > 0.02      # what sounded ends; what he does in the stillness is heard

def test_a_stop_without_a_go_lasts_to_the_end_and_over_the_beats(monkeypatch):
    have(monkeypatch); st = story(hits=[{"what": "stop", "shot": 1, "at": 1.0}]); ck, a, _e = third(st); total = ck[-1]["end"]; assert SS.score(st, ck, total)["dead"] == [(pytest.approx(a + 1.0, abs=0.02), total)]
    st["beats"][4]["sound"]["hits"] = [{"what": "go", "shot": 1, "at": 0.0}]; b = next(c["start"] for c in ck if c["beat"] == 5); assert SS.score(st, ck, total)["dead"][0][1] == pytest.approx(b, abs=0.02)

def test_a_sound_played_backwards_ends_on_its_frame(tmp_path, monkeypatch):
    have(monkeypatch, bang=1.0 - rising()); st = quiet(story(hits=[{"what": "bang", "shot": 1, "at": 2.0, "backwards": True}], room="")); _c, a, _e = third(st)
    for b in st["beats"]: b["sound"]["room"] = ""
    x, _r = made(st, tmp_path); assert level(x, a + 1.4, a + 1.98) > 0.05 and level(x, a + 1.9, a + 1.98) > 3 * level(x, a + 1.5, a + 1.6) and level(x, a + 2.02, a + 2.5) == 0.0

def test_invisible_s_music_comes_at_the_turn_and_leaves_one_hole_where_he_is_missed():
    st = ST.read(json.loads(ST._file(os.path.join("first", "invisible.json"))))
    how = [b["sound"]["music"] for b in st["beats"]]; assert how == ["out"] * 10 + ["bed", "out", "bed", "bed"] and st["beats"][10]["lines"][0]["say"].startswith("She doesn't") and ST.seconds(st) == pytest.approx(49.4)
    assert all(h["what"] in FIRST for b in st["beats"] for h in b["sound"]["hits"]) and {b["sound"]["room"] for b in st["beats"]} == {"bathroom", "street", "bus", "park", "wind in leaves", "rain", "rain on an umbrella"}

def test_all_the_first_film_places_is_there_but_a_quiet_bathroom():
    """No free recording of a quiet tiled room was found (24 Dec 2026): it is left out, the brush and the tap are heard alone."""
    st = ST.read(json.loads(ST._file(os.path.join("first", "invisible.json"))))
    assert {h["what"] for b in st["beats"] for h in b["sound"]["hits"] if SS._rec(h["what"]) is None} == set() and {b["sound"]["room"] for b in st["beats"] if SS._rec(SS.place(b["sound"]["room"])) is None} == {"bathroom"}

def test_a_stand_in_is_played_softer(tmp_path, monkeypatch):
    have(monkeypatch, good=np.ones(SR // 10), weak=np.ones(SR // 10)); SS.library()["weak"]["level"] = 0.5; st = quiet(story(hits=[{"what": "good", "shot": 1, "at": 1.0}, {"what": "weak", "shot": 1, "at": 2.0}])); _c, a, _e = third(st)
    for b in st["beats"]: b["sound"]["room"] = ""
    x, _r = made(st, tmp_path); weak, good = level(x, a + 2.01, a + 2.09), level(x, a + 1.01, a + 1.09); assert weak == pytest.approx(0.5 * good, rel=0.05) and weak > 0.05

def test_a_sound_nobody_has_buys_no_rewrite(monkeypatch):
    """It stands on the story's row and is left out of the film; a rewrite is paid only for what the viewer would miss."""
    from whatifs import models as M
    raw = json.loads(ST._file("fake.json"))["story"]; raw["beats"][1]["sound"]["hits"] = [{"what": "a dragon", "shot": 1, "at": 0.5}]; asked = []
    monkeypatch.setattr(M, "ask", lambda role, *a, **k: asked.append(role) or json.loads(json.dumps(raw if role == "story_writer" else {})))
    st, notes = ST.write("SHSND"); assert asked.count("story_writer") == 1 and [n for n in notes if n.startswith("sound: ") and "a_dragon" in n] == notes and len(notes) == 1

def test_every_placed_sound_begins_at_once():
    """A recording is laid with its first sample on the frame of its cause: a quiet lead-in (the sneeze that was handed over began after 1.2 s) would be heard late."""
    late = {}
    for n in SS.placed():
        if n in (SS.STOP, SS.GO): continue
        x = SS._rec(n); k = SR // 100; e = np.sqrt((x[:len(x) // k * k].reshape(-1, k) ** 2).mean(1)); t = int(np.argmax(e > e.max() / 16)) / 100
        if t > 0.15: late[n] = t
    assert late == {}

def test_the_films_ask_only_for_what_is_there_and_the_office_is_heard():
    for f in ("invisible", "hundred-feet-tall", "read-minds", "boss", "stop-time", "take-back"):
        st = ST.read(json.loads(ST._file(os.path.join("first", f + ".json")))); assert {h["what"] for b in st["beats"] for h in b["sound"]["hits"]} <= set(SS.placed()), f
    st = ST.read(json.loads(ST._file(os.path.join("first", "boss.json")))); assert [SS.place(b["sound"]["room"]) for b in st["beats"][:2]] == ["office"] * 2 and st["beats"][4]["sound"]["room"] == ""      # nobody is there when the phones ring
