"""24 Dec 2026: every film leaves a small dated file that shows how it was made: all tries of its pictures and clips, the refused ones too, the words each tool was given, its voices, sounds and cut. Offline only."""
import datetime as dt, io, json, os, zipfile
from PIL import Image
from whatifs import core, ladder as LAD, publish as PUB, storypics as SP, storyproof as PROOF, storyrun as STR, storyshort as ST
from tests.test_story_pics import bad, eye, fine, first, scene      # noqa: F401 - fixture
from tests import test_story_pics as TP, test_story_run as TR
from tests.test_story_run import quick, road, spoken      # noqa: F401 - fixture

pics = TP.road

def _box(name):
    with zipfile.ZipFile(os.path.join(PUB._fake_drive(), name)) as z: return {n: z.read(n) for n in z.namelist()}

def test_every_try_lies_in_it_small_the_refused_ones_too_with_the_words_and_what_was_said(pics, eye, tmp_path, monkeypatch):
    st = first(); k = ST.pictures(st)[2]; eye.says(f'The scene: "{scene(st, k)}"\n', bad("arm", "a third arm"), fine()); by, go = pics(st); go(); wd = str(tmp_path / "wd"); core.store().append(ST.TAB, [{"ts": core.iso(), "kind": "story", "id": st["id"], "short_id": "SHST", "note": "second line of beat 3 picked"}])
    from whatifs import voice as VO; import numpy as np; w = os.path.join(wd, "voice.wav"); VO._write_wav(w, np.sin(np.arange(VO.SR * 2) / 20).astype(np.float32) * 0.3, VO.SR)
    v = {"wav": w, "timeline": {"units": [{"text": "Hey."}], "eleven_voices": {"YOU": "Sawyer"}}}; fid = PROOF.keep("SHST", wd, st, STR.plan(st, spoken(st)), v); box = _box(fid); d = json.loads(box["film.json"])
    mine = [t for t in d["tries"] if t["what"] == "picture" and t["shot"] == k]; assert len(mine) >= 2 and [t["taken"] for t in mine].count(True) == 1 and "a third arm" in json.dumps(next(t for t in mine if not t["taken"])["faults"])
    assert {t["shot"] for t in d["tries"] if t["what"] == "clip"} and all(t["words"] and t["by"] for t in d["tries"]) and {t["file"] for t in d["tries"]} - {""} == {n for n in box if n.startswith("tries/")} and all(t["file"] for t in d["tries"] if t["what"] == "picture")
    for n in box:
        if n.startswith("tries/"): assert Image.open(io.BytesIO(box[n])).size[0] <= PROOF.WIDE and len(box[n]) < 150_000, n
    assert d["story"]["title"] == st["title"] and d["rows"][0]["note"] == "second line of beat 3 picked" and d["voices"] == {"YOU": "Sawyer"} and d["lines"] and d["cut"] and d["sounds"] and all(x["licence"] for x in d["sounds"]) and d["music"] and all(x["name"] and x["maker"] and x["licence"] for x in d["music"]) and d["made"].startswith("20") and len(box["voice.ogg"]) > 1000

def test_the_road_leaves_it_its_row_names_it_and_the_ladders_clearing_never_takes_it(quick):
    r = TR.go(); assert r["ok"]; row, = ST.rows("proof"); assert row["short_id"] and row["id"] == f"{first()['id']}|proof"; box = _box(row["short_id"]); assert "film.json" in box
    LAD.read(TR.NOW + dt.timedelta(days=90)); assert "film.json" in _box(row["short_id"])

def test_a_drive_that_is_shut_costs_no_film(quick, monkeypatch):
    monkeypatch.setattr(PROOF, "keep", lambda *a: (_ for _ in ()).throw(OSError("no room"))); assert TR.go()["ok"] and ST.rows("proof") == []
