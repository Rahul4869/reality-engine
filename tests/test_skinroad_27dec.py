"""THE PAINTED PICTURES REACH EVERY MACHINE THAT DRAWS (27 Dec 2026): a film's kept skins and handed-in heads are laid in its stage folder on the film's own job, on the four drawing machines and on Modal (through the copied stage folder), taken away after; a lost picture fails its scene, is dropped before the next start, and the scene is then drawn plain under a new name. No buyer runs on a drawing machine. The hand-in (tools/art_in.py, .github/workflows/art_in.yml) takes the draft "painted" release into Drive. Fakes only, no net."""
import datetime as dt, io, json, os, re, subprocess, sys, time
from types import SimpleNamespace
import pytest, yaml
from PIL import Image
from whatifs import builds as BLD, cloud_stage as CD, comicstage as CG, core, freemotion as FM, manage as MG, setfilm as SF, sellers as SL, skins as SK, stagejob as SJ, storymask as MASK

NOW = dt.datetime(2026, 12, 30, 9, 0, tzinfo=dt.timezone.utc)
WALL = "painted_kitchen_day_front.png"
STREET = "painted_street_night_front.png"
ROWS = [{"line": 0, "word": 0, "kind": "scene", "place": "kitchen", "light": "day", "who": [{"person": "hero"}]},
        {"line": 1, "word": 0, "kind": "scene", "place": "street", "light": "night", "who": [{"person": "hero"}, {"person": "ann"}]}]
CLOCK = {"words": [{"w": "a", "t0": i * 2.0, "t1": i * 2.0 + 2.0} for i in range(2)], "lines": [{"first": i, "last": i, "who": ""} for i in range(2)]}


def _clock(n):
    return {"words": [{"w": "a", "t0": i * 2.0, "t1": i * 2.0 + 2.0} for i in range(n)], "lines": [{"first": i, "last": i, "who": ""} for i in range(n)]}


def _png_bytes():
    b = io.BytesIO(); Image.new("RGB", (8, 8), (200, 120, 60)).save(b, "PNG"); return b.getvalue()


def _store(name, data):
    from whatifs import publish as PUB
    with open(os.path.join(PUB._fake_drive(), name), "wb") as f:
        f.write(data)


def _clear_store():
    from whatifs import publish as PUB
    d = PUB._fake_drive()
    for n in os.listdir(d):
        if n.startswith(("painted_", "head_", "heads_")):
            os.remove(os.path.join(d, n))


@pytest.fixture(autouse=True)
def art_world(monkeypatch, tmp_path):
    _clear_store()
    stage = tmp_path / "stage"; stage.mkdir()
    monkeypatch.setattr(CG, "STAGE", str(stage))
    monkeypatch.setattr(SK, "WORK", str(tmp_path / "work"), raising=False)
    yield stage
    _clear_store()


class W: pass


