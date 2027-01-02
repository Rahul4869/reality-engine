"""The making-of of a film drawn by our own 3D kit (2 Jan 2027, item 1582), and what a proof says drew a film. Offline, WI_FAKE=1; the story is invented."""
import copy, json, os, subprocess
import numpy as np, pytest
from PIL import Image, ImageDraw
from whatifs import comicfilm as CF, core, kit3d as KT, sellers as SL
from tests.test_k47_makingof import NOW, SAID, a_film, house, uploads      # noqa: F401 (house is a fixture)
from tests.test_proof_27dec import T0, _read_zip, _zip_of, film_folder

PAPER = {"place": "road", "cast": {"nora": {}, "tim": {}}, "groups": {"both": ["nora", "tim"]}, "shots": [
    {"from": "+0", "who": {"nora": {"at": "wall1"}}, "cam": {"size": "wide"}},
    {"from": "Every evening", "who": {"nora": {}}, "cam": {"size": "bust", "on": "nora"}},
    {"from": "But one evening", "who": {"tim": {}}, "cam": {"size": "face", "on": "tim"}},
    {"from": "Her small helper", "who": {"both": {"do": [["run", "+0.2"]]}}, "cam": {"size": ["full", "waist"]}},
    {"from": "The wind lifts", "who": {}},
    {"from": "Nora grabs", "who": {"nora": {}}, "cam": {"size": "waist"}}]}


def kit_film(tmp_path, fid, paper=PAPER, **k):
    script = {"drawer": "kit3d", "kit3d": copy.deepcopy(paper), "paper": {"people": [{"name": "Nora"}, {"name": "Tim"}]}, "plan": {"palette": "warm"}, "lines": [{"say": s} for s in SAID]}
    return a_film(tmp_path, fid, script=script, **k)


def row_of(fid): return next(r for r in core.store().rows("Specials") if r["id"] == fid)


@pytest.fixture
def nothing_bought(monkeypatch):
    def no(*a, **k): raise AssertionError("a making-of of a 3D film buys and draws nothing")
    monkeypatch.setattr(SL, "buy", no); monkeypatch.setattr(KT, "run_draw", no)


def test_a_3d_film_gives_its_material_out_of_its_own_finished_film(house, tmp_path, nothing_bought):
    from whatifs import makingof as MK
    fid = kit_film(tmp_path, "SC01"); m = MK.material(row_of(fid), str(tmp_path / "again"))
    assert os.path.isfile(m["film"]) and os.path.isfile(m["painting"]) and len(m["sheet"]) == 1 and os.path.isfile(m["sheet"][0])
    shot = m["shot"]; assert shot["flow"]["who"] and shot["t1"] - shot["t0"] >= 2 and shot["t0"] <= shot["hits"][0]["t"] <= shot["t1"]
    assert os.path.basename(m["painting"]) not in ("s001.png", "cast1.png") and {"nora", "Nora", "tim", "Tim"} <= set(m["ours"])
    reel = MK.Reel(m["film"]); near = np.abs(MK._picture(m["painting"]).astype(int) - reel.at(shot["hits"][0]["t"]).astype(int)).mean(); assert near < 3      # the finished still of that very moment


def test_the_words_of_a_3d_film_are_true_and_lawful():
    from whatifs import makingof as MK
    for idea in ("a wind that turns a wheel by itself", "What if the Moon vanished for one night?", "", "a very " * 30 + "long idea"):
        said = MK.words_of(idea, ["Nora"], three=True); all_ = [s for v in said.values() for s in v]; n = sum(len(s.split()) for s in all_)
        assert 90 <= n <= 150 and not [s for s in all_ if MK.faults(s, ["Nora"])] and said["honest"] == MK.SAY3["honest"], (idea, n)
        assert not [s for s in all_ if "paint" in s.lower() or "sheet" in s.lower()] and any("3D" in s for s in said["paint"])
    assert MK.faults("Built in 3D") == [] and MK.faults("Then Tom checked it.") and MK.words_of("x", [])["paint"][0].startswith("Next it is painted")      # a painted film keeps its words


