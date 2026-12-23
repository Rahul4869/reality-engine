"""FELTM (23 Dec 2026): the shelf of real sounds. No network here: the set's answers are stood in for."""
import hashlib, io, json, os
import numpy as np, pytest, soundfile as sf
from whatifs import realsounds as RS


@pytest.fixture
def web(monkeypatch, tmp_path):
    """The set stood in for: {end of an address: bytes}, and what was asked."""
    monkeypatch.setattr(RS, "WORK", str(tmp_path)); have, asked = {}, []
    def get(url, most=0):
        asked.append(url); assert url.startswith("https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/ccf1acaff12f3f4a4c10052dddafbb6d22152c9b/")
        for k, v in have.items():
            if url.endswith(k): return v
        raise OSError("not there")
    monkeypatch.setattr(RS, "_get", get); return have, asked
def _wav(sr=44100, s=0.5):
    b = io.BytesIO(); sf.write(b, 0.3 * np.sin(np.arange(int(sr * s)) / 20), sr, format="WAV"); return b.getvalue()
def _put(monkeypatch, name, b): monkeypatch.setitem(RS.SHELF, name, dict(RS.SHELF[name], sha256=hashlib.sha256(b).hexdigest()))


def test_the_list_is_fixed_cc0_and_whole():
    c = list(RS.SHELF.values()); assert len(c) == len(RS.SET["clips"]) == 27 and len({x.get("id") for x in c}) == 27
    for x in c: assert x["licence"] == RS.CC0 and x["maker"] and x["what"] and x["seconds"] > 0 and -60 < x["lufs"] < 0 and len(x["sha256"]) == 64 and ("file" in x) != ("id" in x and x["split"] in ("dev", "eval")), x["name"]
    assert {RS.SHELF[f"man1-{n}"]["maker"] for n in ("slow-breath", "fast-breath", "no-1", "no-2", "death-cry")} == {"Artmasterrich"} and {x["maker"] for x in c if x["name"].startswith("man2-")} == {"Drkvixn91"}      # one name, one man


def test_the_shipped_breath_is_on_the_same_shelf_and_needs_no_net(web):
    from whatifs import bodytrack as BT
    p = RS.path("breath"); assert os.path.samefile(p, BT.BREATH) and hashlib.sha256(open(p, "rb").read()).hexdigest() == RS.SHELF["breath"]["sha256"] and web[1] == [] and RS.credit(["breath"]) == ""


def test_a_sound_is_fetched_once_checked_and_said_to_be_unheard(web, monkeypatch, tmp_path):
    have, asked = web; b = _wav(); have["clips/dev/345459.wav"] = b; _put(monkeypatch, "man1-slow-breath", b)
    x, said = RS.read("man1-slow-breath", 48000, str(tmp_path)); assert len(x) == 24000 and x.ndim == 1 and "no ear" in said; RS.read("man1-slow-breath"); assert len(asked) == 1
    assert RS.used(str(tmp_path)) == ["man1-slow-breath"] and "CC BY 4.0" in RS.credit(RS.used(str(tmp_path)))


def test_what_did_not_come_right_is_not_used(web, tmp_path):
    have, asked = web; have["clips/dev/345459.wav"] = _wav(); assert RS.path("man1-slow-breath") is None and len(asked) == 2 and not os.path.isdir(tmp_path / "real_sounds")      # other bytes than the list knows
    assert RS.path("gasp-1") is None and RS.read("no such sound") is None and RS.used(str(tmp_path)) == []


def test_a_clip_that_is_not_cc0_in_the_metadata_is_named(web, monkeypatch):
    have, _asked = web; m = {s: {x["id"]: {"license": RS.CC0, "uploader": x["maker"]} for x in RS.SHELF.values() if x.get("split") == s} for s in ("dev", "eval")}; b = _wav()
    for x in list(RS.SHELF.values()):
        if "id" in x: have[f"/{x['id']}.wav"] = b; _put(monkeypatch, x["name"], b)
    put = lambda: have.update({f"metadata/{s}_clips_info_FSD50K.json": json.dumps(m[s]).encode() for s in m}); put(); assert RS.check() == []
    m["dev"]["344407"]["license"] = "http://creativecommons.org/licenses/by-nc/3.0/"; m["eval"]["389996"]["uploader"] = "another"; put(); assert RS.check() == ["gasp-1: its licence is not CC0", "held-breath-gasp: another maker"]