def _world(monkeypatch, tmp_path, script, concat=False):
    w = W(); w.kept, w.sent, w.seen = {}, [], {}
    def store(p, what, wd, names, note=None): w.kept[what] = ({n: open(os.path.join(wd, n), "rb").read() for n in names}, note or {})
    def back(p, wd, only=""):
        for what, (files, _n) in list(w.kept.items()):
            if only and what != only: continue
            for n, b in files.items():
                dest = os.path.join(wd, n); os.makedirs(os.path.dirname(dest) or wd, exist_ok=True); open(dest, "wb").write(b)
        return {k: n for k, (_f, n) in w.kept.items() if not only or k == only}
    monkeypatch.setattr(SF, "_store", store); monkeypatch.setattr(SF, "_back", back)
    monkeypatch.setattr(SF, "_rows", lambda p: {k: {"json": json.dumps(n)} for k, (_f, n) in w.kept.items()})
    def draw(p, path, procs, size=()):
        folder = os.path.join(CG.STAGE, "painted")
        w.seen[p["place"]] = {n: open(os.path.join(folder, n), "rb").read() for n in sorted(os.listdir(folder))} if os.path.isdir(folder) else {}
        open(path, "wb").write(p["place"].encode()); open(path[:-4] + ".json", "w").write("{}")
    monkeypatch.setattr(CG, "_draw_scene", draw)
    if concat: monkeypatch.setattr(CG.subprocess, "run", lambda cmd, **k: SimpleNamespace(stdout='{"streams":[{"nb_read_packets":"25","r_frame_rate":"25/1"}]}') if cmd[0] == "ffprobe" else open(cmd[-1], "wb").write(b"film"))      # RULES 38 (b): the join reads each scene's frames first
    from whatifs import machine_time as MT; monkeypatch.setattr(MT, "repo_public", lambda: True)
    monkeypatch.setattr(BLD, "dispatch", lambda wf, i, ref="main": w.sent.append((wf, i)) or True)
    monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(SF, "_BY_HAND", set())
    monkeypatch.setattr(SJ, "WORK", str(tmp_path / "work")); monkeypatch.setattr(SJ, "_keep", lambda p: None)
    w.p = {"id": "SC1", "step": "scenes"}
    for what, name, val in (("script", "script.json", script), ("voice", "voice.json", {"clock": CLOCK, "seconds": 4.0})):
        d = str(tmp_path / what); os.makedirs(d); open(os.path.join(d, name), "w").write(json.dumps(val)); store(w.p, what, d, [name])
    from whatifs import comicfilm as CF; monkeypatch.setattr(CF, "current", lambda: w.p); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [w.p] if y])
    return w


def _cloud_world(monkeypatch, tmp_path, script):
    w = _world(monkeypatch, tmp_path, script)
    for k in FM.KEYS: monkeypatch.setenv(k, "fake-" + k.lower())
    monkeypatch.setattr(FM, "_py", lambda: sys.executable)
    real_run, w.child, w.cloud_seen = subprocess.run, [], {}
    def child(d, limit, allow, script_name="cloud_stage.py"):
        with open(os.path.join(d, "in.json")) as f: told = json.load(f)
        if "jobs" not in told:      # the meter (freemotion._meter, through credit_left)
            open(os.path.join(d, "report.json"), "w").write(json.dumps({"usd": 0.0})); return True
        w.child.append([j["i"] for j in told["jobs"]])
        painted = os.path.join(d, "stage", "painted")
        w.cloud_seen = {n: open(os.path.join(painted, n), "rb").read() for n in sorted(os.listdir(painted))} if os.path.isdir(painted) else {}
        scenes = {str(j["i"]): {"fault": "", "notes": {}, "s": 0.1, "gl": "vk"} for j in told["jobs"]}
        open(os.path.join(d, "report.json"), "w").write(json.dumps({"closed": True, "usd": 0.01, "why": "", "scenes": scenes}))       # before the films: home() reads it as each comes home
        for j in told["jobs"]:
            real_run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=25", "-frames:v", str(j["frames"]), "-c:v", "libx264", "-preset", "ultrafast", os.path.join(d, f"c{j['i']}.mp4")], check=True, timeout=120)
            scenes[str(j["i"])] = {"fault": "", "notes": {}, "s": 0.1, "gl": "vk"}
        open(os.path.join(d, "report.json"), "w").write(json.dumps({"closed": True, "usd": 0.01, "why": "", "scenes": scenes})); return True
    monkeypatch.setattr(FM, "_child", child)
    return w


def _no_buyer(monkeypatch):
    bought = []; monkeypatch.setattr(SL, "buy", lambda *a, **k: bought.append(a)); return bought


# ------------------------------------------------------------------ scene names
def test_a_film_without_any_painted_picture_keeps_todays_fixed_scene_name():
    rows = [{"line": i, "word": 0, "kind": "scene", "place": p} for i, p in enumerate(("kitchen", "street", "bus", "hall", "field"))]
    clock = _clock(5)
    assert CG.files(rows, clock)[0] == "scene000_5cd9129aed96.mp4"      # today's name, exactly (the joined head's scene paper, 27 Dec 2026: its paper now also says the out rate of 60 pictures a second; 1 Jan 2027: and that its colours are true, so an older file is drawn anew): a film with no painted picture keeps it
    with CG.laid_own({"rows": rows}):
        assert CG.files(rows, clock)[0] == "scene000_5cd9129aed96.mp4"