def test_one_made_from_a_3d_film_to_the_end(house, tmp_path, monkeypatch, nothing_bought):
    from whatifs import makingof as MK
    from PIL import ImageFont
    from whatifs import media as MED
    monkeypatch.setattr(MED, "font", lambda size, bold=True: ImageFont.load_default(size))
    from whatifs import models as M
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: {"ok": True})      # the pretend eye
    fid = kit_film(tmp_path, "SC01", views=900)
    for k in (2, 3): a_film(tmp_path, f"SC{k:02d}", views=k)
    got = MK.run(NOW); row = MK.rows()[0]; note = MK._note(row)
    assert got["ok"] and row["status"] == "POSTED" and note["film"] == fid, (got, note.get("why"))
    assert [p for p, _s in note["parts"]] == ["open", "idea", "story", "people", "plan", "paint", "move", "quiet", "sound", "honest", "best"]
    assert "Built in 3D" in note["said"] and "The painting" not in note["said"] and not [s for s in note["said"] if "painted" in s.lower()]
    assert "the staging and the voice use AI tools" in uploads(house)[0]["desc"]


@pytest.mark.parametrize("what", ["scene", "people", "near"])
def test_what_a_3d_film_lacks_is_said_truly(house, tmp_path, what):
    from whatifs import makingof as MK
    paper = {"scene": "typed"} if what == "scene" else copy.deepcopy(PAPER)
    if what == "people": paper["shots"] = [dict(q, who={}) for q in paper["shots"]]
    if what == "near": paper["shots"] = [dict(q, cam={"size": "wide"}) if len(q.get("who") or {}) != 1 else dict(q, cam={"size": "house"}, who={"both": {}}) for q in paper["shots"]]
    fid = kit_film(tmp_path, "SC01", paper=paper)
    with pytest.raises(MK.Missing) as x: MK.material(row_of(fid), str(tmp_path / "again"))
    assert {"scene": "no shots", "people": "nobody", "near": "near still"}[what] in str(x.value) and "paint" not in str(x.value)


# ------------------------------------------------------------------ the proof says who really drew the film
@pytest.mark.parametrize("kind", ["kit3d", "painted"])
def test_the_proof_says_what_really_drew_the_film(tmp_path, setting, kind):
    from whatifs import proof as PRF
    setting("PROOF_ON", "TRUE"); wd = film_folder(tmp_path); path = os.path.join(wd, "script.json")
    with open(path) as f: script = json.load(f)
    script.update({"drawer": "kit3d", "kit3d": PAPER} if kind == "kit3d" else {"painted": {"shots": []}})      # a painted film's script still says "stage"
    with open(path, "w") as f: json.dump(script, f)
    out = PRF.make("SCPROOF1", wd, T0); assert out and out["ok"]
    names, data = _read_zip(_zip_of(out)); man = json.loads(data[next(n for n in names if n.endswith("manifest.json"))])
    who = man["who_drew"]; assert who["drawer"] == kind and "seller" not in who["by"] and "the stage" not in who["by"] and "own drawing program" not in who["by"]      # the appeal's stage claim is not made of it
    assert ("3D" in who["by"]) if kind == "kit3d" else ("painted" in who["by"])
    assert not man.get("triplets")


@pytest.mark.parametrize("three", [True, False])
def test_the_covers_two_halves_are_both_filled(tmp_path, monkeypatch, three):
    import numpy as np
    from PIL import Image
    from whatifs import makingof as MK
    class Film:
        seconds = 4.0
        def __init__(self, path): pass
        def at(self, t): return np.full((90, 160, 3), (200, 30, 30), np.uint8)
    monkeypatch.setattr(MK, "Reel", Film); mat = {"shot": {"t0": 0, "t1": 2}, "film": "x"}
    for name, colour in (("painting", (30, 200, 30)), ("left", (30, 30, 200))): mat[name] = str(tmp_path / (name + ".png")); Image.new("RGB", (160, 90), colour).save(mat[name])
    if not three: mat.pop("left")
    im = np.asarray(Image.open(MK.thumbnail(mat, str(tmp_path)))); assert im[300, 300, 2 if three else 1] > 150 and im[300, 1000, 0] > 150 and im[300, 1000, 1] < 90, "the moment stands on the right (2 Jan 2027: a comment had swallowed it)"
