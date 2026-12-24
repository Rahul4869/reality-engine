"""THE STORY ROAD, layers and cuts checked before anything is bought (24 Dec 2026). Offline stand-ins only: no key, no network, no money."""
import copy, datetime as dt, json, os, shutil
import cv2, numpy as np, pytest
from whatifs import core, contract as CON, ladder as LAD, sellers as SL, shorts2 as SH, storycut as CUT, storylayer as LAY, storypics as SP, storyrun as STR, storyshort as ST, storyvoice as SV
from tests.test_story_run import NOW, _ledger, _shorts, road, spoken      # noqa: F401 - fixture
@pytest.fixture(autouse=True)
def nothing_is_left_behind():
    """What was read from the broken copies is forgotten: the next test of this process reads the shipped files."""
    yield; LAY._moves.cache_clear(); LAY._piece.cache_clear()
def _copy_shoes(tmp_path, monkeypatch):
    """A self-contained copy of shoes's story, cuts and pieces under tmp_path so tests can remove or break files."""
    src_pieces = os.path.join(os.path.dirname(LAY.file("shoes/floor.jpg")), "..")
    dst_pieces = tmp_path / "pieces"
    shutil.copytree(os.path.join(src_pieces, "shoes"), dst_pieces / "shoes")
    cuts_dir = tmp_path / "cuts"
    cuts_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(LAY.cuts("shoes"), cuts_dir / "shoes.json")
    monkeypatch.setattr(LAY, "file", lambda n: str(dst_pieces / os.path.join(*n.split("/"))))
    monkeypatch.setattr(LAY, "cuts", lambda n: str(cuts_dir / f"{n}.json"))
    LAY._moves.cache_clear()
    LAY._piece.cache_clear()
    raw = json.loads(ST._file(os.path.join("first", "shoes.json")))
    monkeypatch.setattr(ST, "first_list", lambda: [ST.read(copy.deepcopy(raw)) | {"id": raw["id"]}])
    return cuts_dir / "shoes.json", dst_pieces / "shoes"
def _offline_road(monkeypatch, tmp_path):
    """Stub voice, makers and film assembly so a valid layered story passes offline and any stand-in buy is counted."""
    bought = []
    clip = tmp_path / "f.mp4"
    clip.write_bytes(b"film")
    monkeypatch.setattr(SL, "buy", lambda *a, **k: bought.append((a, k)))
    monkeypatch.setattr(SV, "speak", lambda st, ep, wd: dict(spoken(st), secs=[2.5] * len(ST.shots(st))))
    monkeypatch.setattr(SP, "frame_zero", lambda st, ep, wd: (st, {"status": "pass", "why": ""}))
    monkeypatch.setattr(SP, "make", lambda st, secs, ep, wd: {"clips": ["c"] * len(secs), "pictures": ["p"], "by_code": [3, 4, 8, 9, 10, 11, 13, 16, 17], "looked": 1, "again": 0, "soft": {}, "bought": 0, "machine_usd": 0})
    monkeypatch.setattr(STR, "film", lambda st, v, pl, got, ep, wd: {"path": str(clip), "seconds": v["seconds"], "clips": 3, "cover": "", "loop_diff": 1})
    monkeypatch.setattr(STR, "judged", lambda *a: {"ok": True, "failed": [], "rows": [{"feature": "story_film", "status": CON.PASS}]})
    monkeypatch.setattr(LAD, "keep", lambda *a, **k: "")
    return bought
def test_a_story_with_all_its_layer_and_cut_files_passes(road, monkeypatch, tmp_path):
    _copy_shoes(tmp_path, monkeypatch)
    bought = _offline_road(monkeypatch, tmp_path)
    r = SH.run(force=True, now=NOW)
    assert r["ok"] is True and bought == []
@pytest.mark.parametrize("how", ["no_moves_file", "no_entry", "no_piece", "broken_png", "no_alpha_png", "no_cut_piece"])
def test_missing_or_broken_layer_holds_film_names_shot_and_file_and_buys_nothing(road, monkeypatch, tmp_path, how):
    cuts_file, pieces_dir = _copy_shoes(tmp_path, monkeypatch)
    bought = _offline_road(monkeypatch, tmp_path)
    saved = []
    monkeypatch.setattr(SP, "save", lambda *a, **k: saved.append(a))
    core.store().append(ST.TAB, [{"ts": core.iso(NOW), "kind": SP.PAID, "id": "shoes|paid", "short_id": "drive:earlier", "note": "kept", "json": "{}"}])
    if how == "no_moves_file":
        cuts_file.unlink()
        want_file = "shoes.json"
        want_shot = "shot 3"
    elif how == "no_entry":
        data = json.loads(cuts_file.read_text(encoding="utf-8"))
        del data["13"]
        cuts_file.write_text(json.dumps(data), encoding="utf-8")
        want_file = "shoes.json"
        want_shot = "shot 13"
    elif how == "no_piece":
        (pieces_dir / "wool.png").unlink()
        want_file = "wool.png"
        want_shot = "shot 13"
    elif how == "broken_png":
        (pieces_dir / "wool.png").write_bytes(b"not a png")
        want_file = "wool.png"
        want_shot = "shot 13"
    elif how == "no_alpha_png":
        cv2.imwrite(str(pieces_dir / "wool.png"), np.zeros((20, 20, 3), np.uint8))
        want_file = "wool.png"
        want_shot = "shot 13"
    elif how == "no_cut_piece":
        data = json.loads(cuts_file.read_text(encoding="utf-8"))
        data["14"]["pieces"][0]["file"] = "shoes/cut_only.png"
        cuts_file.write_text(json.dumps(data), encoding="utf-8")
        want_file = "cut_only.png"
        want_shot = "shot 14"
    r = SH.run(force=True, now=NOW)
    assert r["ok"] is False and r.get("held") is True
    assert want_shot in r["why"].lower() and want_file in r["why"]
    assert bought == []
    assert saved == []
    assert [row["short_id"] for row in ST.rows(SP.PAID)] == ["drive:earlier"]
    rows = _shorts()
    assert len(rows) == 1 and rows[0]["status"].startswith("HELD (")
    ledger = _ledger(r["id"])
    assert ledger[("short", "story_layers")]["status"] == CON.FAIL
    assert want_shot in ledger[("short", "story_layers")]["evidence"].lower()
    assert want_file in ledger[("short", "story_layers")]["evidence"]
def test_cut_with_different_clip_sha256_still_warns_only(tmp_path, monkeypatch):
    said, fitted = [], []
    monkeypatch.setattr(CUT, "log", lambda m, *a: said.append((m, a)))
    monkeypatch.setattr(SP, "_fit", lambda src, out, secs, most=None: fitted.append((src, secs)) or out)
    p = tmp_path / "other.mp4"
    p.write_bytes(b"different clip bytes")
    st = ST.read(json.loads(ST._file(os.path.join("first", "shoes.json")))) | {"id": "shoes"}
    assert CUT.shown(st, 6, str(p), 2.6, 2.6, "o.mp4") == "o.mp4"
    assert fitted == [(str(p), 2.6)] and len(said) == 1 and said[0][1] == ("WARN",)