def test_scene_names_carry_the_script_pictures_of_their_place_and_persons_not_the_disk():
    plain = CG.files(ROWS, CLOCK)
    only_wall = CG.files(ROWS, CLOCK, skins=[WALL])
    assert only_wall[0] != plain[0] and only_wall[1] == plain[1]          # only its own place and light
    used = [WALL, "heads_hero_front.json", "head_hero_front_sly.png"]
    dressed = CG.files(ROWS, CLOCK, skins=used)
    assert dressed[0] != plain[0] and dressed[1] != plain[1]              # hero stands in both scenes: his head is in both names
    folder = os.path.join(CG.STAGE, "painted"); os.makedirs(folder)
    open(os.path.join(folder, STREET), "wb").write(b"on disk, not in the script")
    assert CG.files(ROWS, CLOCK, skins=[WALL]) == only_wall and CG.files(ROWS, CLOCK) == plain       # the disk never names a scene
    for n in used: _store(n, b"kept")
    with CG.laid_own({"rows": ROWS, "skins": {"used": used}}):
        assert CG.files(ROWS, CLOCK) == dressed                           # the same names on every machine: from the script, laid alike


# ------------------------------------------------------------------ lay, and taken away
def test_lay_empties_fetches_from_the_kept_store_caches_and_never_buys(monkeypatch):
    _store(WALL, b"wall-bytes"); _store(STREET, b"street-bytes")
    calls = []; real = SK._fetch
    def fetch(name, dest): calls.append(name); return real(name, dest)
    monkeypatch.setattr(SK, "_fetch", fetch); bought = _no_buyer(monkeypatch)
    folder = os.path.join(CG.STAGE, "painted"); os.makedirs(folder); open(os.path.join(folder, "stale.png"), "wb").write(b"old")
    script = {"skins": {"used": [WALL, STREET, "painted_nowhere_day_front.png"]}}
    assert SK.lay(script, CG.STAGE) == ["painted_nowhere_day_front.png"]
    assert sorted(os.listdir(folder)) == sorted([WALL, STREET])           # the stale picture is gone, the kept ones are in
    assert open(os.path.join(folder, WALL), "rb").read() == b"wall-bytes"
    assert calls.count(WALL) == 1 and calls.count("painted_nowhere_day_front.png") == 3 and bought == []
    assert SK.lay(script, CG.STAGE) == ["painted_nowhere_day_front.png"]   # a second lay on this machine: the kept folder saves the download
    assert calls.count(WALL) == 1 and bought == []


def test_a_second_film_never_sees_the_first_ones_pictures():
    _store(WALL, b"kitchen"); _store(STREET, b"street")
    folder = os.path.join(CG.STAGE, "painted")
    with CG.laid_own({"skins": {"used": [WALL]}}):
        assert open(os.path.join(folder, WALL), "rb").read() == b"kitchen"
    assert not os.path.exists(os.path.join(folder, WALL))
    with CG.laid_own({"skins": {"used": [STREET]}}):
        assert os.path.exists(os.path.join(folder, STREET)) and not os.path.exists(os.path.join(folder, WALL))
    with CG.laid_own({"rows": ROWS}):
        assert not os.path.exists(folder) or os.listdir(folder) == []
    with pytest.raises(RuntimeError):
        with CG.laid_own({"skins": {"used": [WALL]}}): raise RuntimeError("boom")       # taken away however it ends
    assert not os.path.exists(os.path.join(folder, WALL))


