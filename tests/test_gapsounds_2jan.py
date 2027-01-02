"""K8 (2 Jan 2027): a place that is not a winter street is heard as itself, never with the street's wind (stage3d/sounds.py, sound_paper.py)."""
import importlib.util, json, os, shutil

import numpy as np

STAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "stage3d")
FAKE = "import numpy as np\ndef stadium(seconds, strength, seed):\n    return np.sin(2 * np.pi * 1000 * np.arange(int(seconds * 48000)) / 48000).astype(np.float32)\ndef thunder(seconds, strength, seed):\n    return stadium(seconds, strength, seed)\nSOUNDS = {'thunder': thunder}\nBEDS = {'stadium': stadium}\n"


def load(folder, name):
    spec = importlib.util.spec_from_file_location("gs_" + name, os.path.join(folder, name + ".py")); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def kit(tmp_path, more=True):
    for n in ("sounds.py", "sound_paper.py"): shutil.copy(os.path.join(STAGE, n), tmp_path / n)
    if more: (tmp_path / "sounds_more.py").write_text(FAKE)
    with open(os.path.join(STAGE, "lists.json"), encoding="utf-8") as f: lists = json.load(f)
    return load(str(tmp_path), "sounds"), load(str(tmp_path), "sound_paper"), lists


def paper(place, cues=()):
    return {"seconds": 3.0, "cues": list(cues), "shots": [{"a": 0.0, "b": 3.0, "in": place, "at": ["push", "man"], "cam": [[0, 1.6, 4], [0, 1.5, 0]]}]}


def peak(x, sr):
    return np.argmax(np.abs(np.fft.rfft(x[:, 0]))) * sr / len(x)


def test_a_stadium_is_a_crowd_and_no_wind(tmp_path):
    m, sp, lists = kit(tmp_path); c = sp.convert(paper("stadium"), lists)
    assert [s["place"] for s in c["stretches"]] == ["stadium"]
    assert abs(peak(m.film(c["cues"], c["stretches"], 3.0)[0], m.SR) - 1000) < 5


def test_an_unknown_place_is_a_quiet_room_not_the_street(tmp_path):
    m, sp, lists = kit(tmp_path, more=False)
    harbour, street = (sp.convert(paper(p), lists) for p in ("harbour_office", "road"))
    assert harbour["stretches"][0]["place"] == "room" and street["stretches"][0]["place"] == "street"
    loud = lambda c: float(np.abs(m.film(c["cues"], c["stretches"], 3.0)[0]).max())
    assert loud(harbour) < loud(street) / 4


def test_a_deed_and_a_thing_name_their_cue(tmp_path):
    m, sp, lists = kit(tmp_path); lists["deeds"]["talk"]["cue"] = "thunder"; lists["things"]["boat"]["cue"] = {"stop": "thunder"}
    c = sp.convert(paper("road", [[0.5, "talk", "man", 0, 0, None, None], [1.5, "boat.stop", "boat", 0, 0, None, None]]), lists)
    _air, _deeds, names, dumb = m.film(c["cues"], c["stretches"], 3.0)
    assert [n for _t, n, *_ in names].count("thunder") == 2 and not dumb


def test_the_real_new_sounds_are_registered_when_their_file_is_here():
    if not os.path.isfile(os.path.join(STAGE, "sounds_more.py")): return
    m = load(STAGE, "sounds")
    assert set(m.MORE.SOUNDS) <= set(m.MAKE) and all(m.air_of(b) for b in ("room", "stadium", "crowd", "traffic", "sea", "rain", "fire", "kitchen"))
    air = m.film([{"t": 0.5, "sound": "thunder", "len": 2.0}], [{"a": 0.0, "b": 3.0, "place": "stadium"}], 3.0)
    assert float(np.abs(air[0]).max()) > 0 and float(np.abs(air[1]).max()) > 0 and not air[3]