# ------------------------------------------------------------------ heads in ensure
def test_ensure_adds_the_handed_in_heads_of_its_persons_and_never_buys_them(monkeypatch, tmp_path):
    painted = ["painted_kitchen_day_front.png", "painted_kitchen_day_far.png", "painted_kitchen_day_floor.png"]
    for n in painted: _store(n, b"painted")
    _store("heads_hero_front.json", b"{}"); _store("head_hero_front_sly.png", _png_bytes()); _store("head_hero_front_joy.png", _png_bytes())
    _store("heads_ann_side.json", b"{}")
    _store("heads_bob_front.json", b"{}"); _store("head_bob_front_sly.png", _png_bytes())       # bob is not in this film
    seen_starts = []; real = MASK._in_store
    def listing(name="", starts=False):
        if starts: seen_starts.append(name)
        return real(name, starts)
    monkeypatch.setattr(MASK, "_in_store", listing)
    rows = [{"place": "kitchen", "light": "day", "who": [{"person": "hero"}, {"person": "ann"}]}]
    calls = []
    def buy(kind, text, ep, path, refs=(), **kw):
        calls.append(path); open(path, "wb").write(b"bought"); return path
    got = SK.ensure({"id": "SC9"}, {"rows": rows}, str(tmp_path / "film"), buy=buy, look=lambda *a, **k: "", pays=lambda need_inr: True)
    assert calls == []                                                      # the walls were kept, the heads are handed in: nothing is bought
    assert got["used"][:3] == painted
    assert got["used"][3:] == ["heads_hero_front.json", "head_hero_front_sly.png", "head_hero_front_joy.png", "heads_ann_side.json"]
    assert len(seen_starts) == 1                                            # one listing of the store, not one question a file


# ------------------------------------------------------------------ where the drawer looks
def test_part_draws_each_scene_with_its_wall_laid_and_buys_nothing(monkeypatch, tmp_path):
    _store(WALL, b"wall-bytes")
    w = _world(monkeypatch, tmp_path, {"rows": ROWS, "drawer": "stage", "skins": {"used": [WALL]}})
    bought = _no_buyer(monkeypatch)
    for k in range(4): assert SJ.part("SC1", k, NOW)["ok"]
    assert w.seen["kitchen"].get(WALL) == b"wall-bytes" and STREET not in w.seen["street"]
    assert bought == [] and not os.path.exists(os.path.join(CG.STAGE, "painted", WALL))


def test_film_draws_with_its_wall_laid_and_buys_nothing(monkeypatch, tmp_path):
    _store(WALL, b"wall-bytes")
    w = _world(monkeypatch, tmp_path, {"rows": ROWS, "drawer": "stage", "skins": {"used": [WALL]}}, concat=True)
    bought = _no_buyer(monkeypatch); out = str(tmp_path / "silent.mp4")
    with CG.laid_own({"rows": ROWS, "skins": {"used": [WALL]}}):
        assert CG.film(ROWS, {}, CLOCK, out) == out
    assert w.seen["kitchen"].get(WALL) == b"wall-bytes" and bought == []
    assert open(out, "rb").read() == b"film"


def test_run_draw_and_the_cloud_frames_give_the_drawer_the_painted_folder(monkeypatch):
    folder = os.path.join(CG.STAGE, "painted"); os.makedirs(folder); open(os.path.join(folder, WALL), "wb").write(b"wall")
    class R: stdout = json.dumps({"missing": 0, "black": 0}) + "\n"; stderr = ""
    seen = {}
    def run(cmd, **k): seen["env"] = k.get("env") or {}; return R()
    monkeypatch.setattr(CG, "ready", lambda: None); monkeypatch.setattr(CG.subprocess, "run", run)
    CG.run_draw("paper.json", "out", 0, 1)
    assert seen["env"].get("STAGE_PAINTED") == folder and os.path.isfile(os.path.join(seen["env"]["STAGE_PAINTED"], WALL))
    monkeypatch.setattr(CD, "STAGE", CG.STAGE)
    assert CD._frames({"until": time.time() + 600, "frames": 50}, "sheet.json", "out", "vk") == ""
    assert seen["env"].get("STAGE_PAINTED") == folder


def test_cloud_copies_the_wall_with_the_stage_and_its_child_finds_it(monkeypatch, tmp_path):
    _store(WALL, b"wall-bytes")
    w = _cloud_world(monkeypatch, tmp_path, {"rows": ROWS, "drawer": "stage", "skins": {"used": [WALL]}})
    bought = _no_buyer(monkeypatch)
    r = SJ.cloud("SC1", NOW)
    assert r["ok"] and r["made"] == 2 and bought == []
    assert w.cloud_seen.get(WALL) == b"wall-bytes"                          # the copy for Modal brought it, lying in the stage folder
    assert sorted(w.child[0]) == [0, 1]
    assert not os.path.exists(os.path.join(CG.STAGE, "painted", WALL))


# ------------------------------------------------------------------ a lost picture
def test_cloud_leaves_a_scene_whose_picture_is_lost_to_the_machines(monkeypatch, tmp_path):
    w = _cloud_world(monkeypatch, tmp_path, {"rows": ROWS, "drawer": "stage", "skins": {"used": [WALL]}})   # WALL is nowhere kept
    r = SJ.cloud("SC1", NOW)
    assert not r["ok"] and r["made"] == 1 and r["failed"] == [0]
    assert w.child and sorted(w.child[0]) == [1]                            # Modal is not asked for the lost scene
    assert sorted(k for k in w.kept if k.startswith("scene")) == ["scene001"]


def test_a_lost_picture_fails_its_scene_the_next_start_drops_it_and_it_draws_plain_under_a_new_name(monkeypatch, tmp_path):
    script = {"rows": ROWS, "drawer": "stage", "skins": {"used": [WALL]}}
    w = _world(monkeypatch, tmp_path, script, concat=True)
    plain, dressed = CG.files(ROWS, CLOCK), CG.files(ROWS, CLOCK, skins=[WALL])
    with CG.laid_own(script):
        with pytest.raises(CG.NotDrawn, match=re.escape(WALL)): CG.draw(ROWS, CLOCK, 0, str(tmp_path / "x.mp4"))
    assert w.seen == {}                                                     # not drawn plain in silence
    got = [SJ.part("SC1", k, NOW) for k in range(4)]
    assert any(0 in g["failed"] for g in got)
    assert "scene000" not in w.kept and "scene001" in w.kept                # the other scene went home
    with pytest.raises(SF.Waits): SJ.scenes(w.p, script, {"clock": CLOCK, "seconds": 4.0}, str(tmp_path / "film"), NOW)
    assert w.sent[-1][0] == "stage.yml" and script["skins"]["used"] == []   # before the new start, the lost name is dropped...
    assert json.loads(w.kept["script"][0]["script.json"])["skins"]["used"] == []     # ...and the script is kept
    w.seen.clear()
    assert all(SJ.part("SC1", k, NOW)["ok"] for k in range(4))
    assert w.kept["scene000"][1] == {"file": plain[0]} and plain[0] != dressed[0]    # drawn plain, under its new name
    assert w.seen["kitchen"] == {}


# ------------------------------------------------------------------ the hand-in
def test_art_in_takes_every_good_asset_of_the_draft_painted_release_and_refuses_the_rest(capsys):
    from tools import art_in as AI
    png = _png_bytes()
    names = [WALL, "head_hero_front_sly.png", "heads_hero_front.json", "notes.txt",
             "painted_street_day_front.png", "painted_hill_day_far.png", "head_hero_front_happy.png"]
    assets = [{"name": n, "url": f"u{i}", "size": 13 * 1024 * 1024 if n == "painted_hill_day_far.png" else 4} for i, n in enumerate(names)]
    rels = [{"draft": False, "tag_name": "painted", "name": "painted", "assets": [{"name": "old.png", "url": "ux", "size": 1}]},
            {"draft": True, "tag_name": "other", "name": "other", "assets": [{"name": "no.png", "url": "uy", "size": 1}]},
            {"draft": True, "tag_name": "painted", "name": "painted", "assets": assets}]
    class Resp:
        def raise_for_status(self): pass
        def json(self): return rels
    assert [m["name"] for m in AI._release_assets("o/r", "tok", get=lambda url, headers=None, timeout=None: Resp())] == names
    from tests.test_artmouth_28dec import RIGHT, _face_png, _list_bytes      # a head goes in only with its own measured mouth box (28 Dec 2026)
    head = _face_png()
    data = {"u0": png, "u1": head, "u2": _list_bytes(sly=RIGHT), "u3": png, "u4": b"not a png", "u5": b"small", "u6": png}
    fetched, store = [], {WALL: b"old wall"}
    def download(m): fetched.append(m["url"]); return data[m["url"]]
    def put(name, blob):
        was = name in store; store[name] = blob; return was
    assert AI.main([], fetch_release=lambda repo, tok: AI._release_assets("o/r", "tok", get=lambda url, headers=None, timeout=None: Resp()), download=download, put=put) == 0
    out = capsys.readouterr().out
    assert out.count("\n") == 1 and out.startswith("2 new, 1 replaced, 4 refused: "), out
    for n in ("notes.txt", "painted_street_day_front.png", "painted_hill_day_far.png", "head_hero_front_happy.png"): assert n in out
    assert set(store) == {WALL, "head_hero_front_sly.png", "heads_hero_front.json"} and store[WALL] == png
    assert "u5" not in fetched                                              # the oversize asset is refused from its size, never fetched
    assert AI._check(WALL, png) == "" and AI._check("heads_hero_front.json", b'{"sly": {}}') == "" and AI._check(WALL, b"x")


def test_the_hand_in_workflow_is_started_by_hand_writes_only_and_holds_only_the_drive_keys():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    txt = open(os.path.join(root, ".github", "workflows", "art_in.yml"), encoding="utf-8").read(); y = yaml.safe_load(txt)
    assert set((y.get("on") or y[True]).keys()) == {"workflow_dispatch"}
    assert y["permissions"] == {"contents": "write"}
    drive = {"SHEET_ID", "G_CLIENT_ID", "G_CLIENT_KEY", "G_REFRESH", "G_REFRESH_DRIVE"}
    assert {k for k, v in (y.get("env") or {}).items() if "secrets." in str(v)} == drive
    assert set(re.findall(r"secrets\.([A-Z_]+)", txt)) == drive and "schedule" not in txt
    assert y["env"]["GH_REPO"] == "${{ github.repository }}"
    job = list(y["jobs"].values())[0]; assert job["runs-on"] == "ubuntu-latest"
    runs = [str(s.get("run") or "") for s in job["steps"]]
    assert any("python tools/art_in.py" in r for r in runs) and all("${{" not in r for r in runs)


def test_an_upload_that_fails_leaves_the_older_picture(monkeypatch):
    from tools import art_in as AI
    from whatifs import publish as PUB, storymask as MASK
    with open(os.path.join(PUB._fake_drive(), "head_keep.png"), "wb") as f: f.write(b"old")
    def broken(*a, **k): raise RuntimeError("upload failed")
    monkeypatch.setattr(PUB, "drive_upload", broken)
    with pytest.raises(RuntimeError): AI._put("head_keep.png", b"new")
    assert MASK._in_store("head_keep.png")


def test_the_heads_are_listed_past_the_first_page(monkeypatch):
    import requests
    from whatifs import core, skins as SK
    names = [f"head_p{i}.png" for i in range(260)]; asked = []
    class R:
        def __init__(s, start): s.start = start
        def raise_for_status(s): pass
        def json(s):
            end = s.start + 200
            return dict({"files": [{"id": n, "name": n} for n in names[s.start:end]]}, **({"nextPageToken": str(end)} if end < len(names) else {}))
    def get(url, headers=None, params=None, timeout=None):
        asked.append(dict(params)); return R(int(params.get("pageToken") or 0))
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(core, "gdrive_headers", lambda: {}); monkeypatch.setattr(requests, "get", get)
    assert SK._store_head_names() == names and len(asked) == 2
    assert asked[0]["pageSize"] == 1000 and "nextPageToken" in asked[0]["fields"]
